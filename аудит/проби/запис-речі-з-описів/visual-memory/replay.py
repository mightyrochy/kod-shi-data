"""Learn from saved catalog examples, evaluate on previously unseen stores."""
from collections import Counter, defaultdict
import json
from math import ceil
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
TASKS = {
    "dress": ("motif", "sleeves", "neck", "hem"),
    "top": ("motif", "sleeves", "neck"),
    "outer": ("motif", "hood", "coat_length"),
    "shoes": ("toes", "heel", "shaft"),
}
# Deliberately coarse questions. Unobserved and conflicting answers have no training label.
CODES = {
    "motif": {"plain": "none", "motif": "present"},
    "sleeves": {"bare": "straps sleeveless", "short": "shoulder above_elbow elbow",
                "long": "below_elbow wrist hand"},
    "neck": {"collar": "collar", "round": "round", "v": "v",
             "other": "u square boat sweetheart halter one_shoulder off_shoulder draped straight"},
    "hem": {"above": "mid_thigh above_knee", "below": "knee below_knee mid_calf low_calf",
            "ankle": "ankle foot floor"},
    "hood": {"hood": "yes detachable", "absent": "none"},
    "coat_length": {"short": "underbust waist high_hip hip",
                    "long": "mid_thigh above_knee knee below_knee mid_calf low_calf ankle foot floor"},
    "toes": {"open": "open", "closed": "closed"},
    "heel": {"open": "open", "strap": "strap", "closed": "closed"},
    "shaft": {"low": "foot", "high": "ankle low_calf mid_calf below_knee knee above_knee mid_thigh"},
}


def project(task, value):
    if not isinstance(value, str):
        return None
    for label, codes in CODES[task].items():
        if all(part in codes.split() for part in value.split("–")):
            return label
    return None


def quantize(values):
    # Only the direction of each descriptor matters.
    scaled = values / np.maximum(np.abs(values).max(axis=-1, keepdims=True), 1e-12)
    return np.rint(127 * scaled).astype("int8")


def load(directory=ROOT):
    data = [json.loads(line) for line in (directory / "items.jsonl").read_text().splitlines()]
    with np.load(directory / "features.npz", allow_pickle=False) as archive:
        assert [r["key"] for r in data] == archive["keys"].tolist()
        features = archive["features"].astype(float)
    return data, features


def read_test(data):
    rows = {}
    for line in (ROOT / "reference.txt").read_text().splitlines():
        key, *answers = line.split()
        slot = key.split("-")[0]
        if slot == "top":
            assert answers.pop() == "?"
        for task, value in zip(TASKS[slot], answers, strict=True):
            assert value == "?" or value in CODES[task], (key, task, value)
            assert (key, task) not in rows
            rows[key, task] = value
    assert rows.keys() == {(r["key"], t) for r in data if r["split"] == "test" for t in TASKS[r["slot"]]}
    return rows


def scores(x, y, fit):
    # One ridge regression with an unpenalized intercept and one column per answer.
    a = x - x[fit].mean(0)
    b = y - y.mean(0)
    gram = a[fit] @ a[fit].T
    return a @ a[fit].T @ np.linalg.solve(gram + 0.1 * np.eye(len(fit)), b) + y.mean(0)


def predict(data, vectors):
    # Global and local image descriptors are shared across all tasks.
    x = vectors / np.maximum(np.linalg.norm(vectors, axis=2, keepdims=True), 1e-12)
    x = x.reshape(len(data), -1) / np.sqrt(x.shape[1])
    results = {}
    for task, options in CODES.items():
        classes = list(options)
        indices = defaultdict(list)
        labels = {}
        for index, row in enumerate(data):
            if task not in TASKS[row["slot"]]:
                continue
            if row["split"] != "test":
                label = row["labels"].get(task)
                if label is None:
                    continue
                labels[index] = classes.index(label)
            indices[row["split"]].append(index)
        if not indices["test"]:
            continue
        fit, calibration = indices["fit"], indices["calibration"]
        y = np.eye(len(classes))[[labels[i] for i in fit]]
        pred = scores(x, y, fit)
        # Split conformal classification. Higher gap means less evidence for a class.
        gap = pred.max(axis=1, keepdims=True) - pred
        observed = sorted(gap[i, labels[i]] for i in calibration)
        rank = ceil(.90 * (len(observed) + 1))
        cutoff = observed[rank - 1] if rank <= len(observed) else np.inf
        for i in indices["test"]:
            slot = data[i]["slot"]
            baseline = Counter(labels[j] for j in fit if data[j]["slot"] == slot).most_common(1)[0][0]
            plausible = tuple(c for c, g in zip(classes, gap[i]) if g <= cutoff)
            results[data[i]["key"], task] = (classes[baseline], classes[pred[i].argmax()], plausible)
    return results


def propose(slot, vector):
    """Experimental candidates only. The product never reads these as facts."""
    if slot not in TASKS:
        raise ValueError(slot)
    rows, saved = load()
    keep = [i for i, r in enumerate(rows) if r["split"] != "test"]
    data = [rows[i] for i in keep] + [{"key": "new", "slot": slot, "split": "test"}]
    vectors = np.concatenate((saved[keep], vector[None]))
    results = predict(data, vectors)
    return {t: {"candidates": list(results["new", t][2])} for t in TASKS[slot]}


def evaluate(data, vectors):
    reference = read_test(data)
    results = predict(data, vectors)
    stats = defaultdict(Counter)
    saved = {r["key"]: r["labels"] for r in data if r["split"] == "test"}
    for (key, task), (baseline, first, choices) in results.items():
        answer = reference[key, task]
        for counter in (stats[task], stats["all"]):
            if answer == "?":
                counter["unclear"] += 1
                counter["claimed"] += len(choices) == 1
                continue
            counter["seen"] += 1
            counter["common"] += answer == baseline
            counter["record"] += answer == saved[key].get(task)
            counter["first"] += answer == first
            counter["includes"] += answer in choices
            counter["single"] += len(choices) == 1
            counter["right"] += choices == (answer,)
    return stats


if __name__ == "__main__":
    for task, counts in evaluate(*load()).items():
        print(task, dict(counts))
