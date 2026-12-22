"""Чи допоможе сталий приклад, якщо крамниці не було в навчанні?"""
import gzip
import json
import random
import sys
from collections import Counter

from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from кодувати import ТУТ, межі
from нагоди import ознаки, за_ознаками
from звірити import рівень, НАГОДИ, дані


def поділ(архів):
    мітки = json.loads(gzip.decompress((ТУТ / "судження.json.gz").read_bytes()))
    навч, проба = [], {}
    with gzip.open(архів) as файл:
        for і, р in map(json.loads, файл):
            if і in НАГОДИ:
                проба[і] = ознаки(р)
            elif і in мітки and мітки[і][0] != "xx":
                навч.append((і.rsplit("@", 1)[1], ознаки(р), мітки[і][0]))
    random.Random(5654).shuffle(навч)
    return навч, проба


def навчити(навч, домени, кількість):
    рядки = [(о, м) for д, о, м in навч if д not in домени][:кількість]
    if len(рядки) != кількість:
        raise ValueError("Бракує прикладів")
    вектор = DictVectorizer()
    x = вектор.fit_transform([о for о, _ in рядки])
    м = LogisticRegression(max_iter=300).fit(x, [в for _, в in рядки])
    return вектор, м


def експортувати(вектор, м):
    return {"сталі": м.intercept_.tolist(), "межі": м.classes_.tolist(),
            "ваги": dict(zip(вектор.get_feature_names_out().tolist(), м.coef_.T.tolist(), strict=True))}


def перевірити(навч, проба, кількість):
    іди = sorted(проба)
    домени = [і.rsplit("@", 1)[1] for і in іди]
    відповіді = дані("відповіді.json")
    рах = Counter()
    for _, нові in GroupKFold(5).split(іди, groups=домени):
        вектор, м = навчити(навч, {домени[н] for н in нові}, кількість)
        проста = експортувати(вектор, м)
        ваги = м.predict_proba(вектор.transform([проба[іди[н]] for н in нові]))
        for н, в in zip(нові, ваги):
            і = іди[н]
            перенос = за_ознаками(проба[і], проста)
            for щ in "123":
                згода = {к[0] <= щ <= к[1] for _, к in НАГОДИ[і]}
                if len(згода) != 1:
                    continue
                маса = sum(ч for ч, код in zip(в, м.classes_) if код[0] <= щ <= код[1])
                з_коду = маса >= .5
                рах["завжди", з_коду in згода] += 1
                рішення = list(перенос.values())[int(щ) - 1]
                if рішення is not None:
                    assert рішення == з_коду and max(маса, 1 - маса) >= .9
                    рах["перенос", рішення in згода] += 1
                if max(маса, 1 - маса) >= .9:
                    рах["виразно", з_коду in згода] += 1
                for спроба in (0, 1):
                    край = межі(відповіді[і]["спільно"][спроба][2])
                    з_опису = рівень({"dressiness": край}, int(щ))
                    if з_опису == з_коду:
                        рах[спроба, "згода", з_коду in згода] += 1
                    якщо_сумнів = з_опису if .1 < маса < .9 else з_коду
                    рах[спроба, "доповнено", якщо_сумнів in згода] += 1
    print(кількість, рах, flush=True)


if __name__ == "__main__":
    навч, проба = поділ(sys.argv[1])
    for кількість in (500, 2000):
        перевірити(навч, проба, кількість)
    if len(sys.argv) > 2:
        модель = експортувати(*навчити(навч, set(), 2000))
        from pathlib import Path
        Path(sys.argv[2]).write_bytes(gzip.compress(json.dumps(модель).encode(), mtime=0))
