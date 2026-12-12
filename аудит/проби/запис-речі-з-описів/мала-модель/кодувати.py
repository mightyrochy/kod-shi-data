"""Одна річ і пакет мають той самий формат. Текст читає модель, тут перевіряються лише адреси."""
import json
import re
import sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parents[3] / "джерела"))
from ядро import запис  # noqa: E402

ШКАЛА = ("home", "street", "neat", "smart", "formal", "evening", "ceremony")
ЩАБЛІ = запис.ПОЛЯ["dressiness"]["значення"]["коди"]
ПРИЗНАЧЕННЯ = dict(zip("daily office evening ceremony training beach home sleep".split(),
                        "everyday office evening ceremony sport resort home sleep".split(), strict=True))
ТЕПЛО = {в: в.replace("-", "–") for в in ("light", "light-medium", "medium", "medium-warm", "warm")}
ЗАХИСТ = dict(exposed="not_protected", sheds="water_repellent", sealed="waterproof")
ПОЛЯ = dict(toes="toe_opening", back="heel_opening", contour="toe_contour",
            sleeve="sleeve_length", neck="neckline", hem="length")
РУКА = dict(straps="straps", sleeveless="sleeveless", cap="shoulder", short="shoulder–above_elbow",
            upper_arm="above_elbow", near_elbow="elbow", forearm="below_elbow", long="wrist", over_hand="hand")


def речення(опис):
    return re.split(r"(?<=[.!?])\s+|\n+", опис)


def рядок(номер, місце, опис):
    дані = " ".join(f"{н}:{т}" for н, т in enumerate(речення(опис)))
    return f"{номер} {місце if isinstance(місце, str) else '?'} {дані}"


def підказка(місце, опис):
    return (ТУТ / "завдання.txt").read_text() + рядок(0, місце, опис)


def межі(пара):
    # Два способи передати ту саму пару JSON. Вільну фразу тут не приймаємо.
    if isinstance(пара, str) and пара.startswith("[") and пара.endswith("]"):
        пара = [в.strip() for в in пара[1:-1].split(",")]
    if isinstance(пара, list) and len(пара) == 2 and all(в in ШКАЛА for в in пара):
        а, б = map(ШКАЛА.index, пара)
        if а <= б:
            return "–".join(dict.fromkeys((ЩАБЛІ[а], ЩАБЛІ[б])))


def значення(тип, в):
    if тип == "sleeve":
        return РУКА.get(в)
    if тип == "neck":
        return {"shape": в}
    if тип == "hem":
        return {"mini": "mid_thigh–above_knee", "midi": "below_knee–mid_calf", "maxi": "ankle–floor"}.get(в, в)
    return в


def прочитати(місце, опис, відповідь, номер=0):
    ід, видимі, нагоди, тепло, захист, мета = відповідь
    if ід != номер or not isinstance(видимі, list) or not isinstance(мета, list):
        raise ValueError(f"Неочікуваний рядок {номер}")
    текст = речення(опис)
    код, де, збої, спір = {}, {}, [], set()
    for факт in видимі:
        частини = re.fullmatch(r"([a-z]+)=([a-z_]+)@([0-9]{1,6})", факт) if isinstance(факт, str) else None
        if not частини or частини[1] not in ПОЛЯ:
            збої.append(факт)
            continue
        тип, в, адреса = частини.groups()
        поле, н = ПОЛЯ[тип], int(адреса)
        в = значення(тип, в)
        if (н >= len(текст) or not текст[н].strip() or в is None or поле in спір
                or запис.поле_факту(поле, в, місце) != (в, None)):
            збої.append(факт)
            continue
        if поле in код and код[поле] != в:
            спір.add(поле)
            код.pop(поле)
            де.pop(поле)
            збої.append(факт)
            continue
        код[поле] = в
        де[поле] = н
    if код.get("toe_opening") == "open":
        код["toe_shape"] = "open"
    elif "toe_contour" in код:
        код["toe_shape"] = код["toe_contour"]
    судження = {"dressiness": межі(нагоди), "warmth": ТЕПЛО.get(тепло), "water_protection": ЗАХИСТ.get(захист)}
    if мета and all(в in ПРИЗНАЧЕННЯ for в in мета):
        судження["purpose"] = [в for ключ, в in ПРИЗНАЧЕННЯ.items() if ключ in мета]
    if any(код.get(п) == "open" for п in ("toe_opening", "heel_opening")):
        судження["water_protection"] = "not_protected"
    for поле, в in судження.items():
        if в is not None and запис.поле_факту(поле, в, місце) == (в, None):
            код[поле] = в
    return {"опис": опис, "місце": місце, "код": код, "речення": де, "збої": збої}


def за_цитатою(опис, відповідь, номер=0):
    ід, уривок, опора = відповідь
    if ід != номер:
        raise ValueError("Інша річ")
    знач = {"opening": "open", "cover": "closed"}.get(опора)
    if not знач or not isinstance(уривок, str) or not уривок.strip() or уривок not in опис:
        return {}
    return {"toe_opening": знач, "цитата": уривок}
