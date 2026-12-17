"""Run saved photo answers through both product readers. No API, network or archive changes."""
import json
import sys
from collections import Counter
from itertools import combinations

from observations import CHOICES, ROOT, groups, inline, numbered, project

sys.path.insert(0, str(ROOT.parents[3] / "джерела"))
from ядро import item_record, запис as records, записи_речей as catalog, річ as items

from ядро import знання as knowledge, ситуація as situation
from ядро.поняття import Ситуація as Situation
from міст_річ import річ_з_фото as photo_bridge

SLOTS = {"dress": "сукня", "top": "верх", "shoes": "взуття"}


def verify(key, target, prose, code, item_id):
    slot = SLOTS[target]
    record, _ = records.record_description(prose, json.dumps({"code": code}), slot)
    base = {"id": item_id, "слот": slot, "фото": [item_id.split("@")[0] + ".jpg"]}
    response = json.loads(photo_bridge({"опис_фото": "факти", "опис_речі": prose,
                                        "місце_речі": item_record.SLOT_CODES[slot],
                                        "відповідь_моделі": json.dumps({"code": code})}))
    photo = {"ід": key, "слот": slot, "закріплена": True, "опис": prose,
             "мітки_речі": response["мітки_речі"]}
    context = situation.речі_з_фото(Situation(1, {}), [photo], None)
    wardrobe, = knowledge.закріплені_речі(context)
    row, = catalog.вкласти([base.copy()], {item_id: record})
    for item in (items.читати(row), wardrobe):
        assert item.опис == prose, key
        for name in ("length", "sleeve_length", "neckline", "print", "toe_opening",
                     "toe_contour", "heel_opening", "heel_back", "shoe_height"):
            if name not in code:
                fact = item.код.get(name)
                if name == "heel_back" and code.get("heel_opening") == "open":
                    assert fact.значення == records.НЕ_ПЕВНИЙ and set(fact.межі) == {"open", "strap"}
                    continue
                assert fact is None or fact.значення == records.НЕВІДОМО, (key, name, fact)
        for name, value in code.items():
            fact = item.код.get(name)
            assert fact and json.loads(json.dumps(fact.значення)) == value, (key, name, fact, value)


def read(run, directory, index):
    parse = inline if run.startswith("inline") else numbered
    answers = {}
    seen = set()
    words = fields = 0
    for block in (directory / (run + ".txt")).read_text().split("=== ")[1:]:
        key, text = block.strip().split("\n", 1)
        assert key not in seen and key in index
        seen.add(key)
        target = key.rstrip("0123456789")
        prose, chosen, errors = parse(text, target)
        if errors:
            print(run, key, "rejected", errors)
        code = project(chosen)
        verify(key, target, prose, code, index[key])
        words += len(prose.split())
        fields += len(code)
        for group in groups(target):
            answers[key, group] = frozenset(k for k in chosen if k.startswith(group))
    assert seen == index.keys()
    print(run, "fields", fields, "words/item", round(words / len(index), 1))
    return answers


def score(run, answers, eye):
    counts = Counter()
    for key, features in eye.items():
        for group, expected in features.items():
            given = answers[key, group]
            if not expected:
                counts["claimed" if given else "withheld"] += 1
            elif not given:
                counts["missing"] += 1
            elif given.intersection(expected):
                counts["hit"] += 1
            else:
                counts["different"] += 1
    print(run, dict(counts))


def compare(left, right, a, b, eye):
    assert a.keys() == b.keys()
    same = {k: a[k] for k in a if a[k] and a[k] == b[k]}
    blank = sum(not a[k] and not b[k] for k in a)
    print(left, right, "same", len(same), "both blank", blank, "other", len(a) - len(same) - blank)
    print("same outside reference", [(k, sorted(v)) for k, v in sorted(same.items())
                                      if k[1] in eye[k[0]] and not v.intersection(eye[k[0]][k[1]])])


def replay(directory, batches):
    index = json.loads((directory / "index.json").read_text())
    eye = json.loads((directory / "eye.json").read_text())
    assert index.keys() == eye.keys()
    for runs in batches:
        results = {run: read(run, directory, index) for run in runs}
        for run in runs:
            score(run, results[run], eye)
        for left, right in combinations(runs, 2):
            compare(left, right, results[left], results[right], eye)


def compare_prose(directory):
    import random

    keys = sorted(json.loads((directory / "index.json").read_text()))
    first = set(random.Random(6058).sample(keys, len(keys) // 2))
    counts = Counter()
    seen = set()
    for line in (directory / "review.txt").read_text().splitlines():
        key, vote, _ = line.split(maxsplit=2)
        assert key in keys and key not in seen and vote in ("A", "B", "tie")
        seen.add(key)
        winner = "inline" if (key in first) == (vote == "A") else "free"
        counts["tie" if vote == "tie" else winner] += 1
    assert seen == set(keys)
    print("paired photo review", dict(counts))


if __name__ == "__main__":
    replay(ROOT, [("a", "b", "c"), ("inline1", "inline2")])
    replay(ROOT / "holdout", [("ids",), ("inline",)])
    compare_prose(ROOT / "holdout")
