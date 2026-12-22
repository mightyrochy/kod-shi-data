"""Чи достатньо прямого збігу англійської назви частини й ознаки? Лише приклади для порівняння."""
from pathlib import Path
import gzip
import json
import sys

from аналіз import читати, відбиток
from покажчик import підпис

# Запити для проби, не правила кодування.
ЗАПИТИ = {
    ("sleeve", "long"): ("long", "yes"),
    ("toe", "rounded"): ("contour", "round"),
    ("toe", "pointed"): ("contour", "pointed"),
    ("toe", "square"): ("contour", "square"),
    ("toe", "open"): ("toes", "open"),
    ("toe", "closed"): ("toes", "closed"),
    ("heel", "open"): ("back", "open"),
    ("heel", "closed"): ("back", "closed"),
}


def перевірити(архів, зразок):
    with gzip.open(архів) as ф:
        описи = {і: р["опис"] for і, р in map(json.loads, ф)}
    with gzip.open(зразок) as ф:
        приклади = json.load(ф)
    іди = sorted(описи)
    хеші = {і: відбиток(т) for і, т in описи.items()}
    assert all(хеші[і] == рядок[0] for і, рядок in приклади.items())
    групи = читати(Path(__file__).with_name("групи.jsonl.gz"))
    assert next(групи) == [підпис(хеші), len(іди)]
    усього = 0
    for (а, зв, б, м), речей, адреси in групи:
        знайдені = set()
        for н, л, п in адреси:
            і = іди[н]
            assert 0 <= л < п <= len(описи[і])
            знайдені.add(і)
        assert речей == len(знайдені)
        усього += len(адреси)
        if (а, б) not in ЗАПИТИ or зв != "ознака" or м:
            continue
        поле, код = ЗАПИТИ[а, б]
        відомі = {і: поля[поле][0] for і, (_, поля, _) in приклади.items() if поле in поля}
        є = {і for і, к in відомі.items() if к == код}
        print(а, б, речей, len(відомі), len(є), len(знайдені & відомі.keys()), len(знайдені & є))
    print("Перевірено адрес", усього)


if __name__ == "__main__":
    перевірити(*sys.argv[1:])
