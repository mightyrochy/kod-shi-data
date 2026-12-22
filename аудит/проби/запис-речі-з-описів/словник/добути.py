"""Пропозиції для читання словника. Збіг коду і слів ще не встановлює їх зв'язку."""
from collections import Counter, defaultdict
import gzip
import json
import math
import sys

from дані_словника import ПОЛЯ, ТУТ


def тексти(файл):
    речі = {}
    групи = []
    with open(файл, encoding="utf-8") as ф:
        for рядок in ф:
            і, м, код = json.loads(рядок)
            if і is not None:
                речі[і] = м, код
            else:
                групи.append((tuple(м), код))
    return речі, групи


def крамниця(і):
    return і.rsplit("@", 1)[-1]


def контроль(речі):
    # Друга з п'яти частин з рівномірним розподілом за числом товарів.
    лічба = Counter(map(крамниця, речі))
    частини = [0] * 5
    вибір = set()
    for д in sorted(лічба, key=lambda д: (-лічба[д], д)):
        н = частини.index(min(частини))
        частини[н] += лічба[д]
        if н == 1:
            вибір.add(д)
    return вибір


def навчання(речі):
    магазини = контроль(речі)
    with gzip.open(ТУТ.parent / "навчання/приклади.json.gz") as ф:
        незалежні = {і for і, (_, м, _) in json.load(ф).items() if м}
    return {і for і, (м, _) in речі.items() if м and крамниця(і) not in магазини and і not in незалежні}


def запропонувати(речі, групи):
    іди = sorted(речі)
    вчимо = навчання(речі)
    разом = Counter()
    значення = defaultdict(Counter)
    для_коду = {}
    for і in вчимо:
        м, коди = речі[і]
        разом[м] += 1
        для_коду[і] = [(п, в) for п, вв in коди.items() for в in вв]
        значення[м].update(для_коду[і])
    for ключ, адреси in групи:
        товари = {іди[н] for н, *_ in адреси} & вчимо
        if len(товари) < 15:
            continue
        слоти = Counter(речі[і][0] for і in товари)
        лічба = Counter()
        for і in товари:
            лічба.update(для_коду[і])
        оцінки = []
        for (п, в), к in лічба.items():
            if к < 12:
                continue
            де = ПОЛЯ[п.split(".")[0]]["де"]
            н = sum(с for м, с in sorted(слоти.items()) if м in де)
            if н < 15 or н < len(товари) / 2 or к / н < 0.5:
                continue
            фон = sum(с * значення[м][п, в] / разом[м] for м, с in sorted(слоти.items()) if м in де) / н
            if к/н - фон < 0.22:
                continue
            підтримали = Counter(крамниця(і) for і in товари if в in речі[і][1].get(п, ()))
            if len(підтримали) < 3:
                continue
            бал = (к/н - фон) * math.sqrt(к) * (1 - max(підтримали.values()) / к)
            оцінки.append((бал, п, в, к, н, round(фон, 4), len(підтримали)))
        if оцінки:
            yield ключ, sorted(оцінки, reverse=True)


if __name__ == "__main__":
    добуте = sorted(запропонувати(*тексти(sys.argv[1])), key=lambda р: (-р[1][0][0], р[0]))
    for н, (ключ, варіанти) in enumerate(добуте):
        print(json.dumps([н, ключ, варіанти], ensure_ascii=False))
