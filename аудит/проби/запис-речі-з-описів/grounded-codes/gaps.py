"""Collect proposals only on empty single-value fields. Sample without access to the answer."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from data import dataset, folds, load, questions, read_records, records
from propose import Reviewer, sentences


def missing(row, eligible):
    for field in eligible:
        if "." in field or records.ПОЛЯ[field]["кратність"] != "одне":
            continue
        if row["код"].get(field, records.НЕВІДОМО) == records.НЕВІДОМО:
            yield field


def screen(cache, models, fold):
    rows = dataset()
    groups = folds(rows)
    features, offsets, numbers = load(cache, rows)
    model = Reviewer(models / str(fold) / "model.npz")
    for key, row in read_records():
        if groups[key] != fold:
            continue
        names = list(missing(row, rows[key]["values"]))
        if not names:
            continue
        start, end = offsets[key]
        answers = model.predict(features[start:end], numbers[start:end], row["місце"], names)
        for field, result in answers.items():
            if result["score"] >= .9:
                yield dict(key=key, field=field, **result)


def draw(proposals, limit=48):
    def rank(row):
        return hashlib.sha256((row["key"] + ":" + row["field"]).encode()).digest()
    used = set()
    counts = Counter()
    for row in sorted(proposals, key=rank):
        field, key = row["field"], row["key"]
        if key in used or counts[field] >= 4 or (row["drop"] or 0) < 2.2:
            continue
        used.add(key)
        counts[field] += 1
        yield row
        if len(used) == limit:
            return


def blind(selected):
    texts = {row["key"] for row in selected}
    descriptions = {k: r["опис"] for k, r in read_records() if k in texts}
    options = dict(questions())
    for i, row in enumerate(selected):
        field = row["field"]
        yield [i, field, options[field], sentences(descriptions[row["key"]])]


if __name__ == "__main__":
    root = Path(sys.argv[2])
    subset = int(sys.argv[3])
    with (root / str(subset) / "gaps.jsonl").open("w") as f:
        candidates = list(screen(Path(sys.argv[1]), root, subset))
        for example in candidates:
            print(json.dumps(example, ensure_ascii=False), file=f)
    sample = list(draw(candidates))
    print(len(candidates), len(sample), Counter(r["field"] for r in sample))
    for item in blind(sample):
        print(json.dumps(item, ensure_ascii=False))
