#!/usr/bin/env python3
"""Мірило проходу каталогу на повних даних (наряд `Каталог-прохід-Haiku`): речей із записом і поля, які читають добір,
суд — частка «відомо», «не певний», «невідомо» серед речей, для місця яких поле діє; зведений опис: частка речей, довжина
(знаків; токени — оцінка за знаками), скільки описів називають непевне й скільки згадують два читання. ДО — слід 3 (`аудит/проби/слід-інформації-0312/3-від-крамниці-до-запису-речі.md`,
розділ 4: Річ із рядка каталогу, 3 004 старих записів читаються лише з кольору).

  мірило_каталогу.py [файл записів, типово каталог_записи_речей_v1.json.gz]"""
import gzip
import json
import os
import re
import sys
from collections import Counter

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ТУТ)
import пул as П  # noqa: E402
from ядро.запис import діє  # noqa: E402
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ  # noqa: E402

# Колонки наряду → поле запису, ДО за словами сліду 3 (відомо, %).
КОЛОНКИ = [("вид", "kind", "99,1 (зі словника назви)"), ("матеріал", "material", "69,9 (тканина: волокно, текстура)"),
           ("склад", "fiber", "69,9 (разом з матеріалом)"), ("тепло", "warmth", "0"), ("утеплення", "insulation", "0"),
           ("водостійкість", "water_resistance", "0"), ("ошатність", "dressiness", "74,0 (усе з типу)"),
           ("колір", "colour", "34,6 (+55,1 не певний)"), ("довжина", "length", "42,5"), ("підбор", "heel_cm", "51,5"),
           ("сезон", "shop_season", "18,3 (сезон тканини); сезон крамниці дійшов у 1 157 з 5 829")]


def стан(в):
    if в is None or в == НЕВІДОМО or в == "unknown":
        return "невідомо"
    if isinstance(в, dict) and НЕ_ПЕВНИЙ in в:
        return "не певний"
    if в == "не_стосується":
        return "не_стосується"
    return "відомо"


НЕПЕВНЕ = re.compile(r"\b(uncertain|unclear|may or may not|either|possibly|or a very|between .{3,40} and|"
                     r"not clear|difficult to tell)\b", re.I)
ДВА_ЧИТАННЯ = re.compile(r"\b(one source|the other|other description|both descriptions|first description|second "
                         r"description|some accounts|one account|the descriptions?|two descriptions|sources?)\b", re.I)


def головна():
    шлях = sys.argv[1] if len(sys.argv) > 1 else os.path.join(П.КОРІНЬ, "каталог_записи_речей_v1.json.gz")
    з = json.load(gzip.open(шлях, "rt", encoding="utf-8"))
    пул_, відсіяно = П.пул(П.рядки_каталогу(), П.v1())
    id_пулу = {п["ід"] for п in пул_}
    старі = json.load(gzip.open(os.path.join(П.КОРІНЬ, "джерела/ядро/дані/записи_речей.json.gz"), "rt", encoding="utf-8"))
    print(f"Речей у наявності (пул) {len(id_пулу)}; із записом: ДО {len(id_пулу & set(старі))} з 3 004 старих (код — лише "
          f"колір), ПІСЛЯ {len(id_пулу & set(з))}; записів поза пулом {len(set(з) - id_пулу)}; відсіяно {відсіяно}.")
    збої = Counter(х.split(":")[0].split(" ")[0] for р in з.values() for х in р.get("збої", []))
    print(f"Записів зі збоєм поля (значення поза переліком → «невідомо») {sum(1 for р in з.values() if р.get('збої'))}; "
          f"найчастіше: {збої.most_common(6)}")
    print("\n| колонка | поле | діє (речей) | відомо | не певний | невідомо | ДО, % відомо |")
    print("|---|---|---:|---:|---:|---:|---|")
    for назва, поле, до in КОЛОНКИ:
        c = Counter()
        for р in з.values():
            if not діє(поле, р["місце"]):
                continue
            с = стан(р["код"].get(поле))
            if с == "не_стосується":
                continue
            c[с] += 1
        n = sum(c.values())
        if not n:
            print(f"| {назва} | {поле} | 0 | – | – | – | {до} |")
            continue
        print(f"| {назва} | {поле} | {n} | {100 * c['відомо'] / n:.1f} % | {100 * c['не певний'] / n:.1f} % | "
              f"{100 * c['невідомо'] / n:.1f} % | {до} |")
    пусті = sum(1 for р in з.values() if not р["код"])
    print(f"\nЗаписів без жодного поля коду: {пусті}.")
    оп = sorted(len(р.get("опис") or "") for р in з.values() if р.get("опис") and р["опис"] != НЕВІДОМО)
    if оп:
        print(f"Зі зведеним описом {len(оп)} з {len(з)}; знаків: медіана {оп[len(оп) // 2]}, найбільше {оп[-1]}; токенів "
              f"(оцінка, 3,6 знака на токен): медіана {оп[len(оп) // 2] / 3.6:.0f}, найбільше {оп[-1] / 3.6:.0f}.")
        непевне = sum(1 for р in з.values() if НЕПЕВНЕ.search(р.get("опис") or ""))
        два = sum(1 for р in з.values() if ДВА_ЧИТАННЯ.search(р.get("опис") or ""))
        print(f"Описів, де є слова непевності (оцінка за словами): {непевне}; згадок двох читань: {два}.")


if __name__ == "__main__":
    головна()
