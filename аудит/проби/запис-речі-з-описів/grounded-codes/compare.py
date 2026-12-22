"""At equal review volume, which training signal retrieves more grounded answers?"""
from collections import Counter
import json
from pathlib import Path
import sys

from evaluate import predictions


def compare(root, path):
    with path.open() as f:
        rows = {(key, field): (code, at, strength, expected, support)
                for key, field, code, at, _, strength, expected, support, extra in map(json.loads, f) if extra}
    size = sum(r[2] >= .9 for r in rows.values())
    raw = {}
    for fold in range(3):
        for key, guesses in predictions(root / str(fold)):
            for field, (code, strength, at) in guesses.items():
                if (key, field) in rows:
                    raw[key, field] = (code, at, strength, *rows[key, field][3:])
    assert raw.keys() == rows.keys()
    for name, table in (("archived labels", raw), ("cited answers", rows)):
        top = sorted(table, key=lambda k: (-table[k][2], k))[:size]
        stats = Counter()
        for key in top:
            code, at, _, expected, support = table[key]
            stats["total"] += 1
            stats["unsupported"] += not expected
            stats["match"] += code == expected
            stats["same_sentence"] += code == expected and at in support
        print(name, dict(stats))


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
