"""Оцінка ризику іншого місця. Не засвідчує, кому належить конкретна деталь."""
from collections import Counter
from functools import cache
import gzip
import json
import math
from pathlib import Path

ТУТ = Path(__file__).resolve().parent


def ознаки(місце, деталь, контекст, сусіди=True):
    вихід = {"деталь=" + деталь, "місце=" + місце, "пара=" + місце + "/" + деталь}
    if сусіди:
        for відстань, назви in контекст:
            бік = "до" if відстань < 0 else "після"
            for м in назви:
                тип = "те саме" if місце == м else "інше"
                вихід.update(("згадка=" + м, "згадка=" + тип, тип + "/" + бік,
                              "разом=" + деталь + "/" + м, "поруч=" + деталь + "/" + тип))
                if abs(відстань) == 1:
                    вихід.update(("сусід=" + м, "сусід=" + тип, "сусід=" + тип + "/" + бік))
    return dict.fromkeys(sorted(вихід), 1)


def прочитати():
    with gzip.open(ТУТ / "деталі.jsonl.gz") as ф:
        for і, група, місце, рядки in map(json.loads, ф):
            for поч, лема, контекст, відповідь, є in рядки:
                yield і, група, місце, поч, лема, контекст, відповідь, є


def навчити(сусіди):
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.linear_model import LogisticRegression
    дані, мітки = [], []
    for і, група, місце, поч, лема, контекст, відповідь, є in прочитати():
        if група == "вчимо" and відповідь != "невідомо":
            дані.append(ознаки(місце, лема, контекст, сусіди))
            мітки.append(int(відповідь == "інше місце"))
    словник = DictVectorizer()
    модель = LogisticRegression(max_iter=500, tol=1e-7)
    модель.fit(словник.fit_transform(дані), мітки)
    print("Вчимо", dict(Counter(мітки)), "ознак", len(словник.vocabulary_))
    return float(модель.intercept_[0]), {к: float(модель.coef_[0, н]) for к, н in sorted(словник.vocabulary_.items())}


@cache
def ваги():
    return json.loads((ТУТ / "ваги.json").read_text())


def ризик(місце, лема, контекст, параметри=None):
    стала, коефіцієнти = параметри if параметри is not None else ваги()
    сума = стала + sum(коефіцієнти.get(к, 0.) for к in ознаки(місце, лема, контекст))
    return 1 / (1 + math.exp(-сума))


if __name__ == "__main__":
    параметри = навчити(True)
    (ТУТ / "ваги.json").write_text(json.dumps(параметри, ensure_ascii=False, indent=1)+"\n")
