"""Форма відповіді розмови: та сама JSON Schema для читача, запиту й декодера."""
import json
import math
from pathlib import Path

from внутрішня_мова import ПОТРЕБИ
from формальність import ДРАБИНА


with Path(__file__).with_name("дані").joinpath("ситуація_v1.json").open(encoding="utf-8") as _файл:
    ДАНІ = json.load(_файл)


class НеЗаСхемою(Exception):
    def __init__(self, вид, поле, що):
        super().__init__(що)
        self.вид, self.поле, self.що = вид, поле, що


def _обʼєкт(поля, *обовʼязкові):
    return {"type": "object", "properties": поля, "required": list(обовʼязкові), "additionalProperties": False}


def _рядок(**межі):
    return {"type": "string", "minLength": 1, **межі}


def _список(елемент, мінімум=0):
    return {"type": "array", "items": елемент, "minItems": мінімум}


def _перелік(значення):
    return {"type": "string", "enum": list(значення)}


_ЦИТАТА = _рядок(description="Her exact words from one of her messages")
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
        поля = {"kind": {"const": вид}, "value": _перелік(опис["значення"]), "quote": _ЦИТАТА}
        if вид == "feature":
            варіанти.append(_обʼєкт({**поля, "value": {"const": "heels"},
                                     "max_cm": {"type": "number", "exclusiveMinimum": 0, "maximum": 30}},
                                    "kind", "value", "quote"))
            поля["value"] = _перелік(з for з in опис["значення"] if з != "heels")
        варіанти.append(_обʼєкт(поля, "kind", "value", "quote"))
    return _список({"oneOf": варіанти})


_ФАКТИ = {
    ключ: {**_обʼєкт({"value": _значення_факту(опис), "quote": _ЦИТАТА, "derived": _БУЛЕВЕ}, "value", "quote"),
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
                               "part_of_day": _перелік(ДАНІ["етап"]["part_of_day"]), "quote": _ЦИТАТА}, "quote"), 1),
    "refusals": _відмови(),
    "wishes": _список(_обʼєкт({"value": _перелік(_РІЧ["item_type"]), "quote": _ЦИТАТА}, "value", "quote")),
    "named_items": _список(_обʼєкт({"type": _перелік(_РІЧ["item_type"]), "name": _ЦИТАТА, "shop": _ЦИТАТА,
                                    "colour": _перелік(_РІЧ["color_name"]), "fabric": _перелік(_РІЧ["fabric"]),
                                    "hers": _перелік(_РІЧ["hers"]), "quote": _ЦИТАТА}, "quote")),
    "story": _список(_обʼєкт({"text": _рядок(maxLength=400, description="One short English sentence"),
                               "about": _перелік((*ПОЛЯ_ОПИСУ, "other")), "quote": _ЦИТАТА}, "text", "about", "quote")),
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
            "quote": _рядок(description="Her exact request for this action from her latest message"),
            "tool": {"oneOf": варіанти},
        }, "intent", "quote", "tool"))
    поля["app_action"] = {"oneOf": наміри}
    return _обʼєкт(поля, "reply", "facts", "app_action")


_ТИПИ = {"object": dict, "array": list, "string": str, "boolean": bool,
          "integer": int, "number": (int, float), "null": type(None)}


def _адреса(поле, ключ):
    if ключ == "value" and поле[:6] == "facts.":
        return поле
    return f"{поле}.{ключ}" if поле else ключ


def _варіант(значення, варіанти, поле):
    """Варіанти відрізняються кодом першого поля. Помилка має назвати поле обраного варіанта."""
    if not isinstance(значення, dict):
        raise НеЗаСхемою("схема", поле, "expected an object")
    ключ = next(iter(варіанти[0]["properties"]))
    if ключ not in значення:
        raise НеЗаСхемою("схема", _адреса(поле, ключ), "required field is missing")
    кандидати = [в for в in варіанти if в["properties"][ключ]["const"] == значення.get(ключ)]
    if not кандидати:
        raise НеЗаСхемою("схема", _адреса(поле, ключ), f"{значення.get(ключ)!r} is not in the list")
    обраний = next((в for в in кандидати if "const" in в["properties"].get("value", {})
                   and в["properties"]["value"]["const"] == значення.get("value")), кандидати[-1])
    перевірити(значення, обраний, поле)


def перевірити(значення, опис, поле=""):
    """Перевіряє форму за договором, повертаючи через НеЗаСхемою адресу й причину першої вади."""
    if "oneOf" in опис:
        _варіант(значення, опис["oneOf"], поле)
        return
    тип = опис.get("type")
    if isinstance(тип, list):
        допустимі = тип
        тип = next((т for т in допустимі if isinstance(значення, _ТИПИ[т])), None)
        if тип is None:
            raise НеЗаСхемою("схема", поле or "response", "expected " + " or ".join(допустимі))
    if тип and (not isinstance(значення, _ТИПИ[тип]) or (тип in ("number", "integer") and isinstance(значення, bool))):
        raise НеЗаСхемою("схема", поле or "response", f"expected {тип}")
    if ("const" in опис and значення != опис["const"]) or ("enum" in опис and значення not in опис["enum"]):
        raise НеЗаСхемою("схема", поле, f"value {значення!r} is not in the list")
    if тип == "object":
        поля = опис["properties"]
        for ключ, в in значення.items():
            адреса = _адреса(поле, ключ)
            if ключ not in поля:
                raise НеЗаСхемою("схема", адреса, "unknown key")
            перевірити(в, поля[ключ], адреса)
        for ключ in опис.get("required", ()):
            if ключ not in значення:
                raise НеЗаСхемою("схема", _адреса(поле, ключ), "required field is missing")
    elif тип == "array":
        if len(значення) < опис.get("minItems", 0):
            raise НеЗаСхемою("схема", поле, "expected a non-empty list")
        for номер, в in enumerate(значення):
            перевірити(в, опис["items"], f"{поле}[{номер}]")
    elif тип == "string":
        if "minLength" in опис and (len(значення) < опис["minLength"] or значення.isspace()):
            raise НеЗаСхемою("схема", поле, "expected a non-empty string")
        if "maxLength" in опис and len(значення) > опис["maxLength"]:
            raise НеЗаСхемою("схема", поле, f"expected at most {опис['maxLength']} characters")
    elif тип in ("number", "integer") and (isinstance(значення, float) and not math.isfinite(значення)
                                            or "minimum" in опис and значення < опис["minimum"]
                                            or "maximum" in опис and значення > опис["maximum"]
                                            or "exclusiveMinimum" in опис and значення <= опис["exclusiveMinimum"]):
        raise НеЗаСхемою("схема", поле, "number outside the allowed range")
