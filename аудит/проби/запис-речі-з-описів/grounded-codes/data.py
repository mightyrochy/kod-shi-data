"""Build independent questions from the live vocabulary, without reading prose as code."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[3] / "джерела"
sys.path.append(str(SOURCE))
from ядро import запис as records, відтінки as colours


def questions():
    for name, field in records.ПОЛЯ.items():
        if (not records._видиме(name) or name in records.ОЦІНКИ or name in records.ВИВЕДЕНІ):
            continue
        spec = field["значення"]
        if name == "colour":
            yield "colour.primary", tuple(colours.КОДИ)
        if name == "kind":
            yield "kind", tuple(sorted({c for row in spec["за_місцем"].values() for c in row["коди"]}))
        if "коди" in spec:
            yield name, tuple(spec["коди"])
        # A question about the existence of a detail does not assign it a location.
        for part, leaf in spec.get("частини", {}).items():
            if "коди" in leaf:
                yield f"{name}.{part}", tuple(leaf["коди"])


def project(code, field, leaf, allowed):
    value = code.get(field)
    values = value if isinstance(value, list) else [value]
    if field == "colour" and leaf == "primary":
        if values and isinstance(values[0], dict) and colours.блок(values[0].get("shade")):
            return (colours.блок(values[0]["shade"]),)
        return ()
    found = set()
    for entry in values:
        if leaf:
            entry = entry.get(leaf) if isinstance(entry, dict) else None
        for val in entry if isinstance(entry, list) else [entry]:
            if isinstance(val, dict):
                val = val.get("value")
            if isinstance(val, str) and val in allowed:
                found.add(val)
    return tuple(sorted(found))


def read_records():
    with gzip.open(SOURCE / "каталог_записи_речей_v2.jsonl.gz") as f:
        yield from map(json.loads, f)


def dataset():
    vocabulary = dict(questions())
    by_slot = defaultdict(list)
    for path, options in vocabulary.items():
        field, _, leaf = path.partition(".")
        for slot in records.ПОЛЯ[field]["де"]:
            by_slot[slot].append((path, field, leaf, frozenset(options)))
    output = {}
    for key, row in read_records():
        slot = row["місце"]
        text = row["опис"]
        shop = set(row.get("крамниця", ())) | set(row.get("крамниця_каже", {}))
        values = {}
        for path, field, leaf, options in by_slot.get(slot, ()) if isinstance(slot, str) else ():
            if field not in shop:
                values[path] = project(row["код"], field, leaf, options)
        output[key] = {"slot": slot, "hash": hashlib.sha256(text.encode()).hexdigest(), "values": values}
    return output


def folds(rows, count=3):
    # Keep entire stores together. Duplicate descriptions from another fold
    # are explicitly removed from training in split().
    sizes = Counter(k.split("@")[-1] for k in rows)
    partition = {}
    loads = [0] * count
    for name in sorted(sizes, key=lambda key: (-sizes[key], key)):
        i = loads.index(min(loads))
        partition[name] = i
        loads[i] += sizes[name]
    return {k: partition[k.split("@")[-1]] for k in rows}


def split(rows, assigned, target):
    held = {rows[k]["hash"] for k, fold in assigned.items() if fold == target}
    train = [k for k, r in rows.items() if assigned[k] != target and r["hash"] not in held]
    return train, [k for k in rows if assigned[k] == target]


def load(directory, data):
    features = []
    offsets = {}
    numbers = []
    total = 0
    for path in sorted(directory.glob("*.npz")):
        with np.load(path, allow_pickle=False) as batch:
            for key, digest, size in zip(batch["keys"].tolist(), batch["hashes"].tolist(), batch["counts"].tolist(), strict=True):
                if key in offsets or data[key]["hash"] != digest:
                    raise ValueError(f"Stale or duplicate description: {key}")
                offsets[key] = (total, total + size)
                total += size
            features.append(batch["x"])
            numbers.append(batch["sentence"])
    return np.concatenate(features), offsets, np.concatenate(numbers)


if __name__ == "__main__":
    data = dataset()
    paths = dict(questions())
    counts = Counter((name, code) for row in data.values() for name, values in row["values"].items() for code in values)
    print(len(data), len(paths), len(counts), sum(counts.values()), Counter(folds(data).values()))
    print(sorted(Counter(name for name, code in counts if counts[name, code] >= 20)))
