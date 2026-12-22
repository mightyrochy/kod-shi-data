"""Групуємо без міток. Чи однакові відповіді на питання всередині групи?"""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

from вектори import одиничні, рядки
from пошук import ПИТАННЯ, ТУТ, прочитати


def групи(матриця, к):
    # Сферичне k-means, без назв речей, запитів або кодів.
    вибір = np.random.default_rng(261212).choice(len(матриця), к, replace=False)
    центри = матриця[вибір]
    for _ in range(10):
        група = np.concatenate([(блок @ центри.T).argmax(axis=1)
                                for блок in np.array_split(матриця, 32)])
        порядок = група.argsort(kind="stable")
        межі = np.cumsum(np.bincount(група, minlength=к))[:-1]
        for н, рядки_групи in enumerate(np.split(порядок, межі)):
            if len(рядки_групи):
                центри[н] = одиничні(матриця[рядки_групи].sum(axis=0))
    return група


def звести(записи, вектори, ціле, к):
    усі = sorted(вектори)
    вхід = [вектори[i][0][None, :] if ціле else вектори[i][1] for i in усі]
    матриця = np.concatenate(вхід)
    класи = групи(матриця, к)
    розподіл = dict(zip(усі, np.split(класи, np.cumsum(list(map(len, вхід)))[:-1]), strict=True))
    мітки = json.loads((ТУТ / "свідчення.json").read_text())
    рах = Counter()
    for ід, (а, б) in мітки.items():
        місце = записи[ід]["місце"]
        for н in range(len(ПИТАННЯ[місце])):
            спільні = set(а[н]) & set(б[н])
            if not спільні:
                continue
            номери = [0] if ціле else sorted(спільні)
            можливі = set(розподіл[ід][номери])
            зразки = []
            for інша, (в, г) in мітки.items():
                if записи[інша]["місце"] != місце or ід.split("@")[-1] == інша.split("@")[-1]:
                    continue
                if bool(в[н]) != bool(г[н]):
                    continue
                зразки.append((bool(в[н]), bool(можливі.intersection(розподіл[інша]))))
            рах["питань"] += 1
            рах["є_сусід"] += any(поруч for _, поруч in зразки)
            for так, поруч in зразки:
                рах["усі_пари"] += 1
                рах["обидві_так"] += так
                if поруч:
                    рах["пари_в_групі"] += 1
                    рах["обидві_так_в_групі"] += так
    print(len(матриця), к, dict(рах), flush=True)


if __name__ == "__main__":
    архів, тека = map(Path, sys.argv[1:])
    записи = dict(рядки(архів))
    вектори = прочитати(тека, записи)
    звести(записи, вектори, True, 32)
    звести(записи, вектори, False, 256)
