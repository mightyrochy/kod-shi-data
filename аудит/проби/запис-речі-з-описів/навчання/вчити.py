"""Один спосіб навчання для всіх питань. Відкладена крамниця не дає жодного навчального прикладу."""
from collections import Counter, defaultdict
import gzip
import json
import sys

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.preprocessing import normalize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupKFold
from sklearn.svm import LinearSVC

from приклади import ТУТ, каталог, відбиток, речення, ВЗУТТЯ


def приклади(архів):
    with gzip.open(ТУТ / "приклади.json.gz") as ф:
        дані = json.load(ф)
    описи = {}
    for і, _, текст in каталог(архів, дані):
        х, контроль, навчання = дані[і]
        assert х == відбиток(текст)
        описи[і] = речення(текст)
        for _, адреси in [*контроль.values(), *навчання.values()]:
            assert all(0 <= н < len(описи[і]) for н in адреси)
    assert дані.keys() == описи.keys()
    return дані, описи


def поділ(дані):
    іди = sorted(i for i, (_, поля, _) in дані.items() if поля)
    групи = [i.rsplit("@", 1)[-1] for i in іди]
    for _, номери in GroupKFold(5).split(іди, groups=групи):
        тест = [іди[i] for i in номери]
        магазини = {групи[i] for i in номери}
        тексти = {дані[i][0] for i in тест}
        навчання = [i for i in дані if i.rsplit("@", 1)[-1] not in магазини and дані[i][0] not in тексти]
        yield навчання, тест


def зразки(навчання, дані, описи, поле, додати, ціле):
    for і in навчання:
        _, контроль, додаткові = дані[і]
        відповідь = контроль.get(поле)
        if додати and відповідь is None:
            відповідь = додаткові.get(поле)
        if відповідь is None:
            continue
        к, номери = відповідь
        if ціле:
            yield " ".join(описи[і]), к
        else:
            for н, т in enumerate(описи[і]):
                yield т, к if н in номери else ""


def навчити(пари, вектори=None, слова=True):
    """З кожного прикладу відомо тільки текст та мітку. Порожня мітка — пропуск."""
    тексти, коди = zip(*пари, strict=True)
    ознаки = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2)
    if слова:
        ознаки.fit(тексти)

    def подати(тексти, в):
        if в is None:
            return ознаки.transform(тексти)
        if not слова:
            return в
        return normalize(hstack([csr_matrix(в), ознаки.transform(тексти)], format="csr"))

    матриця = подати(тексти, вектори)
    моделі = {}
    for к, н in sorted(Counter(коди).items()):
        if к and 2 <= н < len(коди):
            моделі[к] = LinearSVC(class_weight="balanced", random_state=42, dual=True, max_iter=5000).fit(
                матриця, np.array(коди) == к)

    def читати(речення, в=None):
        матриця = подати(речення, в)
        бали = [(float(бал), к, н) for к, модель in моделі.items()
                for н, бал in enumerate(модель.decision_function(матриця))]
        return max(бали + [(0.0, "", -1)])

    return читати


def оцінити(дані, описи, ціле, додати, вектори=None, слова=True):
    вихід = defaultdict(Counter)
    for навчання, тест in поділ(дані):
        поля = sorted({п for і in тест for п in дані[і][1]})
        for п in поля:
            if п == "окремо" or (додати and п not in ВЗУТТЯ):
                continue
            вхід = None
            if вектори is not None:
                assert not ціле and not додати
                вхід = np.concatenate([вектори[і] for і in навчання if п in дані[і][1]])
            читати = навчити(зразки(навчання, дані, описи, п, додати, ціле), вхід, слова)
            for і in тест:
                if п not in дані[і][1]:
                    continue
                к, номери = дані[і][1][п]
                контекст = вектори[і] if вектори is not None else None
                _, відповідь, н = читати([" ".join(описи[і])] if ціле else описи[і], контекст)
                рах = вихід[п]
                рах["усі"] += 1
                рах["названо"] += bool(відповідь)
                рах["очікували"] += bool(к)
                рах["збіг"] += bool(к and к == відповідь)
                рах["доказ"] += bool(к and к == відповідь and н in номери and not ціле)
    return вихід


def окремо(дані, описи):
    # Незалежні попередні читання. У навчанні лише додаткові приклади,
    # жодних міток і жодного опису з контрольної сотні.
    for ціле in (True, False):
        рах = Counter()
        for навчання, тест in поділ(дані):
            поза = [і for і in навчання if дані[і][2]]
            читати = навчити(зразки(поза, дані, описи, "toes", True, ціле))
            for і in тест:
                if "окремо" in дані[і][1]:
                    к, _ = дані[і][1]["окремо"]
                    _, в, _ = читати([" ".join(описи[і])] if ціле else описи[і])
                    рах[к or "?", в or "?"] += 1
        print("Окремо", ціле, dict(рах), flush=True)


def показати(рах):
    print("поле,питань,очікували,названо,збіг,збіг_з_доказом")
    for п, р in sorted(рах.items()) + [("разом", sum(рах.values(), Counter()))]:
        print(п, р["усі"], р["очікували"], р["названо"], р["збіг"], р["доказ"], sep=",")


if __name__ == "__main__":
    дані, описи = приклади(sys.argv[1])
    print("Число описів з погодженими відповідями та додаткових",
          sum(bool(к.keys() - {"окремо"}) for _, к, _ in дані.values()), sum(bool(д) for _, _, д in дані.values()))
    for додати in (False, True):
        for ціле in (True, False):
            print("Додаткові", додати, "ціле", ціле, flush=True)
            показати(оцінити(дані, описи, ціле, додати))
    окремо(дані, описи)
