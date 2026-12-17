"""Keep catalogue questions separate from the answer key. Never mutate the catalogue."""
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys

from data import read_records, records


def compact(text):
    return json.dumps(text, separators=(",", ":"), ensure_ascii=False)


def build(root, destination):
    by_key = defaultdict(dict)
    for fold in range(3):
        with (root / str(fold) / "gaps.jsonl").open() as f:
            for result in map(json.loads, f):
                if (result["drop"] or 0) < 2.2:
                    continue
                by_key[result["key"]][result["field"]] = result["sentence"]
    count = 0
    with gzip.GzipFile(str(destination), "wb", mtime=0) as out:
        for key, row in read_records():
            if key in by_key:
                sha = hashlib.sha256(row["опис"].encode()).hexdigest()
                item = dict(key=key, sha256=sha, questions=by_key.pop(key))
                count += len(item["questions"])
                out.write((compact(item) + "\n").encode())
    if by_key:
        raise ValueError("Missing catalogue items")
    print(count)


def packets(path):
    with gzip.open(path) as f:
        entries = {row["key"]: row for row in map(json.loads, f)}
    for key, row in read_records():
        item = entries.pop(key, None)
        if not item:
            continue
        if hashlib.sha256(row["опис"].encode()).hexdigest() != item["sha256"]:
            raise ValueError(f"Description changed: {key}")
        fields = {}
        for name in item["questions"]:
            spec = records.ПОЛЯ[name]
            if row["код"].get(name, records.НЕВІДОМО) != records.НЕВІДОМО:
                continue
            if name in row.get("крамниця", ()) or name in row.get("крамниця_каже", {}):
                continue
            if row["місце"] not in spec["де"]:
                continue
            values = spec["значення"]
            fields[name] = {"question": spec["означення"], "options": values.get("межі") or values["коди"]}
        if fields:
            yield dict(key=key, description=row["опис"], fields=fields)
    if entries:
        raise ValueError("Catalogue changed")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        build(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        for packet in packets(Path(sys.argv[1])):
            print(compact(packet))
