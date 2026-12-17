"""Друге читання методу від фото (#6058, менеджер 7791536619): колір — назвою реєстру 267, на кожній частині — те, що
для такої речі читають правила (`запис.поля_правил`), і 60 речей, яких метод ще не читав.

Словник — рядки з першого читання (тека вище) і з другого читання 40 тих самих речей (`словник-*.json` тут): рядок лише
там, де обидва читання словника згодні; на шкалі сусідні коди двох читань — рядок «не певний». Нові 60 речей у
словник не входять: на них видно, яка частка їхніх фраз уже має рядок і скільки нових фраз дає кожна двадцятка речей.
Моделі скрипт не кличе.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/метод-від-фото/друге-читання/звести.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[4]
sys.path.insert(0, str(КОРІНЬ / "джерела"))
from ядро import відтінки  # noqa: E402

ШКАЛИ = {"length", "sleeve_length", "shoe_height", "sole_thickness", "thickness", "brim", "bag_size", "neckline.depth",
         "fit", "scarf_width"}


def _норм(рядок):
    return " ".join(рядок.lower().split())


def _ключ(відповідь):
    if not isinstance(відповідь, dict) or відповідь.get("none"):
        return None
    return відповідь.get("field"), str(відповідь.get("code"))


def _порядок(поле, словник_полів):
    основа, _, частина = поле.partition(".")
    значення = (словник_полів.get(основа) or {}).get("значення") or {}
    if частина:
        сп = (значення.get("частини") or {}).get(частина)
        return сп.get("коди") if isinstance(сп, dict) else None
    return значення.get("коди")


def словник(тека, словник_полів):
    вхід = json.loads((тека / "словник-вхід.json").read_text(encoding="utf-8"))
    а = json.loads((тека / "словник-А.json").read_text(encoding="utf-8"))
    б = json.loads((тека / "словник-Б.json").read_text(encoding="utf-8"))
    рядки = {}
    for частина, фрази in вхід["parts"].items():
        for фраза in фрази:
            x, y = _ключ((а.get(частина) or {}).get(фраза)), _ключ((б.get(частина) or {}).get(фраза))
            порядок = _порядок(x[0], словник_полів) if x else None
            if x and x == y:
                рядки[(частина, фраза)] = x
            elif (x and y and x[0] == y[0] and x[0] in ШКАЛИ and порядок and x[1] in порядок and y[1] in порядок
                  and abs(порядок.index(x[1]) - порядок.index(y[1])) == 1):
                рядки[(частина, фраза)] = (x[0], "|".join(sorted((x[1], y[1]))))
            elif x is None and y is None:
                рядки[(частина, фраза)] = ("—", "коду нема")
    return рядки


def ознаки(річ):
    for частина in річ["parts"]:
        назва = частина["part"].split(":")[0].strip().lower()
        if частина["status"] in ("not_visible", "absent"):
            continue
        for ознака in частина.get("properties", []):
            фраза = _норм(ознака)
            вид = "не видно" if фраза.endswith("not visible") else "колір" if фраза.startswith("colour:") else "фраза"
            yield назва, фраза, вид


def _колір_тіла(річ):
    for частина in річ["parts"]:
        if частина["part"].lower().startswith("body"):
            for ознака in частина.get("properties", []):
                if ознака.lower().startswith("colour:"):
                    return ознака.split(":", 1)[1].strip().lower()
    return None


def main():
    словник_полів = json.loads((КОРІНЬ / "джерела/ядро/дані/мітки_речі.json").read_text(encoding="utf-8"))["поля"]
    рядки = {**словник(ТУТ.parent, словник_полів), **словник(ТУТ, словник_полів)}
    читання = json.loads((ТУТ / "читання.json").read_text(encoding="utf-8"))
    реєстр = {к: р for р, коди in відтінки.групи().items() for к in коди}
    фрази, колір, стани = Counter(), Counter(), Counter()
    for ключ in ("нові_1", "нові_2"):
        for річ in читання[ключ].values():
            for частина, фраза, вид in ознаки(річ):
                if вид == "колір":
                    колір["в реєстрі" if фраза.split(":", 1)[1].strip() in реєстр else "поза реєстром"] += 1
                elif вид == "фраза":
                    фрази["є рядок словника" if (частина, фраза) in рядки else "нема рядка"] += 1
    відомі, ріст = set(рядки), []
    іди = sorted(читання["нові_1"])
    for початок in range(0, len(іди), 20):
        нові = {(ч, ф) for і in іди[початок:початок + 20] for ч, ф, в in ознаки(читання["нові_1"][і])
                if в == "фраза" and (ч, ф) not in відомі}
        ріст.append(len(нові))
        відомі |= нові
    for ід, а in читання["нові_1"].items():
        б = читання["нові_2"].get(ід)
        if not б:
            continue
        ка, кб = _колір_тіла(а), _колір_тіла(б)
        if ка and кб:
            стани["колір тіла: в обох"] += 1
            стани["колір тіла: той самий відтінок"] += ка == кб
            стани["колір тіла: та сама родина"] += реєстр.get(ка) == реєстр.get(кб)
        са = {ч["part"].split(":")[0].strip().lower(): ч["status"] for ч in а["parts"]}
        сб = {ч["part"].split(":")[0].strip().lower(): ч["status"] for ч in б["parts"]}
        for ч in set(са) & set(сб):
            стани["стан частини: в обох"] += 1
            стани["стан частини: той самий"] += са[ч] == сб[ч]
    print(json.dumps({"рядків словника": len(рядки), "фрази нових речей": dict(фрази),
                      "нових фраз на кожні 20 нових речей": ріст, "колір нових речей": dict(колір),
                      "два читання нових речей": dict(стани)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
