"""Повтор записаних відповідей проходу #5117 (с3, с7 на голові 48219552) через межу поточного коду — без моделі.

Наряд Шар-текстів-крок-5а. На кожен обмін «Ти стилістка» з фактами: причини відхилень, чи прийнято без повтору,
опис і порада, як їх складе показ, і речення «Чого я не знаю». Запуск з кореня репозиторію (ДО — з копії `main`):
python3 аудит/проби/шар-текстів-крок-5а/повтор_проходу.py [корінь_коду]
"""
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[2]
КОД = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else КОРІНЬ
sys.path.insert(0, str(КОД / "джерела"))

from межа_текстів import Межа  # noqa: E402
from ядро import розбір  # noqa: E402

ПРОХОДИ = {сц: КОРІНЬ / f"аудит/проби/шар-текстів-крок-5/прохід-{сц}/ядро/1/{сц}/обміни.jsonl" for сц in ("с3", "с7")}
ПЕРШІ_РУК_1_2 = {"с3": (18, 21), "с7": (14, 17)}  # перший виклик з фото руки 1 і руки 2 (звіт проходу, (1))


def обміни(шлях):
    for рядок in шлях.read_text(encoding="utf-8").splitlines():
        д = json.loads(рядок)
        тексти = [ч["text"] for ч in д["запит"]["messages"][0]["content"] if ч.get("type") == "text"]
        тіло = next((json.loads(т) for т in reversed(тексти) if т.startswith("{")), None)
        if not тіло or "facts" not in тіло or "Ти стилістка" not in json.dumps(тіло.get("task"), ensure_ascii=False):
            continue
        відп = json.loads(д["відповідь"])
        yield д["номер"], тіло, "".join(ч["text"] for ч in відп["content"] if ч["type"] == "text"), тексти


def повтор(шлях):
    for номер, тіло, текст, тексти in обміни(шлях):
        м = Межа(лише_невідоме={"held"}, з_порадами=True, без_адрес_пулу=True)
        м.факти = {н: dict(ф) for н, ф in тіло["facts"].items()}
        дані = розбір._дані({"текст": текст}, "опис", 1, усе_за_схемою=False)
        речення, розбіжності, прийнято = розбір._тексти_картки(дані, м)
        yield dict(обмін=номер, фото=sum(т.startswith("Catalogue photo") for т in тексти),
                   причини=dict(Counter(р["чому"] for р in розбіжності)), прийнято=прийнято,
                   опис=" ".join(р["says"] for р in речення["text"]), порада=[р["says"] for р in речення["advice"]],
                   невідоме=[р.get("текст") for р in речення["unknown"]])


if __name__ == "__main__":
    підсумок = {}
    for сц, шлях in ПРОХОДИ.items():
        рядки = list(повтор(шлях))
        перші = [р for р in рядки if р["обмін"] in ПЕРШІ_РУК_1_2[сц]]
        підсумок[сц] = dict(обмінів=len(рядки), без_відхилень=sum(not р["причини"] for р in рядки),
                            перші_рук_1_2_без_відхилень=sum(not р["причини"] for р in перші),
                            відхилень=dict(sum((Counter(р["причини"]) for р in рядки), Counter())), обміни=рядки)
    print(json.dumps(підсумок, ensure_ascii=False, indent=1))
