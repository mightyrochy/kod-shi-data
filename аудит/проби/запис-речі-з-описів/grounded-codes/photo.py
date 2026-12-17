"""How much of the prediction can two readers check in one archived view?"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

DIRECTORY = Path(__file__).resolve().parent
FOLDER = DIRECTORY.parents[3] / "ohliad-zapysu/foto"
QUESTIONS = ["toe_opening", "heel_opening", "toe_contour"]


def compare(photos):
    stats = Counter()
    for row in photos:
        stats["items"] += 1
        for field, a, b in zip(QUESTIONS, row["terra"], row["sol"], strict=True):
            answer, score = row["predictions"][field]
            verified = a == b and a != "?"
            stats["questions"] += 1
            stats["two_readers"] += verified
            if score >= .9:
                stats["proposed"] += 1
                stats["confirmed"] += verified and answer == a
                stats["contradicted"] += verified and answer != a
                stats["unresolved"] += not verified
    return stats


def collect(predictions, folder, first, second):
    rows = {}
    with predictions.open() as f:
        for key, field, value, _, _, score, _, _, extra in map(json.loads, f):
            path = folder / (key.split("@")[0] + ".jpg")
            if extra and path.exists():
                rows.setdefault(key, {})[field] = (value, score)
    with first.open() as left, second.open() as right:
        for i, (key, one, two) in enumerate(zip(sorted(rows), left, right, strict=True)):
            n, *terra = one.split()
            m, *sol = two.split()
            assert int(n) == int(m) == i
            name = key.split("@")[0] + ".jpg"
            digest = hashlib.sha256((folder / name).read_bytes()).hexdigest()
            yield dict(key=key, file=name, sha256=digest, predictions=rows[key], terra=terra, sol=sol)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for row in collect(*map(Path, sys.argv[1:])):
            print(json.dumps(row, ensure_ascii=False))
    else:
        with (DIRECTORY / "readings/photo.jsonl").open() as f:
            rows = list(map(json.loads, f))
        for row in rows:
            if hashlib.sha256((FOLDER / row["file"]).read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError(row["file"])
        print(dict(compare(rows)))
