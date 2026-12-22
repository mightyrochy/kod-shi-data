"""Назви речей з перших тверджень в описах, без використання властивостей товарів."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from аналіз import читати, відбиток
from добути import навчання

ТУТ = Path(__file__).resolve().parent


def дерева(тека, архів):
    очікуємо = {і: відбиток(р["опис"]) for і, р in читати(архів)}
    for н in range(3):
        for і, хеш, слова in читати(тека / f"{н}.jsonl.gz"):
            if очікуємо.pop(і) != хеш:
                raise ValueError(і)
            yield і, хеш, слова
    if очікуємо:
        raise ValueError("Неповна вибірка")


def назва(слова):
    """The item is a coat. These are a pair of shoes."""
    г = next((н for н, с in enumerate(слова) if с[4] == "ROOT"), None)
    if г is None or слова[г][2].lower() != "be":
        return
    діти = {с[4]: н for н, с in enumerate(слова) if с[5] == г}
    if "neg" in діти or "nsubj" not in діти or "attr" not in діти:
        return
    if слова[діти["nsubj"]][2].lower() not in ("item", "this", "these", "piece", "it"):
        return
    н = діти["attr"]
    if слова[н][2].lower() == "pair":
        н = next((д for д, с in enumerate(слова) if с[4] == "pobj" and слова[с[5]][5] == н
                  and слова[с[5]][2].lower() == "of"), н)
    if слова[н][3] == "NOUN":
        return слова[н][2].lower()


def зібрати(тека, архів):
    речі = {і: (р["місце"] if isinstance(р["місце"], str) and р["місце"] != "комплект" else None, None)
            for і, р in читати(архів)}
    вибір = навчання(речі)
    вживання = defaultdict(Counter)
    крамниці = defaultdict(set)
    for і, _, слова in дерева(тека, архів):
        if і in вибір and (імя := назва(слова)):
            м = речі[і][0]
            вживання[імя][м] += 1
            крамниці[імя, м].add(і.rsplit("@", 1)[-1])
    назви = {}
    for імя, лічба in sorted(вживання.items()):
        м, к = лічба.most_common(1)[0]
        н = len(крамниці[імя, м])
        if к >= 10 and к >= .90 * лічба.total() and н >= 3:
            назви[імя] = [м, к, лічба.total(), н]
    print("Речей у навчанні, назв", len(вибір), len(назви))
    текст = [json.dumps([імя, *рядок], ensure_ascii=False) for імя, рядок in назви.items()]
    (ТУТ / "назви.json").write_text("[\n"+",\n".join(текст)+"\n]\n", encoding="utf-8")


if __name__ == "__main__":
    зібрати(Path(sys.argv[1]), sys.argv[2])
