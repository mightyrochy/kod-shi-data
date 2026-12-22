"""Коди знімка використовуються тільки як підказки до словника."""
from collections import defaultdict
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
import sys

from ядро import запис, записи_речей

ТУТ = Path(__file__).resolve().parent
ПОЛЯ = {п: о for п, о in запис.ПОЛЯ.items()
        if (п == "kind" or запис._видиме(п)) and п not in запис.ОЦІНКИ and п not in запис.ВИВЕДЕНІ}


def читати(шлях):
    with gzip.open(шлях) as ф:
        yield from map(json.loads, ф)


def скласти(шлях, код):
    поле, _, частина = шлях.partition(".")
    значення = {частина: код} if частина else код
    return [значення] if ПОЛЯ[поле]["кратність"] == "кілька" else значення


@lru_cache(maxsize=None)
def приймає(місце, шлях, код):
    поле = шлях.split(".")[0]
    значення = скласти(шлях, код)
    return запис.поле_факту(поле, значення, місце) == (значення, None)


def значення(місце, код):
    """Окреме свідчення не відтворює зв'язку між двома частинами складного поля."""
    for поле, знач in код.items():
        if поле not in ПОЛЯ or not запис.діє(поле, місце):
            continue
        опис = ПОЛЯ[поле]["значення"]
        if "реєстр" in опис and (not isinstance(знач, list) or len(знач) != 1):
            continue
        for е in знач if isinstance(знач, list) else [знач]:
            if isinstance(е, dict):
                for ч, в in е.items():
                    сп = опис.get("частини", {}).get(ч, {})
                    шлях = поле + "." + ч
                    if (isinstance(в, str) and (в in сп.get("коди", ()) or шлях == "colour.shade")
                            and в not in ("none", "невідомо") and приймає(місце, шлях, в)):
                        yield шлях, в
            elif isinstance(е, str) and е not in ("none", "невідомо"):
                сп = опис.get("за_місцем", {}).get(місце, опис)
                if "коди" in сп and (е in сп["коди"] or "шкала" in сп) and приймає(місце, поле, е):
                    yield поле, е


def вхід(групи):
    база = записи_речей.записи()
    іди = sorted(база)
    хеші = [(і, hashlib.sha256(база[і]["опис"].encode()).hexdigest()) for і in іди]
    підпис = hashlib.sha256(json.dumps(хеші, ensure_ascii=False).encode()).hexdigest()
    покажчик = читати(групи)
    if next(покажчик) != [підпис, len(іди)]:
        raise ValueError("Покажчик належить іншому знімку описів")
    for і, р in база.items():
        м = р["місце"]
        if not isinstance(м, str) or м == "комплект":
            yield [і, None, {}]
            continue
        цілі = defaultdict(set)
        for п, к in значення(м, р["код"]):
            цілі[п].add(к)
        yield [і, м, {п: sorted(к) for п, к in цілі.items()}]
    for (а, зв, б, позначки), н, адреси in покажчик:
        if позначки or н < 20:
            continue
        yield [None, [а, зв, б], адреси]


if __name__ == "__main__":
    for рядок in вхід(sys.argv[1]):
        print(json.dumps(рядок, ensure_ascii=False, separators=(",", ":")))
