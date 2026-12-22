"""Перетворює відповідь зору про запропоновані речі на звичайні записи ядра."""
import json

from . import запис
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ


def схема(фото):
    """Одна форма для запиту й читача. Коди речі далі звіряє читач запису."""
    рядок = {"type": "string", "minLength": 1}
    код = {"type": "object", "properties": {поле: {} for поле in запис.поля_моделі(None)}, "additionalProperties": {}}
    мірка = {"type": "object", "required": ["label", "value"], "properties": {"label": рядок, "value": рядок}}
    # Порядок полів — порядок відповіді моделі. Вкладене стоїть першим, а річ і запис закінчуються простим полем
    # (рядок чи перелік рядків): тоді кінець речі — одна закривна дужка, а не стос, де модель губить одну (#6593).
    запис_речі = {"type": "object", "required": ["code"], "properties": {
        "code": код, "shop_says": код, "from_shop": {"type": "array", "items": рядок},
        "shop_measurements": {"type": "array", "items": мірка}, "description": рядок}}
    значення = {
        "record": запис_речі, "id": рядок, "name": рядок,
        "photos": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": list(фото)}},
    }
    return {"type": "object", "required": ["items"], "properties": {"items": {
        "type": "array", "items": {"type": "object", "required": ["id", "photos", "record"],
                                  "properties": значення}}}}


def підготувати(фото, питання, повтор=None):
    """Один запит зору для всіх кандидатів, з тією самою карткою запису, що в каталозі. `повтор` — `retry` запиту:
    відкинуті читачем записи першої відповіді з причиною (`запит.запит_фото_речі`, `читач.повтор`)."""
    умова = ("The attached photos show the items she asks about. Return every distinct item she is considering. "
             "Use one record for several views of the same item. Give each distinct candidate its own record, "
             "even when garments are of the same kind or appear in the same picture. Identify photos by their "
             "labels and give each candidate a short name in Ukrainian. Visible shop words can supply garment facts. "
             "In record.shop_measurements, copy only explicitly visible shop garment measurements for this item, "
             "using the exact label and value, with their units and any stated sizes. Omit unreadable measurements "
             "and measurements of the person in the photo. Never infer a garment measurement from its image. "
             "Use these codebook rules inside each item's record.")
    промпт = {"task": умова, "question": питання, "answer_schema": схема(фото), "codebook": запис.підказка(),
              **({"retry": повтор} if повтор else {})}
    return {"промпт": json.dumps(промпт, ensure_ascii=False), "підписи": {ф: f"Photo {ф}" for ф in фото}}


def _мірки_зі_скрина(рядки, місце):
    """Передає дослівні мітки та значення штатному читачеві мірок крамниці."""
    from фід_мірки import мірки_крамниці

    значення = {}
    for р in рядки:
        значення.setdefault(р["label"], set()).add(р["value"])
    параметри = {назва: next(iter(в)) for назва, в in значення.items() if len(в) == 1}
    return мірки_крамниці({"параметри": параметри}, місце)


def прочитати(відповідь, фото):
    """Відповідь зору → `Прочитане` спільним читачем (`читач.читати`): кожна річ — окремий запис за своїм `id`, а
    відкинуте йде на повтор з причиною (`читач.повтор`) разом з усією відповіддю, коли в ній нема JSON-об'єкта."""
    from . import читач

    фото = tuple(dict.fromkeys(фото))
    межа = читач.Межа("purchase_photo", схема(фото), {"items": читач.Елементи("id")})

    def прочитати_річ(ключ, дані):
        іди_фото = tuple(dict.fromkeys(дані["photos"]))
        сирий = дані["record"]
        мітки = запис.з_готового(сирий)
        вид = мітки["код"].get("kind", НЕВІДОМО)
        місце = мітки["місце"]
        if місце in запис.МІСЦЯ and сирий.get("shop_measurements"):
            if мірки := _мірки_зі_скрина(сирий["shop_measurements"], місце):
                мітки["мірки_крамниці"] = мірки
        if вид == НЕВІДОМО and not any(в != НЕВІДОМО for п, в in мітки["код"].items() if п not in запис.ВИВЕДЕНІ):
            raise читач.Хибне(ключ, "Could not establish any of the item's features from the photo")
        річ = {"слот": місце if місце in запис.МІСЦЯ else НЕВІДОМО,
               "назва": дані.get("name"), "мітки_речі": мітки, "кадри": іди_фото}
        if isinstance(місце, dict) and місце.get(НЕ_ПЕВНИЙ):
            річ["потрібне_місце"] = місце[НЕ_ПЕВНИЙ]
        return річ

    return читач.читати(відповідь, межа, прочитати_річ)


def речі(прочитане, фото):
    """Прочитане → речі, прив'язані до її реальних фото, кадри без речі й збої читача."""
    фото = tuple(dict.fromkeys(фото))
    порядок = {ф: номер for номер, ф in enumerate(фото)}
    знайдені = sorted(прочитане.прийняті.values(), key=lambda р: min(порядок[ф] for ф in р["кадри"]))
    використано = set()
    for номер, р in enumerate(знайдені, 1):
        використано.update(р["кадри"])
        р.update(ід=f'{р["кадри"][0]}·{номер}', фото=р["кадри"][0], покупка_з_фото=True,
                 чия="хочу купити", закріплена=False)
    непрочитані = [ф for ф in фото if ф not in використано]
    return {"речі": знайдені, "непрочитані": непрочитані,
            "збої": [з.чому for з in прочитане.відкинуті], "журнал": list(прочитане.журнал)}
