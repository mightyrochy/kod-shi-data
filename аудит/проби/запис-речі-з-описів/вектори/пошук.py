"""Порівняння того самого запиту з цілим описом та реченнями в контексті."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys

import numpy as np

from вектори import Вектори, рядки, одиничні


ТУТ = Path(__file__).resolve().parent
СПІЛЬНІ = {
    "чорний": ("The main body of the item is black.", "Only a small detail is black, the body is another colour."),
    "зі_змійкою": ("There is a zipper on this item.", "There is no visible zipper on this item."),
    "без_змійки": ("There is no visible zipper on this item.", "There is a zipper on this item."),
}
ПИТАННЯ = {
    "верх": {**СПІЛЬНІ,
             "довгий_рукав": ("The long sleeves extend to the wrists.", "The sleeves are short or absent."),
             "плече": ("The shoulder seams are dropped.", "The seam sits at the natural shoulder point.")},
    "взуття": {**СПІЛЬНІ,
               "носок": ("The front of the shoe is open and exposes the toes.", "The shoe covers the toes."),
               "шнурки": ("The shoes have laces.", "The shoes have no laces.")},
}


def вибірка(записи):
    жереб = random.Random(261212)
    return [i for м in ("верх", "взуття")
            for i in жереб.sample(sorted(i for i, р in записи.items() if р["місце"] == м), 60)]


def прочитати(тека, записи):
    вихід = {}
    for файл in sorted(тека.glob("batch-*.npz")):
        with np.load(файл) as дані:
            фрази = np.split(дані["sentences"].astype(np.float32), np.cumsum(дані["counts"])[:-1])
            for ід, весь, ч, н, х in zip(дані["ids"], дані["documents"], фрази, дані["lengths"],
                                        дані["hashes"], strict=True):
                if ід in вихід or hashlib.sha256(записи[ід]["опис"].encode()).hexdigest() != х:
                    raise ValueError(ід)
                вихід[str(ід)] = (весь, одиничні(ч), int(н))
    if вихід.keys() != записи.keys():
        raise ValueError("Неповна вибірка векторів")
    return вихід


def запити(модель):
    return {м: {к: np.stack([в for в, _, _ in модель.кодувати(пара)]) for к, пара in п.items()}
            for м, п in ПИТАННЯ.items()}


def оцінити(ціле, ч, запит):
    # Не орієнтуємо пошук на номер речення, названий у пробі.
    за_реченнями = ч @ запит.T
    краще = за_реченнями[:, 0].argsort()[::-1]
    перше = краще[0]
    return краще, (ціле @ запит[0], за_реченнями[перше, 0],
                   за_реченнями[перше, 0] - за_реченнями[перше, 1])


def середня_точність(пари):
    """Average precision по всіх порогах, з однаковими балами в одній групі."""
    поз = sum(є for _, є in пари)
    if not поз or поз == len(пари):
        return None
    відсортовано = sorted(пари, reverse=True)
    сума = разом = додано = 0
    for н, (бал, є) in enumerate(відсортовано, 1):
        разом += є
        додано += є
        if н == len(пари) or бал != відсортовано[н][0]:
            сума += додано * разом / н
            додано = 0
    return round(сума / поз, 3)


def проба(записи, вектори, запит):
    мітки = json.loads((ТУТ / "свідчення.json").read_text())
    assert set(мітки) == set(вибірка(записи))
    підсумок = Counter()
    for м, питання in запит.items():
        for п, (назва, в) in enumerate(питання.items()):
            рах = Counter()
            бали = [[], [], []]
            for ід, пара in мітки.items():
                р = записи[ід]
                if р["місце"] != м:
                    continue
                ціле, ч, _ = вектори[ід]
                а, б = (set(д[п]) for д in пара)
                assert all(0 <= i < len(ч) for i in а | б)
                if bool(а) != bool(б):
                    рах["суперечка"] += 1
                    continue
                рах["згода"] += 1
                черга, оцінки = оцінити(ціле, ч, в)
                for колонка, бал in zip(бали, оцінки, strict=True):
                    колонка.append((float(бал), int(bool(а))))
                if а:
                    рах["є"] += 1
                    рах["спільний_доказ"] += bool(а & б)
                    for к in (1, 2, 3):
                        рах[f"доказ_у_{к}"] += bool(а & б & set(черга[:к]))
            підсумок.update(рах)
            print(м, назва, dict(рах), list(map(середня_точність, бали)))
    print("Усього", dict(підсумок))


if __name__ == "__main__":
    архів, тека = map(Path, sys.argv[1:])
    записи = dict(рядки(архів))
    вектори = прочитати(тека, записи)
    print("Описів", len(вектори), "понад 128 і 510 токенів",
          [sum(н > межа for _, _, н in вектори.values()) for межа in (128, 510)])
    проба(записи, вектори, запити(Вектори(тека)))
