"""Чого опис не сказав із того, що питають правила: лише код над рядками обліку -> мовчить.json.

Для кожної справжньої речі вибірки — поля, які читають правила (`ядро.запис.поля_правил`), без тих, що пише лише крамниця, виводить
код або є оцінкою. Поле без жодного рядка — питання, на яке може відповісти тільки той, хто бачить фото.
"""
import json
from collections import Counter
from pathlib import Path

import облік as О
import лічба as Л

З = О.З
ТУТ = Path(__file__).resolve().parent
ОЦІНКИ = {*З.ОЦІНКИ, "register", "dressiness_basis", "stride_room", "hold_security", "condition", "other_observations"}


def питає(місце):
    return [п for п in З.поля_правил(місце) if п in З.ПОЛЯ and "фото" in З.ПОЛЯ[п]["джерела"] and п not in ОЦІНКИ
            and п not in З.ВИВЕДЕНІ]


def головна():
    полів, чинна_вигадала, без_рядка, на_річ = Counter(), Counter(), Counter(), []
    for р in json.loads((ТУТ / "вибірка.json").read_text(encoding="utf-8")):
        о, ч = Л.відповідь("облік", р["id"]), Л.відповідь("чинна", р["id"])
        є = {х[2] for х in о["рядки"] + о["дописано"] if х[1] != "other"}
        if "colour_name" in є or "colour_placements" in є:
            є |= {"colour", "colour_name", "colour_placements"}
        мовчать = [п for п in питає(р["місце"]) if п not in є]
        на_річ.append((len(питає(р["місце"])), len(мовчать)))
        for п in питає(р["місце"]):
            полів[п] += 1
        for п in мовчать:
            без_рядка[п] += 1
            if ч["код"].get(п) not in (None, "невідомо"):
                чинна_вигадала[п] += 1
    вихід = {"речей": len(на_річ), "полів на річ": sum(a for a, _ in на_річ) / len(на_річ),
             "без рядка на річ": sum(b for _, b in на_річ) / len(на_річ),
             "поле: [питають, без рядка, з них чинний запит дав відповідь]":
                 {п: [полів[п], н, чинна_вигадала[п]] for п, н in без_рядка.most_common()}}
    (ТУТ / "мовчить.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(вихід, ensure_ascii=False))


if __name__ == "__main__":
    головна()
