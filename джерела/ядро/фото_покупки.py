"""Речі, які вона думає купити, на її фото чи скринах: зір описує кожну словами, а картку за описом заповнює спільний шлях
(`картка_речі.py`), той самий, що в каталозі й гардеробі."""
import json

from . import запис, картка_речі
from .поняття import НЕВІДОМО


def схема(фото):
    """Одна форма для запиту й читача. Вкладене стоїть першим, а річ закінчується простим полем: тоді кінець речі — одна
    закривна дужка, а не стос, де модель губить одну (#6593)."""
    рядок = {"type": "string", "minLength": 1}
    мірка = {"type": "object", "required": ["label", "value"], "properties": {"label": рядок, "value": рядок}}
    значення = {
        "photos": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": list(фото)}},
        "shop_measurements": {"type": "array", "items": мірка},
        "id": рядок, "name": рядок, "description": рядок,
    }
    return {"type": "object", "required": ["items"], "properties": {"items": {
        "type": "array", "items": {"type": "object", "required": ["id", "photos", "description"],
                                  "properties": значення}}}}


def підготувати(фото, питання, повтор=None):
    """Один запит зору для всіх речей, про які вона питає. `повтор` — `retry` запиту: відкинуті читачем речі першої
    відповіді з причиною (`запит.запит_фото_речі`, `читач.повтор`)."""
    умова = ("The attached photos show the items she asks about. Return every distinct item she is considering, one entry "
             "per item: several views of the same item are one entry, distinct candidates are separate entries even when "
             "they are of the same kind or in the same picture. Identify photos by their labels and give each item a "
             "short name in Ukrainian. In description, look closely and describe the item in detail in English, in plain "
             "prose: only this item and only what you see, and what the shop's words on the picture say about its "
             "fabric, lining and season. In shop_measurements, copy only explicitly visible shop garment measurements "
             "for this item, using the exact label and value, with their units and any stated sizes. Omit unreadable "
             "measurements and measurements of the person in the photo.")
    промпт = {"task": умова, "question": питання, "answer_schema": схема(фото), **({"retry": повтор} if повтор else {})}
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
    """Відповідь зору → `Прочитане` спільним читачем (`читач.читати`): кожна описана річ — окремий запис за своїм `id`,
    відкинуте йде на повтор з причиною (`читач.повтор`)."""
    from . import читач

    фото = tuple(dict.fromkeys(фото))
    межа = читач.Межа("purchase_photo", схема(фото), {"items": читач.Елементи("id")})
    return читач.читати(відповідь, межа, lambda _, дані: {**дані, "photos": tuple(dict.fromkeys(дані["photos"]))})


def готова(описана, картки):
    """Описана річ і її картка → річ розмови з записом."""
    мітки = картка_речі.розгорнути(картка_речі.запис(описана["description"], картки))
    місце = мітки["місце"]
    if описана.get("shop_measurements") and (мірки := _мірки_зі_скрина(описана["shop_measurements"], місце)):
        мітки["мірки_крамниці"] = мірки
    return {"слот": місце if місце in запис.МІСЦЯ else НЕВІДОМО, "назва": описана.get("name"), "мітки_речі": мітки,
            "кадри": описана["photos"]}


def речі(готові, фото):
    """Готові речі → речі, прив'язані до її реальних фото, і кадри без речі."""
    фото = tuple(dict.fromkeys(фото))
    порядок = {ф: номер for номер, ф in enumerate(фото)}
    знайдені = sorted(готові, key=lambda р: min(порядок[ф] for ф in р["кадри"]))
    використано = set()
    for номер, р in enumerate(знайдені, 1):
        використано.update(р["кадри"])
        р.update(ід=f'{р["кадри"][0]}·{номер}', фото=р["кадри"][0], покупка_з_фото=True,
                 чия="хочу купити", закріплена=False)
    return {"речі": знайдені, "непрочитані": [ф for ф in фото if ф not in використано]}
