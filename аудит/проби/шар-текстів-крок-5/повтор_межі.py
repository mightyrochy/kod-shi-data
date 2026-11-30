# -*- coding: utf-8 -*-
"""Повтор записаних відповідей текстів картки (с3, с7) через межу поточного коду — без моделі й моста.

Наряд Шар-текстів-крок-5. Для кожного записаного обміну `текст_картки`/`опис` з фактами: межа картки з тих самих
фактів, що пішли моделі (`facts` тіла запиту — вихід `ядро.запит.межа_картки`), і той самий розбір
(`ядро.розбір._тексти_картки`) над записаною відповіддю. Вивід — JSON: на кожен обмін причини відхилень, прийняті
речення й опис, як його складе показ. Запуск з кореня репозиторію: python3 аудит/проби/шар-текстів-крок-5/повтор_межі.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(КОРІНЬ / "джерела"))

from межа_текстів import Межа  # noqa: E402
from ядро import розбір  # noqa: E402

ПРОХОДИ = {
    "с3": "аудит/проби/ядро-час-до-карток/ядро/1/с3/обміни.jsonl",
    "с7": "аудит/проби/ядро-види-дня/прохід-с7-форма/ядро/1/с7/обміни.jsonl",
}


def обміни(шлях):
    for рядок in (КОРІНЬ / шлях).read_text(encoding="utf-8").splitlines():
        д = json.loads(рядок)
        тексти = [ч["text"] for ч in д["запит"]["messages"][0]["content"] if ч.get("type") == "text"]
        тіло = next((json.loads(т) for т in reversed(тексти) if т.startswith("{")), None)
        if not тіло or "facts" not in тіло or "Ти стилістка" not in json.dumps(тіло.get("task"), ensure_ascii=False):
            continue
        відп = json.loads(д["відповідь"])
        yield д["номер"], тіло, "".join(ч["text"] for ч in відп["content"] if ч["type"] == "text"), тексти


def межа_з(тіло):
    м = Межа(лише_невідоме={"held"}, з_порадами=True, без_адрес_пулу=True)
    м.факти = {н: dict(ф) for н, ф in тіло["facts"].items()}
    return м


def повтор(шлях):
    вих = []
    for номер, тіло, текст, тексти in обміни(шлях):
        м = межа_з(тіло)
        дані = розбір._дані({"текст": текст}, "опис", 1, усе_за_схемою=False)
        if not isinstance(дані, dict):
            вих.append(dict(обмін=номер, збій=str(дані)))
            continue
        речення, розбіжності, прийнято = розбір._тексти_картки(дані, м)
        причини = Counter(р["чому"] for р in розбіжності)
        вих.append(dict(обмін=номер, фото=sum(т.startswith("Catalogue photo") for т in тексти),
                        причини=dict(причини), прийнято=прийнято,
                        опис=" ".join(р["says"] for р in речення["text"]),
                        порада=[р["says"] for р in речення["advice"]],
                        невідоме=[р.get("текст") for р in речення["unknown"]],
                        запасний=" ".join(р["says"] for р in речення["fallback"]) if not речення["text"] else ""))
    return вих


if __name__ == "__main__":
    підсумок = {}
    for прохід, шлях in ПРОХОДИ.items():
        рядки = повтор(шлях)
        підсумок[прохід] = dict(
            обмінів=len(рядки), прийнято_без_повтору=sum(not р.get("причини") for р in рядки),
            відхилень=dict(sum((Counter(р.get("причини", {})) for р in рядки), Counter())), обміни=рядки)
    print(json.dumps(підсумок, ensure_ascii=False, indent=1))
