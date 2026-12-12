"""Зводить вже вказані адреси свідчень. Не читає кодів з архіву товарів."""
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ТУТ = Path(__file__).resolve().parent
ОСНОВА = "аудит/проби/запис-речі-з-описів/"
ВЗУТТЯ = ("toes", "back", "contour")
ОДЯГ = ("sleeve", "neck", "hem")
СПІЛЬНІ = ("black", "zip", "no_visible_zip")


# Дозволені відповіді з вихідного завдання «мала-модель/завдання.txt».
КОДИ = {
    "toes": {"open", "closed"},
    "back": {"open", "closed"},
    "contour": set("round square almond pointed".split()),
    "sleeve": set("straps sleeveless cap short upper_arm near_elbow forearm long over_hand".split()),
    "neck": set("collar round v u square boat sweetheart halter one_shoulder off_shoulder draped straight".split()),
    "hem": set("underbust waist high_hip hip mid_thigh above_knee knee below_knee mid_calf low_calf "
               "ankle foot floor mini midi maxi".split()),
}


def читати(коміт, файл):
    return json.loads(subprocess.check_output(["git", "show", f"{коміт}:{ОСНОВА}{файл}"]))


def речення(текст):
    return re.split(r"(?<=[.!?])\s+|\n+", текст)


def відбиток(текст):
    return hashlib.sha256(текст.encode()).hexdigest()


def каталог(архів, іди):
    with gzip.open(архів) as ф:
        for і, запис in map(json.loads, ф):
            if і in іди:
                yield і, запис["місце"], запис["опис"]


def згода(прочитано):
    а, б = прочитано
    if set(а) == set(б) and len(а) <= 1:
        if not а:
            return ["", []]
        к, = а
        if спільні := sorted(а[к] & б[к]):
            return [к, спільні]


def розкласти(поля, відповідь):
    вихід = {п: defaultdict(set) for п in поля}
    for рядок in відповідь[1]:
        запис, н = рядок.split("@")
        п, к = запис.split("=")
        вихід[п][к].add(int(н))
    return вихід


def зібрати(архів):
    в = читати("854ba515a91bf0c2ff39de5dd15c323a5a1e0237", "вектори/свідчення.json")
    м = читати("f4fffa0c4619949104ec63620090e5fd655c6089", "мала-модель/відповіді.json")
    з = читати("fb618321b6ed7a5e238c5d6ca764e466a2f599b5", "збирання/взуття.json")
    окремі = читати("f4fffa0c4619949104ec63620090e5fd655c6089", "мала-модель/проба_носка.json")
    assert окремі.keys() <= м.keys()
    дані = {}
    for і, місце, текст in каталог(архів, в.keys() | м.keys() | з.keys()):
        х = відбиток(текст)
        контроль = {}
        if і in в:
            додаткові = ("open_toes", "laces") if місце == "взуття" else ("long", "dropped")
            for п, а, б in zip(СПІЛЬНІ + додаткові, *в[і], strict=True):
                контроль[п] = згода([{"yes": set(р)} if р else {} for р in (а, б)])
        if і in м:
            assert м[і]["опис"] == х
            if місце == "взуття" or місце in ("верх", "сукня", "верхній_шар"):
                поля = ВЗУТТЯ if місце == "взуття" else ОДЯГ
                пара = [розкласти(поля, р) for р in м[і]["спільно"]]
                for п in поля:
                    if all(р[п].keys() <= КОДИ[п] for р in пара):
                        контроль[п] = згода([р[п] for р in пара])
        if і in окремі:
            а, б = окремі[і]
            if а[0] == б[0]:
                контроль["окремо"] = ["" if а[0] == "unknown" else а[0], []]
        додаткові = {}
        if і in з and і not in в and і not in м:
            assert з[і][0] == х
            for п, р in zip(ВЗУТТЯ, з[і][1:], strict=True):
                додаткові[п] = [р[0], [р[1]]] if р else ["", []]
        if контроль or додаткові:
            дані[і] = [х, {п: р for п, р in контроль.items() if р is not None}, додаткові]
    assert з.keys() <= дані.keys() and в.keys() <= дані.keys()
    return дані


if __name__ == "__main__":
    дані = зібрати(sys.argv[1])
    print(len(дані))
    with gzip.GzipFile(ТУТ / "приклади.json.gz", "wb", mtime=0) as ф:
        ф.write(json.dumps(дані, ensure_ascii=False, sort_keys=True).encode())
