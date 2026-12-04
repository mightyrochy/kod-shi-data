#!/usr/bin/env python3
"""Записи каталогу з журналу проходу (наряд `Каталог-прохід-Haiku`, п.8): запис речі — той, що склав записувач одним
читанням (`ядро.запис.записати`, у журналі); до нього додаються відбиток картки, кількість кадрів, модель і дата.

Результат — `{id рядка каталогу: запис}` у `ядро/записи_речей.py` вигляді, gzip. Береться останній рядок журналу речі;
річ, чия картка після оновлення каталогу змінилась (інший відбиток), і річ без `ok` в запис не йде.

  зібрати.py --стан /tmp/каталог [--гілка-стану-тека /tmp/каталог/гілка] [--вихід каталог_записи_речей_v1.json.gz]"""
import argparse
import gzip
import json
import os
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ТУТ)
import пул as П  # noqa: E402

МОДЕЛЬ = "haiku-5-5"


def рядки_стану(стан):
    """Останній рядок кожної речі: частини гілки стану й локальний журнал (пізніші перекривають)."""
    вихід = {}
    for ф in sorted(__import__("glob").glob(os.path.join(стан, "гілка", "частини", "*.jsonl.gz"))):
        with gzip.open(ф, "rt", encoding="utf-8") as в:
            for л in в:
                if л.strip():
                    р = json.loads(л)
                    вихід[р["ід"]] = р
    ж = os.path.join(стан, "журнал.jsonl")
    if os.path.exists(ж):
        for л in open(ж, encoding="utf-8"):
            if л.strip():
                р = json.loads(л)
                вихід[р["ід"]] = р
    return вихід


def записи(стан):
    """({id: запис}, лічба): готові речі з чинною карткою."""
    v1 = П.v1()
    пул_, _ = П.пул(П.рядки_каталогу(), v1)
    слот = {п["ід"]: п for п in пул_}
    лічба = {"записів": 0, "стара_картка": 0, "не_в_пулі": 0, "не_ok": 0}
    вихід = {}
    for ід, р in рядки_стану(стан).items():
        if р["статус"] != "ok":
            лічба["не_ok"] += 1
        elif ід not in слот:
            лічба["не_в_пулі"] += 1
        else:
            к, в = П.картка(v1[слот[ід]["ід_v1"]], слот[ід]["слот"], слот[ід]["фото_рядка"])
            if в != р["картка"]:
                лічба["стара_картка"] += 1
                continue
            з = dict(р["запис"])
            з.update({"картка": в, "фото_шт": р["фото"], "модель": МОДЕЛЬ, "дата": р["дата"]})
            вихід[ід] = з
            лічба["записів"] += 1
    return dict(sorted(вихід.items())), лічба


def головна():
    а = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    а.add_argument("--стан", default="/tmp/каталог")
    а.add_argument("--вихід", default=os.path.join(П.КОРІНЬ, "каталог_записи_речей_v1.json.gz"))
    арг = а.parse_args()
    вихід, лічба = записи(арг.стан)
    with gzip.GzipFile(арг.вихід, "wb", compresslevel=9, mtime=0) as ф:
        ф.write(json.dumps(вихід, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    print(json.dumps(лічба, ensure_ascii=False), os.path.getsize(арг.вихід), "байт")


if __name__ == "__main__":
    головна()
