"""Compare view strategies on the same item-property pairs, without network or model calls."""
from collections import Counter, defaultdict
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = {"dress": ("pattern", "sleeves", "hem"), "top": ("pattern", "sleeves", "neckline"),
          "outer": ("pattern", "sleeves", "hood"), "shoes": ("toes", "back", "shaft")}
VALUES = {"pattern": "PM", "sleeves": "NSL", "hem": "ABC", "neckline": "VRCO",
          "hood": "HX", "toes": "OC", "back": "OSC", "shaft": "LH"}


def read(name):
    result = {}
    items = json.loads((HERE / "items.json").read_text())
    for line in (HERE / (name + ".txt")).read_text().splitlines():
        key, *answers = line.split()
        assert key in items
        for field, token in zip(FIELDS[key[:-2]], answers, strict=True):
            assert (key, field) not in result
            if name == "source" and token != "?":
                assert token[:-1] in {"A", "B", "AB"}, (key, token)
                token = token[-1]
            assert token in ("?", *VALUES[field]), (key, token)
            result[key, field] = token
    assert len(result) == 3 * len(items)
    return result


def resolve(a, b):
    """One visible answer suffices unless the other frame contradicts it."""
    if a == "?" or a == b:
        return b
    return a if b == "?" else "?"


def compare(groups):
    identity = dict(line.split() for line in (HERE / "identity.txt").read_text().splitlines())
    assert set(identity) == set(json.loads((HERE / "items.json").read_text()))
    assert set(identity.values()) <= set("SDX?")
    source = read("source")
    first, last, both, ref1, ref2 = map(read, ("first", "last", "both", "ref1", "ref2"))
    totals = defaultdict(Counter)
    views = Counter()
    for pair, a in first.items():
        if identity[pair[0]] not in groups:
            continue
        b = last[pair]
        ref = ref1[pair] if ref1[pair] == ref2[pair] else "?"
        views["unresolved" if ref == "?" else "comparable"] += 1
        if a != b and "?" not in (a, b):
            views["conflict"] += 1
        if a == "?" and b != "?":
            views["filled"] += 1
        answers = {"source": source[pair], "first": a, "last": b, "both": both[pair],
                   "reconcile": resolve(a, b), "agreement": a if a == b else "?"}
        for name, value in answers.items():
            if ref == "?":
                result = "unverified" if value != "?" else "silent"
            else:
                result = "match" if value == ref else "missing" if value == "?" else "mismatch"
            totals[name][result] += 1
            if result == "mismatch" and name == "agreement":
                print("both differ from readers", *pair, value, "readers", ref)
    return views, totals


if __name__ == "__main__":
    for groups in ("SDX?", "S"):
        cases, results = compare(groups)
        print(groups, dict(cases))
        for method, counts in results.items():
            print(method, dict(counts))
