"""Оцінюємо перенесення між крамницями. Навчаємося тільки з уже наявних відповідей Luna."""
import gzip
import json
import sys

from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from кодувати import межі, ЩАБЛІ
from нагоди import ознаки, ТУТ


def приклади(архів):
    відповіді = json.loads((ТУТ / "відповіді.json").read_text())
    ознаки_речей = {}
    with gzip.open(архів) as файл:
        for і, р in map(json.loads, файл):
            if і in відповіді:
                ознаки_речей[і] = ознаки(р)
    return ознаки_речей, відповіді


def навчити(вхід, відповіді, іди, номери):
    x, y = [], []
    for і in іди:
        for н in номери:
            краї = межі(відповіді[і]["спільно"][н][2])
            if краї:
                м = краї.split("–")
                x.append(вхід[і])
                y.append(str(ЩАБЛІ.index(м[0])) + str(ЩАБЛІ.index(м[-1])))
    вектор = DictVectorizer()
    модель = LogisticRegression(max_iter=300).fit(вектор.fit_transform(x), y)
    return вектор, модель


def перевірити(вхід, відповіді, номери):
    попередні = json.loads((ТУТ / "проба_нагод.json").read_text())
    іди = sorted(вхід)
    домени = [і.rsplit("@", 1)[1] for і in іди]
    пари = []
    for раніше, нові in GroupKFold(5).split(іди, groups=домени):
        вектор, модель = навчити(вхід, відповіді, [іди[к] for к in раніше], номери)
        for к in нові:
            і = іди[к]
            if і not in попередні:
                continue
            ваги = модель.predict_proba(вектор.transform([вхід[і]]))[0]
            for щ in "123":
                згода = {м[0] <= щ <= м[1] for _, м in попередні[і]}
                if len(згода) == 1:
                    маса = sum(в for в, код in zip(ваги, модель.classes_) if код[0] <= щ <= код[1])
                    пари.append((max(маса, 1 - маса), (маса >= .5) in згода))
    for поріг in (.5, .8, .9):
        лишилися = [в for вага, в in пари if вага >= поріг]
        print(номери, поріг, sum(лишилися), len(лишилися), len(пари))


if __name__ == "__main__":
    вхід, відповіді = приклади(sys.argv[1])
    for номери in ((0,), (1,), (0, 1)):
        перевірити(вхід, відповіді, номери)
