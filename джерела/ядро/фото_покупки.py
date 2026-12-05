"""Перетворює відповідь зору про запропоновані речі на звичайні записи ядра."""
import json

from . import запис, читач
from .поняття import НЕВІДОМО


def схема(фото):
    """Одна форма для запиту й читача. Коди речі далі звіряє читач запису."""
    рядок = {"type": "string", "minLength": 1}
    код = {"type": "object", "additionalProperties": {}}
    значення = {
        "id": рядок, "name": рядок,
        "photos": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": list(фото)}},
        "slot": {"type": "string", "enum": list(запис.МІСЦЯ)},
        "record": {"type": "object", "required": ["code"], "properties": {
            "code": код, "from_shop": {"type": "array", "items": рядок}, "shop_says": код, "description": рядок}},
    }
    return {"type": "object", "required": ["items"], "properties": {"items": {
        "type": "array", "items": {"type": "object", "required": ["id", "photos", "slot", "record"],
                                  "properties": значення}}}}


def прийняти(відповідь, фото):
    """Зберігає кожну прочитану річ із прив'язкою до її реальних фото."""
    фото = tuple(dict.fromkeys(фото))
    межа = читач.Межа("purchase_photo", схема(фото), {"items": читач.Елементи("id")})

    def прочитати(ключ, дані):
        іди_фото = tuple(dict.fromkeys(дані["photos"]))
        місце = дані["slot"]
        текст = json.dumps(дані["record"], ensure_ascii=False)
        мітки = запис.записати(місце, "", іди_фото, lambda *_: текст)
        вид = мітки["код"].get("kind", НЕВІДОМО)
        місце_виду = запис.місце(мітки["код"])
        if місце_виду in запис.МІСЦЯ and місце_виду != місце:
            raise читач.Хибне(ключ, "The garment kind belongs to a different slot")
        if вид == НЕВІДОМО and not any(в != НЕВІДОМО for п, в in мітки["код"].items() if п not in запис.ВИВЕДЕНІ):
            raise читач.Хибне(ключ, "Could not establish any of the item's features from the photo")
        return {"слот": місце, "назва": дані.get("name", вид), "мітки_речі": мітки, "кадри": іди_фото}

    прочитане = читач.читати(відповідь, межа, прочитати)
    порядок = {ф: номер for номер, ф in enumerate(фото)}
    речі = sorted(прочитане.прийняті.values(), key=lambda р: min(порядок[ф] for ф in р["кадри"]))
    використано = set()
    for номер, р in enumerate(речі, 1):
        використано.update(р["кадри"])
        р.update(ід=f'{р["кадри"][0]}·{номер}', фото=р["кадри"][0], чия="хочу купити")
    непрочитані = [ф for ф in фото if ф not in використано]
    return {"речі": речі, "непрочитані": непрочитані,
            "збої": [з.чому for з in прочитане.відкинуті], "журнал": list(прочитане.журнал)}
