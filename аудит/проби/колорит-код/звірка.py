"""Таблиця «поле × жінка: задум, прохід 1, прохід 2» з записи.json; мірило (а) наряду #5040.
Лічба: збіг із задумом точний чи на сусідній щабель; назви (підтон, тон, сім'я) — лише точний збіг.
Запуск: python3 -I аудит/проби/колорит-код/звірка.py > аудит/звіти/колорит-код/ЗВІТ_ВИМІРУ.md"""
import json
from pathlib import Path

Т = Path(__file__).parent
ЩАБЛІ = {
    "skin_depth": ["very_light", "light", "mid_light", "mid_deep", "deep", "very_deep"],
    "hair_depth": ["very_light", "light", "mid_light", "mid_deep", "deep", "very_deep"],
    "hair_grey": ["none", "partial", "full"],
    "eye_depth": ["light", "mid_lightness", "deep"],
    "clarity": ["soft", "mid_chroma", "clear"],
}
НАЗВИ = ["skin_undertone", "hair_tone", "eye_family"]
ПОЛЯ = list(ЩАБЛІ) + НАЗВИ


def розібрати(текст):
    try:
        ч = текст[текст.index("{"): текст.rindex("}") + 1]
        return json.loads(ч)
    except Exception:
        return None


def збіг(поле, а, б):
    if a is None or б is None:
        return a == б
    if поле in ЩАБЛІ:
        щ = ЩАБЛІ[поле]
        return a in щ and б in щ and abs(щ.index(a) - щ.index(б)) <= 1
    return a == б


def основне():
    задум = json.loads((Т / "задум.json").read_text())
    записи = json.loads((Т / "записи.json").read_text())["записи"]
    рядки, п_зад, п_між, пар = [], {п: [0, 0] for п in ПОЛЯ}, {п: [0, 0] for п in ПОЛЯ}, 0
    for ж, проходи in записи.items():
        в = [розібрати(х.get("відповідь") or "") or {} for х in проходи]
        for п in ПОЛЯ:
            з = задум[ж].get(п)
            if з is None:
                continue
            зн = [о.get(п) for о in в] + [None, None]
            зн = зн[:2]
            ок = [збіг(п, з, x) for x in зн]
            п_зад[п][0] += sum(ок); п_зад[п][1] += 2
            м = збіг(п, зн[0], зн[1]); п_між[п][0] += m; п_між[п][1] += 1
            рядки.append(f"| {п} | {ж} | {з} | {зн[0]} | {зн[1]} | {'так' if all(ок) else 'ні'} |")
    print("| поле | жінка | задум | прохід 1 | прохід 2 | обидва збіг |\n|---|---|---|---|---|---|")
    print("\n".join(рядки))
    print("\n| поле | збігів із задумом | проходи між собою |\n|---|---|---|")
    for п in ПОЛЯ:
        a, b = п_зад[п], п_між[п]
        print(f"| {п} | {a[0]}/{a[1]} ({a[0] / max(a[1], 1):.0%}) | {b[0]}/{b[1]} |")


if __name__ == "__main__":
    основне()
