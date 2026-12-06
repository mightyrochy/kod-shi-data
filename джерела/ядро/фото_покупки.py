"""Перетворює відповідь зору про запропоновані речі на звичайні записи ядра."""
import json

from . import запис
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ


def схема(фото):
    """Одна форма для запиту й читача. Коди речі далі звіряє читач запису."""
    рядок = {"type": "string", "minLength": 1}
    код = {"type": "object", "properties": {поле: {} for поле in запис.поля_моделі(None)}, "additionalProperties": {}}
    значення = {
        "id": рядок, "name": рядок,
        "photos": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": list(фото)}},
        "record": {"type": "object", "required": ["code"], "properties": {
            "code": код, "from_shop": {"type": "array", "items": рядок}, "shop_says": код, "description": рядок}},
    }
    return {"type": "object", "required": ["items"], "properties": {"items": {
        "type": "array", "items": {"type": "object", "required": ["id", "photos", "record"],
                                  "properties": значення}}}}


def підготувати(фото, питання):
    """Один запит зору для всіх кандидатів, з тією самою карткою запису, що в каталозі."""
    умова = ("The attached photos show the items she asks about. Return every distinct item she is considering. "
             "Use one record for several views of the same item. Give each distinct candidate its own record, "
             "even when garments are of the same kind or appear in the same picture. Identify photos by their "
             "labels and give each candidate a short name in Ukrainian. Visible shop words can supply garment facts. "
             "Use these codebook rules inside each item's record.")
    промпт = {"task": умова, "question": питання, "answer_schema": схема(фото), "codebook": запис.підказка(None)}
    return {"промпт": json.dumps(промпт, ensure_ascii=False), "підписи": {ф: f"Photo {ф}" for ф in фото}}


def прийняти(відповідь, фото):
    """Зберігає кожну прочитану річ із прив'язкою до її реальних фото."""
    from . import читач

    фото = tuple(dict.fromkeys(фото))
    межа = читач.Межа("purchase_photo", схема(фото), {"items": читач.Елементи("id")})

    def прочитати(ключ, дані):
        іди_фото = tuple(dict.fromkeys(дані["photos"]))
        текст = json.dumps(дані["record"], ensure_ascii=False)
        # Відповідь зору вже прочитала всі кадри. Спільний запис тут приймає збережений текст кандидата.
        мітки = запис.записати(None, "", іди_фото, lambda *_: текст)
        вид = мітки["код"].get("kind", НЕВІДОМО)
        місце = мітки["місце"]
        if вид == НЕВІДОМО and not any(в != НЕВІДОМО for п, в in мітки["код"].items() if п not in запис.ВИВЕДЕНІ):
            raise читач.Хибне(ключ, "Could not establish any of the item's features from the photo")
        річ = {"слот": місце if місце in запис.МІСЦЯ else НЕВІДОМО,
               "назва": дані.get("name"), "мітки_речі": мітки, "кадри": іди_фото}
        if isinstance(місце, dict) and місце.get(НЕ_ПЕВНИЙ):
            річ["потрібне_місце"] = місце[НЕ_ПЕВНИЙ]
        return річ

    прочитане = читач.читати(відповідь, межа, прочитати)
    порядок = {ф: номер for номер, ф in enumerate(фото)}
    речі = sorted(прочитане.прийняті.values(), key=lambda р: min(порядок[ф] for ф in р["кадри"]))
    використано = set()
    for номер, р in enumerate(речі, 1):
        використано.update(р["кадри"])
        р.update(ід=f'{р["кадри"][0]}·{номер}', фото=р["кадри"][0], покупка_з_фото=True,
                 чия="хочу купити", закріплена=False)
    непрочитані = [ф for ф in фото if ф not in використано]
    return {"речі": речі, "непрочитані": непрочитані,
            "збої": [з.чому for з in прочитане.відкинуті], "журнал": list(прочитане.журнал)}
