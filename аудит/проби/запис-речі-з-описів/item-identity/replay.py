"""Can a second photo identify an exact catalog row? No transfer of item facts."""
from collections import Counter
import gzip
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[4]


def collisions():
    with gzip.open(ROOT / "джерела/каталог_записи_речей_v2.jsonl.gz") as stream:
        records = {key.split("@")[0]: key for key, _ in map(json.loads, stream)}
    counts = {name: Counter() for name in ("url", "shop_sku", "gallery")}
    with gzip.open(ROOT / "каталог_повний.xml.gz") as stream:
        for _, offer in ET.iterparse(stream):
            if offer.tag != "offer":
                continue
            key = records.pop(offer.attrib["id"], None)
            if key:
                if url := offer.findtext("url"):
                    counts["url"][url] += 1
                if sku := offer.findtext("vendorCode"):
                    counts["shop_sku"][key.split("@")[1], sku] += 1
                if images := tuple(p.text for p in offer.findall("picture") if p.text):
                    counts["gallery"][images] += 1
            offer.clear()
    if records:
        raise ValueError("Missing XML rows")
    for name, counter in counts.items():
        print(name, "present", counter.total(), "repeated groups", sum(n > 1 for n in counter.values()),
              "rows sharing a key", sum(n for n in counter.values() if n > 1))


def read_views():
    def unpack(data, name):
        ids = data[name + "_ids"].tolist()
        hashes = data[name + "_sha"].tolist()
        values = data[name + "_vectors"].astype(float)
        values /= np.linalg.norm(values, axis=1, keepdims=True)
        return dict(zip(ids, zip(hashes, values, strict=True), strict=True))

    with np.load(Path(__file__).with_name("views.npz"), allow_pickle=False) as data:
        return unpack(data, "gallery"), unpack(data, "query")


def rank(gallery, queries, exclude=False):
    keys = list(gallery)
    index = np.stack([row[1] for row in gallery.values()])
    scores = np.stack([row[1] for row in queries.values()]) @ index.T
    for item, row in zip(queries, scores):
        yield item, [(keys[i], row[i]) for i in np.argsort(-row, kind="stable")
                     if not exclude or keys[i] != item]


def evaluate():
    gallery, queries = read_views()
    present = dict(rank(gallery, queries))
    absent = dict(rank(gallery, queries, exclude=True))
    ranks = [next(j for j, (key, _) in enumerate(rows, 1) if key == item)
             for item, rows in present.items()]
    print("first", ranks.count(1), "top five", sum(i <= 5 for i in ranks), "of", len(ranks))
    # Descriptive overlap only. This cutoff uses the entire test sample.
    strongest_other = max(rows[0][1] for rows in absent.values())
    above = sum(key == rows[0][0] and rows[0][1] > strongest_other for key, rows in present.items())
    print("strongest different row", round(strongest_other, 4), "correct above that score", above)
    for limit in (.80, .90, .95):
        print(limit, "right with target", sum(k == v[0][0] and v[0][1] >= limit for k, v in present.items()),
              "wrong with target", sum(k != v[0][0] and v[0][1] >= limit for k, v in present.items()),
              "wrong when absent", sum(v[0][1] >= limit for v in absent.values()))


if __name__ == "__main__":
    evaluate()
    collisions()
