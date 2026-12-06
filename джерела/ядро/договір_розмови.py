"""Договір розмови: та сама JSON Schema для запиту, декодера й читача (`читач`), і її слова з номерами.

Її слова модель не передруковує, а називає номерами слів, які нумерує код (`слова_її`, `нумеровані`; корінь
`Е2-межі`, «Чинне зараз»): уривок складає код із цих номерів (`уривок`) — він її слова за побудовою, а номер поза її
реплікою — хибне значення лише свого запису. Слова код не тлумачить і не зводить: ділить репліку пропусками й лічить.
"""
from dataclasses import dataclass
import json
from pathlib import Path

from внутрішня_мова import ПОТРЕБИ
from формальність import ДРАБИНА
from .читач import ЦІЛЕ, ПОЛЯ, Межа, Хибне


with Path(__file__).with_name("дані").joinpath("ситуація_v1.json").open(encoding="utf-8") as _файл:
    ДАНІ = json.load(_файл)


def _обʼєкт(поля, *обовʼязкові):
    return {"type": "object", "properties": поля, "required": list(обовʼязкові), "additionalProperties": False}


def _рядок(**межі):
    return {"type": "string", "minLength": 1, **межі}


def _список(елемент, мінімум=0):
    return {"type": "array", "items": елемент, "minItems": мінімум}


def _перелік(значення):
    return {"type": "string", "enum": list(значення)}


_СЛОВА = {"type": "array", "items": {"type": "integer", "minimum": 1}, "minItems": 1,
          "description": "Numbers of her words this comes from (her numbered words in conversation)"}
_БУЛЕВЕ = {"type": "boolean"}
# `about` речення → поле її Ситуації, яке воно описує.
ПОЛЯ_ОПИСУ = {**{к: о["поле"] for к, о in ДАНІ["факти"].items()},
              "refusals": "відмови", "stages": "етапи", "wishes": "бажання", "named_items": "названі_речі"}


def _значення_факту(опис):
    вид = опис["вид"]
    if вид == "перелік":
        return _перелік(опис["значення"])
    if вид == "список":
        return _список(_перелік(опис["значення"]), 1)
    if вид == "число":
        return {"type": "number", "minimum": 0}
    return _перелік(щ["код"] for щ in ДРАБИНА)


def _відмови():
    варіанти = []
    for вид, опис in ДАНІ["відмови"].items():
        поля = {"kind": {"const": вид}, "value": _перелік(опис["значення"]), "words": _СЛОВА}
        if вид == "feature":
            варіанти.append(_обʼєкт({**поля, "value": {"const": "heels"},
                                     "max_cm": {"type": "number", "exclusiveMinimum": 0, "maximum": 30}},
                                    "kind", "value", "words"))
            поля["value"] = _перелік(з for з in опис["значення"] if з != "heels")
        варіанти.append(_обʼєкт(поля, "kind", "value", "words"))
    return _список({"oneOf": варіанти})


_ФАКТИ = {
    ключ: {**_обʼєкт({"value": _значення_факту(опис), "words": _СЛОВА, "derived": _БУЛЕВЕ}, "value", "words"),
           "type": ["object", "null"]}
    for ключ, опис in ДАНІ["факти"].items()
}
_РІЧ = ДАНІ["річ"]
_ПОЛЯ = {
    "reply": _рядок(maxLength=1200, description="Your Ukrainian message to her"),
    "need": _перелік(ПОТРЕБИ),
    "question": {"type": "string"},
    "facts": _обʼєкт(_ФАКТИ, *_ФАКТИ),
    "stages": _список(_обʼєкт({"place": _перелік(ДАНІ["етап"]["place"]), "outdoors": _БУЛЕВЕ,
                               "part_of_day": _перелік(ДАНІ["етап"]["part_of_day"]), "words": _СЛОВА}, "words"), 1),
    "refusals": _відмови(),
    "wishes": _список(_обʼєкт({"value": _перелік(_РІЧ["item_type"]), "words": _СЛОВА}, "value", "words")),
    "named_items": _список(_обʼєкт({"type": _перелік(_РІЧ["item_type"]), "name_words": _СЛОВА, "shop_words": _СЛОВА,
                                    "colour": _перелік(_РІЧ["color_name"]), "fabric": _перелік(_РІЧ["fabric"]),
                                    "hers": _перелік(_РІЧ["hers"]), "words": _СЛОВА}, "words")),
    "story": _список(_обʼєкт({"text": _рядок(maxLength=400, description="One short English sentence"),
                               "about": _перелік((*ПОЛЯ_ОПИСУ, "other")), "words": _СЛОВА}, "text", "about", "words")),
}


def схема(інструменти=None):
    """Договір цього ходу. Форми аргументів інструментів приходять даними з мосту."""
    поля = dict(_ПОЛЯ)
    виклик = (інструменти or {}).get("схема") or {}
    варіанти = []
    for варіант in виклик.get("oneOf", ()):
        опис = варіант["properties"]
        аргументи = опис["args"]
        обовʼязкові = ["name", "args"] if аргументи.get("required") else ["name"]
        варіанти.append(_обʼєкт(опис, *обовʼязкові))
    наміри = [_обʼєкт({"intent": {"const": "not_requested"}}, "intent")]
    if варіанти:
        наміри.append(_обʼєкт({
            "intent": {"const": "requested"},
            "words": {**_СЛОВА, "description": "Numbers of her words asking for this action, from her latest message"},
            "tool": {"oneOf": варіанти},
        }, "intent", "words", "tool"))
    поля["app_action"] = {"oneOf": наміри}
    return _обʼєкт(поля, "reply", "facts", "app_action")


# Записи відповіді розмови для читача: кожен факт — свій запис, решта полів — цілим (перелік етапів, меж, опису дня —
# увесь чинний перелік цього ходу).
ЗАПИСИ = {"reply": ЦІЛЕ, "need": ЦІЛЕ, "question": ЦІЛЕ, "facts": ПОЛЯ, "stages": ЦІЛЕ, "refusals": ЦІЛЕ,
          "wishes": ЦІЛЕ, "named_items": ЦІЛЕ, "story": ЦІЛЕ, "app_action": ЦІЛЕ}


def межа(інструменти=None):
    """Межа розмови для читача: договір цього ходу і його записи. `need` і `question` кажуть, що робить застосунок
    після тексту їй, — самі по собі ходу не дають."""
    return Межа("розмова", схема(інструменти), ЗАПИСИ, frozenset(("need", "question")))


# ── ЇЇ СЛОВА З НОМЕРАМИ ────────────────────────────────────────────────────────────────────────────────────────────

_КРАЙ = frozenset(",.;:!?…«»\"“”„()[]{}—–")


@dataclass(frozen=True)
class Слова:
    """Її слова, пронумеровані кодом через усі її репліки: `межі[н - 1]` — (номер репліки в розмові, початок,
    кінець) слова `н`; `тексти` — текст кожної її репліки за номером; `остання` — номер її останньої репліки."""
    тексти: dict
    межі: tuple
    остання: int = None


def слова_її(репліки):
    """Її репліки → `Слова`. Слово — суцільний ряд знаків без пропуску; код слів не тлумачить (п.12)."""
    тексти, межі, остання = {}, [], None
    for номер, р in enumerate(репліки or ()):
        if not (isinstance(р, dict) and р.get("хто") == "вона" and isinstance(р.get("текст"), str)):
            continue
        текст = р["текст"]
        тексти[номер], остання = текст, номер
        початок = None
        for і, знак in enumerate(текст + " "):
            if знак.isspace():
                if початок is not None:
                    межі.append((номер, початок, і))
                    початок = None
            elif початок is None:
                початок = і
    return Слова(тексти, tuple(межі), остання)


def нумеровані(слова, номер_репліки):
    """Слова однієї її репліки з номерами для запиту: «1=мінус 2=десять …»; не її репліка — None."""
    if номер_репліки not in слова.тексти:
        return None
    текст = слова.тексти[номер_репліки]
    return " ".join(f"{н}={текст[п:к]}" for н, (р, п, к) in enumerate(слова.межі, 1) if р == номер_репліки)


def _обрізати(шматок):
    початок, кінець = 0, len(шматок)
    while початок < кінець and шматок[початок] in _КРАЙ:
        початок += 1
    while кінець > початок and шматок[кінець - 1] in _КРАЙ:
        кінець -= 1
    return шматок[початок:кінець]


def уривок(номери, слова, поле, лише_остання=False):
    """Номери її слів → (уривок її словами, чи всі слова з її останньої репліки). Номер поза її репліками (чи поза
    останньою, коли `лише_остання`) — `Хибне` лише цього запису. Суцільний ряд слів однієї репліки — її текст від
    першого слова до останнього; розрив — « … »."""
    if not isinstance(номери, list) or not номери:
        raise Хибне(поле, "expected numbers of her words")
    ряд = sorted(set(номери))
    for н in ряд:
        if not (isinstance(н, int) and 1 <= н <= len(слова.межі)):
            raise Хибне(поле, f"word {н} is not one of her words; her words are 1 to {len(слова.межі)}")
        if лише_остання and слова.межі[н - 1][0] != слова.остання:
            перше = next(і for і, м in enumerate(слова.межі, 1) if м[0] == слова.остання)
            raise Хибне(поле, f"word {н} is not from her latest message; its words are {перше} to {len(слова.межі)}")
    шматки, почато = [], ряд[0]
    for попередній, н in zip(ряд, ряд[1:] + [None]):
        if н is not None and н == попередній + 1 and слова.межі[н - 1][0] == слова.межі[попередній - 1][0]:
            continue
        репліка, початок, _ = слова.межі[почато - 1]
        шматки.append(_обрізати(слова.тексти[репліка][початок:слова.межі[попередній - 1][2]]))
        почато = н
    текст = " … ".join(ш for ш in шматки if ш)
    if not текст:
        raise Хибне(поле, "these words are only punctuation")
    return текст, all(слова.межі[н - 1][0] == слова.остання for н in ряд)
