"""Compare successful photo inputs with the feed for the exact saved catalog IDs."""
import gzip
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOG = "d444e026d36c6e887d2866e9bca2c0df18862ab9"
HELPERS = ROOT / "аудит/звіти/запис-речі-код"
sys.path.insert(0, str(HELPERS / "скрипти"))
from кадри_спільні import власні as dedicated


def git(*args):
    return subprocess.check_output(["git", "-c", "core.quotePath=false", *args], cwd=ROOT)


def inputs():
    # Some cards were processed twice. Never count calls as products.
    logs = defaultdict(set)
    for path in git("ls-tree", "-r", "--name-only", LOG).decode().splitlines():
        for line in gzip.decompress(git("show", LOG + ":" + path)).splitlines():
            row = json.loads(line)
            if row["статус"] == "ok":
                logs[row["ід"], row["картка"]].add(row["фото"])
    result = {}
    with gzip.open(ROOT / "джерела/каталог_записи_речей_v2.jsonl.gz") as f:
        for item_id, record in map(json.loads, f):
            source_id = item_id.split("@")[0]
            counts = tuple(sorted(logs[item_id, record["картка"]]))
            assert counts and source_id not in result
            result[source_id] = counts
    return result


def summarize():
    counts = inputs()
    print("images per item", sorted(Counter(counts.values()).items()))
    single = {item for item, n in counts.items() if n == (1,)}
    with gzip.open(ROOT / "каталог_записи_v1.jsonl.gz") as f:
        fallback = {r["ід"]: r.get("кадри", []) for r in map(json.loads, f) if r.get("ід") in single}
    excluded = set(json.loads((HELPERS / "дані/кадри_чужі.json").read_text())["кадри"])
    groups = Counter()
    with gzip.open(ROOT / "каталог_повний.xml.gz") as f:
        for _, row in ET.iterparse(f):
            if row.tag != "offer":
                continue
            item = row.attrib["id"]
            if item in single:
                raw = list(dict.fromkeys(p.text for p in row.findall("picture") if p.text))
                candidates = dedicated(raw, excluded) or dedicated(fallback.get(item, []), excluded)
                groups[min(len(raw), 2), min(len(candidates), 2)] += 1
                single.remove(item)
            row.clear()
    assert not single
    print("one input by (distinct XML pictures, candidates), 2 means 2+", sorted(groups.items()))


if __name__ == "__main__":
    summarize()
