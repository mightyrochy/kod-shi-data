"""Парні приклади. Перевіряємо обидві сторони пари, зокрема коли слова майже однакові."""
from collections import Counter
import sys

from вчити import приклади, навчити, зразки, поділ


def додаткові():
    for предмет in ("coat", "skirt", "backpack", "blouse"):
        for колір in ("green", "blue", "red"):
            yield "black", (f"The {предмет} is black with {колір} trim.",
                            f"The {предмет} is {колір} with black trim.")
            yield "black", (f"The {предмет} is black against a {колір} background.",
                            f"The {предмет} is {колір} against a black background.")
        yield "zip", (f"The {предмет} has a visible zipper.", f"The {предмет} has no visible zipper.")
        yield "zip", (f"There is a zipper on the {предмет}.", f"There is no zipper on the {предмет}.")


def нові():
    for предмет in ("jacket", "dress", "bag", "sweater"):
        for колір in ("white", "yellow", "purple"):
            yield "black", "тло", (f"The {предмет} is black and the backdrop is {колір}.",
                                   f"The {предмет} is {колір} and the backdrop is black.")
            yield "black", "частина", (f"The {предмет} has a black body and {колір} edging.",
                                       f"The {предмет} has a {колір} body and black edging.")
            yield "black", "сусідня річ", (f"The featured {предмет} is black and the scarf is {колір}.",
                                           f"The featured {предмет} is {колір} and the scarf is black.")
        yield "zip", "заперечення", (f"A zipper is visible on this {предмет}.",
                                     f"A zipper is not visible on this {предмет}.")
        yield "zip", "належність", (f"The {предмет} has a zipper and the skirt has buttons.",
                                    f"The {предмет} has buttons and the skirt has a zipper.")


def доповнити(поле):
    for п, (так, ні) in додаткові():
        if п == поле or (п == "zip" and поле == "no_visible_zip"):
            if поле == "no_visible_zip":
                так, ні = ні, так
            yield так, "yes"
            yield ні, ""


def проба(дані, описи, зміни):
    рах = Counter()
    пари = Counter()
    for навчання, тест in поділ(дані):
        for п in ("black", "zip", "no_visible_zip"):
            рядки = list(зразки(навчання, дані, описи, п, False, False))
            if зміни:
                рядки.extend(доповнити(п))
            читати = навчити(рядки)
            for і in тест:
                if п not in дані[і][1]:
                    continue
                к, номери = дані[і][1][п]
                _, в, н = читати(описи[і])
                рах[п, "збіг"] += bool(в and к == в)
                рах[п, "зайві"] += bool(в and not к)
                рах[п, "доказ"] += н in номери
            for поле, тип, пара in нові():
                if п == поле:
                    рішення = tuple(bool(читати([т])[1]) for т in пара)
                    пари[тип] += рішення == (True, False)
    print("З додатковими парами", зміни, dict(рах), dict(пари))


if __name__ == "__main__":
    дані, описи = приклади(sys.argv[1])
    print("Кількість пар", Counter(тип for _, тип, _ in нові()))
    for зміни in (False, True):
        проба(дані, описи, зміни)
