"""Таблиці розмірів крамниць каталогу → `ядро/дані/тіла_розмірів.json`: на яке тіло кожна шиє який український розмір.

З теки джерел: python3 тіла_розмірів.py <каталог.pkl — перелік рядків `протокол._каталог`> > ядро/дані/тіла_розмірів.json"""
import collections
import json
import pickle
import sys

sys.path.insert(0, ".")
from обхвати_крамниці import _зона, _позначки  # noqa: E402
from ядро import розміри  # noqa: E402

ЗОНИ = ("bust", "waist", "hips")


def номер(мітки):
    """Більший український розмір рядка: спершу за літерою, а без неї — за числом."""
    літери = [розміри.українське("letters", р)[1] for р in мітки if р in розміри.ЛІТЕРИ]
    return max(літери or [р for р in мітки if isinstance(р, int) and 40 <= р <= 66], default=None)


тіла = collections.defaultdict(dict)
for рядок in pickle.load(open(sys.argv[1], "rb")):
    таблиця = (рядок.get("мірки_крамниці") or {}).get("таблиця_мірок")
    if not таблиця or any("довжина" in н.lower() or "ширина" in н.lower() for н, од in таблиця["columns"] if од == "cm"):
        continue
    крамниця = рядок["id"].split("@")[-1]
    for клітини in таблиця["rows"]:
        пари = list(zip(таблиця["columns"], клітини))
        if (n := номер({р for (_, од), к in пари if од == "size" and к for р in _позначки(к)})) is None:
            continue
        for (назва, од), к in пари:
            if од == "cm" and к is not None and (зона := _зона(назва)):
                від, до = к if isinstance(к, (list, tuple)) else (к, к)
                було = тіла[крамниця].setdefault(n, {}).get(зона, (від, до))
                тіла[крамниця][n][зона] = (min(від, було[0]), max(до, було[1]))
print("{\n" + ",\n".join(f' "{к}": ' + json.dumps({str(n): [тіла[к][n][з] for з in ЗОНИ] for n in sorted(тіла[к]) if len(тіла[к][n]) == 3})
                          for к in sorted(тіла)) + "\n}")
