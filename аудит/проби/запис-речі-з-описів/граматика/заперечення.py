"""Виділення піддерева біля граматичного заперечення, без термінів одягу."""
from collections import Counter
from pathlib import Path
import sys

from аналіз import читати, відбиток, проби


def області(вузли):
    діти = [[] for _ in вузли]
    for н, (*_, г) in enumerate(вузли):
        if н != г:
            діти[г].append(н)
    for н, (_, _, лема, _, зв, г) in enumerate(вузли):
        if зв == "neg" or (зв == "det" and лема.lower() == "no"):
            голова = г
        elif зв == "prep" and лема.lower() == "without":
            голова = н
        else:
            continue
        шлях = set()
        черга = [голова]
        while черга:
            в = черга.pop()
            if в in шлях:
                continue
            шлях.add(в)
            for д in діти[в]:
                роль = вузли[д][4]
                if роль in ("punct", "advcl", "relcl", "parataxis"):
                    continue
                if роль == "conj" and any(вузли[х][4] in ("nsubj", "nsubjpass") for х in діти[д]):
                    continue
                черга.append(д)
        yield н, голова, sorted(шлях)


def звірити(тека):
    from межі import звірити as збіг, слова
    вхід = проби("вхід")
    відомі = проби("записи")
    рах = Counter()
    for і, х, вузли in читати(тека / "проба.jsonl.gz"):
        текст = вхід[і]["опис"]
        assert х == відбиток(текст)
        частини = слова(текст)
        початки = {т.start(): н for н, т in enumerate(частини)}
        кінці = {т.end(): н + 1 for н, т in enumerate(частини)}
        опори = set()
        for р in відомі[і]["факти"]:
            т = р["слова"]
            if р["стан"] == "нема" and р["джерело"] == "опис" and текст.count(т) == 1:
                а = текст.index(т)
                опори.add((початки[а], кінці[а + len(т)], "нема"))
        очікувані = sorted(опори)
        знайдені = set()
        маркери = set()
        for н, г, шлях in області(вузли):
            а = вузли[шлях[0]][0]
            б = вузли[шлях[-1]][0] + len(вузли[шлях[-1]][1])
            індекси = [i for i, т in enumerate(частини) if т.start() < б and т.end() > а]
            if індекси:
                знайдені.add((індекси[0], індекси[-1]+1, "нема"))
            маркери.add(вузли[н][0])
        рах["відомі"] += len(очікувані)
        рах["з маркером"] += sum(any(частини[а].start() <= д < частини[б-1].end() for д in маркери)
                                  for а, б, _ in очікувані)
        рах["кандидати"] += len(знайдені)
        for поріг in (1, 0.5):
            рах[поріг] += збіг(очікувані, sorted(знайдені), поріг)["нема"]
    print(dict(рах))


if __name__ == "__main__":
    звірити(Path(sys.argv[1]))
