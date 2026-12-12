"""Ті самі питання, речення та поділ за крамницями, що і в #6011."""
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC

from аналіз import читати
from граматика import звязки
from покажчик import ключ
from заперечення import області


def конструкції(текст, вузли):
    # Нумерація з вихідної розмітки, навіть коли аналізатор інакше ділить текст.
    поч = [0] + [м.end() for м in re.finditer(r"(?<=[.!?])\s+|\n+", текст)]
    номери = [bisect_right(поч, с[0]) - 1 for с in вузли]
    вихід = [[] for _ in поч]
    for м, г, шлях in області(вузли):
        for н in шлях:
            if номери[м] == номери[н]:
                вихід[номери[н]].append("заперечення/" + вузли[н][2].lower())
    for ребро in звязки(вузли):
        а, _, б, г, _ = ребро
        if not номери[а] == номери[б] == номери[г]:
            continue
        х, дія, у, ознаки = ключ(вузли, ребро)
        маркер = "зап/" if ознаки else ""
        вихід[номери[а]].extend((маркер + х + "/" + дія + "/" + у, маркер + х + "/" + дія,
                                 маркер + дія + "/" + у))
    return вихід


def зібрати(тека, дані, архів):
    from приклади import каталог
    потрібні = {і for і, р in дані.items() if р[1]}
    тексти = {і: т for і, _, т in каталог(архів, потрібні)}
    вихід = {}
    for ч in range(3):
        for і, х, вузли in читати(тека / f"{ч}.jsonl.gz"):
            if і in потрібні:
                assert дані[і][0] == х
                вихід[і] = конструкції(тексти[і], вузли)
    assert вихід.keys() == потрібні
    return вихід


def порівняти(дані, описи, побудови, режим):
    from вчити import поділ
    розбити = TfidfVectorizer(ngram_range=(1, 2)).build_analyzer()

    def ознаки(зразок):
        і, н = зразок
        if режим != "конструкції":
            yield from розбити(описи[і][н])
        if режим != "слова":
            yield from побудови[і][н]

    рах = defaultdict(Counter)
    for навчання, тест in поділ(дані):
        for п in sorted({п for і in тест for п in дані[і][1]} - {"окремо"}):
            вибір = [(і, н) for і in навчання if п in дані[і][1] for н in range(len(описи[і]))]
            коди = [к if н in адреси else "" for і, н in вибір for к, адреси in [дані[і][1][п]]]
            слова = TfidfVectorizer(analyzer=ознаки, min_df=2, sublinear_tf=True)
            х = слова.fit_transform(вибір)
            моделі = {}
            for к, н in sorted(Counter(коди).items()):
                if к and 2 <= н < len(коди):
                    м = LinearSVC(class_weight="balanced", random_state=42, dual=True, max_iter=5000)
                    моделі[к] = м.fit(х, np.array(коди) == к)
            for і in тест:
                if п not in дані[і][1]:
                    continue
                к, адреси = дані[і][1][п]
                х = слова.transform([(і, н) for н in range(len(описи[і]))])
                бали = [(float(бал), в, н) for в, м in моделі.items()
                        for н, бал in enumerate(м.decision_function(х))]
                _, в, н = max(бали + [(0.0, "", -1)])
                р = рах[п]
                р["усі"] += 1
                р["названо"] += bool(в)
                р["очікували"] += bool(к)
                р["збіг"] += bool(к and к == в)
                р["доказ"] += bool(к and к == в and н in адреси)
    return рах


if __name__ == "__main__":
    from вчити import приклади, показати
    архів, тека = map(Path, sys.argv[1:])
    дані, описи = приклади(архів)
    побудови = зібрати(тека, дані, архів)
    for р in ("слова", "конструкції", "разом"):
        print(р, flush=True)
        показати(порівняти(дані, описи, побудови, р))
