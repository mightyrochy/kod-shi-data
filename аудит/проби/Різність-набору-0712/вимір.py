"""Вада 22 наряду Область-складання-й-суд, крок 1: чи повторюють образи одного набору складання один одного.

Без моделі, на записах: файли *_ПАКЕТ_V1_ОБРАЗИ_V1.txt з `outfits_wanted` (запит складання рук 1–2) і пулом із колонкою
`kind`. Пара образів набору — «однакові» (той самий склад), «в одну річ» (спільних речей щонайменше дві, а різниці —
не більше однієї речі з кожного боку); «основа» — те саме лише для одягу, верхнього одягу й взуття.

    python3 -I вимір.py <тека> [<тека> …]   # рядок на набір і зведення на теку першого рівня
"""
import collections
import itertools
import json
import pathlib
import re
import sys

ОСНОВА = {"top", "bottom", "dress", "outerwear", "shoes", "set"}


def частини(шлях):
    текст = pathlib.Path(шлях).read_text(encoding="utf-8")
    шматки = re.split(r"^── (?:ПРОМПТ|ВІДПОВІДЬ)[^\n]*──\n", текст, flags=re.M)
    return шматки[1], (шматки[2] if len(шматки) > 2 else "")


def близькі(а, б):
    return а != б and len(а & б) >= 2 and len(а - б) <= 1 and len(б - а) <= 1


def набір(шлях):
    try:
        запит, відповідь = (json.loads(ч) for ч in частини(шлях))
    except (ValueError, IndexError):
        return None
    пул = запит.get("pool")
    колонки = пул.get("cols") if isinstance(пул, dict) else None
    if not запит.get("outfits_wanted") or not колонки or "kind" not in колонки or not isinstance(відповідь, dict):
        return None
    вид = {р[колонки.index("n")]: р[колонки.index("kind")] for р in пул["rows"]}
    образи = відповідь.get("outfits") or []
    склади = [frozenset(о.get("items") or []) for о in образи]
    основи = [frozenset(н for н in с if вид.get(н) in ОСНОВА) for с in склади]
    пари = list(itertools.combinations(range(len(склади)), 2))
    лік = collections.Counter(н for с in склади for н in с)
    return dict(образів=len(образи), пар=len(пари),
                однакові=sum(склади[а] == склади[б] for а, б in пари),
                в_одну_річ=sum(близькі(склади[а], склади[б]) for а, б in пари),
                основа_та_сама=sum(len(основи[а]) >= 2 and основи[а] == основи[б] for а, б in пари),
                основа_в_одну_річ=sum(близькі(основи[а], основи[б]) for а, б in пари),
                речей_понад_два=sum(к > 2 for к in лік.values()),
                полюси=dict(collections.Counter(str(о.get("pole")) for о in образи)))


def main(теки):
    for тека in теки:
        зведення = collections.defaultdict(collections.Counter)
        for шлях in sorted(pathlib.Path(тека).rglob("*_ПАКЕТ_V1_ОБРАЗИ_V1.txt")):
            р = набір(шлях)
            if р is None:
                continue
            print(json.dumps(dict(файл=str(шлях), **р), ensure_ascii=False))
            з = зведення[шлях.relative_to(тека).parts[0]]
            з["наборів"] += 1
            з["наборів_із_повтором"] += bool(р["однакові"] or р["в_одну_річ"] or р["основа_та_сама"])
            for к in ("образів", "пар", "однакові", "в_одну_річ", "основа_та_сама", "основа_в_одну_річ", "речей_понад_два"):
                з[к] += р[к]
        for к, з in sorted(зведення.items()):
            print("ЗВЕДЕННЯ", к, json.dumps(dict(з), ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
