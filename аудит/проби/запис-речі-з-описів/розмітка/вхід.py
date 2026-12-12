"""Фіксований відбір без огляду відповідей, дзеркальні описи й формат завдання."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
import sys

from аналіз import читати, відбиток, дерево, мережа
from дані import отримати

ТУТ = Path(__file__).resolve().parent
МІСЦЯ = ("сукня", "верх", "низ", "верхній_шар", "взуття", "сумка", "кольє", "сережки")


def відбір(архів):
    база = {і: р["місце"] for і, р in читати(архів)}
    за_місцем = defaultdict(list)
    for і, текст, цитати in отримати("колір"):
        if база[і] in МІСЦЯ and len(цитати) >= 2:
            за_місцем[база[і]].append(і)
    return [і for м in МІСЦЯ for і in sorted(за_місцем[м], key=lambda і: відбиток("5654/" + і))[:3]]


def контроль():
    for річ, деталь, інша in (("coat", "lining", "scarf"), ("dress", "skirt", "bag"),
                              ("blouse", "collar", "jacket"), ("bag", "strap", "shoe")):
        for пара in (0, 1):
            а, б = ("black", "white") if not пара else ("white", "black")
            yield f"The item is a {а} {річ} with a {б} {деталь}.", [("black", "T" if not пара else деталь, "+")]
            yield f"The {інша} is {б}. The product is a {а} {річ}.", [("black", "T" if not пара else "X", "+")]
            фраза = "is not visible" if пара else "is visible"
            yield f"The item is a {річ}. A zipper on its {деталь} {фраза}.", [("zipper", деталь, "~" if пара else "+")]


def зібрати(архів, розбір):
    взяти = відбір(архів)
    дані = {і: (х, вузли) for і, х, вузли in читати(розбір)}
    тексти = {і: т for і, т, ц in отримати("колір")}
    приклади = [(і, тексти[і], *дані[і], []) for і in взяти]
    модель = мережа()
    for текст, еталон in контроль():
        приклади.append((None, текст, відбиток(текст), дерево(модель(текст)), еталон))
    with gzip.GzipFile(ТУТ / "описи.jsonl.gz", "wb", mtime=0) as ф:
        for і, текст, х, слова, еталон in приклади:
            assert х == відбиток(текст)
            рядок = [х[:6], і, текст, слова, еталон]
            ф.write((json.dumps(рядок, ensure_ascii=False, separators=(",", ":"))+"\n").encode())


def аркуші(тека):
    дані = list(читати(ТУТ / "описи.jsonl.gz"))
    assert len({р[0] for р in дані}) == len(дані) == 48
    for бік in ("a", "b"):
        for н in range(3):
            рядки = sorted(дані[н::3], key=lambda р: відбиток(бік + р[0]))
            зразки = [к + " " + " ".join(f"{с[1]}[{д}]" for д, с in enumerate(слова) if с[1].strip())
                      for к, і, текст, слова, еталон in рядки]
            (тека / f"{бік}{н}.txt").write_text((ТУТ / "завдання.txt").read_text()+"\n"+"\n".join(зразки)+"\n")

            вставки = [к + " " + " ".join(текст.split()) for к, і, текст, слова, еталон in рядки]
            запит = (ТУТ / "вставки/завдання.txt").read_text()
            (тека / f"i{бік}{н}.txt").write_text(запит+"\n"+"\n".join(вставки)+"\n")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        зібрати(*sys.argv[2:])
    аркуші(Path(sys.argv[1]))
