"""Запис речі — один модуль (корінь `Річ-запис-речі`, наряд `Запис-речі-код-виконання`): фото й слова крамниці → код,
стислий рядок і вільний опис.

Визначення — `дані/мітки_речі.json`, згенероване з проєкту `проєкт_коду.yaml` звіту `запис-речі-код` (руками не
правиться). Головне правило кореня: те, що про річ читають код і складання, — код із закритих значень; значення поза
переліком поля в запис не входить (поле стає «невідомо», збій названо), стислий рядок кандидата складається лише з коду,
вільний опис — повний, англійською, його читає стилістка над обраними речами й суддя (наряд `Каталог-прохід-Haiku`,
слово власника 03.12 08:12).

Запис робиться один раз: проходом каталогу окремо від продукту й під час додавання речі в гардероб (`записати`); під
час збирання модель фото речей не читає. Запис — одне читання моделі, один виклик на річ (рішення 03.12 (6)): другого
проходу й зведення полів нема, діапазон шкали «від–до» і «не певний» з кандидатами пише сама модель; колір — коди
відтінку моделі (паспорт `Річ-колір-вимір`: пікселів для кольору речі код не міряє). Підказка — картка місця
(`підказка`), місце — з чинного слота; вид іншого місця модель лише позначає (`джерело_місця` «каталог»). Чотири поля виводить код (`вивести`): місце,
прізвисько, розтяжність, як носять; ошатність і тепло — діапазони «від–до», які пише модель, код їх не виводить.

Значення в коді: код переліку, число, рядок «від–до» шкали, `{"не_певний": [кандидати]}`, «невідомо» (`НЕВІДОМО`),
складене — об'єкт частин (кілька — перелік об'єктів), колір — перелік `{"shade", "share"}`.
Модель пише `unknown` і `{"uncertain": [...]}`; читач зводить їх до станів ядра.
"""
import json
import re
from functools import lru_cache
from math import isclose
from pathlib import Path

from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, Факт

with Path(__file__).with_name("дані").joinpath("мітки_речі.json").open(encoding="utf-8") as _файл:
    ВИЗНАЧЕННЯ = json.load(_файл)

ПОЛЯ = ВИЗНАЧЕННЯ["поля"]
МІСЦЯ = tuple(ВИЗНАЧЕННЯ["місця"])
МІСЦЯ_EN = ВИЗНАЧЕННЯ["місця_en"]
ШКАЛИ = ВИЗНАЧЕННЯ["шкали"]
ВИВЕДЕНІ = tuple(п for п, о in ПОЛЯ.items() if о["джерела"] == ["код"])
_РЯДОК = ВИЗНАЧЕННЯ["рядок"]
_ПОРЯДОК = {п: і for і, п in enumerate(ПОЛЯ)}
_СТАНИ = (НЕВІДОМО, "unknown", "не_стосується")
_НЕМА = ("none",)
_ДЖЕРЕЛА = ("фото", "крамниця")
ВОВНА = ("wool", "cashmere", "alpaca", "mohair", "angora")
ТКАНІ = ("woven", "lace", "mesh", "nonwoven", "braided")


# ---------------------------------------------------------------- визначення
def діє(поле, місце):
    """Чи стосується поле речі цього місця."""
    return поле in ПОЛЯ and місце in ПОЛЯ[поле]["де"]


def поля_моделі(місце):
    """Поля, які модель пише для речі місця, у порядку визначення."""
    return tuple(п for п, о in ПОЛЯ.items() if місце in о["де"] and п not in ВИВЕДЕНІ)


def місця_виду(вид):
    """Місця, у чиєму переліку видів стоїть вид."""
    return tuple(м for м, з in ПОЛЯ["kind"]["значення"]["за_місцем"].items() if вид in з["коди"])


def зведений_вид(вид):
    """Вид від моделі → код виду словника чи None: код він сам; назва, яку покриває один код того самого місця
    (`поля.kind.значення.синоніми` у `дані/мітки_речі.json`: `pumps` → `shoes`, `jeans` → `trousers`), — його код (регістр
    і пробіли не міняють змісту); решта — None. Єдине місце, де синонім виду зводиться до коду."""
    if not isinstance(вид, str):
        return None
    сп = ПОЛЯ["kind"]["значення"]
    ім = "_".join(вид.lower().replace("-", " ").split())
    if any(ім in з["коди"] for з in сп["за_місцем"].values()):
        return ім
    return сп.get("синоніми", {}).get(ім)


# ---------------------------------------------------------------- підказка
СИСТЕМНИЙ = ("You write the code record of one clothing or accessory item from a Ukrainian online shop for a styling "
             "app. The code is read by a program: every value must be one of the codes listed for its field. "
             "Answer with raw JSON only, no code fence, no commentary.")


def _коди_тексту(сп, місце, відступ):
    """Рядки картки: коди поля з англійською межею."""
    if "за_місцем" in сп:
        сп = сп["за_місцем"].get(місце, {"коди": [], "межі": {}})
    if "коди" in сп:
        return [f"{відступ}- {к}: {сп['межі'][к]}" if сп["межі"].get(к) else f"{відступ}- {к}" for к in сп["коди"]]
    if "число" in сп:
        return [f"{відступ}a number ({сп['число']}); between two — {{\"uncertain\": [from, to]}}"]
    if "текст" in сп:
        return [f"{відступ}short text"]
    return []


def _картка_поля(поле, місце):
    о = ПОЛЯ[поле]
    сп = о["значення"]
    форма = "several" if о["кратність"] == "кілька" else "one"
    if сп.get("від_до"):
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
        т.append('A list of parts; each part is an object with "kind" (a kind code of its own slot: '
                 + "; ".join(f"{м}: " + ", ".join(з["коди"]) for м, з in ПОЛЯ["kind"]["значення"]["за_місцем"].items()
                             if м in ("верх", "низ", "сукня", "верхній_шар"))
                 + ") and the fields of that slot that differ from the set as a whole.")
    elif "реєстр" in сп:
        from . import відтінки
        т.append('A list of {"shade": <code>, "share": <0..1>}, the main shade first, at most 4. A shade code is a name '
                 'built from the register\'s own words, "<modifier>_<tone>" (very_dark_blue, light_grayish_blue): the register '
                 "lists the blocks below, but a name of this form is accepted even when that exact pair is not listed — it "
                 "is reduced to the register block of the same tone with that lightness and saturation. Give the name that "
                 "describes the colour you see; do not take the nearest listed block of another tone, and use no other "
                 "words. Modifiers: " + ", ".join(відтінки.МОДИФІКАТОРИ) + ". Blocks by hue family (the tone is the code "
                 "without its modifier) — " + "; ".join(f"{р}: " + ", ".join(к) for р, к in відтінки.групи().items()) + ".")
    elif "частини" in сп:
        т.append(("A list of objects" if форма == "several" else "An object") + " with parts: "
                 + ", ".join(сп["частини"]) + ". Unknown part: \"unknown\".")
        for ч, чсп in сп["частини"].items():
            т.append(f"  {ч}:")
            т += _коди_тексту(чсп, місце, "  ")
    else:
        т += _коди_тексту(сп, місце, "")
    if "за_місцем" in сп:
        # Каталог часом кладе річ не на те місце: вид іншого місця записуємо його кодом — тоді річ проходить ще раз
        # карткою свого місця (`записати`).
        т.append("If the item is not a " + МІСЦЯ_EN.get(місце, місце) + ", write the kind code of its real slot: "
                 + "; ".join(f"{м}: " + ", ".join(з["коди"]) for м, з in сп["за_місцем"].items() if м != місце) + ".")
    return "\n".join(т)


def підказка(місце):
    """Системний текст запису речі місця — спільний для всіх речей місця (префікс для кешу моделі)."""
    в = ВИЗНАЧЕННЯ
    стани = в["стани_en"]
    т = [СИСТЕМНИЙ, "",
         f"The item's slot in an outfit: {місце} — {в['місця_en'][місце]}. Code only the fields below.", "",
         "=== ANSWER ===",
         '{"code": {<field>: <value>}, "from_shop": [<fields whose value comes from the shop\'s words>], '
         '"shop_says": {<visible field>: <the shop\'s value in that field\'s codes, when it differs from the photo>}, '
         '"description": <text>}',
         "",
         "=== RULES ===",
         "- " + в["фото_і_крамниця_en"],
         "- Read the shop's title, description, attributes and size table before filling the fields. Use explicit "
         "product type, fabric name, construction details, pockets, fastenings and trim when the photos do not "
         "clearly contradict them. Mark the fields taken from the shop in from_shop. If a clear photo contradicts "
         "the shop, keep the photo's code and record the shop's code in shop_says.",
         "- In details, pockets, fastening and trim, include each explicitly stated feature of this item, even when "
         "hidden in the photos. For shop_season, include only the seasons named by the shop. In shop_measurements, "
         "use garment measurements, keeping model height and model size separate. Do not use the model's body "
         "measurements or treat a half-circumference as a circumference. Copy actual size labels, not units, "
         "and leave size unknown when the shop gives none.",
         "- For a set, include every part explicitly sold together in the shop listing, even if hidden under another "
         "part in the photos. Do not include items used only for styling.",
         "- A value is only one of the codes listed for its field (or a number where a number is asked). "
         "No other words, no new codes, no typical or middle value.",
         f'- "unknown": {стани["unknown"]}.',
         f'- uncertain: {стани["uncertain"]}.',
         f'- "none": {стани["none"]}. Visible and absent (no print, no trim, no hood, no straps) is "none", never '
         '"unknown". Use "none" only if the shop explicitly states absence or the relevant area is visible and the '
         'feature is absent. An obscured, out-of-frame or indistinct area with no explicit shop statement is "unknown".',
         '- "shop_says" values are codes of that field exactly as in its card (colour — a shade list); a shop word '
         'with no code — leave it out.',
         "- A field of kind \"several\" takes a list; a range field takes \"from–to\" with codes of its scale "
         "as one string (\"everyday–neat\") or one code; one code only when the signs fit that step alone — signs of two "
         "neighbouring steps give the range, not one guess.",
         "- Write every field of the card, each time: a code, \"none\" (the item has no such part) or \"unknown\". "
         "An empty list is not a value: absent — \"none\".",
         f'- "description": {в["опис_en"]}',
         "",
         "=== FIELDS ==="]
    for поле in поля_моделі(місце):
        т += [_картка_поля(поле, місце), ""]
    return "\n".join(т[:-1]) + "\n"


def повідомлення(слова_крамниці, фото_шт, таблиця=None):
    """Текст користувача: слова крамниці й таблиця мірок; фото додає виклик моделі."""
    т = [f"Shop words{', size table' if таблиця else ''} and {фото_шт} photo(s) of one item follow.", "",
         "=== SHOP WORDS ===", слова_крамниці or "(none)"]
    if таблиця:
        т += ["", "=== SIZE TABLE (from the shop; rows separated by ';') ===", таблиця]
    return "\n".join(т)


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


def _число(в):
    if isinstance(в, bool) or not isinstance(в, (int, float)) or в < 0 or в != в or в == float("inf"):
        raise _Поза(f"очікувано невід'ємне число, а не {в!r}")
    return в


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
        if сп["шкала"] != "рука" or коди[б] not in ("straps", "sleeveless"):
            raise _Поза(f"«від» вище за «до»: {в!r}")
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


def _одне(сп, в, місце):
    """Одне значення без станів → значення коду; поза визначенням — `_Поза`."""
    if "за_місцем" in сп:
        # Вид іншого місця — теж код: за ним `записати` дає речі ще один прохід карткою її місця.
        вид = зведений_вид(в)
        if вид is None:
            raise _Поза(f"{в!r} поза видами всіх місць")
        return вид
    if "шкала" in сп:
        return _шкала(сп, в)
    if "коди" in сп:
        if в not in сп["коди"]:
            raise _Поза(f"{в!r} поза переліком")
        return в
    if "число" in сп:
        return _число(в)
    if "текст" in сп:
        if not isinstance(в, str) or not в or в.isspace():
            raise _Поза(f"очікувано короткий текст, а не {в!r}")
        return в
    raise _Поза("поле без значень")


def _значення(сп, в, місце):
    """Значення частини чи простого поля зі станами."""
    стан = _стан(в)
    if стан:
        return стан
    кандидати = _кандидати(в)
    if кандидати is not None:
        return {НЕ_ПЕВНИЙ: [_одне(сп, к, місце) for к in кандидати]}
    return _одне(сп, в, місце)


def _обʼєкт(сп, в, місце):
    if not isinstance(в, dict):
        raise _Поза(f"очікувано об'єкт частин, а не {в!r}")
    чужі = sorted(set(в) - set(сп["частини"]))
    if чужі:
        raise _Поза(f"частини {чужі} поза визначенням")
    о = {ч: x if x in _НЕМА and not {"шкала", "число"} & set(сп["частини"][ч]) else _значення(сп["частини"][ч], x, місце)
         for ч, x in в.items()}
    if not о or all(x == НЕВІДОМО for x in о.values()):
        raise _Поза(f"об'єкт без жодної відомої частини: {в!r}")
    return о


def _колір(в):
    from . import відтінки
    пункти = в if isinstance(в, list) else [в]
    відп = [{"код": x.get("shade"), "частка": x.get("share")} if isinstance(x, dict) else {"код": x, "частка": None}
            for x in пункти]
    if all(x["частка"] is None for x in відп):
        блоки = [відтінки.блок(x["код"]) for x in відп]
        if None in блоки or len({відтінки.нормалізувати(x["код"]) for x in відп}) != len(відп):
            raise _Поза(f"коди відтінку поза словником чи двічі: {в!r}")
        return [{"shade": б} for б in dict.fromkeys(блоки)]
    мітка, збій = відтінки.перевірити({"в": відп}, "фото")
    if збій:
        raise _Поза(збій)
    return [{"shade": x["код"], "share": x["частка"]} for x in мітка["значення"]]


def _частина_комплекту(в):
    if not isinstance(в, dict) or not isinstance(в.get("kind"), str):
        raise _Поза(f"частина комплекту — об'єкт із «kind», а не {в!r}")
    вид = зведений_вид(в["kind"])
    місця = місця_виду(вид) if вид else ()
    місце = в.get("slot") if в.get("slot") in місця else місця[0] if len(місця) == 1 else None
    if місце is None:
        raise _Поза(f"вид частини {в['kind']!r} поза видами місць")
    код, збої = {}, []
    for поле, x in {**в, "kind": вид}.items():
        if поле == "slot":
            continue
        значення, збій = поле_запису(поле, x, місце)
        if збій:
            збої.append(збій)
        elif значення is not None:
            код[поле] = значення
    if збої:
        raise _Поза("; ".join(збої))
    return {"slot": місце, **код}


def поле_запису(поле, в, місце):
    """Одне поле відповіді моделі → (значення коду або None, збій або None).

    Поля поза визначенням, поза місцем чи виведене кодом — збій, значення нема; значення поза переліком — поле
    «невідомо» зі збоєм: запис не вгадує за модель."""
    if поле not in ПОЛЯ:
        return None, f"{поле}: поля нема у визначенні"
    if поле in ВИВЕДЕНІ:
        return None, f"{поле}: поле виводить код"
    if not діє(поле, місце):
        return None, f"{поле}: поле не для місця {місце}"
    о = ПОЛЯ[поле]
    сп = о["значення"]
    try:
        if isinstance(в, list) and len(в) == 1 and (_стан(в[0]) or в[0] in _НЕМА):
            в = в[0]  # ["unknown"] чи ["none"] — той самий стан, а не перелік
        if isinstance(в, list) and not в:
            raise _Поза("порожній перелік")
        стан = _стан(в)
        if стан:
            return стан, None
        кандидати = _кандидати(в)
        if кандидати is not None and any(isinstance(к, (list, dict)) for к in кандидати) and "реєстр" not in сп:
            # «не певний» складеного чи переліку (модель вагається між кандидатами) — кожен кандидат тим самим полем
            значення = []
            for к in кандидати:
                з, збій = поле_запису(поле, к, місце)
                if збій:
                    raise _Поза(f"кандидат «не певний» {к!r} поза визначенням")
                значення.append(з)
            return {НЕ_ПЕВНИЙ: значення}, None
        if в in _НЕМА and ("частини" in сп or "речі" in сп or о["кратність"] == "кілька" or "шкала" not in сп):
            return в, None  # «нема такої частини»; щабель шкали «нема» не буває
        if "речі" in сп:
            return [_частина_комплекту(x) for x in (в if isinstance(в, list) else [в])], None
        if "реєстр" in сп:
            кандидати = _кандидати(в)
            if кандидати is not None:
                return {НЕ_ПЕВНИЙ: [x["shade"] for x in _колір(кандидати)]}, None
            return _колір(в), None
        if "частини" in сп:
            головна = next(iter(сп["частини"]))
            пункти = в if isinstance(в, list) else [в]
            if пункти and all(isinstance(x, dict) and x.get(головна) in _НЕМА for x in пункти):
                return _НЕМА[0], None  # [{"what": "none"}] — та сама відсутність
            if о["кратність"] == "кілька":
                return [_обʼєкт(сп, x, місце) for x in (в if isinstance(в, list) else [в])], None
            if isinstance(в, list) and len(в) == 1:  # один об'єкт у списку — ясна форма одного значення
                в = в[0]
            return _обʼєкт(сп, в, місце), None
        if о["кратність"] == "кілька" and not _кандидати_чи_none(в):
            пункти = в if isinstance(в, list) else [в]
            return [_значення(сп, x, місце) for x in пункти], None
        return _значення(сп, в, місце), None
    except _Поза as помилка:
        return НЕВІДОМО, f"{поле}: {помилка}"


def _кандидати_чи_none(в):
    try:
        return _кандидати(в) is not None
    except _Поза:
        return True


def розібрати(текст, місце):
    """Відповідь моделі → {місце, код, крамниця, крамниця_каже, опис, збої}; код — лише перевірені значення."""
    try:
        # Відповідь — сирий JSON (СИСТЕМНИЙ); обгортку кодовим блоком знімає виклик моделі, не ядро.
        сире = json.loads(текст)
    except (ValueError, TypeError) as помилка:
        return {"місце": місце, "код": {}, "крамниця": [], "крамниця_каже": {}, "опис": НЕВІДОМО,
                "збої": [f"*: не JSON: {помилка}"]}
    if not isinstance(сире, dict):
        сире = {}
    код, збої = {}, []
    for поле, в in (сире.get("code") if isinstance(сире.get("code"), dict) else {}).items():
        значення, збій = поле_запису(поле, в, місце)
        if збій:
            збої.append(збій)
        if значення is not None:
            код[поле] = значення
    з_крамниці = [п for п in сире.get("from_shop") or [] if isinstance(п, str) and п in код
                  and "крамниця" in ПОЛЯ[п]["джерела"]] if isinstance(сире.get("from_shop"), list) else []
    крамниця = sorted({*з_крамниці, *(п for п in код if "фото" not in ПОЛЯ[п]["джерела"])},
                      key=_ПОРЯДОК.__getitem__)
    каже = {}
    for поле, в in (сире.get("shop_says") if isinstance(сире.get("shop_says"), dict) else {}).items():
        значення, збій = поле_запису(поле, в, місце)
        if збій:
            збої.append(f"shop_says.{збій}")
        elif значення not in (None, НЕВІДОМО) and значення != код.get(поле):
            каже[поле] = значення
    опис = сире.get("description")
    return {"місце": місце, "код": код, "крамниця": крамниця, "крамниця_каже": каже,
            "опис": опис if isinstance(опис, str) and опис and not опис.isspace() else НЕВІДОМО, "збої": збої}


# ---------------------------------------------------------------- виведення
def _зн(код, поле):
    """Відоме значення поля; None — нема, «невідомо», «не певний»."""
    в = код.get(поле)
    if в is None or в == НЕВІДОМО or (isinstance(в, dict) and НЕ_ПЕВНИЙ in в):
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
    if "кольє" in де and код.get("drop") not in (None, НЕВІДОМО):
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
        "leggings": lambda: вид == "trousers" and _зн(к, "fit") == "tight" and _зн(к, "construction") == "jersey",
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


def вивести(код, місце_речі):
    """Поля, які виводить код: місце, прізвисько, розтяжність, як носять (лише де поле діє)."""
    вихід = {"slot": місце(код)}
    п = прізвисько(код)
    if п:
        вихід["nickname"] = п
    if діє("stretch", місце_речі):
        вихід["stretch"] = розтяжність(код)
    if діє("carry", місце_речі):
        вихід["carry"] = як_носять(код)
    return вихід


# ---------------------------------------------------------------- стислий рядок
def _слова(з):
    """Код значення словами рядка: англійський код без підкреслень; «не певний» — «a or b»."""
    if isinstance(з, dict) and НЕ_ПЕВНИЙ in з:
        return " or ".join(_слова(к) for к in з[НЕ_ПЕВНИЙ])
    if isinstance(з, (int, float)) and not isinstance(з, bool):
        return "%g" % з
    if isinstance(з, str) and з not in _РЯДОК["слова"]:
        for ш in ШКАЛИ.values():
            межі = _щаблі(tuple(ш)).get(з)
            if межі and межі[0] != межі[1]:
                return "–".join(_слова(ш[і]) for і in межі)
    return _РЯДОК["слова"].get(з, з) if isinstance(з, str) else str(з)


def _у_рядку(поле, з, місце_речі):
    правило = ПОЛЯ[поле]["у_рядку"]
    if not правило["так"] or з in _СТАНИ or з in _НЕМА or з == []:
        return False
    if isinstance(з, dict) and list(з.values())[:1] == ["none"]:
        return False
    if isinstance(з, dict) and any(isinstance(к, (list, dict)) for к in з.get(НЕ_ПЕВНИЙ, ())):
        return False  # проходи розійшлися в складеному — у рядок не йде
    if "місця" in правило and місце_речі not in правило["місця"]:
        return False
    if isinstance(з, str) and (з in правило.get("крім", ()) or "лише" in правило and з not in правило["лише"]):
        return False
    return True


def рядок(код, місце_речі):
    """Стислий рядок кандидата стилістці — лише з коду (разом із виведеними полями), за правилом визначення."""
    шматки = []
    for поле in _РЯДОК["порядок"]:
        if (поле == "kind" and код.get("nickname")) or (поле == "construction" and "fabric_type" in код
                                                     and _у_рядку("fabric_type", код["fabric_type"], місце_речі)):
            continue
        з = код.get(поле)
        if з is None or (поле in ВИВЕДЕНІ and з == НЕВІДОМО):
            continue
        if поле == "parts":
            if isinstance(з, list):
                шматки.append(" + ".join(рядок(ч, ч.get("slot", місце_речі)) for ч in з if isinstance(ч, dict)))
            continue
        if поле not in ВИВЕДЕНІ and not _у_рядку(поле, з, місце_речі):
            continue
        if поле == "stretch" and з != "stretch":
            continue
        складене = "частини" in ПОЛЯ[поле]["значення"]
        текст = []
        for в in (з if isinstance(з, list) else [з]):
            if not складене or (isinstance(в, dict) and НЕ_ПЕВНИЙ in в):
                текст.append(_слова(в))
            elif isinstance(в, dict):
                if поле == "fiber" and (в.get("part", "shell") != "shell" or текст):
                    continue
                назви = [_слова(вв) for к, вв in в.items()
                         if к in _РЯДОК["частини"].get(поле, (к,)) and вв not in _РЯДОК["звичні"].get(поле, ())
                         and вв not in _СТАНИ]
                if назви and " ".join(назви) not in текст:
                    текст.append(" ".join(назви))
        текст = [т for т in текст if т]
        if текст and isinstance(з, str) and з in _РЯДОК["без_шаблону"]:
            шматки.append(", ".join(текст))
        elif текст:
            шматки.append(_РЯДОК["шаблони"].get(поле, "{}").format(", ".join(текст)))
    return "; ".join(шматки)


# ---------------------------------------------------------------- запис
_ВІДМОВИ = (  # (збій читача → що сказати моделі): лише значення поза переліком; решта збоїв повтору не має
    (re.compile(r"^(.+) поза переліком$"), "{} is not one of the codes listed for this field"),
    (re.compile(r"^(.+) поза видами всіх місць$"), "{} is not one of the kinds listed in the card"),
    (re.compile(r"^коди відтінку поза словником чи двічі: (.+)$"),
     "the shade codes {} include a code that is not in the shade register, or repeat one"),
    (re.compile(r"^код відтінку (.+) поза словником чи двічі$"),
     "the shade code {} is not in the shade register, or is repeated"),
    (re.compile(r"^(.+) поза шкалою .+$"), "{} is not a step of the scale of this field"),
    (re.compile(r"^частини (.+) поза визначенням$"), "the parts {} are not defined for this field"))


БЕЗ_ПОВТОРУ = frozenset({"colour", "kind"})  # колір і вид не повторюють: «найближчий з переліку» хибний — лікує словник (03.12 (9), (10))


def відмови(збої):
    """Збої читача → {поле: [що не так, англійською]} лише про значення поза переліком: порожній перелік, об'єкт без
    жодної відомої частини (так модель у невдалій формі каже «невідомо»), `shop_says`, поле не того місця, комплект
    (`parts`), кандидати «не певний», відмова самого повтору і поля з `БЕЗ_ПОВТОРУ` (колір, вид) повтору не мають."""
    вихід = {}
    повторені = {з.partition(": ")[0] for з in збої if з.partition(": ")[2].startswith("повтор")}
    for збій in збої:
        поле, _, причина = збій.partition(": ")
        if (поле in повторені or поле not in ПОЛЯ or поле in ВИВЕДЕНІ or поле in БЕЗ_ПОВТОРУ or поле == "parts"
                or причина.startswith(("кандидат", "повтор"))):
            continue
        for шаблон, англ in _ВІДМОВИ:
            збіг = шаблон.match(причина)
            if збіг:
                вихід.setdefault(поле, []).append(англ.format(збіг.group(1)))
                break
    return вихід


def _запит_повтору(повідомлення_речі, запити):
    рядки = [f"- {поле}: {'; '.join(п)}" for поле, п in запити.items()]
    return (повідомлення_речі + "\n\n=== CORRECTION ===\nYour previous answer for this item was rejected for these fields "
            "only; the rest of it was accepted:\n" + "\n".join(рядки) + "\nLook at the same item again and answer only "
            'these fields, each in the form its card describes: {"code": {<field>: <value>}}. Use only codes listed in the '
            "card of the field; where none fits exactly, give the nearest listed one, never a new name; \"unknown\" only "
            "if the photos do not show it.")


def _повтор(місце_речі, р, повідомлення_речі, фото, модель):
    """Один повтор на річ про поля, у яких читач відмовив (значення поза переліком): модель бачить ту саму річ, відкинуте
    значення й причину; відповідь іде тим самим читачем, відмовив знову — поле лишається «невідомо» зі збоєм.
    Повертає кількість викликів."""
    запити = відмови(р["збої"])
    if not запити:
        return 0
    текст = модель(підказка(місце_речі), _запит_повтору(повідомлення_речі, запити), фото)
    try:
        код = json.loads(текст).get("code")
        код = код if isinstance(код, dict) else {}
    except (ValueError, TypeError, AttributeError) as помилка:
        р["збої"].append(f"повтор: відповідь не JSON: {помилка}")
        return 1
    for поле in запити:
        if поле not in код:
            continue
        значення, збій = поле_запису(поле, код[поле], місце_речі)
        if збій:
            р["збої"].append(f"{поле}: повтор: {збій[len(поле) + 2:]}")
        elif значення is not None:
            р["код"][поле] = значення
            р["збої"] = [з for з in р["збої"] if not з.startswith(f"{поле}: ")]
    return 1


def _скласти(місце_речі, р, викликів):
    код = {п: в for п, в in р["код"].items() if діє(п, місце_речі) and п not in ВИВЕДЕНІ}
    запис = {"місце": місце_речі, "код": код, "крамниця": [п for п in р["крамниця"] if п in код],
             "крамниця_каже": р["крамниця_каже"], "опис": р["опис"], "збої": list(р["збої"])}
    запис["джерело_місця"] = "код" if місце(код) == місце_речі else "каталог"
    запис["код"].update(вивести(код, місце_речі))
    запис["рядок"] = рядок(запис["код"], місце_речі)
    запис["викликів"] = викликів
    return запис


def записати(місце_речі, слова_крамниці, фото, модель, таблиця=None):
    """Фото й слова крамниці → запис {місце, код, крамниця, крамниця_каже, рядок, опис, збої, джерело_місця, викликів}.

    `модель(системний, користувацький, фото)` повертає текст відповіді: прохід каталогу дає виклик моделі запису,
    додавання в гардероб — свій. Модель читає річ раз (рішення 03.12 (6)): друге читання хиб запису не лікує — вони
    однакові в обох читаннях, — а знімає вагання моделі між сусідніми значеннями, і ці значення (діапазон шкали «від–до»,
    «не певний» з кандидатами) модель пише сама. Колір — коди відтінку моделі: пікселів код не міряє (паспорт
    `Річ-колір-вимір`). Місце — каталожне; вид іншого місця лише позначає джерело місця «каталог», а не кличе модель
    удруге. Поле, в якому читач відмовив через значення поза переліком, модель називає ще раз (`_повтор`, рішення
    03.12 (8)): один повтор на річ, лише про ці поля — повтор на відмову, а не друге читання."""
    повідомлення_речі = повідомлення(слова_крамниці, len(фото), таблиця)
    р = розібрати(модель(підказка(місце_речі), повідомлення_речі, фото), місце_речі)
    return _скласти(місце_речі, р, 1 + _повтор(місце_речі, р, повідомлення_речі, фото, модель))


def дочитати(запис, слова_крамниці, фото, модель, таблиця=None):
    """Готовий запис, чиї поля читач відкинув → запис після повтору на відмову (той самий `_повтор`); читання речі
    удруге нема: код, опис і слова крамниці лишаються з запису, міняються лише відкинуті поля. Нема що повторювати —
    запис без змін."""
    місце_речі = запис["місце"]
    р = {"код": {п: в for п, в in запис["код"].items() if п not in ВИВЕДЕНІ}, "крамниця": list(запис["крамниця"]),
         "крамниця_каже": запис["крамниця_каже"], "опис": запис["опис"], "збої": list(запис["збої"])}
    повторів = _повтор(місце_речі, р, повідомлення(слова_крамниці, len(фото), таблиця), фото, модель)
    return {**запис, **_скласти(місце_речі, р, запис.get("викликів", 1) + повторів)} if повторів else запис


def перечитати(запис, поле, слова_крамниці, фото, модель, таблиця=None):
    """Готовий запис → запис із полем, перечитаним моделлю одним полем (рішення 03.12 (9), (10): колір і вид після
    виправленого словника): та сама річ, ті самі кадри, слова крамниці й системний запит; у запиті — лише «відповідай про
    це поле», без згадки про попереднє значення. Читач той самий: прийняв — значення поля й вироблені з нього замінено,
    збої поля знято; відмовив чи відповідь не JSON — запис як був, до збоїв дописано `<поле>: перечитування: …`. Решта
    запису (код інших полів, опис, слова крамниці, метадані проходу) лишається. Виклик один, повтору нема."""
    місце_речі = запис["місце"]
    запит = (повідомлення(слова_крамниці, len(фото), таблиця) + "\n\n=== RE-READ ===\nLook at the same item again and answer "
             f'only the field {поле}, in the form its card describes: {{"code": {{"{поле}": <value>}}}}. "unknown" only if '
             "the photos do not show it.")
    р = {"код": {п: в for п, в in запис["код"].items() if п not in ВИВЕДЕНІ}, "крамниця": list(запис["крамниця"]),
         "крамниця_каже": запис["крамниця_каже"], "опис": запис["опис"], "збої": list(запис["збої"])}
    викликів = запис.get("викликів", 1) + 1
    try:
        код = json.loads(модель(підказка(місце_речі), запит, фото)).get("code")
        код = код if isinstance(код, dict) else {}
    except (ValueError, TypeError, AttributeError) as помилка:
        р["збої"].append(f"{поле}: перечитування: відповідь не JSON: {помилка}")
        return {**запис, **_скласти(місце_речі, р, викликів)}
    if поле not in код:
        р["збої"].append(f"{поле}: перечитування: поля нема у відповіді")
        return {**запис, **_скласти(місце_речі, р, викликів)}
    значення, збій = поле_запису(поле, код[поле], місце_речі)
    if збій:
        р["збої"].append(f"{поле}: перечитування: {збій[len(поле) + 2:]}")
    else:
        р["код"][поле] = значення
        р["збої"] = [з for з in р["збої"] if not з.startswith(f"{поле}: ")]
    return {**запис, **_скласти(місце_речі, р, викликів)}


_З_ЧОГО = {"slot": ("kind", "drop"), "nickname": ("kind",), "stretch": ("construction", "material", "fiber"),
           "carry": ("kind", "handles")}


def факти(запис):
    """Запис → {поле: Факт} для Річ: джерело — крамниця, фото чи код за визначенням і списком «крамниця»."""
    код = запис.get("код") if isinstance(запис, dict) else None
    if not isinstance(код, dict):
        return {}
    крамниця = set(запис.get("крамниця") or ())
    вихід = {}
    for поле, з in код.items():
        if поле not in ПОЛЯ or з == НЕВІДОМО:
            continue
        з_чого = ()
        if поле in ВИВЕДЕНІ:
            джерело, з_чого = "код", _З_ЧОГО[поле]
        elif поле in крамниця:
            джерело = "крамниця"
        else:
            джерело = "фото" if "фото" in ПОЛЯ[поле]["джерела"] else "крамниця"
        if isinstance(з, dict) and НЕ_ПЕВНИЙ in з:
            вихід[поле] = Факт(НЕ_ПЕВНИЙ, джерело, з_чого=з_чого, межі=tuple(з[НЕ_ПЕВНИЙ]))
        else:
            вихід[поле] = Факт(з, джерело, з_чого=з_чого)
    return вихід
