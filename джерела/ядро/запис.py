"""Запис речі — один модуль (корінь `Річ-запис-речі`, наряд `Запис-речі-код-виконання`): фото й слова крамниці → код,
стислий рядок і вільний опис.

Визначення — `дані/мітки_речі.json`, згенероване з проєкту `проєкт_коду.yaml` звіту `запис-речі-код` (руками не
правиться). Головне правило кореня: те, що про річ читають код і складання, — код із закритих значень; значення поза
переліком поля в запис не входить (поле стає «невідомо», збій названо), стислий рядок кандидата складається лише з коду,
вільний опис — повний, англійською, його читає стилістка над обраними речами й суддя (наряд `Каталог-прохід-Haiku`,
слово власника 03.12 08:12); два описи двох проходів зводить третій текстовий виклик без фото (`звести_опис`).

Запис робиться один раз: проходом каталогу окремо від продукту й під час додавання речі в гардероб (`записати`); під
час збирання модель фото речей не читає. Запис — два незалежні проходи моделі (`прохід`), і в код іде лише те, в чому
вони зійшлися (`звести`): розбіжність проходів — «не певний», значення одного проходу — «невідомо»; колір — коди
відтінку моделі (паспорт `Річ-колір-вимір`: пікселів для кольору речі код не міряє). Підказка — картка місця (`підказка`), місце — з чинного слота; річ, у якої
модель побачила вид іншого місця, проходить ще раз карткою свого місця. Чотири поля виводить код (`вивести`): місце,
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
        т.append('A list of {"shade": <code>, "share": <0..1>}, the main shade first, at most 4. Only codes from '
                 "this register; no exact code — the nearest listed one. Shade codes by hue family — " + "; ".join(f"{р}: " + ", ".join(к) for р, к in відтінки.групи().items()) + ".")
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
    (від нижчого з них до вищого: розбіжність проходів — теж діапазон); None — значення шкали не каже."""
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
        if not any(в in з["коди"] for з in сп["за_місцем"].values()):
            raise _Поза(f"{в!r} поза видами всіх місць")
        return в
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
        if any(x["код"] not in відтінки.КОДИ for x in відп) or len({x["код"] for x in відп}) != len(відп):
            raise _Поза(f"коди відтінку поза словником чи двічі: {в!r}")
        return [{"shade": x["код"]} for x in відп]
    мітка, збій = відтінки.перевірити({"в": відп}, "фото")
    if збій:
        raise _Поза(збій)
    return [{"shade": x["код"], "share": x["частка"]} for x in мітка["значення"]]


def _частина_комплекту(в):
    if not isinstance(в, dict) or not isinstance(в.get("kind"), str):
        raise _Поза(f"частина комплекту — об'єкт із «kind», а не {в!r}")
    місця = місця_виду(в["kind"])
    місце = в.get("slot") if в.get("slot") in місця else місця[0] if len(місця) == 1 else None
    if місце is None:
        raise _Поза(f"вид частини {в['kind']!r} поза видами місць")
    код, збої = {}, []
    for поле, x in в.items():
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
            # «не певний» складеного чи переліку (`звести`: проходи розійшлися) — кожен кандидат тим самим полем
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
def прохід(місце_речі, слова_крамниці, фото, модель, таблиця=None):
    """Один прохід моделі → розібраний запис {місце, код, крамниця, крамниця_каже, опис, збої, викликів}; вид іншого
    місця — ще один виклик карткою того місця. У код речі один прохід не йде: його зводить `записати`."""
    запис, викликів = None, 0
    for _ in range(2):
        викликів += 1
        запис = розібрати(модель(підказка(місце_речі), повідомлення(слова_крамниці, len(фото), таблиця), фото),
                          місце_речі)
        виведене = місце(запис["код"])
        if isinstance(виведене, str) and виведене in МІСЦЯ and виведене != місце_речі and викликів == 1:
            місце_речі = виведене
            continue
        break
    запис["місце"] = місце_речі
    запис["викликів"] = викликів
    return запис


def записати(місце_речі, слова_крамниці, фото, модель, таблиця=None):
    """Фото й слова крамниці → запис {місце, код, крамниця, крамниця_каже, рядок, опис, збої, проходів, викликів}.

    `модель(системний, користувацький, фото)` повертає текст відповіді: прохід каталогу дає виклик моделі запису,
    додавання в гардероб — свій. Два незалежні проходи (`прохід`), і в код іде лише те, в чому вони зійшлися
    (`звести`)."""
    а = прохід(місце_речі, слова_крамниці, фото, модель, таблиця)
    б = прохід(місце_речі, слова_крамниці, фото, модель, таблиця)
    return звести(а, б, місце_речі, модель)


# ---------------------------------------------------------------- зведення двох проходів
# Рішення менеджера 29.11 (паспорт `аудит/корені/Річ-запис-речі.md`): один прохід Haiku в код не пишемо — у п'ятій
# частині значень поля другий прохід дає інше. Розбіжність двох проходів і є міра певності: перелік — спільні пункти;
# шкала — той самий чи сусідній щабель, тоді «від–до»; інакше — «не певний» з обома значеннями (читач `_зн` бере його
# як нема), а де значення дав лише один прохід — «невідомо»: одного кандидата «не певний» не має (`поняття`).
def _ключ(в):
    return json.dumps(в, sort_keys=True, ensure_ascii=False)


def _не_певний(х, у):
    """Два відомі різні значення → «не певний» з кандидатами обох (кандидати самих проходів — разом, до трьох)."""
    кандидати = []
    for в in (х, у):
        for к in (в[НЕ_ПЕВНИЙ] if isinstance(в, dict) and НЕ_ПЕВНИЙ in в else [в]):
            if _ключ(к) not in map(_ключ, кандидати):
                кандидати.append(к)
    return {НЕ_ПЕВНИЙ: кандидати} if 2 <= len(кандидати) <= 3 else НЕВІДОМО


def _межі_шкали(коди, в):
    return _щаблі(tuple(коди)).get(в) if isinstance(в, str) else None


def _звести_значення(сп, х, у):
    """Значення частини чи простого поля з двох проходів → те, в чому вони зійшлися."""
    if _ключ(х) == _ключ(у):
        return х
    if НЕВІДОМО in (х, у):
        return НЕВІДОМО
    if any(isinstance(в, dict) and НЕ_ПЕВНИЙ in в for в in (х, у)):
        return _не_певний(х, у)
    if "шкала" in сп:
        а, б = _межі_шкали(сп["коди"], х), _межі_шкали(сп["коди"], у)
        if а and б and max(а[0], б[0]) - min(а[1], б[1]) <= 1:  # перетин чи сусідні щаблі
            return _шкала(сп, f"{сп['коди'][min(а[0], б[0])]}–{сп['коди'][max(а[1], б[1])]}")
        return _не_певний(х, у)
    if "число" in сп and all(isinstance(в, (int, float)) and not isinstance(в, bool) for в in (х, у)):
        if abs(х - у) <= max(1, 0.1 * max(х, у)):  # той самий допуск, що в мірилі збігу
            return round((х + у) / 2, 1)
        return НЕВІДОМО
    return _не_певний(х, у)


def _звести_обʼєкт(сп, х, у):
    """Об'єкт частин: головна частина — та сама, решта частин — кожна своїм зведенням; інша головна — «не певний»."""
    if not (isinstance(х, dict) and isinstance(у, dict)) or НЕ_ПЕВНИЙ in х or НЕ_ПЕВНИЙ in у:
        return _звести_значення({}, х, у)
    головна = next(iter(сп["частини"]))
    if _ключ(х.get(головна)) != _ключ(у.get(головна)) or х.get(головна) in (None, НЕВІДОМО):
        return _не_певний(х, у)
    о = {}
    for ч in сп["частини"]:
        if ч in х or ч in у:
            о[ч] = _звести_значення(сп["частини"][ч], х.get(ч, НЕВІДОМО), у.get(ч, НЕВІДОМО))
    return о


def _звести_частину(х, у):
    """Звести явні поля частини. Лише відсутнє в обох поле успадковується від комплекту."""
    вихід = {"slot": х["slot"], "kind": х["kind"]}
    for поле in dict.fromkeys((*х, *у)):
        if поле not in вихід:
            вихід[поле] = звести_поле(поле, х.get(поле, НЕВІДОМО), у.get(поле, НЕВІДОМО))
    return вихід


def _звести_перелік(поле, сп, х, у):
    """Зберегти спільні пункти. Не парувати різні об'єкти з кількома можливими відповідниками."""
    if "речі" in сп:
        головні = ("slot", "kind")
    elif "частини" in сп:
        головні = (next(iter(сп["частини"])),)
        if поле == "shop_measurements":
            головні += ("size", "value")
        elif поле == "fiber":
            головні += ("part",)
    else:
        спільне = [в for в in х if в in у]
        return спільне or _не_певний(х, у)

    def групи(перелік):
        """Згрупувати об'єкти за ключем, достатнім для зіставлення двох проходів."""
        вихід = {}
        for в in перелік:
            значення = tuple(в.get(к, НЕВІДОМО) for к in головні)
            if not isinstance(значення[0], str) or значення[0] in _СТАНИ:
                continue
            if поле == "shop_measurements" and not isinstance(значення[-1], (int, float)):
                continue
            вихід.setdefault(_ключ(значення), []).append(в)
        return вихід

    ліві, праві = групи(х), групи(у)
    спільне = []
    for ключ, записи in ліві.items():
        інші = праві.get(ключ, [])
        if len(записи) == len(інші) == 1:
            а, б = записи[0], інші[0]
            спільне.append(_звести_частину(а, б) if "речі" in сп else _звести_обʼєкт(сп, а, б))
        else:
            for в in записи:
                if в in інші:
                    спільне.append(в)
                    інші.remove(в)
    if поле == "fiber":
        основа = _волокна_основи(спільне)
        if (len(основа) == 1 and "share" not in основа[0]
                and max(len(_волокна_основи(х)), len(_волокна_основи(у))) > 1):
            # Після відсіву інших волокон відсутню частку не можна прочитати як 100 %.
            спільне = [dict(в, share=НЕВІДОМО) if в is основа[0] else в for в in спільне]
    return спільне or _не_певний(х, у)


def _звести_колір(х, у):
    """Відтінки моделі: той самий основний код — відтінки, що є в обох проходах (частки — середні); інший основний —
    «не певний» з обома основними (ділянки обох, `відтінки.факт`)."""
    if НЕВІДОМО in (х, у) or not (isinstance(х, list) and isinstance(у, list) and х and у):
        return _звести_значення({}, х, у) if НЕВІДОМО not in (х, у) else НЕВІДОМО
    if х[0]["shade"] != у[0]["shade"]:
        return {НЕ_ПЕВНИЙ: [х[0]["shade"], у[0]["shade"]]}
    частки = {в["shade"]: в.get("share") for в in у}
    вихід = []
    for в in х:
        if в["shade"] in частки:
            а, б = в.get("share"), частки[в["shade"]]
            вихід.append({"shade": в["shade"]} if а is None or б is None else
                         {"shade": в["shade"], "share": round((а + б) / 2, 2)})
    return вихід


def звести_поле(поле, х, у):
    """Значення поля з двох проходів (коди `поле_запису`) → значення коду; відсутнє в проході поле — «невідомо»."""
    о = ПОЛЯ[поле]
    сп = о["значення"]
    if _ключ(х) == _ключ(у):
        return х
    if НЕВІДОМО in (х, у):
        return НЕВІДОМО
    if "реєстр" in сп:
        return _звести_колір(х, у)
    if о["кратність"] == "кілька" and isinstance(х, list) and isinstance(у, list):
        if sorted(map(_ключ, х)) == sorted(map(_ключ, у)):
            return х
        return _звести_перелік(поле, сп, х, у)
    if "частини" in сп:
        return _звести_обʼєкт(сп, х, у)
    return _звести_значення(сп, х, у)


# Зведення двох описів (наряд `Каталог-прохід-Haiku` #5206, проба `аудит/проби/опис-речі-повний-0312`): третій виклик
# моделі, текстовий, без фото. Спірне між двома описами — непевне кількома словами, а не одне з двох; про два описи
# стилістка знати не має.
ЗВЕДЕННЯ_ОПИСУ = (
    "Two descriptions of the same catalogue item follow. They were written independently from the same photos and "
    "the same shop text. Write one description of the item for a stylist who will know about the item only what you "
    "write. Keep every fact that both state, and every fact that one states and the other does not contradict. Where "
    "the two contradict each other (a length, a count, a size, a shape, a colour, whether a part is present or "
    "attached, which side something is on), do not pick one and do not give both as separate facts: say it is "
    "uncertain, in a few words inside the sentence (\"mid-calf to floor length\", \"one or two chest pockets\", "
    "\"black or a very dark red\", \"a belt that may or may not be sewn on\"). Add nothing that is in neither. The "
    "reader must not learn that there were two descriptions: never write \"description\", \"source\", \"account\", "
    "\"version\", \"reading\", \"one says\", \"one gives ... the other\", \"varies\" or \"differs\" about them; "
    "state the uncertainty about the item itself (\"the toe is square or slightly tapered\", \"the logo is stamped or "
    "embossed\"). A disagreement between the photos and "
    "the shop's words that the descriptions report stays, as what the photos show and what the shop says. Describe "
    "only this item: leave out any other garment or accessory it is worn or shown with, without saying that it is "
    "left out; leave out occasions, dress codes and style labels such as everyday, casual, office, business, special "
    "occasion, party, evening, sporty, and how dressy or how warm the item is, even when they are attributed to the "
    "shop (delete the phrase, do not report it: not \"the shop says it suits everyday wear\", not \"a sporty casual look\", \"for "
    "special occasions\" or \"for everyday wear\"); also leave out any item that appears in a photo but is not this "
    "item, without saying so; keep the shop's own words about lining, insulation, rain protection and season, marked "
    "as the shop's. Plain prose, four to seven sentences. Answer with the description only.")


# Зведення описує одну річ: модель попри підказку інколи пише про два читання («in one reading … in the other»), про речі,
# з якими її носять, чи про нагоди й стильові ярлики — такий текст просять переписати (до трьох викликів, останній
# лишається, як є). Перелік — слова, які до речі самої не належать; ним код не тлумачить слів крамниці.
_ЗАЙВЕ_В_ЗВЕДЕННІ = re.compile(
    r"\b(in one (reading|account|source|description|version)|(the )?other (reading|account|source|description|version)"
    r"|two (descriptions|readings|accounts|sources)|both (descriptions|readings|accounts)|one source|some accounts"
    r"|worn with|paired with|shown with|styled with|everyday|casual|office|business|occasions?|dress codes?)\b", re.I)


def звести_опис(а, б, модель):
    """Два описи → один третім текстовим викликом `модель(системний, користувацький, [])`; нема одного з них —
    береться інший без виклику. Зайве в зведенні (`_ЗАЙВЕ_В_ЗВЕДЕННІ`) — переписати, до трьох викликів."""
    if а == НЕВІДОМО or б == НЕВІДОМО:
        return б if а == НЕВІДОМО else а
    вхід = f"Description 1:\n{а}\n\nDescription 2:\n{б}"
    текст = ""
    for _ in range(3):
        текст = модель(ЗВЕДЕННЯ_ОПИСУ, вхід, [])
        текст = текст.strip() if isinstance(текст, str) else ""
        if not текст:
            raise ValueError("порожнє зведення опису")
        зайве = sorted({м.group(0).lower() for м in _ЗАЙВЕ_В_ЗВЕДЕННІ.finditer(текст)})
        if not зайве:
            break
        вхід = (f"Description 1:\n{а}\n\nDescription 2:\n{б}\n\nYour previous answer used these phrases, which "
                f"must not appear: {', '.join(зайве)}. Write the description again without them.")
    return текст


def звести(а, б, місце_речі, модель=None):
    """Два проходи (`прохід`) → запис речі: у полі — те, в чому проходи зійшлися (`звести_поле`); колір — коди
    відтінку моделі (пікселів код не міряє, паспорт `Річ-колір-вимір`). Проходи в різних місцях — місце з каталогу, а
    вид «не певний». Дано `модель` — опис зводить третій текстовий виклик (`звести_опис`), нема — береться опис
    першого проходу (виміри проходів без нового виклику)."""
    місце_речі = а["місце"] if а["місце"] == б["місце"] else місце_речі
    код = {}
    for поле in sorted(set(а["код"]) | set(б["код"]), key=_ПОРЯДОК.__getitem__):
        if діє(поле, місце_речі) and поле not in ВИВЕДЕНІ:
            код[поле] = звести_поле(поле, а["код"].get(поле, НЕВІДОМО), б["код"].get(поле, НЕВІДОМО))
    каже = {п: в for п, в in а["крамниця_каже"].items() if _ключ(б["крамниця_каже"].get(п)) == _ключ(в)}
    запис = {"місце": місце_речі, "код": код,
             "крамниця": [п for п in а["крамниця"] if п in б["крамниця"] and п in код],
             "крамниця_каже": каже,
             "опис": звести_опис(а["опис"], б["опис"], модель) if модель else (
                 а["опис"] if а["опис"] != НЕВІДОМО else б["опис"]),
             "збої": list(dict.fromkeys(а["збої"] + б["збої"]))}
    запис["джерело_місця"] = "код" if місце(код) == місце_речі else "каталог"
    запис["код"].update(вивести(код, місце_речі))
    запис["рядок"] = рядок(запис["код"], місце_речі)
    запис["проходів"] = 2
    запис["викликів"] = а.get("викликів", 1) + б.get("викликів", 1) + (
        1 if модель and НЕВІДОМО not in (а["опис"], б["опис"]) else 0)
    return запис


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
