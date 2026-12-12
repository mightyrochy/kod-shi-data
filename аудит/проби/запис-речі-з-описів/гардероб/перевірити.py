"""Два незалежні читання за готовими описами. Жодних звернень до мережі."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import sys

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parents[3] / "джерела"))
from ядро import запис  # noqa: E402


def звірити(архів):
    проба = json.loads((ТУТ / "відповіді.json").read_text())
    шаблони = json.loads(gzip.decompress((ТУТ / "запити.json.gz").read_bytes()))
    рах, зміни = Counter(), Counter()
    with gzip.open(архів) as файл:
        for ід, р in map(json.loads, файл):
            if ід not in проба:
                continue
            дані = проба.pop(ід)
            місце, опис = дані["місце"], р["опис"]
            запит = шаблони[місце] + "\nDescription: " + json.dumps(опис, ensure_ascii=False)
            рах["тотожний запит"] += hashlib.sha256(запит.encode()).hexdigest() == дані["запит"]
            пари = []
            for спроба in дані["спроби"]:
                з = запис.з_опису(опис, json.dumps(спроба), місце)
                assert з["опис"] == опис and not з["крамниця"]
                код = запис.факти(з)
                пари.append(код)
                рах["відповідей"] += 1
                рах["частин"] += len(з["код"]["parts"]) if isinstance(з["код"].get("parts"), list) else 0
                for п in ("kind", "colour", "dressiness", "warmth", "purpose", "water_protection"):
                    рах[п] += п in код
            а, б = пари
            for п in а.keys() | б.keys():
                зміни[п, "збіг" if п in а and п in б and а[п].значення == б[п].значення else "різниця"] += 1
    if проба:
        raise ValueError("Частини описів немає")
    print(рах)
    for п in sorted({п for п, _ in зміни}):
        print(п, зміни[п, "збіг"], зміни[п, "різниця"])


if __name__ == "__main__":
    звірити(sys.argv[1])
