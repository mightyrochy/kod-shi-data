"""Prepare blind packets. The short reader never sees a proposed value."""
import json
from pathlib import Path
import sys

from data import records, read_records
from gaps import draw
from propose import sentences


def selected(root, fold):
    with (root / str(fold) / "gaps.jsonl").open() as f:
        return list(draw(map(json.loads, f)))


def packets(root, destination):
    sample = selected(root, 1) + selected(root, 2)
    keys = {row["key"] for row in sample}
    texts = {k: sentences(r["опис"]) for k, r in read_records() if k in keys}
    fields = sorted({r["field"] for r in sample})
    with (destination / "questions.txt").open("w") as f:
        for field in fields:
            spec = records.ПОЛЯ[field]
            choices = spec["значення"]
            print(field, spec["означення"], json.dumps(choices.get("межі") or choices["коди"], ensure_ascii=False), file=f)
    for mode in ("short", "full", "claims"):
        with (destination / (mode + ".txt")).open("w") as out:
            for i, row in enumerate(sample):
                lines = texts[row["key"]]
                indices = sorted({0, row["sentence"]}) if mode == "short" else range(len(lines))
                if mode == "claims":
                    field, value = row["field"], row["candidate"]
                    spec = records.ПОЛЯ[field]
                    print(i, field, value, spec["означення"], spec["значення"].get("межі", {}).get(value, ""),
                          end=" ", file=out)
                print(i, row["field"], " ".join(f"[{n}] {lines[n]}" for n in indices), file=out)


if __name__ == "__main__":
    packets(*map(Path, sys.argv[1:]))
