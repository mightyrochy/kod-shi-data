"""Розрізняємо пошук цитати в описі та читання вже відомої цитати."""
from collections import Counter
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import numpy as np
import pycrfsuite
from scipy.optimize import linear_sum_assignment
from sklearn.feature_extraction import DictVectorizer
from sklearn.model_selection import GroupKFold
from sklearn.svm import LinearSVC

from дані import отримати


def слова(текст):
    return list(re.finditer(r"\w+|[^\w\s]", текст))


def приклад(рядок):
    і, текст, цитати = рядок
    токени = слова(текст)
    початки = {т.start(): н for н, т in enumerate(токени)}
    кінці = {т.end(): н + 1 for н, т in enumerate(токени)}
    межі = sorted({(початки[а], кінці[б], стан) for а, б, стан in цитати})
    return і, [т.group().lower() for т in токени], межі


def оточення(т, а, б, вікно):
    вихід = {}
    for зсув in range(1, вікно + 1):
        for край, н in (("л", а - зсув), ("п", б + зсув - 1)):
            слово = т[н] if 0 <= н < len(т) else "#"
            вихід[f"{край}{зсув}"] = слово
            вихід[f"{край}_{слово}"] = True
    return вихід


def ознаки_цитати(т, а, б, режим):
    х = {}
    if режим != "навколо":
        х.update({"є_" + с: True for с in т[а:б]})
        х.update(перше=т[а], останнє=т[б-1])
    if режим != "усередині":
        х.update(оточення(т, а, б, 6))
    return х


def розрізнити(навчання, режим):
    коди = DictVectorizer()
    х, у = zip(*[(ознаки_цитати(т, а, б, режим), с) for _, т, межі in навчання for а, б, с in межі])
    модель = LinearSVC(class_weight="balanced", random_state=42, dual=True, max_iter=5000)
    модель.fit(коди.fit_transform(х), у)

    def читати(т, межі):
        if not межі:
            return []
        х = [ознаки_цитати(т, а, б, режим) for а, б in межі]
        return list(модель.predict(коди.transform(х)))

    return читати


def ознаки_слів(т):
    return [dict(оточення(т, н, н+1, 2), саме=с, початок=с[:3], кінець=с[-3:])
            for н, с in enumerate(т)]


def навчити_меж(навчання, файл):
    тренер = pycrfsuite.Trainer(verbose=False)
    for _, т, межі in навчання:
        мітки = ["O"] * len(т)
        # Спільна частина двох цитат належить до їхнього об'єднання.
        # На оцінюванні кожна вихідна цитата рахується окремо.
        for а, б, _ in межі:
            if мітки[а] == "O":
                мітки[а] = "B"
            for н in range(а+1, б):
                мітки[н] = "I"
        тренер.append(ознаки_слів(т), мітки)
    тренер.set_params({"c1": 0.1, "c2": 0.1, "max_iterations": 60})
    тренер.train(str(файл))
    тегер = pycrfsuite.Tagger()
    тегер.open(str(файл))
    return тегер


def виділити(тегер, т):
    вихід = []
    for н, мітка in enumerate(тегер.tag(ознаки_слів(т))):
        if мітка == "B" or (мітка == "I" and (not вихід or вихід[-1][1] != н)):
            вихід.append([н, н+1])
        elif мітка == "I":
            вихід[-1][1] = н+1
    return вихід


def звірити(очікувані, знайдені, поріг):
    if not очікувані or not знайдені:
        return Counter()
    бали = np.zeros((len(очікувані), len(знайдені)))
    for н, (а, б, с) in enumerate(очікувані):
        for м, (в, г, стан) in enumerate(знайдені):
            збіг = max(0, min(б, г) - max(а, в)) / (max(б, г) - min(а, в))
            if с == стан and збіг >= поріг:
                бали[н, м] = 1 + збіг / (1 + len(очікувані))
    пари = linear_sum_assignment(бали, maximize=True)
    return Counter(очікувані[н][2] for н, м in zip(*пари) if бали[н, м] > 0)


def покриття(тегер, т, межі, рах):
    # Після tag() можна читати ймовірності належності кожного слова
    # до цитати в цьому самому описі без нового розбору.
    бали = [1 - тегер.marginal("O", н) for н in range(len(т))]
    рах["слів"] += len(т)
    for поріг in (0.5, 0.1, 0.01):
        маска = [бал >= поріг for бал in бали]
        рах["слів", поріг] += sum(маска)
        for а, б, _ in межі:
            рах["цілих", поріг] += all(маска[а:б])
            рах["хоча б слово", поріг] += any(маска[а:б])


def поділи(дані):
    групи = [і.rsplit("@", 1)[-1] for і, _, _ in дані]
    for індекси, тест in GroupKFold(5).split(дані, groups=групи):
        тексти = {tuple(дані[j][1]) for j in тест}
        навчання = [дані[j] for j in індекси if tuple(дані[j][1]) not in тексти]
        yield навчання, тест


def порівняти(напрям, тека):
    дані = list(map(приклад, отримати(напрям)))
    рах = Counter()
    обсяг = Counter()
    for н, (навчання, тест) in enumerate(поділи(дані)):
        читачі = {р: розрізнити(навчання, р) for р in ("усередині", "навколо", "обидва")}
        тегер = навчити_меж(навчання, тека / f"{напрям}{н}.crfsuite")
        for j in тест:
            _, т, межі = дані[j]
            очікувані = [с for _, _, с in межі]
            адреси = [(а, б) for а, б, _ in межі]
            for с in очікувані:
                рах["цитати", с] += 1
            for р, читач in читачі.items():
                відповідь = читач(т, адреси)
                for с, к in zip(очікувані, відповідь, strict=True):
                    рах[р, с, str(к)] += 1
                if len(set(очікувані)) == 2:
                    рах[р, "обидва в описі"] += 1
                    рах[р, "усі збіглися"] += відповідь == очікувані
            вибрані = виділити(тегер, т)
            покриття(тегер, т, межі, обсяг)
            стани = читачі["обидва"](т, вибрані)
            здобуті = [(а, б, с) for (а, б), с in zip(вибрані, стани, strict=True)]
            for с in стани:
                рах["названо", str(с)] += 1
            for поріг in (1, 0.5):
                for с, к in звірити(межі, здобуті, поріг).items():
                    рах[f"поріг {поріг}", с] += к
        тегер.close()
    print(напрям, flush=True)
    print(dict(обсяг), flush=True)
    for ключ, к in sorted(рах.items()):
        print(*ключ, к, sep=",", flush=True)


if __name__ == "__main__":
    with TemporaryDirectory() as тека:
        for напрям in ("колір", "факти"):
            порівняти(напрям, Path(тека))
