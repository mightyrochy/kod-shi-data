"""Відтворення двох сліпих читань. Архів містить текст опису, попередні оцінки тут лише для порівняння."""
import gzip
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

from кодувати import ТУТ, ЩАБЛІ, ПОЛЯ, за_цитатою, прочитати, рядок, речення
from фрагменти import завдання, підтверджено
from ядро import запис, під_день, записи_речей, річ


def дані(файл):
    return json.loads((ТУТ / файл).read_text())


def порядок(всі, н):
    іди = sorted(всі)
    random.Random(810 + н).shuffle(іди)
    return іди


def підготувати(записи, тека):
    тека.mkdir(exist_ok=True)
    for н in range(2):
        товари = порядок(записи, н)
        зразки = [і for і in товари if і in НОСОК]
        обрані = завдання(записи, дані("відповіді.json"), порядок(НОСОК, н), н)
        with (тека / f"фрагменти-{н}.txt").open("w") as ф:
            for к, (_, текст) in enumerate(обрані):
                print(к, текст, file=ф)
        with (тека / f"спільно-{н}.txt").open("w") as ф:
            for к, і in enumerate(товари):
                р = записи[і]
                print(рядок(к, р["місце"], р["опис"]), file=ф)
        with (тека / f"цитата-{н}.txt").open("w") as ф:
            for к, і in enumerate(зразки):
                print(к, " ".join(речення(записи[і]["опис"])), file=ф)


def рівень(код, щ):
    межі = код.get("dressiness")
    if not isinstance(межі, str):
        return None
    краї = межі.split("–")
    if all(в in ЩАБЛІ for в in краї):
        return ЩАБЛІ.index(краї[0]) <= щ <= ЩАБЛІ.index(краї[-1])


def випробувати(записи):
    відповіді = дані("відповіді.json")
    пари, нагоди, носок, збої, передано = {}, Counter(), Counter(), Counter(), Counter()
    for н in range(2):
        взуття = 0
        обрані = завдання(записи, відповіді, порядок(НОСОК, н), н)
        фрагменти = {і: к for к, (і, _) in enumerate(обрані)}
        for к, і in enumerate(порядок(записи, н)):
            р, в = записи[і], відповіді[і]
            опис, місце = р["опис"], р["місце"]
            assert hashlib.sha256(опис.encode()).hexdigest() == в["опис"]
            новий = прочитати(місце, опис, в["спільно"][н], к)
            збої.update(новий["збої"])
            код = новий["код"]
            for п in (*ПОЛЯ.values(), "dressiness", "warmth", "water_protection", "purpose"):
                if п in ("sleeve_length", "length", "neckline") and місце not in ("сукня", "верх", "верхній_шар"):
                    continue
                if запис.діє(п, місце):
                    пари.setdefault(п, {}).setdefault(і, []).append(код.get(п))
            if і in НАГОДИ:
                for щ in (1, 2, 3):
                    голоси = {int(м[0]) <= щ <= int(м[1]) for _, м in НАГОДИ[і]}
                    if len(голоси) == 1:
                        for назва, джерело in ((н, код), ("v2", р["код"])):
                            if назва == "v2" and н:
                                continue
                            вх = рівень(джерело, щ)
                            нагоди[назва, "невідомо" if вх is None else вх in голоси] += 1
            if і in НОСОК:
                а, б = НОСОК[і]
                уривок = в["цитата"][н]
                факт = за_цитатою(опис, уривок, взуття)
                друга = підтверджено(опис, в["спільно"][н], в["перевірка"][н], фрагменти[і])
                взуття += 1
                if уривок[2] != "?" and not факт:
                    збої["дослівно немає"] += 1
                for назва, знач in (("спільно", код.get("toe_opening")), ("цитата", факт.get("toe_opening")),
                                    ("фрагмент", друга.get("toe_opening"))):
                    пари.setdefault(назва, {}).setdefault(і, []).append(знач)
                    if а[0] == б[0]:
                        носок[назва, н, а[0], знач or "unknown"] += 1
                    if знач == "open":
                        з = dict(новий, код={"toe_opening": знач, "toe_shape": знач})
                        офер = {"id": і, "слот": місце, "фото_ід": і}
                        товар = річ.читати(записи_речей.вкласти([офер], {і: з})[0])
                        if під_день.відмова(товар, {"речі": [{"toe_shape": ["open"]}]}):
                            передано[назва, н] += 1
    for п, приклади in пари.items():
        м = Counter("обидва мовчать" if а is б is None else "збіг" if а == б else
                    "один мовчить" if None in (а, б) else "різні" for а, б in приклади.values())
        print(п, len(приклади), dict(м))
    print("Нагоди", нагоди)
    print("Перейшло у відмову", передано)
    for метод in ("спільно", "цитата", "фрагмент"):
        for н in range(2):
            print(метод, н, {(а, б): x for (м, к, а, б), x in носок.items() if (м, к) == (метод, н)})
    print("Збої", збої)


НОСОК = дані("проба_носка.json")
НАГОДИ = дані("проба_нагод.json")
if __name__ == "__main__":
    іди = set(НОСОК) | set(НАГОДИ)
    with gzip.open(sys.argv[1]) as вхід:
        вибірка = {і: р for і, р in map(json.loads, вхід) if і in іди}
    if вибірка.keys() != іди:
        raise ValueError("Немає всіх описів проби")
    if len(sys.argv) > 2:
        підготувати(вибірка, Path(sys.argv[2]))
    else:
        випробувати(вибірка)
