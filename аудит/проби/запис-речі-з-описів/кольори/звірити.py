"""Читає знімок через ядро. Порівняння зі зразками власника від 08.11."""
import csv
import gzip
import hashlib
from itertools import product
from urllib.parse import urlsplit
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

from колір_простір_перетворення import de00, hx, lch
from колір_тон import in_arc
from ядро import річ, записи_речей
from ядро.поняття import НЕ_ПЕВНИЙ
from ядро.відтінки import ВІДТІНКИ

ПРОБИ = Path(__file__).resolve().parents[2]


def таблиця(шлях):
    with шлях.open(encoding="utf-8") as ф:
        yield from csv.DictReader(ф, delimiter="\t")


def перші_кадри():
    """Порівнює адресу першого кадру огляду й першого в галереї картки, не оцінює якість знімка."""
    адреси = {}
    with gzip.open(ПРОБИ.parents[1] / "каталог_записи_v1.jsonl.gz") as ф:
        for к in map(json.loads, ф):
            if к.get("ід") and к.get("кадри"):
                домен = urlsplit(к["адреса"]).hostname.removeprefix("www.")
                адреси[f'{к["ід"]}@{домен}'] = к["кадри"]
    результат = {}
    огляд = ПРОБИ / "річ_колір_огляд_людьми"
    for набір in ("sproba1", "sproba2"):
        галерея = {р["номер"]: Path(р["файл"]).stem for р in таблиця(огляд / f"галереї_{набір}.tsv")
                   if р["порядок"] == "1"}
        for р in таблиця(огляд / f"лічба_{набір}_власник.tsv"):
            if р["у_мірилі"] != "1":
                continue
            ід = р["річ"]
            # Ім’я файла за правилом галереї.py.
            імена = [hashlib.md5(url.encode(), usedforsecurity=False).hexdigest() for url in адреси[ід]]
            результат[набір, р["номер"]] = ід, імена.index(галерея[р["номер"]]) + 1
    return результат


def усі_зразки(варіанти):
    """Двом різним кольорам потрібні два окремі коди, порядок не важить."""
    return bool(варіанти) and any(len(set(коди)) == len(варіанти) for коди in product(*варіанти))


def зразки():
    ключі = перші_кадри()
    вибірка = defaultdict(list)
    for рядок in таблиця(ПРОБИ / "річ_колір_мірка" / "продукт.tsv"):
        ід, кадр = ключі[рядок["набір"], рядок["номер"]]
        вибірка[ід].append((кадр, рядок["походження"], рядок["свотч"]))
    return вибірка


def у_вікні(lab, код):
    l, c, h = lch(lab)
    l0, l1, c0, c1, дуга = ВІДТІНКИ[код]["межі"]
    return l0 <= l <= l1 and c0 <= c <= c1 and (дуга is None or in_arc(h, дуга))


def рядки(знімок):
    вибірка = зразки()
    with gzip.open(знімок) as ф:
        for ід, запис in map(json.loads, ф):
            if ід not in вибірка:
                continue
            рядок, = записи_речей.вкласти([{"id": ід, "слот": запис["місце"]}], {ід: запис})
            товар = річ.читати(рядок)
            факт = товар.поля["колір"]
            колір = факт.значення
            варіанти = list(факт.межі["відтінки"]) if колір == НЕ_ПЕВНИЙ else []
            коди = [к for к, _ in колір["відтінки"]] if isinstance(колір, dict) else []
            зразки_речі = вибірка.pop(ід)
            for кадр, походження, зразок in зразки_речі:
                lab = hx(зразок)
                відстані = {к: de00(lab, в["lab"]) for к, в in ВІДТІНКИ.items()}
                yield {
                    "ід": ід, "кадр_огляду_в_картці": кадр, "вибір": походження, "зразок": зразок, "зразків": len(зразки_речі),
                    "варіанти": варіанти, "в_реєстрі": sum(у_вікні(lab, к) for к in ВІДТІНКИ),
                    "коди": коди, "у_вікні": [к for к in коди if у_вікні(lab, к)],
                    "основний": відстані[коди[0]] if коди else None,
                    "найближчий_із_запису": min((відстані[к] for к in коди), default=None),
                    "найближчий_у_реєстрі": min(відстані.values()),
                }
    if вибірка:
        raise ValueError(f"В архіві немає {len(вибірка)} речей")


def звірити(знімок):
    дані = sorted(рядки(знімок), key=lambda р: р["ід"])
    for хто in ("підібрано", "код ДО", "код ПІСЛЯ", "усі"):
        група = [р for р in дані if р["вибір"] == хто or хто == "усі"]
        для_порівняння = [р for р in група if р["коди"]]
        print(хто, len(група), "з кодом", len(для_порівняння),
              "непевних", sum(bool(р["варіанти"]) for р in група),
              "у вікні", sum(bool(р["у_вікні"]) for р in група), file=sys.stderr)
        for ключ in ("основний", "найближчий_із_запису", "найближчий_у_реєстрі"):
            вибір = [р[ключ] for р in для_порівняння if ключ != "основний" or р["зразків"] == 1]
            if вибір:
                print(ключ, len(вибір), round(median(вибір), 2), file=sys.stderr)
    for перший in (True, False, None):
        речі = defaultdict(list)
        for рядок in дані:
            if перший is None or (рядок["кадр_огляду_в_картці"] == 1) == перший:
                речі[рядок["ід"]].append(рядок["у_вікні"])
        print("Перший кадр", перший, "всі зразки", sum(map(усі_зразки, речі.values())), "/", len(речі),
              file=sys.stderr)
    print(json.dumps(дані, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    звірити(sys.argv[1])
