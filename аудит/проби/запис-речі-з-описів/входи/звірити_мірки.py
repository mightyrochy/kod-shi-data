"""З теки джерела запустити з PYTHONPATH=. і передати шлях до повного XML. Потрібен знімок із PR 5985."""
import sys
from collections import Counter

from ядро import запит, записи_речей, під_день, протокол, річ
from ядро.правила_речі.основа import код

МІРКИ = {"heel_height": "каблук", "platform_height": "платформа", "insole_length": "устілка",
         "depth": "глибина", "width": "ширина", "height": "висота"}


def збігається(запис, факт):
    if факт.get("source") != "крамниця" or факт.get("unit") != "cm":
        return False
    значення = запис["value"]
    if "to_value" in запис:
        значення = [значення, запис["to_value"]]
    if "size" in запис and запис["size"] != факт.get("size"):
        return факт.get("by_size", {}).get(запис["size"]) == значення
    return факт.get("value") == значення or значення in факт.get("values", [])


def звірити(каталог):
    архів = записи_речей.записи()
    разом, збіги = Counter(), Counter()
    for рядок in каталог:
        if рядок["слот"] not in ("взуття", "сумка"):
            continue
        товар = річ.читати(рядок)
        обрис = код(товар, "toe_contour")
        if обрис:
            разом[обрис] += 1
            if під_день.відмова(товар, {"речі": [{"toe_shape": [обрис]}]}):
                збіги[обрис] += 1
        запис = архів[рядок["id"]]
        номери = запис.get("свідчення", {}).get("shop_measurements", {}).get("рядки")
        if not номери:
            continue
        мірки = запит._рядок(1, товар, {"за": None})["shop_measurements"]
        for і in range(len(номери)):
            вимір = запис["код"]["shop_measurements"][і]
            назва = МІРКИ[вимір["what"]]
            разом[назва] += 1
            if isinstance(мірки, dict) and збігається(вимір, мірки.get(назва, {})):
                збіги[назва] += 1
    if not set(МІРКИ.values()) <= разом.keys():
        raise ValueError("У фіді немає всіх видів мірок знімка")
    for ключ in sorted(разом):
        print(ключ, збіги[ключ], "/", разом[ключ])


if __name__ == "__main__":
    звірити(протокол._каталог({"каталог": sys.argv[1]}))
