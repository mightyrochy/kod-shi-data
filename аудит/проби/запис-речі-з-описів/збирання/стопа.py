"""Коди зіставлених описів взуття. Речення слугує адресою доказу, зміст читає модель."""
import hashlib
import json
import re
from pathlib import Path

from ядро import запис
from ядро.поняття import НЕВІДОМО

ЗАДНИК = json.loads(Path(__file__).with_name("задник.json").read_text())
ПОЛЯ = ("toe_opening", "heel_opening", "toe_contour")
ВІДПОВІДІ = json.loads(Path(__file__).with_name("взуття.json").read_text())


def речення(опис):
    return re.split(r"(?<=[.!?])\s+|\n+", опис)


def доповнити(ід, р):
    if р["місце"] != "взуття":
        return
    відбиток, *рядок = ВІДПОВІДІ[ід]
    if hashlib.sha256(р["опис"].encode()).hexdigest() != відбиток:
        raise ValueError(f"Змінився опис {ід}")
    текст = речення(р["опис"])
    код = р["код"]
    for поле, відповідь in zip(ПОЛЯ, рядок, strict=True):
        if відповідь is None:
            код[поле] = НЕВІДОМО
            continue
        значення, н = відповідь
        if (н < 0 or not текст[н]
                or запис.поле_факту(поле, значення, р["місце"]) != (значення, None)):
            raise ValueError((ід, поле, відповідь))
        код[поле] = значення
        р.setdefault("свідчення", {})[поле] = {"речення": н}

    if ід in ЗАДНИК:
        задник, н = ЗАДНИК[ід]
        if н != рядок[1][1] or (задник == "closed") != (код["heel_opening"] == "closed"):
            raise ValueError(f"Різні свідчення про задник {ід}")
        р["свідчення"]["heel_back"] = {"речення": н, "було": код.get("heel_back")}
        код["heel_back"] = задник
        if "heel_back" in р["крамниця"]:
            р["крамниця"].remove("heel_back")

    # Сумісність із запитами за toe_shape=open. П’яточний ремінець і
    # відсутність будь-якого задника лишаються різними значеннями heel_back.
    було = код.get("toe_shape", НЕВІДОМО)
    нове = було
    if код["toe_opening"] == "open":
        нове = "open"
    elif (було == "open" and код["toe_opening"] == "closed") or було == НЕВІДОМО:
        нове = код["toe_contour"]
    if нове != було:
        свідок = {"було": було, "з_крамниці": "toe_shape" in р["крамниця"]}
        р["свідчення"]["toe_shape"] = свідок
        if свідок["з_крамниці"]:
            р["крамниця"].remove("toe_shape")
        код["toe_shape"] = нове
