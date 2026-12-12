"""Пробне обчислення за кодами речі. Без навчальних залежностей і доступу до опису."""
import gzip
import json
import math
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parents[3] / "джерела"))
from ядро import запис  # noqa: E402

ПОЛЯ = """
kind material construction knit_gauge exposure fabric_type shoulder_seam hem_finish
structure drape surface surface_prominence insulation print collar lapel_type shine
sheerness thickness front_closure fastening hood sleeve_length armhole sleeve_shape
silhouette fit waistline rise length heel_shape sole_thickness toe_shape heel_back
shoe_height vamp bag_shape bag_size brim scarf_width belt_width
""".split()


def ознаки(р):
    код = р["код"]
    вихід = {}
    for п in ПОЛЯ:
        в = код.get(п)
        if not isinstance(в, str) or в == "невідомо":
            continue
        читане, збій = запис.поле_факту(п, в, р["місце"])
        if not збій and читане == в:
            вихід[п] = в
    for п in ("details", "trim"):
        if isinstance(код.get(п), list):
            for ч in код[п]:
                if isinstance(ч, dict) and isinstance(ч.get("what"), str):
                    в = ч["what"]
                    if в in запис.ПОЛЯ[п]["значення"]["частини"]["what"]["коди"]:
                        вихід[п + "." + в] = True
    return вихід


def оцінити(р, модель):
    """Лише три перевірені щаблі. Вага моделі не є виміряною ймовірністю."""
    return за_ознаками(ознаки(р), модель)


def за_ознаками(вхід, модель):
    ключі = [п if в is True else f"{п}={в}" for п, в in вхід.items()]
    складові = [модель["ваги"][к] for к in ключі if к in модель["ваги"]]
    назви = ("everyday", "neat", "smart")
    if not складові or f"kind={вхід.get('kind')}" not in модель["ваги"]:
        return dict.fromkeys(назви)
    бали = [sum(ряд) for ряд in zip(модель["сталі"], *складові, strict=True)]
    найбільше = max(бали)
    ваги = [math.exp(б - найбільше) for б in бали]
    разом = sum(ваги)
    вихід = {}
    for щ, назва in zip("123", назви):
        маса = sum(в for в, код in zip(ваги, модель["межі"], strict=True) if код[0] <= щ <= код[1]) / разом
        вихід[назва] = True if маса >= .9 else False if маса <= .1 else None
    return вихід


if __name__ == "__main__":
    модель = json.loads(gzip.decompress((ТУТ / "ваги.json.gz").read_bytes()))
    рах = Counter()
    with gzip.open(sys.argv[1]) as файл:
        for ід, р in map(json.loads, файл):
            оцінки = оцінити(р, модель)
            рах.update(оцінки.values())
            рах["хоча б одне невідоме"] += None in оцінки.values()
            print(json.dumps([ід, оцінки], ensure_ascii=False))
    print(рах, file=sys.stderr)
