#!/usr/bin/env python3
"""Крок 6 наряду #5657: записи проходу заново з сирих відповідей, без нового читання моделі.

  python3 перебудова.py <журнал.jsonl> <новий журнал.jsonl> [--звірити]

Кожну річ читач `ядро.запис.записати` проходить удруге на тих самих відповідях: модель-заглушка віддає по черзі останні `викликів`
сирих відповідей речі (відповіді її останньої спроби: перше читання й читання частин). Нові рядки журналу — той самий рядок із
новим записом; `--звірити` лише рахує, чим новий запис відрізняється від збереженого (код, місце, збої), нічого не пишучи."""
import argparse
import collections
import json
import os
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ТУТ, "../../запис-речі-каталог/скрипти"))
import прохід_каталог as ПК  # noqa: E402
from ядро import запис as З  # noqa: E402


def заново(рядок):
    """Рядок журналу → новий запис із його сирих відповідей."""
    запис = рядок["запис"]
    відповіді = list(рядок["сирі_відповіді"][-запис["викликів"]:])

    def модель(_системний, _текст, _фото):
        return ПК.чистий_json(відповіді.pop(0))

    новий = З.записати(рядок["місце"], "", [None] * рядок.get("фото", 1), модель, None)
    if відповіді:
        raise ValueError("лишились невикористані відповіді: %d" % len(відповіді))
    return новий


def головна():
    а = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    а.add_argument("журнал")
    а.add_argument("вихід")
    а.add_argument("--звірити", action="store_true")
    арг = а.parse_args()
    лічба = collections.Counter()
    приклади = collections.defaultdict(list)
    вих = None if арг.звірити else open(арг.вихід, "w", encoding="utf-8")
    for л in open(арг.журнал, encoding="utf-8"):
        р = json.loads(л)
        if р["статус"] != "ok":
            if вих:
                вих.write(л)
            continue
        лічба["речей"] += 1
        try:
            новий = заново(р)
        except Exception as е:  # noqa: BLE001 — рядок, який не відтворився, лишається як був
            лічба["не відтворено"] += 1
            if len(приклади["не відтворено"]) < 5:
                приклади["не відтворено"].append((р["ід"], str(е)[:150]))
            if вих:
                вих.write(л)
            continue
        старий = р["запис"]
        for ключ in ("код", "місце", "збої", "крамниця_каже", "опис"):
            if старий.get(ключ) != новий.get(ключ):
                лічба["відрізняється " + ключ] += 1
                if len(приклади[ключ]) < 5:
                    приклади[ключ].append(р["ід"])
        if новий.get("слова"):
            лічба["є слова"] += 1
        р["запис"] = новий
        if вих:
            вих.write(json.dumps(р, ensure_ascii=False) + "\n")
    print(json.dumps(лічба, ensure_ascii=False, indent=1))
    print(dict(приклади))


if __name__ == "__main__":
    головна()
