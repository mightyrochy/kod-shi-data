"""A second cohort selected for genuinely missing v2 fields. No refitting on the first test."""
from collections import Counter, defaultdict

import numpy as np

from replay import CODES, ROOT, load, predict, read_test


def compare_sources():
    rows, vectors = load()
    records = {row["key"]: row["labels"] for row in rows if row["split"] == "test"}
    counts = defaultdict(Counter)
    ref = read_test(rows)
    for (key, task), (_, first, choices) in predict(rows, vectors).items():
        record = records[key][task]
        truth = ref[key, task]
        if record is None:
            group = "empty" if len(choices) == 1 else "empty_multiple"
        elif choices == (record,):
            group = "agree"
        elif record not in choices:
            group = "conflict"
        else:
            group = "compatible"
        value = record if record is not None else first
        counts[group]["unclear" if truth == "?" else "hit" if truth == value else "different"] += 1
    return counts


def extra():
    original, features = load()
    rows, vectors = load(ROOT / "extra")
    assert not ({r["sha256"] for r in rows} & {r["sha256"] for r in original})
    assert not ({r["id"] for r in rows} & {r["id"] for r in original})
    assert not ({r["id"].split("@")[1] for r in rows} &
                {r["id"].split("@")[1] for r in original if r["split"] != "test"})
    results = predict(original + rows, np.concatenate((features, vectors)))
    ref = dict(line.split() for line in (ROOT / "extra/reference.txt").read_text().splitlines())
    assert ref.keys() == {r["key"] for r in rows}
    counts = defaultdict(Counter)
    for row in rows:
        key = row["key"]
        topic = key.split("-")[0]
        task = topic if topic in ("heel", "toes") else "sleeves"
        assert row["labels"][task] is None
        baseline, first, choices = results[key, task]
        answer = ref[key]
        assert answer == "?" or answer in CODES[task]
        c = counts[task]
        c["total"] += 1
        if answer == "?":
            c["hidden"] += 1
            c["claimed"] += len(choices) == 1
        else:
            c["baseline"] += answer == baseline
            c["first"] += answer == first
            c["single"] += len(choices) == 1
            c["matched"] += choices == (answer,)
            c["baseline_on_single"] += len(choices) == 1 and answer == baseline
            c["rare"] += answer != baseline
            c["rare_matched"] += answer != baseline and choices == (answer,)
    return counts


if __name__ == "__main__":
    for group, c in compare_sources().items():
        print(group, dict(c))
    for task, c in extra().items():
        print(task, dict(c))
