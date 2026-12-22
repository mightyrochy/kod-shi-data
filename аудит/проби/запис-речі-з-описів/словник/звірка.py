"""Незалежна від старого коду перевірка за записаними раніше значеннями та реченнями #6011."""
from bisect import bisect_right
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import re

from ядро import записи_речей, річ
from словник import відповідності, звузити
from застосувати import ступені
from дані_словника import ТУТ, читати, приймає, скласти

# Переклад питань старої проби для зіставлення, не для видобування відповіді.
ПИТАННЯ = {"neck": "neckline.shape", "hem": "length", "sleeve": "sleeve_length", "contour": "toe_shape"}
РУКАВ = dict(straps="straps", sleeveless="sleeveless", cap="shoulder", short="shoulder–above_elbow",
             upper_arm="above_elbow", near_elbow="elbow", forearm="below_elbow", long="wrist", over_hand="hand")


def перевірити():
    with gzip.open(ТУТ.parent / "навчання/приклади.json.gz") as ф:
        приклади = json.load(ф)
    база = записи_речей.записи()
    словник = {н: (п, в) for н, п, в in відповідності().values()}
    відповіді = defaultdict(dict)
    рах = Counter()
    форми = set()
    for і, рядки in читати(ТУТ / "кандидати.jsonl.gz"):
        опис = база[і]["опис"]
        for шлях, код, адреси in рядки:
            м = база[і]["місце"]
            assert приймає(м, шлях, код)
            if (м, шлях, код) not in форми:
                поле = шлях.split(".")[0]
                значення = скласти(шлях, код)
                товар = {"код": {поле: значення}, "місце": м, "опис": опис, "повний_запис": True}
                рядок = {"id": і, "слот": м, "фото_ід": і}
                результат = річ.читати(записи_речей.вкласти([рядок], {і: товар})[0])
                очікуване = tuple(значення) if isinstance(значення, list) else значення
                assert результат.код[поле].значення == очікуване and результат.опис == опис, (м, шлях, код)
                форми.add((м, шлях, код))
            зібрані = defaultdict(list)
            for н, а, б in адреси:
                п, в = словник[н]
                assert п == шлях
                зібрані[в].append([н, а, б])
                assert 0 <= а < б <= len(опис)
                рах["адрес"] += 1
            assert list(звузити(шлях, зібрані)) == [код]
            if шлях in ПИТАННЯ.values():
                assert шлях not in відповіді[і]
                відповіді[і][шлях] = (код, адреси)
            рах["підказок"] += 1
    print("Поєднань місця, поля та значення через річ.читати", len(форми))
    print("Звірено з читачем, словником і текстом", dict(рах))
    сума = Counter()
    for питання, шлях in ПИТАННЯ.items():
        лічба = Counter()
        for і, (х, відомі, _) in приклади.items():
            if питання not in відомі:
                continue
            к, номери = відомі[питання]
            if not к:
                continue
            опис = база[і]["опис"]
            assert х == hashlib.sha256(опис.encode()).hexdigest()
            if питання == "sleeve":
                к = РУКАВ[к]
            if not приймає(база[і]["місце"], шлях, к):
                лічба["поза словником"] += 1
                continue
            лічба["відомо"] += 1
            if шлях not in відповіді[і]:
                continue
            лічба["відповіли"] += 1
            код, адреси = відповіді[і][шлях]
            if код != к and ступені(шлях.split(".")[0], код) & ступені(шлях.split(".")[0], к):
                лічба["перетин"] += 1
            if код == к:
                лічба["збіг"] += 1
                початки = [0] + [м.end() for м in re.finditer(r"(?<=[.!?])\s+|\n+", опис)]
                лічба["те ж речення"] += any(bisect_right(початки, а)-1 in номери and
                                             bisect_right(початки, а) == bisect_right(початки, б-1)
                                             for н, а, б in адреси)
        сума.update(лічба)
        print(шлях, dict(лічба))
    print("Усього", dict(сума))


if __name__ == "__main__":
    перевірити()
