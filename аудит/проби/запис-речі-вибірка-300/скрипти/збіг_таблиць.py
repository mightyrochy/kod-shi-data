#!/usr/bin/env python3
"""Чи той самий опис дає ту саму таблицю (наряд області #5654, п.3; паспорт `Річ-запис-речі`, п.5 (в)): два проходи
другого кроку на тих самих описах — для кожного поля, у скількох речах обидва проходи його наповнили і в скількох із
них значення різні; окремо — головний відтінок кольору (відтінок із найбільшою часткою). Речі, чий опис у двох журналах
різний, не порівнюються. Комплект порівнюється на рівні набору, частини — ні.

  python3 аудит/проби/запис-речі-вибірка-300/скрипти/збіг_таблиць.py <журнал-1.jsonl> <журнал-2.jsonl> [--мін 10]"""
import argparse
import collections
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from огляд_двох_кроків import наповнене  # noqa: E402
from ядро.поняття import НЕ_ПЕВНИЙ  # noqa: E402

ПОЛЯ_НАРЯДУ = ("колір.головний", "sleeve_length", "neckline", "length")


def журнал(шлях):
    відкрити = gzip.open if шлях.endswith(".gz") else open
    with відкрити(шлях, "rt", encoding="utf-8") as ф:
        return {р["ід"]: р["запис"] for р in map(json.loads, ф) if isinstance(р.get("запис"), dict)}


def головний_відтінок(колір):
    """Відтінок із найбільшою часткою; колір «не певний» — його кандидати разом (одне значення)."""
    if isinstance(колір, dict) and isinstance(колір.get(НЕ_ПЕВНИЙ), list):
        return "не певний: " + " | ".join(sorted(map(str, колір[НЕ_ПЕВНИЙ])))
    if not isinstance(колір, list):
        return None
    відтінки = [(x.get("share") or 0, x.get("shade")) for x in колір if isinstance(x, dict) and x.get("shade")]
    return max(відтінки, key=lambda x: x[0])[1] if відтінки else None


def поля(код):
    п = {к: в for к, в in код.items() if к != "parts"}
    п["колір.головний"] = головний_відтінок(код.get("colour"))
    return п


def порівняти(а, б):
    """{поле: [обидва наповнили, з них різні, наповнив лише один, «не певний» у першому, у другому]}, речей порівняно."""
    лік = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    речей = 0
    for ід in sorted(set(а) & set(б)):
        if а[ід].get("опис") != б[ід].get("опис") or not isinstance(а[ід].get("опис"), str):
            continue
        речей += 1
        па, пб = поля(а[ід].get("код") or {}), поля(б[ід].get("код") or {})
        for поле in set(па) | set(пб):
            на, нб = наповнене(па.get(поле)), наповнене(пб.get(поле))
            for к, п in ((3, па), (4, пб)):
                лік[поле][к] += isinstance(п.get(поле), dict) and НЕ_ПЕВНИЙ in п[поле] or \
                    isinstance(п.get(поле), str) and п[поле].startswith("не певний")
            if на and нб:
                лік[поле][0] += 1
                лік[поле][1] += json.dumps(па[поле], sort_keys=True) != json.dumps(пб[поле], sort_keys=True)
            elif на or нб:
                лік[поле][2] += 1
    return лік, речей


def головна():
    а = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    а.add_argument("перший")
    а.add_argument("другий")
    а.add_argument("--мін", type=int, default=10, help="поле в таблиці — коли обидва наповнили щонайменше в стількох")
    арг = а.parse_args()
    лік, речей = порівняти(журнал(арг.перший), журнал(арг.другий))
    обидва = sum(в[0] for в in лік.values())
    різні = sum(в[1] for в in лік.values())
    print(f"речей з тим самим описом: {речей}; пар наповнених значень {обидва}, різних {різні} "
          f"({різні / max(обидва, 1):.0%}); наповнено лише одним проходом {sum(в[2] for в in лік.values())}")
    for поле in ПОЛЯ_НАРЯДУ:
        о, р, л, н1, н2 = лік.get(поле, (0, 0, 0, 0, 0))
        print(f"  {поле}: різні {р} з {о}, лише одним {л}; «не певний» {н1} і {н2}")
    print("поле | обидва | різні | частка | лише одним | «не певний»")
    for поле, (о, р, л, н1, н2) in sorted(лік.items(), key=lambda x: -x[1][1] / max(x[1][0], 1)):
        if о >= арг.мін:
            print(f"{поле} | {о} | {р} | {р / о:.0%} | {л} | {н1} і {н2}")


if __name__ == "__main__":
    головна()
