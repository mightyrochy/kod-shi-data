"""Проба відтворюваних оцінок зі скінченних видимих ознак. Текст не є входом."""
import gzip
import hashlib
import json
import sys

from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score

from нагоди import ТУТ, ознаки


def за_щаблями(матриця, навч, y, вибірка, порівняння, окремо):
    """Сумуємо масу всіх інтервалів, яким належить кожен щабель."""
    import random
    навч = навч.copy()
    random.Random(5654).shuffle(навч)
    for скільки in (500, 2000, len(навч)):
        індекси = навч[:скільки]
        м = LogisticRegression(max_iter=300).fit(матриця[індекси], [y[н][0] for н in індекси])
        підсумок = []
        for (ід, _), ваги in zip(порівняння, м.predict_proba(вибірка)):
            for щ in "123":
                згода = {п[0] <= щ <= п[1] for _, п in окремо[ід]}
                if len(згода) == 1:
                    вага = sum(в for в, межі in zip(ваги, м.classes_) if межі[0] <= щ <= межі[1])
                    підсумок.append((max(вага, 1 - вага), (вага >= .5) in згода))
        for поріг in (.5, .8, .9):
            лишилися = [в for вага, в in підсумок if вага >= поріг]
            print(скільки, поріг, sum(лишилися), len(лишилися), flush=True)


def проба(архів, мітки):
    окремо = json.loads((ТУТ / "проба_нагод.json").read_text())
    x, y, контроль, порівняння = [], [], [], []
    with gzip.open(архів) as файл:
        for ід, р in map(json.loads, файл):
            if ід in окремо:
                порівняння.append((ід, ознаки(р)))
            elif ід in мітки:
                x.append(ознаки(р))
                y.append(мітки[ід])
                контроль.append(int.from_bytes(hashlib.sha256(ід.encode()).digest()[:2]) % 5 == 0)
    print(len(x), len(порівняння), flush=True)
    матриця = DictVectorizer()
    дані = матриця.fit_transform(x)
    вибірка = матриця.transform([в for _, в in порівняння])
    for п in range(4):
        навч = [н for н, в in enumerate(контроль) if not в and y[н][п] not in ('x', 'xx')]
        іспит = [н for н, в in enumerate(контроль) if в and y[н][п] not in ('x', 'xx')]
        модель = LogisticRegression(max_iter=300).fit(дані[навч], [y[н][п] for н in навч])
        відповідь = модель.predict(дані[іспит])
        справжні = [y[н][п] for н in іспит]
        print(п, len(іспит), accuracy_score(справжні, відповідь), balanced_accuracy_score(справжні, відповідь), flush=True)
        if п == 0:
            за_щаблями(дані, навч, y, вибірка, порівняння, окремо)
            влучно = усі = 0
            for (ід, _), код in zip(порівняння, модель.predict(вибірка)):
                for щ in "123":
                    згода = {м[0] <= щ <= м[1] for _, м in окремо[ід]}
                    if len(згода) == 1:
                        усі += 1
                        влучно += (код[0] <= щ <= код[1]) in згода
            print(влучно, усі, flush=True)


if __name__ == "__main__":
    проба(sys.argv[1], json.loads(gzip.decompress((ТУТ / "судження.json.gz").read_bytes())))
