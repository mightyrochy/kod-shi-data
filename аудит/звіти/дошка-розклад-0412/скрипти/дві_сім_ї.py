# -*- coding: utf-8 -*-
"""Сім'я кольору того самого коду відтінку в трьох визначеннях `main` (менеджер 04.12, тема Річ-колір-межі).
Запуск: python3 аудит/звіти/дошка-розклад-0412/скрипти/дві_сім_ї.py <шлях до джерела/>"""
import sys, json, collections as C
sys.path.insert(0, sys.argv[1]); import os; os.chdir(sys.argv[1])
import palettes as PL, колір_тон as КТ, дріт_моделі as ДМ
import колір_простір_перетворення as cs
from ядро import відтінки as В
import вибір_палітри as ВП
reg = В.ВІДТІНКИ
пари = C.Counter(); різні = 0; n = 0; прикл = []
for код, д in reg.items():
    lab = tuple(д["lab"]); L, Cc, h = cs.lch(lab) if hasattr(cs, "lch") and not isinstance(lab, str) else (None,)*3
    річ = В._родина_коду(код)
    риса = ВП._сім_я(h, Cc)
    n += 1
    if річ != риса:
        різні += 1; пари[(річ, риса)] += 1
        if len(прикл) < 8: прикл.append((код, round(L), round(Cc), round(h), річ, риса))
print("кодів", n, "родина речі ≠ сім'я риси/палітри", різні)
print(пари.most_common(12)); [print(п) for п in прикл]
print("словник риси:", sorted(set(ДМ.СІМ_Я.values())), "| речі:", sorted(set(В._родина_коду(к) for к in reg)))
рівн = {"achromatic": "neutral", "violet": "purple"}
сп = C.Counter()
for код, д in reg.items():
    L, Cc, h = cs.lch(tuple(д["lab"]))
    a = В._родина_коду(код); b = ВП._сім_я(h, Cc)
    сп["той самий" if рівн.get(a, a) == b else "інша"] += 1
print("після вирівнювання назв (achromatic=neutral, violet=purple):", dict(сп))
import колір_річ as КР
т = C.Counter(); пп = C.Counter()
for код, д in reg.items():
    lab = tuple(д["lab"]); a = В._родина_коду(код); c = КР.сім_я(lab)
    cn = "achromatic" if str(c).startswith("нейтраль") else c
    т["збіг" if cn == a else "інша"] += 1
    if cn != a: пп[(a, c)] += 1
print("FAMILIES колір_річ.сім_я проти родини речі:", dict(т), пп.most_common(6))
print("FAMILIES:", list(getattr(КР, "FAMILIES", {}))[:12])
