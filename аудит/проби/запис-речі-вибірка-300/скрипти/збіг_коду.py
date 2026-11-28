#!/usr/bin/env python3
"""Збіг коду речі (наряд `Запис-речі-код-виконання`, кроки 4–5): два проходи `прохід_код.py` між собою чи прохід проти
ручного коду 40 речей огляду (`аудит/звіти/запис-речі-код/приклади.yaml`).

Правило збігу поля — за його визначенням (`джерела/ядро/дані/мітки_речі.json`):
  перелік (одне, кілька, складене, текст) — точно; «не певний» — той самий набір кандидатів;
  шкала — той самий чи сусідній щабель; діапазон «від–до» (ошатність, тепло) — перетин щаблів;
  число — різниця не більша за 1 одиницю чи 10 %; колір — той самий основний відтінок (колір міряє крок 7).
«Невідомо» в обох — збіг (чесно невідомо однаково); «невідомо» в одному — розбіжність. Поле, якого нема в обох
записах, не лічиться; нема в одному — «невідомо». Поріг — 9 з 10 (наряд, мірило (а)).

Запуск з кореня:
  python3 .../збіг_коду.py <журнал_а.jsonl> <журнал_б.jsonl> [--вихід файл]
  python3 .../збіг_коду.py <журнал.jsonl> --ручний [--вихід файл]"""
import argparse
import json
import os
import statistics
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
КОРІНЬ = os.path.abspath(os.path.join(ТУТ, "../../../.."))
sys.path.insert(0, os.path.join(КОРІНЬ, "джерела"))
from ядро import запис as З  # noqa: E402
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ  # noqa: E402

ПОРІГ = 0.9


def журнал(шлях):
    вихід = {}
    for л in open(шлях, encoding="utf-8"):
        з = json.loads(л)
        if з.get("статус") == "ok":
            вихід[з["ід"]] = з
    return вихід


def кан(в):
    return json.dumps(в, ensure_ascii=False, sort_keys=True)


def кандидати(в):
    return list(в[НЕ_ПЕВНИЙ]) if isinstance(в, dict) and НЕ_ПЕВНИЙ in в else [в]


def щаблі(сп, в):
    """Множина номерів щаблів значення шкали (діапазон — усі між, «не певний» — об'єднання)."""
    коди = list(сп["коди"])
    вихід = set()
    for к in кандидати(в):
        межі = З._щаблі(tuple(коди)).get(к) if isinstance(к, str) else None
        if межі is None:
            return None
        вихід |= set(range(межі[0], межі[1] + 1))
    return вихід


def збіг(поле, а, б):
    """Чи значення двох записів поля збігаються за правилом поля."""
    if а == НЕВІДОМО or б == НЕВІДОМО:
        return а == б
    сп = З.ПОЛЯ[поле]["значення"]
    if поле == "colour":
        def основний(в):
            if isinstance(в, dict):
                return кан(sorted(кан(x) for x in в.get(НЕ_ПЕВНИЙ, [])))
            перший = в[0] if isinstance(в, list) and в else в
            return перший.get("shade") if isinstance(перший, dict) else перший
        return основний(а) == основний(б)
    if "шкала" in сп and З.ПОЛЯ[поле]["кратність"] != "кілька":
        ща, щб = щаблі(сп, а), щаблі(сп, б)
        if ща is None or щб is None:
            return кан(а) == кан(б)
        if сп.get("від_до"):
            return bool(ща & щб)
        return min(abs(x - y) for x in ща for y in щб) <= 1
    if "число" in сп:
        ча, чб = кандидати(а), кандидати(б)
        if all(isinstance(x, (int, float)) for x in ча + чб):
            return any(abs(x - y) <= max(1, 0.1 * max(abs(x), abs(y))) for x in ча for y in чб)
    if isinstance(а, list) and isinstance(б, list):
        return sorted(кан(x) for x in а) == sorted(кан(x) for x in б)
    if isinstance(а, dict) and НЕ_ПЕВНИЙ in а and isinstance(б, dict) and НЕ_ПЕВНИЙ in б:
        return sorted(кан(x) for x in а[НЕ_ПЕВНИЙ]) == sorted(кан(x) for x in б[НЕ_ПЕВНИЙ])
    return кан(а) == кан(б)


def ручний():
    import yaml
    приклади = yaml.safe_load(open(os.path.join(КОРІНЬ, "аудит/звіти/запис-речі-код/приклади.yaml"), encoding="utf-8"))
    return {п["ід"]: {"ід": п["ід"], "запис": {"місце": п["місце"], "код": п["код"]}} for п in приклади}


def порівняти(а, б):
    поля, розбіжності, місця = {}, [], [0, 0]
    for ід in sorted(set(а) & set(б)):
        за, зб = а[ід]["запис"], б[ід]["запис"]
        місця[0] += 1
        місця[1] += за.get("місце") == зб.get("місце")
        ка, кб = за.get("код") or {}, зб.get("код") or {}
        for поле in sorted(set(ка) | set(кб)):
            if поле not in З.ПОЛЯ or поле in З.ВИВЕДЕНІ:
                continue
            ва, вб = ка.get(поле, НЕВІДОМО), кб.get(поле, НЕВІДОМО)
            т = поля.setdefault(поле, [0, 0])
            т[0] += 1
            if збіг(поле, ва, вб):
                т[1] += 1
            else:
                розбіжності.append((поле, ід, ва, вб))
    return поля, розбіжності, місця


def витрати(ж):
    з = list(ж.values())
    if not з or "с" not in з[0]:
        return None
    return {"речей": len(з), "с_мед": statistics.median(x["с"] for x in з),
            "вхід_мед": statistics.median(x.get("вхід", 0) for x in з),
            "вихід_мед": statistics.median(x.get("вихід", 0) for x in з),
            "проходів_2": sum(1 for x in з if x["запис"].get("проходів") == 2)}


def головна():
    а = argparse.ArgumentParser()
    а.add_argument("а")
    а.add_argument("б", nargs="?")
    а.add_argument("--ручний", action="store_true")
    а.add_argument("--вихід")
    арг = а.parse_args()
    жа = журнал(арг.а)
    жб = ручний() if арг.ручний else журнал(арг.б)
    поля, розб, місця = порівняти(жа, жб)
    назва_б = "ручний код" if арг.ручний else os.path.basename(арг.б)
    т = ["# Збіг коду: %s — %s" % (os.path.basename(арг.а), назва_б), "",
         "Речей в обох: %d; місце збіглось: %d" % (місця[0], місця[1]), "",
         "| поле | пар | збіг | частка | ≥ 9/10 |", "|---|---|---|---|---|"]
    нижче = 0
    for поле, (n, k) in sorted(поля.items(), key=lambda x: (x[1][1] / x[1][0], x[0])):
        частка = k / n
        нижче += частка < ПОРІГ
        т.append("| %s | %d | %d | %.2f | %s |" % (поле, n, k, частка, "так" if частка >= ПОРІГ else "НІ"))
    т += ["", "Полів: %d; нижче 9 з 10: %d" % (len(поля), нижче)]
    for ж, ім in ((жа, os.path.basename(арг.а)), (None if арг.ручний else жб, арг.б and os.path.basename(арг.б))):
        в = витрати(ж) if ж else None
        if в:
            т.append("Витрати %s: %s" % (ім, json.dumps(в, ensure_ascii=False)))
    т += ["", "## Розбіжності (поле · річ · %s · %s)" % (os.path.basename(арг.а), назва_б), ""]
    т += ["- %s · %s · %s · %s" % (п, ід, кан(ва), кан(вб)) for п, ід, ва, вб in розб]
    текст = "\n".join(т) + "\n"
    if арг.вихід:
        open(арг.вихід, "w", encoding="utf-8").write(текст)
    print("\n".join(т[:len(поля) + 8]))
    return 0


if __name__ == "__main__":
    sys.exit(головна())
