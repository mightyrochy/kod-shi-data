"""Запис речі — один модуль (корінь `Річ-запис-речі`, наряд `Запис-речі-код-виконання`): фото й слова крамниці → код
і вільний опис.

Визначення — `дані/мітки_речі.json`. Запис зберігає відомі коди й вільні значення моделі. Читачі використовують
значення, які знають за визначенням. Вільний опис англійською читають стилістка в рядку кандидата (`запит._рядок`)
й суддя (наряд `Каталог-прохід-Haiku`, слово власника 03.12 08:12).

Каталог і гардероб читають вільний опис та окрему відповідь про факти через з_опису.
Оцінки для добору дає модель. Місце, прізвисько, розтяжність і спосіб носіння виводить код.
Окремий сценарій «Хочу купити» зберігає запит до зору зі скриншотами.
Значення в коді: код переліку, число, рядок «від–до» шкали, `{"не_певний": [кандидати]}`, «невідомо» (`НЕВІДОМО`),
складене — об'єкт частин (кілька — перелік об'єктів), колір — перелік `{"shade", "share"}`.
Модель пише `unknown` і `{"uncertain": [...]}`; читач зводить їх до станів ядра.
"""
import json
from functools import lru_cache
from math import isclose
from pathlib import Path

from . import читач
from .item_record import BODY_REFERENCES, GARMENT_SLOTS, internal_slot, photo_kind_if_missing
from .драбина import ДРАБИНА
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, НЕ_СТОСУЄТЬСЯ, Факт

with Path(__file__).with_name("дані").joinpath("мітки_речі.json").open(encoding="utf-8") as _файл:
    ВИЗНАЧЕННЯ = json.load(_файл)


def _означення_ошатності(ознаки):
    """Спільні норми щаблів нагоди й ознаки тканини, крою та оздоби без речей-прикладів (паспорт, пп.17 і 28)."""
    означення = {}
    for щ in ДРАБИНА:
        норми = "; ".join(f"{н.гілка} — {н.опис}" if н.гілка else н.опис for н in щ.норми)
        означення[щ.код] = f"Occasion standard: {норми}. Item cues: {ознаки[щ.код]}"
    return означення


_ОШАТНІСТЬ = ВИЗНАЧЕННЯ["поля"]["dressiness"]["значення"]
_ОШАТНІСТЬ["межі"] = _означення_ошатності(_ОШАТНІСТЬ["межі"])

_ПОЛЯ_ФАЙЛУ = ВИЗНАЧЕННЯ["поля"]
ПОЛЯ = {п: _ПОЛЯ_ФАЙЛУ[п] for п in dict.fromkeys((*ВИЗНАЧЕННЯ["поля_спочатку"], *_ПОЛЯ_ФАЙЛУ))}
МІСЦЯ = tuple(ВИЗНАЧЕННЯ["місця"])
ШКАЛИ = ВИЗНАЧЕННЯ["шкали"]
ВИВЕДЕНІ = tuple(п for п, о in ПОЛЯ.items() if о["джерела"] == ["код"])
_ПОРЯДОК = {п: і for і, п in enumerate(_ПОЛЯ_ФАЙЛУ)}
_СТАНИ = (НЕВІДОМО, "unknown", "uncertain")
_НЕМА = ("none",)
_ДЖЕРЕЛА = ("фото", "крамниця")
ВОВНА = ("wool", "cashmere", "alpaca", "mohair", "angora")
ТКАНІ = ("woven", "lace", "mesh", "nonwoven", "braided")


# ---------------------------------------------------------------- визначення
def _місця(місце):
    """Місце запису → місця, де поле може діяти: одне; «не певний» — кожен кандидат; «невідомо» — жодного."""
    if isinstance(місце, dict):
        return tuple(місце.get(НЕ_ПЕВНИЙ) or ())
    return (місце,) if isinstance(місце, str) else ()


def діє(поле, місце):
    """Чи стосується поле речі цього місця; місце «не певний» (`{"не_певний": [...]}`) — хоч одного з кандидатів."""
    return поле in ПОЛЯ and any(м in ПОЛЯ[поле]["де"] for м in _місця(місце))


def поля_моделі(місце):
    """Поля, які модель пише для речі місця, у порядку визначення. Місце None — річ, чийого місця ще нема (її фото):
    усі поля моделі, а яке з них діє, скаже вид (`записати`)."""
    return tuple(п for п, о in ПОЛЯ.items() if п not in ВИВЕДЕНІ and (місце is None or місце in о["де"]))


def місце_частини(частина):
    """Явне місце частини, інакше єдине місце її виду. Не вгадуємо з назви комплекту."""
    if частина.get("slot") in МІСЦЯ:
        return частина["slot"]
    вид = частина.get("kind")
    місця = місця_виду(вид) if isinstance(вид, str) else ()
    return місця[0] if len(місця) == 1 else None


def місця_виду(вид):
    """Місця, у чиєму переліку видів стоїть вид; слово, що називає лише місце (`necklace`, `earrings`, `bracelet` —
    `поля.kind.значення.загальні`), — це місце: код виду його слово не дає, а місце дає."""
    сп = ПОЛЯ["kind"]["значення"]
    де = tuple(м for м, з in сп["за_місцем"].items() if вид in з["коди"])
    return де or ((сп["загальні"][вид],) if isinstance(вид, str) and вид in сп.get("загальні", {}) else ())


def зведений_вид(вид):
    """Вид від моделі → код виду словника чи None: код він сам; назва, яку покриває один код того самого місця
    (`поля.kind.значення.синоніми` у `дані/мітки_речі.json`: `pumps` → `shoes`, `jeans` → `trousers`), — його код; решта —
    None. Назва — точний код: форми писання читач не тлумачить (п.12). Єдине місце, де синонім виду зводиться до коду."""
    if not isinstance(вид, str):
        return None
    сп = ПОЛЯ["kind"]["значення"]
    if any(вид in з["коди"] for з in сп["за_місцем"].values()):
        return вид
    return сп.get("синоніми", {}).get(вид)


def назва_виду(вид, місце=None):
    """Українське слово виду для неї (`поля.kind.значення.за_місцем.<місце>.назви`): у своєму місці, а коли вид там не
    стоїть — у першому місці, де він є; вид поза словником — None."""
    за_місцем = ПОЛЯ["kind"]["значення"]["за_місцем"]
    for м in ((місце,) if місце in за_місцем else ()) + місця_виду(вид):
        if вид in за_місцем[м]["назви"]:
            return за_місцем[м]["назви"][вид]
    return None


# ---------------------------------------------------------------- підказка
СИСТЕМНИЙ = ("You write the code record of one clothing or accessory item from a Ukrainian online shop for a styling "
             "app. Record everything you can tell about this item from the photos and the shop information. "
             "Answer with raw JSON only, no code fence, no commentary.")


def _коди_тексту(сп, відступ):
    """Рядки картки зі значеннями поля та їхніми означеннями."""
    if "за_місцем" in сп:
        означення = {}
        for група in сп["за_місцем"].values():
            for код in група["коди"]:
                означення.setdefault(код, []).append(група["межі"][код])
        return [f"{відступ}- {код}: {'; '.join(dict.fromkeys(межі))}" for код, межі in означення.items()]
    if "коди" in сп:
        return [f"{відступ}- {к}: {сп['межі'][к]}" if сп["межі"].get(к) else f"{відступ}- {к}" for к in сп["коди"]]
    if "число" in сп:
        return [f"{відступ}a number ({сп['число']}); between two — {{\"uncertain\": [from, to]}}"]
    if "текст" in сп:
        пояснення = сп["текст"]
        return [f"{відступ}free text ({пояснення})" if isinstance(пояснення, str) else f"{відступ}free text"]
    return []


def _картка_поля(поле):
    """Пояснює моделі одне поле спільної картки запису."""
    о = ПОЛЯ[поле]
    сп = о["значення"]
    форма = "several" if о["кратність"] == "кілька" else "one"
    if поле == "dressiness":
        форма = 'range "from–to" on the scale below'
    elif сп.get("від_до"):
        форма = "range \"from–to\" on the scale below, or one step"
    elif "шкала" in сп:
        форма += " step of the scale below, \"from–to\" when it falls between two"
    джерела = " or ".join({"фото": "photo", "крамниця": "shop's words", "код": "photo"}[д] for д in о["джерела"]
                          if д != "код" or len(о["джерела"]) == 1)
    т = [f"### {поле} ({форма}; from {джерела})", о["означення"]]
    if о.get("невідомо"):
        т.append(f"unknown: {о['невідомо']}")
    if о.get("не_певний"):
        т.append(f"uncertain: {о['не_певний']}")
    if "речі" in сп:
        т.append('For a set, include a separate object for every part sold together. Fill in its kind, warmth, '
                 'length, fit and all other fields by the same rules as for the whole item.')
    elif "реєстр" in сп:
        from . import відтінки
        т.append('A list of {"shade": <code>}, the main shade first. Include all visible shades of the item. Only codes from '
                 "this register; no exact code — the nearest listed one. Shade codes by hue family — " + "; ".join(f"{р}: " + ", ".join(к) for р, к in відтінки.групи().items()) + ".")
    elif "частини" in сп:
        т.append(("A list of objects" if форма == "several" else "An object") + " with parts: "
                 + ", ".join(сп["частини"]) + ". Unknown part: \"unknown\".")
        for ч, чсп in сп["частини"].items():
            т.append(f"  {ч}:")
            т += _коди_тексту(чсп, "  ")
    else:
        т += _коди_тексту(сп, "")
    return "\n".join(т)


_З_ПРОПУСКАМИ = (
    '- Fill in every field for every item. Use "none" for a feature the item lacks or a property that does not '
    'apply, and "unknown" when the information is missing. Write "none" for an empty list.',
)

_БЕЗ_ПРОПУСКІВ = (
    '- No silent gaps. Every field of the FIELDS list that can apply to this kind of item stands in "code" with '
    'a value, "none" or "unknown", in the order of the CHECKLIST in the item message. Leave out only a field that '
    'cannot apply to this kind of item at all (shoe_height for a dress, handles for a skirt). A field you skip is '
    'read as "not looked at", not as "nothing there". Write "none" for an empty list.',
    '- A set: "parts" lists every piece sold together, each with its own kind and slot; each part is read '
    'separately afterwards.',
    '- "why": for every field you write as "unknown" or "none", give one short reason (at most 10 words): what '
    'you looked at and why it shows nothing, e.g. "back not visible, shop silent", "no pocket on the visible '
    'front", "shop gives no air-permeability data". Fields with a value need no reason.',
    '- water_protection is your estimate, not a shop claim: give it for every item whose material and '
    'construction you can see or read. Untreated textile or knit, suede, straw, open or woven structure — '
    'not_protected; smooth leather, coated or tightly woven synthetic with closed seams — water_repellent; '
    'moulded rubber or sealed construction — waterproof. Write "unknown" only when the material or construction '
    'is hidden, and say what is hidden in "why".',
)


@lru_cache(maxsize=2)
def підказка(без_пропусків=False):
    """Спільний системний текст із усіма полями запису, також префікс кешу моделі. `без_пропусків` — запис речі
    (`записати`: відтворення давніх проб): кожне поле, що стосується речі, у відповіді (значення, «none» чи «unknown» з
    причиною в `why`), а не мовчки пропущене (крок 4а наряду #5657); зоровий запит покупки (`фото_покупки`) бере
    текст без цього — його відповідь має власну схему.

    Т9-8: кожен запит несе весь словник (`ВИЗНАЧЕННЯ`) і свою схему відповіді з `unknown`/`uncertain`; слово поза словником
    лишається в записі (`розібрати`), а не відкидається. Вимір на ≥200 речах — міра цього правила, окремий від коду."""
    в = ВИЗНАЧЕННЯ
    стани = в["стани_en"]
    why = '"why": {<field>: <short reason>}, ' if без_пропусків else ""
    т = [СИСТЕМНИЙ, "",
         "=== ANSWER ===",
         '{"code": {<field>: <value>}, ' + why +
         '"from_shop": [<fields whose value comes from the shop\'s words>], '
         '"shop_says": {<visible field>: <the shop\'s value when it differs from the photo>}, '
         '"description": <text>}',
         "",
         "=== RULES ===",
         "- " + в["фото_і_крамниця_en"],
         "- Read the shop's title, description, attributes and size table before filling the fields. Use explicit "
         "product type, fabric name, construction details, embellishment, pockets and fastenings when the photos do not "
         "clearly contradict them. Mark the fields taken from the shop in from_shop. If a clear photo contradicts "
         "the shop, keep the photo's value and record the shop's value in shop_says.",
         "- In details, pockets and fastening, include each explicitly stated feature of this item, even when "
         "hidden in the photos. For shop_season, include only the seasons named by the shop. In shop_measurements, "
         "use garment measurements, keeping model height and model size separate. Do not use the model's body "
         "measurements or treat a half-circumference as a circumference. Copy actual size labels, not units, "
         "and leave size unknown when the shop gives none.",
         "- For a set, include every part explicitly sold together in the shop listing, even if hidden under another "
         "part in the photos. Do not include items used only for styling.",
         "- Assess warmth, dressiness and dressiness_basis for each part of a set as well as for the set. "
         "For every shoe with a shaft, read shoe_height from the upper edge against the leg at its worn position.",
         "- Record all stated fibres and percentages separately for the shell and lining in fiber. Fill in shine "
         "and surface from the visible finish, using close and overall views when available.",
         "- In shop_measurements, keep garment length, model_height and model_size as separate measurements. "
         "For shoes, include each stated measurement with its reference points and method. Use toe_shape, "
         "heel_back, vamp and shoe_straps to record how much of the foot is exposed.",
         "- Describe each handle and strap in handles so its carrying use can be read. Fill in belt_width and "
         "scarf_width when known. For headwear and gloves, record structure and warmth, with brim for headwear. "
         "For jewellery, include chain_length in shop_measurements when stated, the worn drop in drop, and the "
         "fastening type in fastening.means.",
         "- Use a listed code when it fits. When the item is a narrower case of a listed code, write "
         "{\"value\": <code>, \"exact\": <your word>}. If no code covers it, use your own words for the value or "
         "part of a value. "
         "Use numbers for measurements and the listed steps for the warmth and dressiness ranges. "
         "Apply the colour register as specified in its field card.",
         f'- "unknown": {стани["unknown"]}.',
         f'- uncertain: {стани["uncertain"]}.',
         f'- "none": {стани["none"]}. Visible and absent (no print, no embellishment, no hood, no straps) is "none", never '
         '"unknown". Use "none" only if the shop explicitly states absence or the relevant area is visible and the '
         'feature is absent. An obscured, out-of-frame or indistinct area with no explicit shop statement is "unknown".',
         '- Use the same value format for "shop_says" as for that field (colour — a shade list).',
         "- A field of kind \"several\" takes a list. Use the range format in each field card. For warmth, use one code "
         "when the signs fit that step alone, or a \"from–to\" range when they fit two neighbouring steps.",
         *(_БЕЗ_ПРОПУСКІВ if без_пропусків else _З_ПРОПУСКАМИ),
         f'- "description": {в["опис_en"]}',
         "",
         "=== FIELDS ==="]
    for поле in поля_моделі(None):
        т += [_картка_поля(поле), ""]
    return "\n".join(т[:-1]) + "\n"


def текст_повтору(причина):
    """Вказівка моделі на повтор зламаної форми відповіді запису (англійською, як промпт). Модель не бачить своєї першої
    відповіді, тож каже їй лише причину й форму. Єдиний текст повтору для запису з фото, окремих полів і запису за
    описом."""
    return (f"Your previous answer could not be read: {причина}. Answer again as one complete raw JSON object in the "
            "same form.")


def повідомлення(слова_крамниці, фото_шт, таблиця=None, частина=None, помилка=None):
    """Текст користувача: слова крамниці й таблиця мірок; фото додає виклик моделі. `частина` — (вид, номер, з скількох):
    читання однієї частини комплекту, як окремої речі (`записати`). `помилка` — причина зламаної форми попередньої
    відповіді: повтор цього самого запиту (`прочитати_з_повтором`)."""
    т = [f"Shop words{', size table' if таблиця else ''} and {фото_шт} photo(s) of one item follow.", "",
         "=== SHOP WORDS ===", слова_крамниці or "(none)"]
    if таблиця:
        т += ["", "=== SIZE TABLE (from the shop; rows separated by ';') ===", таблиця]
    if частина:
        вид, номер, всього = частина
        т += ["", "=== THIS ITEM ===",
              f'The listing sells a set. Describe only part {номер} of {всього}, a "{вид}", as one ordinary item: '
              'write "code", "why" and "description" for this piece alone, not for the set, and do not write "parts". '
              "The other pieces show only how it is worn."]
    т += ["", "=== CHECKLIST ===",
          'Write every field below in "code", in this order, with a value, "none" or "unknown"; leave out only a field '
          "that cannot apply to this kind of item at all. "
          'Give a reason in "why" for each "unknown" and "none".',
          ", ".join(("kind", *(п for п in поля_моделі(None) if п != "kind")))]
    if помилка:
        т += ["", "=== FORMAT ERROR ===", текст_повтору(помилка)]
    return "\n".join(т)


# ---------------------------------------------------------------- повтор зламаної форми


def прочитати_з_повтором(запитати, місце):
    """Виклик моделі й розбір запису в один крок: (запис, скільки викликів). `запитати(помилка)` — один виклик моделі,
    `помилка` — None на першому. Відповідь зламаної форми (`розібрати` кладе причину в `повтор`) повертається тій самій
    моделі один раз: це новий виклик тим самим запитом із причиною. Модель не бачить першої відповіді й читає наново;
    зламану відповідь відкинуто цілою, тож у кожного поля лишається один автор, а нових полів поверх неї нема. Повтор у
    записі лишає рядок `збої` (що спрацювало й чому); повтор, що теж не прочитався, лишає причину в `повтор`."""
    запис = розібрати(запитати(None), місце)
    причина = запис.get("повтор")
    if not причина:
        return запис, 1
    повтор = розібрати(запитати(причина), місце)
    повтор["збої"].append(f"*: зламана форма: прочитано ще раз тим самим запитом ({причина})")
    return повтор, 2


# ---------------------------------------------------------------- перевірка значень
class _Поза(ValueError):
    """Значення поза визначенням поля."""


def _стан(в):
    if в in _СТАНИ:
        return НЕВІДОМО
    return None


def _кандидати(в):
    if isinstance(в, dict) and len(в) == 1 and next(iter(в)) in ("uncertain", НЕ_ПЕВНИЙ):
        к = next(iter(в.values()))
        if not isinstance(к, list) or not 2 <= len(к) <= 3 or len({json.dumps(x, sort_keys=True) for x in к}) != len(к):
            raise _Поза(f"«не певний» — 2–3 різні кандидати, а не {к!r}")
        return к
    return None


def _форма(сп, в, кілька=False):
    """Те саме значення, яке модель написала іншою формою, — у формі визначення поля (наряд #5654, абзац після п.6:
    значення поза формою не гасить поля): «не певний» з однаковими кандидатами — цей кандидат; порожній перелік — збій; об'єкт самих станів
    (`{"from": "unknown", "to": "unknown"}`) і перелік самих станів (`["unknown", "unknown"]`) — стан; об'єкт з одним
    ключем там, де значення — слово чи число (`{"kind": "ankle"}`, `{"value": "none"}`), — його значення, а ключ-стан
    (`{"unknown": true}`) — цей стан, а `{"abstract": true}` — цей код; перелік з одного значення поля «одне» — це
    значення; об'єкт з кількома ключами там, де значення — код переліку, з одним кодом серед значень (`{"kind":
    "over_toes", "where": "vamp"}`), — цей код; число рядком — число."""
    if isinstance(в, dict) and len(в) == 1 and next(iter(в)) in ("uncertain", НЕ_ПЕВНИЙ):
        к = next(iter(в.values()))
        if isinstance(к, list) and к and len({json.dumps(x, sort_keys=True) for x in к}) == 1:
            return _форма(сп, к[0], кілька)
        return в
    простий = not {"частини", "реєстр", "речі"} & set(сп)
    if простий and isinstance(в, dict) and в and all(isinstance(x, str) and _стан(x) for x in в.values()):
        return НЕВІДОМО
    if isinstance(в, list) and not в and "реєстр" not in сп:
        return _НЕМА[0]  # порожній перелік — «нічого нема»: так кодувальниця пише відсутню деталь, кишеню, оздобу
    if isinstance(в, list) and not в:
        raise _Поза("порожній перелік")
    if isinstance(в, list) and простий:
        в = [_форма(сп, x) if isinstance(x, dict) else x for x in в]
        if len(в) == 1 and not кілька:
            return _форма(сп, в[0])
    if isinstance(в, list) and all(isinstance(x, str) and (_стан(x) or x in _НЕМА) for x in в):
        return _НЕМА[0] if all(x in _НЕМА for x in в) else НЕВІДОМО
    if isinstance(в, dict) and len(в) == 1 and простий:
        ключ, значення = next(iter(в.items()))
        if ключ in _СТАНИ or ключ in _НЕМА or значення is True:
            return ключ
        if isinstance(значення, (str, int, float)) and not isinstance(значення, bool):
            return значення
        return в
    if простий and isinstance(в, dict) and set(в) == {"value", "exact"}:
        return _форма(сп, в["value"], кілька)
    if isinstance(в, dict) and "коди" in сп and простий:
        коди = [сп.get("синоніми", {}).get(x, x) for x in в.values() if isinstance(x, str)]
        коди = [к for к in коди if к in сп["коди"]]
        return коди[0] if len(коди) == 1 else в
    if "число" in сп and isinstance(в, str):
        try:
            число = json.loads(в)
        except (ValueError, RecursionError):
            return в
        return число if type(число) in (int, float) else в
    return в


def _число(в):
    if isinstance(в, bool) or not isinstance(в, (int, float)) or в < 0 or в != в or в == float("inf"):
        raise _Поза(f"очікувано невід'ємне число, а не {в!r}")
    return в


def _форма_висоти(в):
    """Перетворює записане слово висоти на число чи дві межі в сантиметрах."""
    if not isinstance(в, str):
        return в
    форма = в.removeprefix("uncertain:")
    тире = next((і for і, знак in enumerate(форма) if знак in ("–", "-")), None)
    if тире is not None:
        форма = f"[{форма[:тире]},{форма[тире + 1:]}]"
    try:
        значення = json.loads(форма)
    except (ValueError, RecursionError):
        return в
    if форма == в:
        return значення if type(значення) in (int, float) else в
    if not isinstance(значення, list) or len(значення) != 2:
        return в
    від, до = map(_число, значення)
    if від >= до:
        raise _Поза(f"нижня межа має бути меншою за верхню: {в!r}")
    return {НЕ_ПЕВНИЙ: [від, до]}


_ТИРЕ = ("–", "-", " – ", " - ")


@lru_cache(maxsize=None)
def _щаблі(коди):
    """{запис: (від, до)} — усі щаблі й пари «від–до» шкали: рядок діапазону код звіряє з переліком, а не розбирає."""
    вихід = {к: (і, і) for і, к in enumerate(коди)}
    for і, а in enumerate(коди):
        for й, б in enumerate(коди):
            for т in _ТИРЕ:
                вихід[f"{а}{т}{б}"] = (і, й)
    return вихід


def _шкала(сп, в):
    """Щабель шкали чи «від–до» (два щаблі, від нижчого); один щабель — без тире."""
    коди = tuple(сп["коди"])
    щаблі = _щаблі(коди)
    if isinstance(в, dict) and set(в) == {"from", "to"}:
        в = [в["from"], в["to"]]  # {"from": a, "to": b} — те саме «від–до»
    if isinstance(в, list) and len(в) == 2 and all(isinstance(к, str) and к in коди for к in в):
        межі = (щаблі[в[0]][0], щаблі[в[1]][0])
    elif isinstance(в, str) and в in щаблі:
        межі = щаблі[в]
    else:
        raise _Поза(f"{в!r} поза шкалою {сп['шкала']}")
    а, б = межі
    if а > б:
        if сп["шкала"] == "тіло":
            # Місця на тілі кодувальниця називає й знизу вгору (`ankle–low_calf`): той самий проміжок, порядок не значущий.
            а, б = б, а
        elif сп["шкала"] != "рука" or коди[б] not in ("straps", "sleeveless"):
            raise _Поза(f"«від» вище за «до»: {в!r}")
        else:
            # Архівні діапазони руки могли починатися біля плеча й закінчуватися бретелями або відсутністю рукава.
            а, б = б, а
    return коди[а] if а == б else f"{коди[а]}–{коди[б]}"


def межі_шкали(шкала, значення):
    """(від, до) — номери щаблів шкали `ШКАЛИ[шкала]` для значення коду: щабель, «від–до» чи кандидати «не певний»
    (від нижчого з них до вищого: діапазон, який написала модель); None — значення шкали не каже."""
    щаблі = _щаблі(tuple(ШКАЛИ[шкала]))
    кандидати = значення if isinstance(значення, (list, tuple)) else (значення,)
    межі = [щаблі.get(к) if isinstance(к, str) else None for к in кандидати]
    if not межі or None in межі:
        return None
    return min(а for а, _ in межі), max(б for _, б in межі)


def можливі_щаблі(шкала, значення):
    """Об’єднання окремих інтервалів. Між двома альтернативами не домислюємо інших щаблів.

    Порожній результат означає брак відомостей, зокрема коли один з варіантів поза шкалою.
    """
    коди = ШКАЛИ[шкала]
    варіанти = значення if isinstance(значення, (list, tuple)) else (значення,)
    місця = set()
    for варіант in варіанти:
        межі = межі_шкали(шкала, варіант)
        if межі is None:
            return ()
        від, до = межі
        місця.update(коди[від:до + 1])
    return tuple(код for код in коди if код in місця)


def _одне(сп, в, повний):
    """Одне значення без станів. У повному записі слово поза переліком лишається як є."""
    if "за_місцем" in сп:
        вид = зведений_вид(в)
        if вид is not None:
            return вид
        if повний and isinstance(в, str) and в and not в.isspace():
            return в
        raise _Поза(f"{в!r} поза видами всіх місць")
    if "шкала" in сп:
        if повний and сп["шкала"] not in _ЗАКРИТІ_ШКАЛИ and isinstance(в, str) and в and not в.isspace() \
                and в not in _щаблі(tuple(сп["коди"])):
            return в  # слово поза шкалою (`midi`, `upper thigh`) лишається в повному записі як є, як і в переліку
        return _шкала(сп, в)
    if повний and ("коди" in сп or "текст" in сп) and _слова_обʼєктом(в):
        return в  # слова моделі об'єктом (`{"region": "upper", "colour": "grey"}`) лишаються в повному записі як є
    if "коди" in сп:
        if isinstance(в, str):
            код = сп.get("синоніми", {}).get(в, в)
            if код in сп["коди"]:
                return код
            if повний and в and not в.isspace():
                return в
        raise _Поза(f"{в!r} поза переліком")
    if "число" in сп:
        return _число(в)
    if "текст" in сп:
        if not isinstance(в, str) or not в or в.isspace():
            raise _Поза(f"очікувано короткий текст, а не {в!r}")
        return в
    raise _Поза("поле без значень")


def _слова_обʼєктом(в):
    """Об'єкт, де кожне значення — непорожнє слово: модель розклала слова за своїми ключами."""
    return isinstance(в, dict) and bool(в) and all(isinstance(x, str) and x and not x.isspace() for x in в.values())


# Значення з уточненням: код словника й точніше слово моделі (власник 13.12: «Можна писати загальний матеріал а в
# скобках уточнення, якщо відомо. Там можна робити з усіма параметрами»). Добір і суд читають код; повний запис зберігає
# обидва; слова уточнення код не тлумачить.
ЗНАЧЕННЯ, УТОЧНЕННЯ = "value", "exact"


def _значення(сп, в, повний):
    """Значення частини чи простого поля зі станами. `{"value": код, "exact": слово}` — код; повний запис — обидва."""
    if isinstance(в, dict) and set(в) == {ЗНАЧЕННЯ, УТОЧНЕННЯ}:
        код = _значення(сп, в[ЗНАЧЕННЯ], повний)
        return {ЗНАЧЕННЯ: код, УТОЧНЕННЯ: в[УТОЧНЕННЯ]} if повний else код
    в = _форма(сп, в)
    стан = _стан(в)
    if стан:
        return стан
    кандидати = _кандидати(в)
    if кандидати is not None:
        return {НЕ_ПЕВНИЙ: [_одне(сп, к, повний) for к in кандидати]}
    return _одне(сп, в, повний)


def _лише_невідоме(сп, в):
    """Пункт поля з частинами, що нічого не каже: «unknown» чи об'єкт його частин, де кожна — «невідомо»."""
    if isinstance(в, dict):
        return bool(в) and set(в) <= set(сп["частини"]) and all(_стан(x) for x in в.values())
    return bool(_стан(в))


def _обʼєкт(сп, в, повний):
    """Об'єкт із частинами. Де поле має `назва_замість_об'єкта` (деталі, оздоба, застібка), назва головної частини без
    об'єкта (`"pleats"`) — той самий запис із невідомими рештою частин."""
    if isinstance(в, str) and сп.get("назва_замість_об'єкта") and в not in _НЕМА:
        в = {сп["назва_замість_об'єкта"]: в}
    if повний and isinstance(в, str) and в and not в.isspace():
        return в  # слова моделі замість об'єкта частин лишаються в повному записі як є; читач їх не бере
    if not isinstance(в, dict):
        raise _Поза(f"очікувано об'єкт частин, а не {в!r}")
    о = {ч: x if x in _НЕМА and (повний or not {"шкала", "число"} & set(сп["частини"][ч]))
         else [_значення(сп["частини"][ч], y, повний) for y in x] if повний and isinstance(x, list) and len(x) > 1
         else _значення(сп["частини"][ч], x, повний)
         for ч, x in в.items() if ч in сп["частини"] and x is not None}  # null частини — частини нема в відповіді
    if not о or all(x == НЕВІДОМО for x in о.values()):
        raise _Поза(f"об'єкт без жодної відомої частини: {в!r}")
    if повний:  # частина поза визначенням (`note`, `count`) лишається в повному записі як є; читач бере лише свої
        о.update((ч, x) for ч, x in в.items() if ч not in сп["частини"])
    return о


def межі_основи(палітра):
    """Непевна основа в першому shade. Наступні відтінки можуть бути оздобою."""
    from .відтінки import блок

    if not isinstance(палітра, list) or not палітра or not isinstance(палітра[0], dict):
        return None
    основа = палітра[0]
    if not isinstance(основа.get("shade"), dict):
        return None
    частка = основа.get("share")
    if частка is not None and not _стан(частка) and (type(частка) not in (int, float) or not 0 < частка <= 1):
        return None
    try:
        кандидати = _кандидати(основа["shade"])
    except _Поза:
        return None
    if not кандидати:
        return None
    коди = [блок(к) for к in кандидати]
    if None in коди or len(set(коди)) != len(коди):
        return None
    return {НЕ_ПЕВНИЙ: коди}


def _колір(в, повний):
    """Колір — відтінки, основний першим, з частками чи без. Назва поза словником відтінків (`відтінки.блок`) не
    забирає названих правильно (наряд #5654, абзац після п.6): у повному записі вона лишається як є, на своєму місці й
    зі своєю часткою (`_колір_як_названо`). Читачеві — лише відтінки словника: основний поза ним — кольору нема (збій),
    інший — випадає, а решту зводить `відтінки.перевірити`."""
    from . import відтінки
    if isinstance(в, dict) and set(в) == {"list"} and isinstance(в["list"], list):
        в = в["list"]  # список кольору в зайвій обгортці: форма інша, значення те саме
    пункти = в if isinstance(в, list) else [в]
    if not пункти:
        raise _Поза("порожній перелік")
    відп = [{"код": x.get("shade"), "частка": x.get("share")} if isinstance(x, dict) else {"код": x, "частка": None}
            for x in пункти]
    for x in відп:
        if _стан(x["частка"]):
            x["частка"] = None  # частки модель не знає — відтінок без частки
        if not isinstance(x["код"], str) or not x["код"] or x["код"].isspace():
            raise _Поза(f"назва відтінку — слово, а не {x['код']!r}")
    if повний:
        return _колір_як_названо(відтінки, відп)
    if відтінки.блок(відп[0]["код"]) is None:
        raise _Поза(f"основний відтінок {відп[0]['код']!r} поза словником")
    відп = [x for x in відп if відтінки.блок(x["код"]) is not None]
    if any(x["частка"] is None for x in відп) or (len(відп) == 1 and відп[0]["частка"] != 1):
        if len({x["код"] for x in відп}) != len(відп):
            raise _Поза(f"код відтінку двічі: {в!r}")
        return _колір_як_названо(відтінки, відп)
    мітка, збій = відтінки.перевірити({"в": відп}, "фото")
    if збій:
        raise _Поза(збій)
    return [{"shade": x["код"], "share": x["частка"]} for x in мітка["значення"]]


def _колір_як_названо(відтінки, відп):
    """Колір повного запису: кожна названа назва на своєму місці — блоком словника, а поза ним — як є; частка — як
    названо (зводить її читач, `_колір`); та сама назва чи синонім блоку вдруге — одна назва з сумою часток."""
    вихід = []
    for x in відп:
        назва, частка = відтінки.блок(x["код"]) or x["код"], x["частка"]
        if частка is not None and (isinstance(частка, bool) or not isinstance(частка, (int, float)) or not 0 <= частка <= 1):
            raise _Поза(f"частка {частка!r} поза [0; 1]")
        той = next((у for у in вихід if у["shade"] == назва), None)
        if той is None:
            вихід.append({"shade": назва, **({"share": частка} if частка is not None else {})})
        elif частка is not None:
            той["share"] = round(той.get("share", 0) + частка, 4)
    return вихід


def _частина_комплекту(в, повний):
    """Частина з власним видом і полями та збої окремих полів повного запису."""
    if isinstance(в, str) and в and not в.isspace():
        в = {"kind": в}  # частина назвою виду (`"jacket"`) — та сама частина без інших полів
    if not isinstance(в, dict) or "kind" not in в:
        raise _Поза(f"частина комплекту — об'єкт із «kind», а не {в!r}")
    вид = зведений_вид(в["kind"])
    місця = місця_виду(вид) if вид else ()
    slot = internal_slot(в.get("slot"))
    місце = slot if slot in місця else місця[0] if len(місця) == 1 else НЕВІДОМО
    if not повний and місце == НЕВІДОМО:
        raise _Поза(f"вид частини {в['kind']!r} поза видами місць")
    код, збої = {}, []
    for поле, x in в.items():
        if поле == "slot":
            continue
        значення, збій = поле_запису(поле, x, місце, повний=повний)
        if збій:
            збої.append(збій)
        if значення is not None:
            код[поле] = значення
    if збої and not повний:
        raise _Поза("; ".join(збої))
    return {"slot": місце, **_відкритість(код)}, збої


def поле_запису(поле, в, місце, *, повний=False):
    """Одне поле відповіді моделі → (значення коду або None, збій або None).

    У повному записі зберігаються поля всіх місць і вільні слова в полях з переліком, шкалою й реєстром кольору, а
    значення поза визначенням не гасить поля (наряд #5654, абзац після п.6): пункт переліку, який не читається, випадає
    сам — прочитані поруч лишаються, а збій називає його. Для чинних читачів кожне поле перевіряється за місцем та
    визначенням."""
    if поле not in ПОЛЯ:
        return None, f"{поле}: поля нема у визначенні"
    if поле in ВИВЕДЕНІ and поле not in ОСІ_ВИВЕДЕНОГО:  # форму підбора й носка старі записи ще зберігають словом моделі
        return None, f"{поле}: поле виводить код"
    if в == НЕ_СТОСУЄТЬСЯ:  # питання поля не стоїть (`умова` в таблиці): окремий стан, його ставить лише код
        return (НЕ_СТОСУЄТЬСЯ if повний or діє(поле, місце) else None), None
    if not повний and not діє(поле, місце):
        if в in _НЕМА or _стан(в):
            return None, None
        return None, f"{поле}: поле не для місця {місце}"
    о = ПОЛЯ[поле]
    сп = о["значення"]
    try:
        if поле in ("heel_cm", "heel_height_by_eye"):
            в = _форма_висоти(в)
        в = _форма(сп, в, о["кратність"] == "кілька")
        if isinstance(в, list) and len(в) == 1 and (_стан(в[0]) or в[0] in _НЕМА):
            в = в[0]  # ["unknown"] чи ["none"] — той самий стан, а не перелік
        стан = _стан(в)
        if стан:
            return стан, None
        кандидати = _кандидати(в)
        if кандидати is not None and any(isinstance(к, (list, dict)) for к in кандидати) and "реєстр" not in сп:
            # «не певний» складеного чи переліку (модель вагається між кандидатами) — кожен кандидат тим самим полем
            значення = []
            for к in кандидати:
                з, збій = поле_запису(поле, к, місце, повний=повний)
                if збій:
                    raise _Поза(f"кандидат «не певний» {к!r} поза визначенням")
                значення.append(з)
            return {НЕ_ПЕВНИЙ: значення}, None
        if в in _НЕМА and (повний or "частини" in сп or "речі" in сп or о["кратність"] == "кілька" or "шкала" not in сп):
            return в, None
        if "речі" in сп:
            частини = [_частина_комплекту(x, повний) for x in (в if isinstance(в, list) else [в])]
            збої = "; ".join(з for _, помилки in частини for з in помилки)
            return [ч for ч, _ in частини], f"{поле}: {збої}" if збої else None
        if "реєстр" in сп:
            if межі := межі_основи(в):
                return межі, None
            кандидати = _кандидати(в)
            if кандидати is not None:
                return {НЕ_ПЕВНИЙ: [x["shade"] for x in _колір(кандидати, повний)]}, None
            return _колір(в, повний), None
        if "частини" in сп:
            головна = next(iter(сп["частини"]))
            пункти = в if isinstance(в, list) else [в]
            if пункти and all(isinstance(x, dict) and x.get(головна) in _НЕМА for x in пункти) and (
                    о["кратність"] == "кілька" or all(з in _НЕМА for x in пункти for з in x.values())):
                # [{"what": "none"}] — та сама відсутність. Об'єкт поля «одне» — лише коли «нема» кожна частина: частини
                # exposure незалежні, і відкритий живіт при закритій спині — значення, а не «нема».
                return _НЕМА[0], None
            # Пункт, де кожна частина «невідомо», — той самий стан «невідомо», що й ["unknown"]: не збій форми й не
            # причина губити відомі пункти поруч ([{"what": "pleats"}, {"what": "unknown", "where": "unknown"}]).
            відомі = [x for x in пункти if not _лише_невідоме(сп, x)]
            if not відомі:
                raise _Поза("немає жодної відомої частини")
            if о["кратність"] == "кілька":
                return _пункти(поле, lambda x: _обʼєкт(сп, x, повний), відомі, повний)
            if isinstance(в, list) and len(відомі) == 1:  # один об'єкт у списку — ясна форма одного значення
                в = відомі[0]
            return _обʼєкт(сп, в, повний), None
        if о["кратність"] == "кілька" and not _кандидати_чи_none(в):
            пункти = в if isinstance(в, list) else [в]
            return _пункти(поле, lambda x: _значення(сп, x, повний), пункти, повний)
        if повний and isinstance(в, list) and len(в) > 1:
            # кілька значень поля «одне» (`["jersey", "knit"]`: річ із двох тканин) — у повному записі як названо
            return _пункти(поле, lambda x: _значення(сп, x, повний), в, повний)
        return _значення(сп, в, повний), None
    except _Поза as помилка:
        return НЕВІДОМО, f"{поле}: {помилка}"


def _пункти(поле, читати, пункти, повний):
    """Пункти переліку → (прочитані, збій). У повному записі пункт поза визначенням випадає сам, прочитані поруч
    лишаються, а збій називає те, що випало; читачеві (`повний` — ні) — збій цілого поля, і пункти окремо читає
    `поле_факту`. Жодного прочитаного — збій поля."""
    прочитані, погані = [], []
    for x in пункти:
        try:
            прочитані.append(читати(x))
        except _Поза as помилка:
            if not повний:
                raise
            погані.append(str(помилка))
    if not прочитані:
        raise _Поза("; ".join(погані))
    return прочитані, f"{поле}: {'; '.join(погані)}" if погані else None


def поле_факту(поле, в, місце):
    """Значення для добору з повного запису. Вільне слово лишається у записі, а помилка форми йде в діагностику; пункт
    переліку поза визначенням не забирає прочитаних поруч. Колір читає `поле_запису` сам: основний відтінок поза
    словником — кольору нема, а не колір з другого відтінку."""
    if поле in ПОЛЯ and not діє(поле, місце):
        return None, None
    if в == НЕ_СТОСУЄТЬСЯ:  # читач бачить те саме, що й «невідомо»: факту нема
        return НЕВІДОМО, None
    if в in _НЕМА and поле in ПОЛЯ and {"шкала", "реєстр"} & ПОЛЯ[поле]["значення"].keys():
        return None, None
    if поле in ПОЛЯ and ПОЛЯ[поле]["кратність"] == "одне":
        в = _список_одного(ПОЛЯ[поле]["значення"], в)
    значення, збій = поле_запису(поле, в, місце)
    if not збій:
        return значення, None
    повне, вада_форми = поле_запису(поле, в, місце, повний=True)
    if поле not in ПОЛЯ:
        return None, збій
    сп = ПОЛЯ[поле]["значення"]
    if "речі" in сп and вада_форми is None:
        # Склад комплекту (`parts`): кожна частина — запис своєї речі, і її поля читає той самий `поле_факту`, коли
        # правило судить частину (`річ.частини`): слово поза переліком у полі частини не стирає ні частини, ні решти
        # частин (крок 6 наряду Каталог-запис-повний: «поле поза визначенням не стирається»).
        return повне, None
    if isinstance(в, list) and ПОЛЯ[поле]["кратність"] == "кілька" and "реєстр" not in сп:
        відомі = []
        for пункт in в:
            прочитане, вада = поле_запису(поле, [_частини_читача(сп, пункт)], місце)
            if вада is None and isinstance(прочитане, list):
                відомі.extend(_зі_словом_моделі(сп, пункт, прочитане))
        if відомі or вада_форми is None:
            return відомі or None, None
    elif isinstance(в, dict) and "частини" in сп:
        прочитане, вада = поле_запису(поле, _частини_читача(сп, в), місце)
        if вада is None:
            return прочитане, None
    if вада_форми is None:
        return None, None
    return значення, збій


def _список_одного(сп, в):
    """Кілька кодів у полі чи частині з одним значенням (`fabric_type: ["crepe", "satin"]`, `neckline.shape: ["v",
    "round"]`) — для добору кандидати «не певний»: запис не каже, котрий код про всю річ, а правило, якому треба згоди
    всіх кандидатів, мовчить, доки їх не згодні. Шкала такий список читає проміжком сама; код поза словником робить
    поле невідомим, як і без цього."""
    def кандидати(сп_, x):
        if "коди" not in сп_ or {"шкала", "реєстр", "число"} & сп_.keys():
            return x
        if not isinstance(x, list) or len(x) < 2 or not all(isinstance(к, str) and not _стан(к) for к in x):
            return x
        return {НЕ_ПЕВНИЙ: list(dict.fromkeys(x))}

    if isinstance(в, dict) and "частини" in сп and НЕ_ПЕВНИЙ not in в:
        return {ч: кандидати(сп["частини"][ч], x) if ч in сп["частини"] else x for ч, x in в.items()}
    return кандидати(сп, в)


# Головна частина пункту, яку модель назвала словом поза словником, а пункт без неї бреше чи губить ознаку: складова
# складу без волокна бреше часток решти про основне волокно, принт без мотиву губить масштаб, на який дивиться її відмова
# від великого принта. Пункт лишається, і в ньому — слово моделі (`lamb_leather`, `paisley`): воно відоме, модель його
# записала, просто не кодом словника. Правило, що порівнює коди, на слові мовчить.
_СЛОВО_ГОЛОВНОЇ = ("fiber", "motif")


def _зі_словом_моделі(сп, пункт, прочитане):
    """Прочитаний пункт зі словом моделі в головній частині там, де читач поставив «невідомо» замість слова поза
    словником (`_частини_читача`)."""
    головна = next(iter(сп.get("частини") or {}), None)
    слово = пункт.get(головна) if isinstance(пункт, dict) else None
    if головна not in _СЛОВО_ГОЛОВНОЇ or not isinstance(слово, str) or _порожнє_слово(слово):
        return прочитане
    return [{**п, головна: слово} if isinstance(п, dict) and п.get(головна) == НЕВІДОМО else п for п in прочитане]


def _частини_читача(сп, пункт):
    """Пункт з частинами без частин, яких читач не прочитає (`"placement": ["hem", "sleeves"]` — кілька значень частини
    «одне»): решта частин пункту лишається, як невідома частина. Головну частину (`what` деталі, `motif` принта) читач
    мусить прочитати — без неї пункт нічого не каже, і він випадає цілим. Складова складу й принт — виняток
    (`_СЛОВО_ГОЛОВНОЇ`): головна частина поза словником тут стає «невідомо», щоб решту пункту прочитати, а слово моделі
    повертає `_зі_словом_моделі`."""
    if not isinstance(пункт, dict) or "частини" not in сп:
        return пункт
    прочитані = {}
    for ч, x in пункт.items():
        try:
            if ч in сп["частини"] and _значення(сп["частини"][ч], x, False) is not None:
                прочитані[ч] = x
        except _Поза:
            continue
    головна = next(iter(сп["частини"]))
    if головна in _СЛОВО_ГОЛОВНОЇ and головна in пункт and головна not in прочитані \
            and not _порожнє_слово(пункт[головна]):
        return {головна: НЕВІДОМО, **{ч: x for ч, x in прочитані.items() if ч != головна}}
    if головна in ("what", "motif", "fiber", "means") and головна in пункт and головна not in прочитані:
        return пункт
    return прочитані or пункт


def _кандидати_чи_none(в):
    try:
        return _кандидати(в) is not None
    except _Поза:
        return True


def _порожнє_слово(в):
    """Відповідь «не знаю»: null, `unknown`, порожній рядок, перелік чи об'єкт, де порожнє все. «none» і «not applicable» —
    слова моделі, не порожнеча."""
    if isinstance(в, str):
        return not в or в.isspace() or в in _СТАНИ
    if isinstance(в, (list, tuple)):
        return all(_порожнє_слово(х) for х in в)
    if isinstance(в, dict):
        return all(_порожнє_слово(х) for х in в.values())
    return в is None


def _відкритість(код):
    """Одна проєкція для опису, скриншота покупки та вже збережених ознак."""
    if not any(п in код for п in ("toe_opening", "toe_contour", "heel_opening")):
        return код
    код = dict(код)
    # Попередні запити про відкриті пальці перевіряють toe_shape=open.
    # Окремо зберігаємо контур. З його форми закритість не випливає.
    форма = код.get("toe_shape")
    контури = ПОЛЯ["toe_contour"]["значення"]["коди"]
    if код.get("toe_opening") == "open" and форма in контури and код.get("toe_contour") in (None, "unknown", НЕВІДОМО):
        код["toe_contour"] = форма
    if код.get("toe_opening") == "open":
        код["toe_shape"] = "open"
    elif форма == "open" and код.get("toe_opening") == "closed":
        код["toe_opening"] = НЕВІДОМО
        код["toe_shape"] = код.get("toe_contour") if код.get("toe_contour") in контури else НЕВІДОМО
    elif форма in (None, "unknown", НЕВІДОМО) and код.get("toe_contour") in контури:
        код["toe_shape"] = код["toe_contour"]
    if код.get("heel_opening") == "open" and код.get("heel_back") in (None, НЕВІДОМО):
        # Відкрита п’ята не свідчить, чи є ремінець. Обидва варіанти відкриті для погоди.
        код["heel_back"] = {НЕ_ПЕВНИЙ: ["open", "strap"]}
    if код.get("toe_opening") == "open" or код.get("heel_opening") == "open":
        код["water_protection"] = "not_protected"
    return код


def причина_форми(сире, чому, ключі):
    """Чи відповідь моделі має форму запису: перший JSON-об'єкт (`читач.перший_обʼєкт`, `чому` — його причина, коли
    об'єкта нема) і хоч один із `ключі` об'єктом. Нема — причина англійською, як промпт, для повтору; є — None. Єдине
    місце, де форма відповіді запису визнається зламаною: `розібрати` і `з_опису` кладуть причину в запис як `повтор`, а
    хто викликає модель, повторює запит із нею один раз (`прочитати_з_повтором`, `міст_річ`)."""
    if сире is None:
        return чому or "no JSON object in the answer"
    if any(isinstance(сире.get(к), dict) for к in ключі):
        return None
    назва = " or ".join(f'"{к}"' for к in ключі)
    return f"the answer has no {назва} object"


def розібрати(текст, місце):
    """Відповідь моделі → повний запис із кодом, джерелами, описом і збоями форми. Зламана форма (`причина_форми`) —
    причина в `повтор`."""
    # Той самий читач, що на інших межах (`ядро.читач`): перший JSON-обʼєкт; огорожа й текст довкола — не вада.
    сире, _журнал, чому = читач.перший_обʼєкт(текст)
    повтор = причина_форми(сире, чому, ("code",))
    if сире is None:
        return {"місце": місце, "код": {}, "крамниця": [], "крамниця_каже": {}, "опис": НЕВІДОМО,
                "збої": [f"*: не JSON: {чому}"], "повтор": повтор}
    код, збої, слова = {}, [], {}
    for поле, в in (сире.get("code") if isinstance(сире.get("code"), dict) else {}).items():
        значення, збій = поле_запису(поле, в, місце, повний=True)
        if збій:
            збої.append(збій)
        if значення is not None:
            код[поле] = значення
        if поле == "colour" and isinstance(в, list) and isinstance(значення, dict) and НЕ_ПЕВНИЙ in значення:
            слова.setdefault("code", {})[поле] = в
        if isinstance(в, dict) and set(в) == {"value", "exact"}:
            слова.setdefault("code", {})[поле] = в
        if в == "uncertain" or ((збій or значення is None) and поле != "parts" and not _порожнє_слово(в)):
            слова.setdefault("code", {})[поле] = в  # слово моделі, яке не лягло у форму поля, не губиться (п.7 паспорта)
        # R-FP-01 [default]: категорія й ознака — окремі осі. Назва виду, що вже несе ознаку (`wrap_dress`, `slip_dress`),
        # зводиться до коду виду (`dress`), а ознака не губиться: слово моделі лишається в `слова.code.kind`.
        if поле == "kind" and isinstance(в, str) and isinstance(значення, str) and в != значення:
            слова.setdefault("code", {})[поле] = в
        # R-ONT-05 [soft]: `parts` — частини КОМПЛЕКТУ (місце «комплект» або `kind: set`), не частини одного предмета. Комір, капюшон, кишені речі — прямі поля
        # (`collar`, `hood`, `pockets`, `neckline`, `details`). Перелік `parts` на речі не-комплекті не сплющує її в
        # комплект: частини лишаються словом моделі в `слова.code.parts`, а збій називає причину.
        if (поле == "parts" and місце != "комплект" and сире["code"].get("kind") != "set"
                and not _порожнє_слово(в) and в != "none"):
            збої.append("parts: частини одного предмета не сплющують у parts — комір, капюшон, кишені йдуть прямими полями")
            слова.setdefault("code", {})[поле] = в
    код = _відкритість(код)
    з_крамниці = [п for п in сире.get("from_shop") or [] if isinstance(п, str) and п in код
                  and "крамниця" in ПОЛЯ[п]["джерела"]] if isinstance(сире.get("from_shop"), list) else []
    крамниця = sorted({*з_крамниці, *(п for п in код if "фото" not in ПОЛЯ[п]["джерела"] and п not in ВИВЕДЕНІ)},
                      key=_ПОРЯДОК.__getitem__)
    каже = {}
    for поле, в in (сире.get("shop_says") if isinstance(сире.get("shop_says"), dict) else {}).items():
        значення, збій = поле_запису(поле, в, місце, повний=True)
        if збій:
            збої.append(f"shop_says.{збій}")
            if not _порожнє_слово(в):
                слова.setdefault("shop_says", {})[поле] = в  # слово крамниці у відповіді моделі лишається як є
        elif значення not in (None, НЕВІДОМО) and значення != код.get(поле):
            каже[поле] = значення
    опис = сире.get("description")
    запис = {"місце": місце, "код": код, "повний_запис": True, "крамниця": крамниця, "крамниця_каже": каже,
             "опис": опис if isinstance(опис, str) and опис and not опис.isspace() else НЕВІДОМО, "збої": збої}
    # Причина «невідомо»/«none» — слово моделі про те, що вона дивилась і не знайшла: поле без значення без неї — пропуск.
    причини = {п: р for п, р in (сире.get("why") if isinstance(сире.get("why"), dict) else {}).items()
               if п in код and isinstance(р, str) and р and not р.isspace()}
    if причини:
        запис["причини"] = причини
    if слова:
        запис["слова"] = слова
    if повтор:
        запис["повтор"] = повтор
    return запис


# ---------------------------------------------------------------- виведення
def _зн(код, поле):
    """Відоме значення поля; None — нема, «невідомо», «не певний»."""
    в = код.get(поле)
    if в is None or в in (НЕВІДОМО, НЕ_СТОСУЄТЬСЯ) or (isinstance(в, dict) and НЕ_ПЕВНИЙ in в):
        return None
    return в


def _волокна_основи(волокна):
    """Пункти складу лицьової тканини, включно з невідомими волокнами."""
    return [в for в in волокна if isinstance(в, dict) and в.get("part", "shell") == "shell"]


def _основа(код):
    """Волокна й частки основи. Єдине волокно без указаної частки означає 100 %."""
    волокна = _волокна_основи(код.get("fiber") or [])
    if len(волокна) == 1 and "share" not in волокна[0]:
        return [(волокна[0].get("fiber"), 100)]
    return [(в.get("fiber"), в.get("share")) for в in волокна]


def _між(шкала, з, від, до):
    """Щабель чи «від–до» цілком між щаблями «від» і «до»."""
    ш = _щаблі(tuple(ШКАЛИ[шкала]))
    return isinstance(з, str) and з in ш and ш[від][0] <= ш[з][0] and ш[з][1] <= ш[до][0]


def _каблук(код, поріг):
    """True — каблук ≥ поріг; False — нижче; None — невідомо чи інтервал навколо порогу."""
    в = код.get("heel_cm")
    if isinstance(в, (int, float)) and not isinstance(в, bool):
        return в >= поріг
    if isinstance(в, dict) and НЕ_ПЕВНИЙ in в:
        ч = [x for x in в[НЕ_ПЕВНИЙ] if isinstance(x, (int, float))]
        if ч and all(x >= поріг for x in ч):
            return True
        if ч and all(x < поріг for x in ч):
            return False
    return None


def _є(код, поле, що, ключ="what"):
    що = (що,) if isinstance(що, str) else що
    return any(isinstance(x, dict) and x.get(ключ) in що for x in код.get(поле) or [])


def місце(код):
    """Місце з виду: одне місце виду — воно; кольє й браслет — кольє, коли довжина на тілі відома."""
    вид = _зн(код, "kind")
    if not вид:
        return НЕВІДОМО
    де = місця_виду(вид)
    if len(де) == 1:
        return де[0]
    if "кольє" in де and код.get("drop") not in (None, НЕВІДОМО, "none"):
        return "кольє"
    return {НЕ_ПЕВНИЙ: list(де)} if де else НЕВІДОМО


def _умови_прізвиська(к):
    вид, різн, мат = _зн(к, "kind"), _зн(к, "fabric_type"), _зн(к, "material")

    def костюм():
        ч = [x for x in (к.get("parts") if isinstance(к.get("parts"), list) else []) if isinstance(x, dict)]
        if len(ч) < 2 or not any(x.get("kind") in ("jacket", "vest") for x in ч):
            return False
        тканини = {_зн(x, "fabric_type") if "fabric_type" in x else різн for x in ч}
        колір = _зн(к, "colour")
        кольори = [_зн(x, "colour") if "colour" in x else колір for x in ч]
        return (len(тканини) == 1 and not тканини.intersection((None, "plain", "none"))
                and all(в is not None and в == кольори[0] for в in кольори))
    return {
        "suit": lambda: вид == "set" and костюм(),
        "jeans": lambda: вид == "trousers" and різн == "denim",
        "leggings": lambda: вид == "trousers" and _зн(к, "fit") == "tight"
                            and _зн(к, "construction") in ("jersey", "knit"),
        "longsleeve": lambda: вид == "t_shirt" and _зн(к, "sleeve_length") in ("wrist", "hand"),
        "polo": lambda: вид == "t_shirt" and _зн(к, "collar") == "shirt_collar" and any(
            isinstance(x, dict) and x.get("means") == "buttons" and x.get("where") == "neckline"
            for x in к.get("fastening") or []),
        "hoodie": lambda: вид == "pullover" and _зн(к, "hood") in ("yes", "detachable"),
        "sweatshirt": lambda: вид == "pullover" and різн == "french_terry",
        "turtleneck": lambda: вид == "pullover" and _зн(к, "collar") == "turtleneck",
        "sheath": lambda: вид == "dress" and _зн(к, "silhouette") in ("straight", "fitted")
                          and _зн(к, "fit") in ("tight", "regular")
                          and _між("тіло", _зн(к, "length"), "above_knee", "below_knee"),
        "trench": lambda: вид == "coat" and різн == "raincoat_fabric" and _зн(к, "front_closure") == "double_breasted"
                         and _є(к, "extras", "belt"),
        "puffer": lambda: вид in ("outer_jacket", "coat") and isinstance(_зн(к, "insulation"), dict)
                          and _зн(к, "insulation").get("filling") == "down",
        "fur_coat": lambda: вид in ("coat", "outer_jacket") and мат in ("fur", "faux_fur"),
        "sheepskin_coat": lambda: вид in ("coat", "outer_jacket") and мат == "shearling",
        "over_knee_boots": lambda: вид == "boots" and _між("тіло", _зн(к, "shoe_height"), "earlobe", "above_knee"),
        "chelsea": lambda: вид == "ankle_boots" and _є(к, "fastening", "elastic_gores", "means"),
        "uggs": lambda: вид in ("ankle_boots", "boots") and мат == "shearling" and _зн(к, "heel_shape") == "none",
        "heeled_ankle_boots": lambda: вид == "ankle_boots" and _каблук(к, 4) is True,
        "heeled_sandals": lambda: вид == "sandals" and _каблук(к, 3) is True,
        "pumps": lambda: вид == "shoes" and _зн(к, "fastening") == "none" and _каблук(к, 3) is True,
        "wrap_scarf": lambda: вид == "scarf" and _зн(к, "scarf_width") == "wide",
        "baseball_cap": lambda: вид == "cap" and _зн(к, "structure") == "soft",
        "flat_cap": lambda: вид == "cap" and _зн(к, "structure") == "rigid",
    }


# Поля, які читають умови прізвиська (`_умови_прізвиська`): прізвиськом річ зве вона й картка, тож переклад опису
# пише й їх. Тест звіряє перелік з умовами.
ПОЛЯ_ПРІЗВИСЬКА = ("kind", "fabric_type", "material", "colour", "extras", "fastening", "fit", "construction",
                   "sleeve_length", "collar", "hood", "silhouette", "length", "front_closure", "insulation",
                   "shoe_height", "heel_shape", "heel_cm", "scarf_width", "structure")


def прізвисько(код):
    """Перша умова прізвиська за порядком визначення, що збіглась; жодна — None (у рядку вид)."""
    умови = _умови_прізвиська(код)
    return next((н for н in ПОЛЯ["nickname"]["значення"]["виведено"] if умови[н]()), None)


def розтяжність(код):
    """Вивести розтяжність з будови, матеріалу або підтвердженого складу основи."""
    пол, мат = _зн(код, "construction"), _зн(код, "material")
    основа = _основа(код)
    ел = [ч for в, ч in основа if в == "elastane" and isinstance(ч, (int, float))]
    if пол in ("jersey", "knit") or any(ч >= 2 for ч in ел):
        return "stretch"
    if мат and мат != "textile":
        return "no_stretch"
    if (пол in ТКАНІ and основа
            and all(isinstance(в, str) and в not in (*_СТАНИ, *_НЕМА) and isinstance(ч, (int, float)) for в, ч in основа)
            and isclose(sum(ч for _, ч in основа), 100)):
        return "no_stretch"
    return НЕВІДОМО


def як_носять(код):
    вид = _зн(код, "kind")
    if вид == "backpack":
        return ["on_back"]
    if вид == "belt_bag":
        return ["on_waist"]
    способи = {"top_handle": ["in_hand"], "shoulder": ["on_shoulder"], "crossbody": ["crossbody"],
               "chain": ["on_shoulder", "crossbody"]}
    вихід = ["in_hand"] if вид == "clutch" else []
    for р in код.get("handles") or []:
        к = р.get("kind") if isinstance(р, dict) else None
        if isinstance(к, str):  # непевний вид ручки ({"uncertain": …}) способу не дає
            вихід += [с for с in способи.get(к, []) if с not in вихід]
    return вихід or НЕВІДОМО


_ВИСОТА_СТИЛЕТА = 7  # см: тонкий підбор від цієї висоти — stiletto, нижчий — kitten


def _висоти_підбора(код):
    """Висота підбора, см: (від, до) — крамниці (`heel_cm`), а без неї на око (`heel_height_by_eye`); None — нема жодної."""
    for поле in ("heel_cm", "heel_height_by_eye"):
        в = код.get(поле)
        if isinstance(в, dict) and НЕ_ПЕВНИЙ in в:
            числа = [x for x in в[НЕ_ПЕВНИЙ] if isinstance(x, (int, float)) and not isinstance(x, bool)]
            if числа:
                return min(числа), max(числа)
        elif isinstance(в, (int, float)) and not isinstance(в, bool):
            return в, в
    return None


def форма_підбора(код):
    """Слово `heel_shape` з трьох осей підбора: товщина при землі (`heel_thickness`), обрис збоку (`heel_profile`) і
    висота. Тонкий підбор без висоти чи з висотою по обидва боки від 7 см — «не певний: kitten чи stiletto». None — осей
    нема чи їх не вистачає: тоді слово лишається таким, яким записане."""
    товщина, профіль, висота = _зн(код, "heel_thickness"), _зн(код, "heel_profile"), _висоти_підбора(код)
    if профіль == "wedge":
        return "wedge"
    if профіль == "none" or товщина == "none" or (висота is not None and висота[1] <= 1):
        return "none"
    if товщина == "thin":
        if висота is None or висота[0] < _ВИСОТА_СТИЛЕТА <= висота[1]:
            return {НЕ_ПЕВНИЙ: ["kitten", "stiletto"]}
        return "stiletto" if висота[0] >= _ВИСОТА_СТИЛЕТА else "kitten"
    if товщина is None:
        return None
    return {"straight": "block", "tapered": "cone", "flared": "flared", "waisted": "sculpted"}.get(профіль)


def _збережена_форма(поле, в):
    """Слово про форму підбора чи носка, яке старий запис зберіг: код поля чи «не певний» між кодами; інше — None."""
    коди = ПОЛЯ[поле]["значення"]["коди"]
    ключ = next((к for к in (НЕ_ПЕВНИЙ, "uncertain") if isinstance(в, dict) and set(в) == {к}), None)
    кандидати = в[ключ] if ключ and isinstance(в[ключ], list) else [в]
    if not кандидати or not all(isinstance(к, str) and к in коди for к in кандидати):
        return None
    return {НЕ_ПЕВНИЙ: кандидати} if ключ else в


def вивести(код, місце_речі):
    """Поля, які виводить код: місце, прізвисько, розтяжність, як носять (лише де поле діє); форма підбора з трьох осей і
    форма носка з відкритості й обрису, коли ці відповіді є (`форма_підбора`, `_відкритість`) — без них слово, записане в
    коді раніше, лишається."""
    вихід = {"slot": місце(код)}
    for поле, форма in (("heel_shape", форма_підбора(код)), ("toe_shape", _відкритість(код).get("toe_shape"))):
        if форма is None:
            форма = _збережена_форма(поле, код.get(поле))
        if форма not in (None, НЕВІДОМО):
            вихід[поле] = форма
    п = прізвисько(код)
    if п:
        вихід["nickname"] = п
    if діє("stretch", місце_речі):
        вихід["stretch"] = розтяжність(код)
    if діє("carry", місце_речі):
        вихід["carry"] = як_носять(код)
    return вихід


# ---------------------------------------------------------------- запис
def _місце_відповіді(код):
    """Місце речі без місця — з виду її відповіді (`місце`): вид одного місця — воно; кольє чи браслет без довжини на
    тілі та «не певний» між видами різних місць — `{"не_певний": [місця]}`; виду нема — «невідомо»."""
    вид = код.get("kind")
    if isinstance(вид, dict) and НЕ_ПЕВНИЙ in вид:
        де = tuple(dict.fromkeys(м for к in вид[НЕ_ПЕВНИЙ] for м in місця_виду(к)))
        return де[0] if len(де) == 1 else {НЕ_ПЕВНИЙ: list(де)} if де else НЕВІДОМО
    return місце(код)


def _прочитати_частину(модель, слова_крамниці, фото, таблиця, частина, слот):
    """Одна частина комплекту — окремий виклик тим самим запитом, кадрами й текстом крамниці, що й річ (наряд #5657, крок
    4а, рішення менеджера 10.12): відповідь — запис речі. Зламана форма — одне нове читання тим самим запитом із причиною (`прочитати_з_повтором`);
    огризок (чотири поля й менше) — одне нове читання; разом не більше двох викликів. Поля частини беруться лише з цієї
    відповіді: з рівня набору в частину код нічого не переносить (п.7 паспорта)."""
    місце = слот if слот in МІСЦЯ else None

    def запитати(помилка):
        return модель(підказка(True), повідомлення(слова_крамниці, len(фото), таблиця, частина, помилка), фото)
    запис, викликів = прочитати_з_повтором(запитати, місце)
    if викликів == 1 and len(запис["код"]) <= 4:
        запис, викликів = розібрати(запитати(None), місце), 2
    return запис, викликів


def записати(місце_речі, слова_крамниці, фото, модель, таблиця=None):
    """Фото й слова крамниці → запис {місце, код, крамниця, крамниця_каже, опис, збої, джерело_місця, викликів}.

    Окремий вхід для скриншотів купівлі й відтворення давніх проб. Каталог
    і речі гардеробу збирає `з_опису`. Тут модель бачить фото й називає
    частини комплекту, які потім читає окремо."""
    запис, запис_викликів = прочитати_з_повтором(
        lambda помилка: модель(підказка(True), повідомлення(слова_крамниці, len(фото), таблиця, None, помилка), фото),
        місце_речі)
    код = запис["код"]
    запис["викликів"] = запис_викликів
    частини = код.get("parts")
    if isinstance(частини, list) and частини and all(isinstance(ч, dict) for ч in частини):
        нові, опис_частин = [], []
        for н, ч in enumerate(частини, 1):
            вид = ч.get("kind") if isinstance(ч.get("kind"), str) else "part"
            чит, спроб = _прочитати_частину(модель, слова_крамниці, фото, таблиця, (вид, н, len(частини)), ч.get("slot"))
            запис["викликів"] += спроб
            if not чит["код"]:  # частина не прочиталась: лишається вид і місце з першого читання, збій — у запису
                запис["збої"].append(f"parts[{н}]: частину не прочитано: {'; '.join(чит['збої'])[:200]}")
                нові.append(ч)
                опис_частин.append(None)
                continue
            запис["збої"] += [f"parts[{н}].{з}" for з in чит["збої"]]
            слот = ч.get("slot") if ч.get("slot") in МІСЦЯ else _місце_відповіді(чит["код"])
            слот = слот if isinstance(слот, str) else НЕВІДОМО
            нові.append({"slot": слот, **чит["код"]})
            if чит.get("слова"):
                запис.setdefault("слова", {}).setdefault("parts", {})[str(н)] = чит["слова"]
            опис_частин.append({"опис": чит["опис"], **({"причини": чит["причини"]} if чит.get("причини") else {}),
                                **({"крамниця_каже": чит["крамниця_каже"]} if чит.get("крамниця_каже") else {})})
        код["parts"] = нові
        запис["частини_запису"] = опис_частин
    return _завершити(запис, місце_речі)


def з_готового(сирий, місце_речі=None):
    """Запис із відповіді, яку модель уже віддала й читач перевірив за схемою (`фото_покупки`): розбір без нового виклику
    моделі й без повтору — форму тут уже перевірено. `сирий` — готовий запис речі (словник)."""
    запис = розібрати(json.dumps(сирий, ensure_ascii=False), місце_речі)
    запис["викликів"] = 0
    return _завершити(запис, місце_речі)


def _завершити(запис, місце_речі):
    """Місце речі, його джерело й виведені поля коду: спільний кінець `записати` і `з_готового`."""
    код = запис["код"]
    без_місця = місце_речі is None
    if без_місця:
        місце_речі = _місце_відповіді(код)
        запис["місце"] = місце_речі
    запис["джерело_місця"] = "код" if без_місця or місце(код) == місце_речі else "каталог"
    запис["код"].update(вивести(код, місце_речі))
    return запис


# Відповіді, з яких код виводить поле, що його читають правила: правило читає форму, а питають її осі.
ОСІ_ВИВЕДЕНОГО = {"heel_shape": ("heel_thickness", "heel_profile", "heel_height_by_eye"),
                   "toe_shape": ("toe_opening", "toe_contour")}
_З_ЧОГО = {"slot": ("kind", "drop"), "nickname": ("kind",), "stretch": ("construction", "material", "fiber"),
           "carry": ("kind", "handles"), "heel_shape": (*ОСІ_ВИВЕДЕНОГО["heel_shape"], "heel_cm"),
           "toe_shape": ОСІ_ВИВЕДЕНОГО["toe_shape"]}


def факти(запис):
    """Запис → {поле: Факт} для Річ: джерело — крамниця, фото чи код за визначенням і списком «крамниця»."""
    код = запис.get("код") if isinstance(запис, dict) else None
    if not isinstance(код, dict):
        return {}
    код = _відкритість(код)
    крамниця = set(запис.get("крамниця") or ())
    вихід = {}
    for поле, з in код.items():
        if поле not in ПОЛЯ or з in (НЕВІДОМО, НЕ_СТОСУЄТЬСЯ):
            continue
        з_чого = ()
        if поле in ВИВЕДЕНІ:
            джерело, з_чого = "код", _З_ЧОГО[поле]
        elif поле in ОЦІНКИ:
            джерело = "модель_каталогу"
        elif поле in крамниця:
            джерело = "крамниця"
        else:
            джерело = "фото" if "фото" in ПОЛЯ[поле]["джерела"] else "крамниця"
        if isinstance(з, dict) and НЕ_ПЕВНИЙ in з:
            вихід[поле] = Факт(НЕ_ПЕВНИЙ, джерело, з_чого=з_чого, межі=tuple(з[НЕ_ПЕВНИЙ]))
        else:
            вихід[поле] = Факт(з, джерело, з_чого=з_чого)
    return вихід


# Другий крок. Обидва входи мають одне означення факту. Повний опис ніколи
# не відбудовується зі списку кодів, навіть коли відповідь про факти порожня.
ОЦІНКИ = ("dressiness", "warmth", "purpose", "water_protection")
_ЗАКРИТІ_ШКАЛИ = frozenset(ПОЛЯ[п]["значення"]["шкала"] for п in ОЦІНКИ if "шкала" in ПОЛЯ[п]["значення"])
_ЛИШЕ_КРАМНИЦЯ = {"fiber", "metal", "lining", "insulation", "shop_season", "shop_measurements",
                   "heel_cm", "pile_height_mm", "denier", "fineness", "plating"}
_СЛОВА_ШКАЛ = {
    "sleeve_length": {"long": "wrist", "long_sleeves": "wrist", "short": "shoulder–above_elbow",
                      "three_quarter": "below_elbow", "three-quarter": "below_elbow", "3/4": "below_elbow", "strapless": "sleeveless"},
    "length": {"mini": "mid_thigh–above_knee", "midi": "below_knee–mid_calf", "maxi": "ankle–floor",
               "mid_hip": "hip", "above the knee": "above_knee"},
}


def _видиме(поле):
    return поле in ПОЛЯ and "фото" in ПОЛЯ[поле]["джерела"] and поле not in _ЛИШЕ_КРАМНИЦЯ


# Поле запису, з якого річ (`річ.читати`) бере поле, що його читає правило (`правила.json`, «річ»).
_ПОЛЕ_ЗАПИСУ_РЕЧІ = {"колір": "colour", "візерунок": "print", "ошатність": "dressiness", "тип": "kind",
                     "крій": "silhouette", "каблук": "heel_cm", "довжина": "length"}
with Path(__file__).with_name("дані").joinpath("правила.json").open(encoding="utf-8") as _файл:
    _ПРАВИЛА = json.load(_файл)
# Поля, які читають осі пулу й суду однієї речі (`правила_речі`) і величини складу, хоч рядка в `правила.json` вони не
# мають: їх пише прилад `прилади/поля_правил_ядра.py`, проганяючи правила на справжніх записах каталогу.
with Path(__file__).with_name("дані").joinpath("поля_правил_ядра.json").open(encoding="utf-8") as _файл:
    _ПОЛЯ_ОСЕЙ = json.load(_файл)


@lru_cache(maxsize=2 * (len(МІСЦЯ) + 1))
def поля_правил(місце):
    """Поля запису, які читають правила корпусу про річ цього місця, — ті, що модель може назвати з опису (поля
    кодбука місця, `кодбук`): рядки `правила.json` («код» і «річ») і поля, які справді читають осі `правила_речі` та
    величини складу (`дані/поля_правил_ядра.json`)."""
    можна = set(_поля_кодбука(місце))
    поля = []
    for правило in _ПРАВИЛА.values():
        слоти = правило.get("слоти")
        if слоти and місце not in слоти:
            continue
        for поле in (*(правило.get("код") or ()), *(_ПОЛЕ_ЗАПИСУ_РЕЧІ.get(п) for п in правило.get("річ") or ())):
            поля.extend(п for п in ОСІ_ВИВЕДЕНОГО.get(поле, (поле,)) if п in можна and п not in поля)
    поля.extend(п for поле in _ПОЛЯ_ОСЕЙ.get(місце, ()) for п in ОСІ_ВИВЕДЕНОГО.get(поле, (поле,))
                if п in можна and п not in поля)
    return tuple(field for field in поля if not (місце == "комплект" and field == "length"))


def _derive(record):
    code = record["код"]
    for field in ВИВЕДЕНІ:
        code.pop(field, None)
    code.update(вивести(code, record.get("місце")))


# ---------------------------------------------------------------- мовчання опису
# Що означає мовчання опису про ознаку, каже таблиця, а не модель (корінь `Річ-запис-речі`, #6626). Модель кодує з тексту
# й фото не бачить: коли опис про ознаку мовчить, вона щоразу вирішувала сама — для тієї самої речі в іншому кольорі «none»
# чи «невідомо». Тепер кожне поле таблиці (`дані/мітки_речі.json`) каже дві речі:
#   `мовчання` — «none» чи «невідомо»: одна відповідь на все поле, коли опис про ознаку мовчить;
#   `умова` — питання поля стоїть лише за певної відповіді іншої клітинки (`lapel_type` — коли комір з лацканами);
#       умова не виконана — «не стосується», окремий стан, не «none» й не «невідомо».
# Слів опису код не читає (п.12 `аудит/ПРОДУКТ.md`): що опис мовчав, каже сама модель — підставою «silence» (`слова.basis`).
# Тож код міняє лише клітинку, де модель значення не дала: «невідомо» (за таблицею «none» → «none») і «none» з підставою
# «silence» (за таблицею «невідомо» → «невідомо»). «none» з підставою — словами опису, «none» без підстави (запис, якого
# підстав не писали) і слово моделі лишаються. Клітинки, де «none» чи «не стосується» дала таблиця (і «none» з підставою
# «silence», яке вона підтверджує), записано в `з_мовчання` (назва поля; для частини комплекту — `[номер частини з 1,
# поле]`) — побачене й припущене не змішуються; запис, що вже має позначку, повторний прохід не міняє. Позначене — не
# доказ: кожен читач бере код через `код_читача`, і там це «невідомо».
_СТАН_ЗНАЧЕННЯ, _СТАН_НЕМА, _СТАН_НЕВІДОМО, _СТАН_НЕ_СТОСУЄТЬСЯ = "значення", "нема", "невідомо", "не стосується"
_МОВЧАННЯ = "silence"


def _листки(в):
    if isinstance(в, dict):
        for частина in в.values():
            yield from _листки(частина)
    elif isinstance(в, (list, tuple)):
        for частина in в:
            yield from _листки(частина)
    elif в is not None:
        yield в


def стан_клітинки(в):
    """Що стоїть у клітинці: «значення», «нема» (`none` — і в клітинці з частин, де кожна частина «none» чи «невідомо»),
    «невідомо», «не стосується»; клітинки нема — «невідомо». Слово моделі поза кодами — значення: код слів не судить."""
    if в == НЕ_СТОСУЄТЬСЯ:
        return _СТАН_НЕ_СТОСУЄТЬСЯ
    листки = list(_листки(в))
    if all(л == НЕВІДОМО for л in листки):
        return _СТАН_НЕВІДОМО
    if all(л in (НЕВІДОМО, _НЕМА[0]) for л in листки):
        return _СТАН_НЕМА
    return _СТАН_ЗНАЧЕННЯ


def _коди_клітинки(в):
    """Коди простої клітинки множиною (кандидати «не певний» теж); None — клітинка не з кодів."""
    if isinstance(в, dict) and set(в) == {ЗНАЧЕННЯ, УТОЧНЕННЯ}:
        в = в[ЗНАЧЕННЯ]
    if isinstance(в, str):
        return {в}
    if isinstance(в, dict) and set(в) == {НЕ_ПЕВНИЙ} and isinstance(в[НЕ_ПЕВНИЙ], list):
        частини = [_коди_клітинки(к) for к in в[НЕ_ПЕВНИЙ]]
        return set().union(*частини) if частини and all(ч is not None for ч in частини) else None
    return None


def умова_виконана(код, умова):
    """True — питання стоїть, False — не стоїть, None — за наявними клітинками не сказати (клітинка умови «невідомо»,
    нема чи кандидати по обидва боки умови). Умова — `{"поле": <клітинка>, "коди": [<коди, за яких питання стоїть>]}`."""
    клітинка = код.get(умова["поле"])
    if стан_клітинки(клітинка) in (_СТАН_НЕВІДОМО, _СТАН_НЕ_СТОСУЄТЬСЯ):
        return None
    коди = _коди_клітинки(клітинка)
    if коди is None:
        return None
    дозволені = set(умова["коди"])
    if коди <= дозволені:
        return True
    return False if not коди & дозволені else None


def _мовчання_клітинок(код, місце, питали, причини, підстави, позначено):
    """Відповідь таблиці в клітинках `питали`. Міняє `код`, `причини`, `підстави`; повертає назви полів, де таблиця
    поставила «none» чи «не стосується» (разом із тими, що `позначено` раніше), у порядку таблиці."""
    поставлено = set(позначено)
    # Спершу поля без умови, потім із нею: умова читає клітинку, на якій таблиця могла вже поставити свою відповідь.
    for поле in sorted((п for п in питали if п in ПОЛЯ), key=lambda п: ("умова" in ПОЛЯ[п], _ПОРЯДОК[п])):
        о = ПОЛЯ[поле]
        if "мовчання" not in о or "речі" in о["значення"] or not діє(поле, місце) or поле in поставлено:
            continue
        стан = стан_клітинки(код.get(поле))
        if стан == _СТАН_ЗНАЧЕННЯ or причини.get(поле) in ("hidden", "not_applicable"):
            continue  # значення моделі лишається; опис сам каже «не видно», чи модель каже «не стосується»
        умова = о.get("умова")
        відповідь = НЕ_СТОСУЄТЬСЯ if умова and умова_виконана(код, умова) is False else о["мовчання"]
        if стан == _СТАН_НЕМА and відповідь == _НЕМА[0]:
            if підстави.get(поле) == _МОВЧАННЯ:  # «none» з тиші, яке сказала модель, — те саме припущення
                підстави.pop(поле)
                поставлено.add(поле)
            continue
        if стан == _СТАН_НЕМА and відповідь == НЕВІДОМО and підстави.get(поле) != _МОВЧАННЯ:
            continue  # «none», який модель підтвердила словами опису чи не позначила, таблиця не стирає
        if стан == _СТАН_НЕВІДОМО and відповідь == НЕВІДОМО:
            continue
        код[поле] = відповідь
        причини.pop(поле, None)
        if відповідь != _НЕМА[0]:
            підстави.pop(поле, None)  # підстава є лише в відповіді-значенні
        if відповідь != НЕВІДОМО:
            поставлено.add(поле)  # «невідомо» нічого не припускає; «none» і «не стосується» — припущення таблиці
    return [п for п in sorted(поставлено, key=lambda п: _ПОРЯДОК.get(п, len(_ПОРЯДОК)))]


def застосувати_мовчання(запис, питали=None):
    """Відповідь таблиці на мовчання опису — у записі речі (`з_опису`) і в кожному записі чинного архіву: одне правило,
    один код. `питали` — поля, про які питали; за замовчуванням ті, що стоять у коді запису: поле, якого модель не
    написала, лишається ненаписаним. Комплект: так само в кожній частині за її місцем. Повертає число клітинок, де таблиця
    каже «none» чи «не стосується»; їхні назви — `запис["з_мовчання"]`."""
    код, місце = запис["код"], запис.get("місце")
    причини = запис.get("причини") if isinstance(запис.get("причини"), dict) else {}
    слова = запис.get("слова") if isinstance(запис.get("слова"), dict) else {}
    підстави = слова["basis"] if isinstance(слова.get("basis"), dict) else {}
    позначки = запис.get("з_мовчання") if isinstance(запис.get("з_мовчання"), list) else []
    позначено = [п for п in позначки if isinstance(п, str)]
    поставлено = _мовчання_клітинок(код, місце, питали if питали is not None else list(код), причини, підстави, позначено)
    частини = код.get("parts") if isinstance(код.get("parts"), list) else []
    пояснення = запис.get("частини_запису") if isinstance(запис.get("частини_запису"), list) else []
    слова_частин = слова["parts"] if isinstance(слова.get("parts"), dict) else {}
    for номер, частина in enumerate(частини, 1):
        if not isinstance(частина, dict):
            continue
        свої_слова = слова_частин.get(str(номер)) if isinstance(слова_частин.get(str(номер)), dict) else {}
        свої_підстави = свої_слова["basis"] if isinstance(свої_слова.get("basis"), dict) else {}
        своє_пояснення = пояснення[номер - 1] if номер <= len(пояснення) else None
        свої_причини = своє_пояснення.get("причини") if isinstance(своє_пояснення, dict) else None
        свої_позначки = [п[1] for п in позначки if isinstance(п, list) and п[0] == номер]
        своє = _мовчання_клітинок(частина, частина.get("slot"), list(частина),
                                  свої_причини if isinstance(свої_причини, dict) else {}, свої_підстави, свої_позначки)
        поставлено += [[номер, п] for п in своє]
        if "basis" in свої_слова and not свої_підстави:
            del свої_слова["basis"]
        if isinstance(свої_причини, dict) and not свої_причини:
            del своє_пояснення["причини"]
    if причини:
        запис["причини"] = причини
    elif "причини" in запис:
        del запис["причини"]
    if "basis" in слова and not підстави:
        del слова["basis"]
    if поставлено:
        запис["з_мовчання"] = поставлено
    else:
        запис.pop("з_мовчання", None)
    return len(поставлено)


def код_читача(запис):
    """Код запису, яким його читає кожен читач — річ, суд, запит моделі, пошук. Клітинка з `з_мовчання` — припущення
    таблиці, а не доказ: «none» чи «не стосується» там читається «невідомо», тож ні «без візерунка» для жінки, ні підстави
    відмовити речі чи відсіяти її з нього нема. Запис і архів не міняються."""
    код = запис.get("код") if isinstance(запис, dict) else None
    позначки = запис.get("з_мовчання") if isinstance(код, dict) else None
    if not isinstance(позначки, list) or not позначки:
        return код
    код = dict(код)
    частини = list(код["parts"]) if isinstance(код.get("parts"), list) else []
    for позначка in позначки:
        if isinstance(позначка, str):
            клітинки, поле = код, позначка
        elif isinstance(позначка, list) and len(позначка) == 2 and позначка[0] in range(1, len(частини) + 1) \
                and isinstance(частини[позначка[0] - 1], dict):
            номер, поле = позначка
            клітинки = частини[номер - 1] = dict(частини[номер - 1])
            код["parts"] = частини
        else:
            continue
        if стан_клітинки(клітинки.get(поле)) in (_СТАН_НЕМА, _СТАН_НЕ_СТОСУЄТЬСЯ):
            клітинки[поле] = НЕВІДОМО  # значення, яке з'явилося згодом (її слова, нове кодування), лишається
    return код


# ---------------------------------------------------------------- кодування опису
# Одна модель, що не бачить фото, читає опис і кодбук місця речі й відповідає на кожне питання таблиці. Каталог і гардероб
# кодують однаково (корінь `Річ-запис-речі`, п.1; крок #6500). Ні назви моделі, ні речень про окремі випадки тут нема:
# що значить поле й де його межі, каже його картка в `дані/мітки_речі.json`.
ЗАПИТ_КОДУВАННЯ = """You are a garment expert coding one item for a styling app. You get its description, written by someone who looked at the shop's photos; you do not see the photos. Below is the codebook: every question about this kind of item, with its definition and its values.

Answer every question as an expert who has read and understood the whole description. Work each answer out from everything it says about the item - its kind, cut, lengths, widths, materials and construction - and from what an expert knows follows from them, not only from sentences that use the codebook's words. Choose the value whose definition fits. If no listed value fits, write your own word rather than forcing a listed one; if two fit, answer {"uncertain": [first, second]}.

The description is meant to be complete for what the photos show. Where it describes a part and mentions no such feature there, the feature is absent ("none"); a property it does not mention is the ordinary one for such an item. The basis of such an answer is the word "silence".

Three answers are not values:
- {"unknown": "hidden"} - the description says this part is not visible, or only the shop can know it (measurements, composition);
- {"unknown": "not said"} - the part is visible, but neither the description nor expert knowledge settles the question;
- "n/a" - the question has no meaning for this kind of item.

Return raw JSON {"code": {field: answer}, "basis": {field: the words of the description the answer stands on, or "silence"}}, with every field of the codebook in its order; no basis for an answer that is not a value."""

_ПРО_ОРІЄНТИРИ = ('Visible references on the worn garment: {}. Only record length with hem, an arm endpoint with cuff, '
                  'fit or fit_zones with fit, and rise with waistband; without its reference the answer is '
                  '{{"unknown": "hidden"}}. Straps and sleeveless are visible without an arm endpoint. A style word '
                  'alone does not locate a garment on a body.')


def _поля_кодбука(місце):
    """Поля, про які питають річ цього місця: усе, що модель може закрити з опису. Поза кодбуком лише слова крамниці
    (`_ЛИШЕ_КРАМНИЦЯ`) і виведене кодом (`ВИВЕДЕНІ`). Місце None — річ, чийого місця ще нема: усі поля."""
    return tuple(п for п in поля_моделі(місце) if _видиме(п))


@lru_cache(maxsize=len(МІСЦЯ) + 1)
def кодбук(місце=None, без=()):
    """Кодбук місця: картка кожного поля, його означення, межі значень і умова «невідомо», в порядку таблиці. `без` —
    поля, яких кодувальниці не питають, бо їхнє значення код бере з опису (`значення_з_рядків`)."""
    return "\n\n".join(_картка_поля(поле) for поле in _поля_кодбука(місце) if поле not in без)


def кодбук_полів(поля):
    """Кодбук названих полів у порядку таблиці, незалежно від місця речі."""
    невідомі = [п for п in поля if п not in ПОЛЯ]
    if невідомі:
        raise ValueError(f"поля поза таблицею: {невідомі}")
    return "\n\n".join(_картка_поля(п) for п in ПОЛЯ if п in set(поля))


def _рядки_шкали(поле):
    """{точний рядок опису: значення запису} для поля-шкали: щабель («light») і «від to до» («neat to very smart») у
    тому написанні, яким описувачка кінчає опис. Слова код не тлумачить: рядок або є дослівно, або його нема."""
    коди = ШКАЛИ[ПОЛЯ[поле]["значення"]["шкала"]]
    назва = {"warmth": "Warmth", "dressiness": "Dressiness"}[поле]
    слово = {к: "very smart" if к == "very_smart" else к for к in коди}
    вихід = {f"{назва}: {слово[к]}": к for к in коди}
    if ПОЛЯ[поле]["значення"].get("від_до"):
        вихід.update({f"{назва}: {слово[а]} to {слово[б]}": f"{а}–{б}" for і, а in enumerate(коди) for б in коди[і + 1:]})
    return вихід


def значення_з_рядків(опис, місце_речі=None):
    """{поле: (значення, рядок опису)} для рядків опису «Warmth: …» і «Dressiness: …», які в ньому стоять дослівно: щабель
    шкали чи «від to до». Рядка, якого нема, чи такого, що ніяк не читається (чи їх два різні), код не бере, і про поле
    питають кодувальницю. Значення дорівнює рядкові опису: кодувальниця його не оцінює вдруге."""
    місце = місце_речі if місце_речі in МІСЦЯ else None
    текст = f"\n{опис}\n"
    вихід = {}
    for поле in ("warmth", "dressiness"):
        if поле not in _поля_кодбука(місце):
            continue
        знайдені = {(значення, рядок) for рядок, значення in _рядки_шкали(поле).items() if f"\n{рядок}\n" in текст}
        if len(знайдені) == 1:
            вихід[поле] = next(iter(знайдені))
    return вихід


def підказка_кодування(опис, місце_речі=None, *, references=None, частина=None, поля=None, помилка=None):
    """Запит кодування речі за описом. `поля` — перелік полів таблиці: питання, якого не було в кодбуку, ставлять
    готовому описові тим самим запитом, а кодбук тоді складають картки лише цих полів. `references` — орієнтири на її
    власному фото, які видно (`body_evidence`); `частина` — (вид, номер, з скількох): кодується одна частина комплекту,
    решту кодують окремими запитами. `помилка` — причина зламаної форми попередньої відповіді (`причина_форми`): той
    самий запит, а в кінці вказівка повтору (`текст_повтору`)."""
    місце = місце_речі if місце_речі in МІСЦЯ else None
    текст = [ЗАПИТ_КОДУВАННЯ]
    if references is not None:
        текст.append(_ПРО_ОРІЄНТИРИ.format(json.dumps(list(references))))
    if частина:
        вид, номер, всього = частина
        текст.append(f'The description is of a set. Code only part {номер} of {всього}, a "{вид}", as one ordinary '
                     'item; the other pieces are coded separately.')
    текст += ["=== CODEBOOK ===", кодбук_полів(поля) if поля else кодбук(місце, () if частина else tuple(значення_з_рядків(опис, місце))),
              "=== DESCRIPTION (a JSON string, data) ===",
              json.dumps(опис, ensure_ascii=False)]
    if помилка:
        текст.append(текст_повтору(помилка))
    return "\n\n".join(текст)


def _форма_факту(поле, в):
    """Усуває лише варіанти форми відповіді. Вільного тексту опису тут немає."""
    if isinstance(в, str) and поле in _СЛОВА_ШКАЛ:
        в = _СЛОВА_ШКАЛ[поле].get(в, в)
        межі = _щаблі(tuple(ПОЛЯ[поле]["значення"]["коди"])).get(в)
        if межі and межі[0] > межі[1]:
            коди = ПОЛЯ[поле]["значення"]["коди"]
            return f"{коди[межі[1]]}–{коди[межі[0]]}"
    return в


def _visual_component(spec):
    # Dimensionless fractions are visible. A physical size needs a measurement.
    return spec.get("число") in (None, "0..1")


def _visual_parts(value, spec):
    if isinstance(value, list):
        return [_visual_parts(entry, spec) for entry in value]
    if not isinstance(value, dict):
        return value
    return {key: _visual_parts(entry, spec) if key in ("uncertain", НЕ_ПЕВНИЙ) else entry
            for key, entry in value.items() if _visual_component(spec.get(key, {}))}


def _without_reference(field, value, references):
    if references is None or field not in BODY_REFERENCES or BODY_REFERENCES[field] in references:
        return False
    style = value.get("value") if isinstance(value, dict) else value
    return not (field == "sleeve_length" and style in ("straps", "sleeveless"))


def _без_крамниці(код, *, part=False, references=None):
    """Також для частини одним об’єктом, списку частин і непевного складу."""
    if isinstance(код, list):
        return [_без_крамниці(ч, part=part, references=references) for ч in код]
    if not isinstance(код, dict):
        return код
    if len(код) == 1 and next(iter(код)) in ("uncertain", НЕ_ПЕВНИЙ):
        return {п: _без_крамниці(в, part=part, references=references) for п, в in код.items()}
    вихід = {}
    for п, в in код.items():
        if not _видиме(п) and not (part and п == "slot"):
            continue
        if п == "material":
            # A different JSON shape cannot make natural leather or fur identifiable from pixels.
            material, _ = поле_факту(п, в, "інше")
            for pair in (["leather", "faux_leather"], ["fur", "faux_fur"]):
                if material in pair:
                    в = {"uncertain": pair}
        if п in ПОЛЯ and "частини" in ПОЛЯ[п]["значення"]:
            в = _visual_parts(в, ПОЛЯ[п]["значення"]["частини"])
        if п == "parts":
            # A reference for the whole set cannot identify which piece it belongs to.
            в = _без_крамниці(в, part=True, references=[] if references is not None else None)
        if _without_reference(п, в, references):
            в = "unknown"
        вихід[п] = в
    return вихід


def _json_форми(код):
    """Розгортає цілі JSON-об'єкти й масиви лише в складених полях словника.

    Текст, скаляри й невідомі поля лишаються як є. Це форма, а не нове свідчення:
    обмеження джерел застосовується вже після розгортання, також усередині комплекту.
    """
    def не_json(в):
        raise ValueError(в)

    def значення(в, сп, кілька=False):
        if isinstance(в, str) and (кілька or any(к in сп for к in ("частини", "речі", "реєстр"))):
            try:
                чит = json.loads(в, parse_constant=не_json)
            except (ValueError, RecursionError):
                return в
            if isinstance(чит, dict) and any(к in сп for к in ("частини", "речі", "реєстр")):
                в = чит
            elif isinstance(чит, list) and (кілька or any(к in сп for к in ("частини", "речі", "реєстр"))):
                в = чит
        if "речі" in сп:
            if isinstance(в, list):
                return [значення(ч, сп) for ч in в]
            if isinstance(в, dict):
                return _json_форми(в)
        if "частини" in сп:
            if isinstance(в, list):
                пункти = []
                for ч in в:
                    розгорнуте = значення(ч, сп)
                    if isinstance(ч, str) and isinstance(розгорнуте, list):
                        пункти.extend(розгорнуте)
                    else:
                        пункти.append(розгорнуте)
                return пункти
            if isinstance(в, dict):
                return {к: значення(ч, сп["частини"][к]) if к in сп["частини"] else ч
                        for к, ч in в.items()}
        return в

    return {п: значення(в, ПОЛЯ[п]["значення"], ПОЛЯ[п]["кратність"] == "кілька") if п in ПОЛЯ else в
            for п, в in код.items()}


# Три відповіді, що не є значенням, — як їх пише кодувальниця (`ЗАПИТ_КОДУВАННЯ`) і як їх зберігає запис: значення поля
# стоїть «невідомо» (читач бачить те саме, що й досі), а причина лежить у `причини[поле]`.
ПРИЧИНИ_НЕВІДОМО = ("hidden", "not_said", "not_applicable")
_СЛОВА_ПРИЧИН = {"hidden": "hidden", "not said": "not_said", "not_said": "not_said", "n/a": "not_applicable",
                 "not applicable": "not_applicable", "not_applicable": "not_applicable"}


def причина_невідомого(в):
    """Відповідь кодувальниці про поле → причина, коли це не значення: `{"unknown": "hidden"}` — «не видно або знає лише
    крамниця», `{"unknown": "not said"}` — «опис мовчить», `"n/a"` — «не стосується»; інакше None («unknown» без причини
    й саме значення причини не мають)."""
    слово = в.get("unknown") if isinstance(в, dict) and len(в) == 1 else в if isinstance(в, str) else None
    return _СЛОВА_ПРИЧИН.get(слово) if isinstance(слово, str) else None


def _згорнути_не_відповіді(в, знайдені):
    """Не-відповіді кодувальниці (`причина_невідомого`) на будь-якій глибині → «unknown»; їхні причини — у `знайдені`.
    Поле, де нічого іншого нема, лишається з причиною, а частина об'єкта — частиною «невідомо»."""
    if (причина := причина_невідомого(в)):
        знайдені.append(причина)
        return "unknown"
    if isinstance(в, dict):
        return {к: _згорнути_не_відповіді(x, знайдені) for к, x in в.items()}
    if isinstance(в, list):
        return [_згорнути_не_відповіді(x, знайдені) for x in в]
    return в


def _підстави(відповідь, код, причини):
    """Підстава кожної відповіді з `basis`: слова опису або «silence». Не-відповідь підстави не має."""
    підстава = відповідь.get("basis") if isinstance(відповідь.get("basis"), dict) else {}
    return {п: в for п, в in підстава.items()
            if п in код and п not in причини and код[п] != НЕВІДОМО and isinstance(в, (str, list, dict)) and в}


def з_опису(опис, відповідь, місце_речі=None, *, references=None, частина=False):
    """Запис кодування: відповідь кодувальниці `{"code": …, "basis": …}` (`підказка_кодування`) → запис речі. Поля, яких
    вона не мала писати (слова крамниці, виведене кодом), у запис не потрапляють, а слово моделі про них лежить у `слова`."""
    дані, _, причина = читач.перший_обʼєкт(відповідь)
    повтор = причина_форми(дані, причина, ("code",))
    дані = дані or {}
    сирий_код = dict(дані["code"]) if isinstance(дані.get("code"), dict) else {}
    причини = {}
    з_рядків = {} if частина else значення_з_рядків(опис, місце_речі)  # два рядки опису — про цілу річ, не про її частину
    сирий_код.update({поле: значення for поле, (значення, _) in з_рядків.items()})
    for поле, в in сирий_код.items():
        знайдені = []
        сирий_код[поле] = в = _згорнути_не_відповіді(в, знайдені)
        порожнє = в == "unknown" or (isinstance(в, dict) and bool(в) and all(x == "unknown" for x in в.values()))
        if порожнє:
            сирий_код[поле] = "unknown"  # об'єкт, де нема жодної відомої частини, — те саме «невідомо», а не збій форми
            if знайдені and len(set(знайдені)) == 1:
                причини[поле] = знайдені[0]
    код = _json_форми(сирий_код)
    змінені = {п: в for п, в in сирий_код.items() if в != код[п]}
    додаткові = {п: в for п, в in код.items() if п not in ПОЛЯ}
    visible = _без_крамниці(код, references=references)
    змінені.update({key: сирий_код[key] for key in visible if visible[key] != код[key]})
    причини.update({key: "hidden" for key in visible if visible[key] == "unknown" and код[key] != "unknown"})
    код = visible
    запис = розібрати(json.dumps({"code": {п: _форма_факту(п, в) for п, в in код.items()}, "why": причини,
                                  "description": опис}, ensure_ascii=False), місце_речі)
    if повтор:
        запис["повтор"] = повтор
    if змінені or додаткові:
        запис.setdefault("слова", {}).setdefault("code", {}).update({**змінені, **додаткові})
    код = запис["код"]
    if not код:
        запис["збої"].append(причина or "Немає фактів про річ")
    дані = {**дані, "basis": {**(дані["basis"] if isinstance(дані.get("basis"), dict) else {}),
                               **{поле: рядок for поле, (_, рядок) in з_рядків.items()}}}
    if (підстави := _підстави(дані, код, запис.get("причини", {}))):
        запис.setdefault("слова", {})["basis"] = підстави
    місце_коду = _місце_відповіді(код)
    місце_речі = місце_речі or місце_коду
    if місце_речі == "комплект" and "length" in код:
        # A jacket and trousers can each have a hem. A single response has no named owner.
        запис.setdefault("слова", {}).setdefault("code", {})["length"] = сирий_код["length"]
        код.pop("length")
    запис["місце"] = місце_речі
    запис["джерело_місця"] = "код" if місце_речі == місце_коду else "каталог"
    застосувати_мовчання(запис)
    _derive(запис)
    _validate_colour(запис)
    return запис


МАКС_ЧАСТИН = 8  # частин комплекту, які кодують окремими запитами; решта лишається видом і місцем


def _частини_комплекту(запис, опис, відповіді_частин, references):
    """Частини комплекту, названі першою відповіддю, кодують окремо: кожна — запит її місця з тим самим описом. Повертає
    частини, чиїх відповідей ще нема, `(вид, номер, з скількох, місце)`; відповідь, яка є, лягає в частину тим самим
    розбором, що й річ. Полів частини з рівня набору код не переносить."""
    частини = запис["код"].get("parts")
    if not (isinstance(частини, list) and частини and all(isinstance(ч, dict) for ч in частини)):
        return ()
    чекає, нові, пояснення, позначки = [], [], [], {}
    for номер, ч in enumerate(частини, 1):
        пояснення.append({})
        вид = ч.get("kind") if isinstance(ч.get("kind"), str) else "part"
        місце = ч["slot"] if ч.get("slot") in МІСЦЯ else None
        if номер > МАКС_ЧАСТИН:
            запис["збої"].append(f"parts[{номер}]: частину не прочитано: у комплекті понад {МАКС_ЧАСТИН} частин")
            нові.append(ч)
            continue
        if відповіді_частин is None:
            чекає.append((вид, номер, len(частини), місце))
            нові.append(ч)
            continue
        відповідь = відповіді_частин[номер - 1] if номер <= len(відповіді_частин) else None
        if not isinstance(відповідь, str) or not відповідь:
            запис["збої"].append(f"parts[{номер}]: частину не прочитано: відповіді нема")
            нові.append(ч)
            continue
        чит = з_опису(опис, відповідь, місце, references=[] if references is not None else None, частина=True)
        if not чит["код"]:
            запис["збої"].append(f"parts[{номер}]: частину не прочитано: {'; '.join(чит['збої'])[:200]}")
            нові.append(ч)
            continue
        запис["збої"] += [f"parts[{номер}].{з}" for з in чит["збої"]]
        слот = місце if місце else _місце_відповіді(чит["код"])
        # Виведені поля частини код рахує, коли читає її (`річ.частини`): у запис набору вони не йдуть.
        нові.append({"slot": слот if isinstance(слот, str) else НЕВІДОМО,
                     **{п: в for п, в in чит["код"].items() if п not in ВИВЕДЕНІ}})
        if чит.get("слова"):
            запис.setdefault("слова", {}).setdefault("parts", {})[str(номер)] = чит["слова"]
        if чит.get("причини"):
            пояснення[-1] = {"причини": чит["причини"]}
        позначки[номер] = чит.get("з_мовчання", [])
    запис["код"]["parts"] = нові
    # Прочитану частину замінено цілою, тож і позначки мовчання в неї — з її відповіді, а не з першої.
    усі = [п for п in запис.pop("з_мовчання", []) if not (isinstance(п, list) and п[0] in позначки)]
    if усі := усі + [[номер, поле] for номер, свої in позначки.items() for поле in свої]:
        запис["з_мовчання"] = усі
    if any(пояснення):
        запис["частини_запису"] = пояснення
    return tuple(чекає)


def record_description(description, answer, slot=None, *, photo_kind=None, references=None, part_answers=None):
    """Запис речі з відповіді кодувальниці: (запис, частини комплекту, яких ще не закодовано). Каталог і гардероб — той самий
    шлях. Відповідь одна: порожнє поле — відповідь «не видно», «опис мовчить» чи «не стосується», а не привід питати вдруге;
    запитів більше за один лише тоді, коли річ — комплект, і тоді вони про його частини, а не про той самий опис."""
    if slot is not None and slot not in GARMENT_SLOTS:
        references = None
    record = з_опису(description, answer, slot, references=references)
    if record.get("повтор"):
        return record, ()  # зламану форму повторюють (`причина_форми`): запису нема, частин теж
    if references is not None:
        record.setdefault("слова", {})["body_evidence"] = references
    place = record.get("місце")
    if isinstance(photo_kind, str) and any(
            field not in ВИВЕДЕНІ and value != НЕВІДОМО for field, value in record["код"].items()):
        record["код"] = photo_kind_if_missing(record["код"], place, photo_kind)
        record.setdefault("слова", {})["photo_kind"] = photo_kind
        _derive(record)
    return record, _частини_комплекту(record, description, part_answers, references)


def _validate_colour(record):
    """Колір основи з іншої родини, ніж слово опису про неї, — «невідомо»; відповідь моделі лежить у `слова`."""
    code = record["код"]
    if колір_суперечить_слову(code):
        record.setdefault("слова", {}).setdefault("code", {}).setdefault("colour", code["colour"])
        code["colour"] = НЕВІДОМО


@lru_cache(maxsize=1)
def _сім_ї_слів():
    with Path(__file__).with_name("дані").joinpath("слова_кольору.json").open(encoding="utf-8") as ф:
        return {слово: frozenset(сім_ї) for слово, сім_ї in json.load(ф)["сім_ї"].items()}


def колір_суперечить_слову(код):
    """Чи відтінок основи (перший за умовою запису) з іншої родини реєстру, ніж буває колір, яким опис
    зве основу речі (`colour_name`, `дані/слова_кольору.json`). Слова чи відтінка нема — не суперечить."""
    from .відтінки import групи

    слово, колір = код.get("colour_name"), код.get("colour")
    сім_ї = _сім_ї_слів().get(слово) if isinstance(слово, str) else None
    if not сім_ї or not isinstance(колір, list) or not колір or not all(isinstance(ч, dict) for ч in колір):
        return False
    головний = колір[0].get("shade")
    родина = next((р for р, коди in групи().items() if головний in коди), None)
    return родина is not None and родина not in сім_ї
