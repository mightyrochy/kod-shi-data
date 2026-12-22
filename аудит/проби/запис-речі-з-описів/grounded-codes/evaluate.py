"""Score withheld stores against separate reading exercises and structured merchant data."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from data import HERE, folds, project, questions, read_records

READERS = {"hem": "length", "sleeve": "sleeve_length", "neck": "neckline.shape",
           "toes": "toe_opening", "back": "heel_opening", "contour": "toe_contour"}
SLEEVES = {"cap": "shoulder", "upper_arm": "above_elbow", "near_elbow": "elbow", "forearm": "below_elbow",
           "long": "wrist–hand", "over_hand": "hand", "short": "shoulder–above_elbow"}


def predictions(directory):
    with np.load(directory / "predictions.npz", allow_pickle=False) as saved:
        ids = saved["ids"].tolist()
        codes = saved["codes"].tolist()
        values = saved["probs"]
        support = saved["support"]
    columns = defaultdict(list)
    for i, (name, code) in enumerate(codes):
        columns[name].append(i)
    per_field = {}
    for name, indices in columns.items():
        at = np.asarray(indices)[values[:, indices].argmax(1)]
        per_field[name] = [(codes[j][1], float(values[i, j]), int(support[i, j])) for i, j in enumerate(at)]
    for i, key in enumerate(ids):
        yield key, {field: rows[i] for field, rows in per_field.items()}


def reader_labels():
    with gzip.open(HERE.parent / "навчання/приклади.json.gz") as f:
        examples = json.load(f)
    labels = defaultdict(list)
    for key, row in read_records():
        if key not in examples:
            continue
        digest, answers, _ = examples[key]
        if digest != hashlib.sha256(row["опис"].encode()).hexdigest():
            continue
        for question, (answer, indices) in answers.items():
            if question in READERS and answer:
                mapped = SLEEVES.get(answer, answer) if question == "sleeve" else answer
                labels[key].append((READERS[question], mapped, indices))
    return labels


def shop_labels():
    with gzip.open(HERE.parent / "словник/заяви.jsonl.gz") as f:
        labels = defaultdict(list)
        for key, field, code, _ in map(json.loads, f):
            labels[key].append((field, code, []))
        return labels


def compare(labels, guesses, fields=None):
    stats = defaultdict(Counter)
    for key, predicted in guesses:
        for field, expected, indices in labels.get(key, []):
            if fields and field not in fields:
                continue
            for counter in (stats[field], stats["all"]):
                counter["total"] += 1
                if field not in predicted:
                    continue
                code, score, source = predicted[field]
                ok = code in expected.split("–")
                counter["scored"] += 1
                counter["match"] += ok
                if indices:
                    counter["same_sentence"] += ok and source in indices
                if score >= .9:
                    counter["high"] += 1
                    counter["high_match"] += ok
    return stats


def baseline(labels):
    allowed = dict(questions())
    counts = Counter()
    present = set()
    for key, row in read_records():
        for name, expected, _ in labels.get(key, []):
            field, _, leaf = name.partition(".")
            values = project(row["код"], field, leaf, allowed.get(name, ()))
            counts["total"] += 1
            if values:
                present.add((key, name))
                counts["answered"] += 1
                counts["matches"] += bool(set(values).intersection(expected.split("–")))
    print("archived single codes", dict(counts))
    return {key: [entry for entry in entries if (key, entry[0]) not in present]
            for key, entries in labels.items()}


def additional():
    # Single past reading, including silence. Not a second agreed reference.
    with gzip.open(HERE.parent / "навчання/приклади.json.gz") as f:
        examples = json.load(f)
    labels = defaultdict(list)
    for key, row in read_records():
        if key not in examples:
            continue
        digest, _, answers = examples[key]
        if digest == hashlib.sha256(row["опис"].encode()).hexdigest():
            for question, (answer, indices) in answers.items():
                labels[key].append((READERS[question], answer, indices))
    return labels


def contrast(labels, guesses, totals):
    for key, predicted in guesses:
        for field, expected, indices in labels.get(key, []):
            if field not in predicted:
                continue
            answer, score, index = predicted[field]
            c = totals[field]
            if expected:
                c["known"] += 1
                c["match"] += answer == expected
                if score >= .9:
                    c["strong"] += 1
                    c["correct"] += answer == expected
                    c["same_sentence"] += answer == expected and index in indices
            else:
                c["unknown"] += 1
                c["unsubstantiated"] += score >= .9


def run(root):
    extra = additional()
    totals_extra = defaultdict(Counter)
    readers = reader_labels()
    shops = shop_labels()
    missing = baseline(readers)
    totals = [defaultdict(Counter) for _ in range(3)]
    groups = folds(dict.fromkeys(k for k, _ in read_records()))
    for fold in range(3):
        directory = root / str(fold)
        guesses = dict(predictions(directory))
        contrast(extra, guesses.items(), totals_extra)
        assert guesses.keys() == {k for k in groups if groups[k] == fold}
        for i, source in enumerate((readers, shops, missing)):
            for field, counts in compare(source, guesses.items()).items():
                totals[i][field].update(counts)
    print("additional", dict(totals_extra))
    for group, results in zip(("readers", "shops", "without archived single code"), totals):
        print(group)
        for name in sorted(results):
            print(name, dict(results[name]))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
