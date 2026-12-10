#!/usr/bin/env python3
"""Дві лічби наряду #5787 без моделі: (1) смуга `smart`+ у зрізі сталого набору — речі, яких у пулі на `main` не було, а верхня
межа ошатності виросла з `neat` (умова блокера області); (2) решта суперечностей запису самому собі за причиною в
`dressiness_basis`.

  аналіз_5787.py --зріз-було зріз_до.json --зріз-стало зріз_після.json --було файл_5781.json.gz --стало файл_новий.json.gz
      [--список решта_суперечностей.tsv.gz] [--md вихід.md]"""
import argparse
import collections
import gzip
import json
import os
import random
import re
import sys

КОРІНЬ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.."))
sys.path.insert(0, os.path.join(КОРІНЬ, "джерела"))
from ядро import запис as З  # noqa: E402

ШКАЛА = З.ШКАЛИ["ошатність"]
ВИЩЕ_НІТ = {"smart", "formal", "very_smart", "ceremonial"}
ПРИЧИНИ = (("оздоба: мереживо, вишивка, паєтки, камені, аплікація, бант, воланти", r"lace|embroider|sequin|rhinestone|crystal|stone|pearl|appliqu|bow|ruffle|frill|feather|bead|studs?\b"),
           ("блиск: сатин, шовк, люрекс, метал", r"satin|sheen|lustre|luster|shin|silk|lurex|gloss|metal|gold|silver|velvet"),
           ("крій і тканина: тонка гладка, чисті лінії, вишуканий крій", r"fine|smooth|tidy|clean|refined|polished|crisp|tailored|structured|cut"))
_ОСНОВА_РЕЧЕННЯ = re.compile(r"[^.;]*\beveryday\b[^.;]*\b(?:overdone|too|more than|beyond|asks|exceed\w*|dressier|decorat\w*)\b[^.;]*", re.I)


def читати(шлях):
    with gzip.open(шлях, "rt", encoding="utf-8") as ф:
        return json.load(ф)


def межі(в):
    if isinstance(в, dict):
        в = list(в.get("не_певний", []))
    return З.межі_шкали("ошатність", в)


def пул(зріз, сцена):
    вих = set()
    for м in зріз[сцена]["місця"].values():
        вих |= set(м["пул"])
    return вих


def головна():
    а = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for н in ("--зріз-було", "--зріз-стало", "--було", "--стало"):
        а.add_argument(н, required=True)
    а.add_argument("--список", default="")
    а.add_argument("--md", default="")
    арг = а.parse_args()
    д, п = (json.load(open(x, encoding="utf-8")) for x in (арг.зріз_було, арг.зріз_стало))
    з0, з1 = читати(арг.було), читати(арг.стало)

    def верх(з, к):
        м = межі(з[к]["код"].get("dressiness"))
        return ШКАЛА[м[1]] if м else None

    т = ["# Смуга `smart`+ у зрізі сталого набору: нові речі пулу з верхньою межею, що виросла з `neat`", "",
         "Нова річ — є в пулі сцени на файлі гілки й нема на `main`. «Виросла» — верхня межа `neat` у файлі `main`, `smart` чи вище — у новому.", "",
         "| сцена | смуга | пул було → стало | нових | з них верхня межа neat → smart+ |", "|---|---|---|---|---|"]
    приклади = {}
    for с in д:
        смуга = д[с]["день"]["смуга_ошатності"]
        A, B = пул(д, с), пул(п, с)
        нов = sorted(B - A)
        ріст = [к for к in нов if к in з0 and верх(з0, к) == "neat" and верх(з1, к) in ВИЩЕ_НІТ]
        т.append(f"| {с} | {смуга} | {len(A)} → {len(B)} | {len(нов)} | {len(ріст)} |")
        if смуга[0] >= 7:
            приклади[с] = ріст
    т.append("")
    random.seed(5787)
    for с, ріст in приклади.items():
        т += [f"## {с}: нові речі зі зростом верхньої межі — {len(ріст)}", "",
              "За місцем: " + ", ".join(f"{м} {к}" for м, к in collections.Counter(str(з1[k]["місце"]) for k in ріст).most_common(8)), ""]
        for к in random.sample(ріст, min(15, len(ріст))):
            осн = " ".join(str(з1[к]["код"].get("dressiness_basis") or "").split())[:260]
            т.append(f"- `{к}` {з1[к]['місце']}: {з0[к]['код'].get('dressiness')} → {з1[к]['код'].get('dressiness')}; {осн}")
        т.append("")
    if арг.список:
        рядки = [л.rstrip("\n").split("\t") for л in gzip.open(арг.список, "rt", encoding="utf-8")][1:]
        т += [f"# Решта суперечностей ({len(рядки)}) за причиною в `dressiness_basis`", "",
              "| причина (слова в реченні основи про `everyday`) | речей |", "|---|---|"]
        лічба = collections.Counter()
        for р in рядки:
            основа = р[5] if len(р) > 5 else ""
            речення = " ".join(m.group(0) for m in _ОСНОВА_РЕЧЕННЯ.finditer(основа)).lower()
            лічба[next((н for н, шаблон in ПРИЧИНИ if re.search(шаблон, речення)), "основа не називає причини на `everyday`")] += 1
        т += [f"| {н} | {к} |" for н, к in лічба.most_common()]
        т += ["", "За місцем: " + ", ".join(f"{м} {к}" for м, к in collections.Counter(str(з1[р[0]]["місце"]) for р in рядки).most_common(12)), ""]
    текст = "\n".join(т) + "\n"
    if арг.md:
        open(арг.md, "w", encoding="utf-8").write(текст)
    print(текст)


if __name__ == "__main__":
    головна()
