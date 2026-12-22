"""Переносить судження моделі на шкали запису. Не тлумачить текст."""
import hashlib
import json
import re

from ядро import запис
from ядро.поняття import НЕВІДОМО
from стопа import речення


ЩАБЛІ = ("home", "everyday", "neat", "smart", "formal", "very_smart", "ceremonial")
ТЕПЛО = {"l": "light", "m": "medium", "w": "warm", "a": "light–medium", "b": "medium–warm"}
ВОДА = {"n": "not_protected", "r": "water_repellent", "p": "waterproof"}
НАМІР = {"d": "everyday", "o": "office", "e": "evening", "c": "ceremony",
         "s": "sport", "r": "resort", "h": "home", "z": "sleep"}
ВХІД = ("material", "fiber", "shop_season", "water_resistance", "toe_opening", "heel_opening", "lining", "insulation")
ФОРМА = re.compile(r"([0-6]{2}|xx)([lmwabx])([nrpx])([doecsrhz]+|x)\.(\d+)")


def дати_моделі(р):
    """До повного опису додаються тільки окремо засвідчені дані, без старої оцінки."""
    код = р["код"]
    дані = {п: код[п] for п in ВХІД if (п in р["крамниця"] or п in ("toe_opening", "heel_opening"))
            and код.get(п) not in (НЕВІДОМО, None, [], "none")}
    факти = json.dumps(дані, separators=(",", ":"), ensure_ascii=False)
    if р["місце"] == "комплект" and isinstance(код.get("parts"), list):
        частини = json.dumps([ч.get("kind") for ч in код["parts"]], separators=(",", ":"), ensure_ascii=False)
        факти = f"ЧАСТИНИ={частини} {факти}"
    опис = " ".join(f"{н}:{т}" for н, т in enumerate(речення(р["опис"])))
    return f'{р["місце"]} {факти} {опис}'.replace("\n", " ")


def відбиток(р):
    return hashlib.sha256(дати_моделі(р).encode()).hexdigest()


def розібрати(слово, текст):
    збіг = ФОРМА.fullmatch(слово)
    if not збіг:
        raise ValueError(f"Форма оцінки {слово}")
    межі, тепло, вода, намір, номер = збіг.groups()
    н = int(номер)
    if н >= len(текст) or not текст[н] or межі[0] > межі[1]:
        raise ValueError(f"Номер речення або межі оцінки {слово}")
    ошатність = НЕВІДОМО
    if межі != "xx":
        ошатність = "–".join(dict.fromkeys(ЩАБЛІ[int(щ)] for щ in межі))
    return {
        "dressiness": ошатність,
        "dressiness_basis": текст[н],
        "warmth": ТЕПЛО.get(тепло, НЕВІДОМО),
        "water_protection": ВОДА.get(вода, НЕВІДОМО),
        "purpose": [НАМІР[п] for п in dict.fromkeys(намір)] if намір != "x" else НЕВІДОМО,
    }


def вкласти(р, оцінки):
    if відбиток(р) != оцінки["вхід"]:
        raise ValueError(f'Змінився вхід оцінки {р["картка"]}')
    текст = речення(р["опис"])
    факти = розібрати(оцінки["річ"], текст)
    відкрито = [п for п in ("toe_opening", "heel_opening") if р["код"].get(п) == "open"]
    if відкрито:
        # Навіть коли верх оброблено, крізь отвір вода потрапляє на стопу.
        р["свідчення"]["water_protection"] = {"з": відкрито, "оцінка": факти["water_protection"]}
        факти["water_protection"] = "not_protected"
    for п, значення in факти.items():
        if значення != НЕВІДОМО and запис.діє(п, р["місце"]):
            результат, збій = запис.поле_факту(п, значення, р["місце"])
            if результат != значення or збій:
                raise ValueError((п, значення, збій))
    р["код"].update(факти)
    р["оцінено"] = "опис_і_параметри"
    р["модель_оцінки"] = оцінки.get("модель", "Codex")
    р.setdefault("свідчення", {})["dressiness"] = {"речення": int(оцінки["річ"].split(".")[1])}
    частини = р["код"].get("parts")
    if isinstance(частини, list):
        for ч, (вид, слово) in zip(частини, оцінки["частини"], strict=True):
            if ч.get("kind") != вид:
                raise ValueError(f"Змінився склад комплекту {вид}")
            if слово:
                ч.update(розібрати(слово, текст))
