"""Запис речі — один модуль (корінь `Річ-запис-речі`, наряд `Запис-речі-код-виконання`): фото й слова крамниці → опис
і код.

Визначення — `дані/мітки_речі.json`. Запис зберігає відомі коди й вільні значення моделі. Читачі використовують
значення, які знають за визначенням. Опис англійською читають стилістка в рядку кандидата (`запит._рядок`) й суддя
(наряд `Каталог-прохід-Haiku`, слово власника 03.12 08:12).

Запис робиться один раз: проходом каталогу окремо від продукту й під час додавання речі в гардероб (`записати`); під
час збирання модель фото речей не читає. Запис — два кроки (паспорт, «Чинне зараз», п.1; слово власника 10.12):
модель дивиться на кадри й пише опис (`описати`), а таблицю коду з опису й слів крамниці без кадрів заповнює модель, що
читає текст (`розкласти`); де опис мовчить — «невідомо». Фото читають раз: зміна таблиці повторює лише другий крок
(`записати(..., описи=...)`). Другого читання для звірки й зведення нема; «не певний» з кандидатами пише модель; колір
— коди відтінку моделі (паспорт `Річ-колір-вимір`: пікселів для кольору речі код не міряє). Оцінок (`ОЦІНКИ`: тепло,
ошатність, призначення, захист від мокрого) другий крок не пише — вони лишаються з чинного файлу каталогу (паспорт,
п.6). Місце — з виду (`джерело_місця` «код») або з переданого слота. Чотири поля виводить код (`вивести`): місце,
прізвисько, розтяжність, як носять. Зоровий запит покупки (`фото_покупки`) бере спільну картку одним викликом
(`підказка`) і її читача (`розібрати`).

Значення в коді: код переліку, число, рядок «від–до» шкали, `{"не_певний": [кандидати]}`, «невідомо» (`НЕВІДОМО`),
складене — об'єкт частин (кілька — перелік об'єктів), колір — перелік `{"shade", "share"}`.
Модель пише `unknown` і `{"uncertain": [...]}`; читач зводить їх до станів ядра.
"""
import json
from functools import lru_cache
from math import isclose
from pathlib import Path

from . import читач
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, Факт

with Path(__file__).with_name("дані").joinpath("мітки_речі.json").open(encoding="utf-8") as _файл:
    ВИЗНАЧЕННЯ = json.load(_файл)


def _означення_ошатності(ознаки):
    """Спільні норми щаблів нагоди й ознаки тканини, крою та оздоби без речей-прикладів (паспорт, пп.17 і 28)."""
    from формальність import ДРАБИНА

    означення = {}
    for щ in ДРАБИНА:
        норми = "; ".join(f"{г['гілка']} — {г['норма']}" if г["гілка"] else г["норма"] for г in щ["гілки"])
        означення[щ["код"]] = f"Occasion standard: {норми}. Item cues: {ознаки[щ['код']]}"
    return означення


_ОШАТНІСТЬ = ВИЗНАЧЕННЯ["поля"]["dressiness"]["значення"]
_ОШАТНІСТЬ["межі"] = _означення_ошатності(_ОШАТНІСТЬ["межі"])

_ПОЛЯ_ФАЙЛУ = ВИЗНАЧЕННЯ["поля"]
ПОЛЯ = {п: _ПОЛЯ_ФАЙЛУ[п] for п in dict.fromkeys((*ВИЗНАЧЕННЯ["поля_спочатку"], *_ПОЛЯ_ФАЙЛУ))}
МІСЦЯ = tuple(ВИЗНАЧЕННЯ["місця"])
ШКАЛИ = ВИЗНАЧЕННЯ["шкали"]
ВИВЕДЕНІ = tuple(п for п, о in ПОЛЯ.items() if о["джерела"] == ["код"])
_ПОРЯДОК = {п: і for і, п in enumerate(_ПОЛЯ_ФАЙЛУ)}
_СТАНИ = (НЕВІДОМО, "unknown", "не_стосується", "uncertain")  # «uncertain» без кандидатів — та сама «не знаю»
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
# Запис речі — два кроки (паспорт `Річ-запис-речі`, «Чинне зараз», п.1; слово власника 10.12 ~18:08 UTC). Крок перший
# (`описати`): модель дивиться на кадри й пише опис видимого — запит на кілька речень у дусі слів власника, без полів,
# переліків, шкал, оцінок і прикладів речей. Від крамниці вона дістає лише назву речі (підпис фото) — щоб знати, яку
# річ на кадрі продають; тексту крамниці не бачить. Крок другий (`розкласти`): той опис і слова крамниці без кадрів розкладає в таблицю коду
# (`мітки_речі.json`) модель, що читає текст; де опис мовчить — «невідомо», де крамниця каже інше — `крамниця_каже`.
# Фото читають раз: зміна таблиці повторює лише другий крок (`записати(..., описи=...)`).
ОПИС_СИСТЕМНИЙ = (
    "Look carefully at these images and describe the clothing item named in the photo caption. The caption is there "
    "only so you know which item it is; when it names a set, that is every piece of the set, and the other clothes it "
    "is worn with are not the item. Give a detailed description of what you see of the item in the images. Your words "
    "will later be laid out into a unified code table, and that code is used in an app that recommends clothes to "
    "people depending on how they look, the weather, the occasion and so on; the app judges those itself from what you "
    "describe. Write in English, in plain prose, without headings or lists.")

# Оцінки речі за нашими ознаками другий крок не судить (паспорт, п.6; слово власника 10.12 17:45 UTC): вони лишаються з
# чинного файлу каталогу як є, доки не вирішено, хто судить придатність речі. `dressiness_basis` — пояснення меж
# ошатності, без самої ошатності його нема з чого писати, тож воно йде з нею.
ОЦІНКИ = ("warmth", "water_protection", "purpose", "dressiness", "dressiness_basis")
# Шкали оцінок закриті й у повному записі: слова поза щаблями тепла й ошатності запис не тримає.
_ЗАКРИТІ_ШКАЛИ = frozenset(ПОЛЯ[п]["значення"]["шкала"] for п in ОЦІНКИ if "шкала" in ПОЛЯ[п]["значення"])

СИСТЕМНИЙ = ("You write the code record of one clothing or accessory item from a Ukrainian online shop for a styling "
             "app. Record everything you can tell about this item from the photos and the shop information. "
             "Answer with raw JSON only, no code fence, no commentary.")

ВИД_СИСТЕМНИЙ = (
    "You name the kind of one clothing or accessory item from a Ukrainian online shop for a styling app, and the parts "
    "when the listing sells a set. You do not see the item: you get its photo caption, its description, written by "
    "someone who looked carefully at its photos for the item the caption names, and the shop's words. "
    "Answer with raw JSON only, no code fence, no commentary.")

# Вид і склад частин дають місце речі в образі (`місця_виду`), тож їх другий крок читає окремим коротким запитом, а
# решту таблиці — з уже відомим видом: у запиті всіх полів (75 тис. знаків) модель писала вид власними словами (вибірка
# 291: 15–18 речей без місця, костюм-трійка — `shoes`).
ВИД = ("kind", "parts")

ТАБЛИЦЯ_СИСТЕМНИЙ = (
    "You fill in the code table of one clothing or accessory item from a Ukrainian online shop for a styling app. You "
    "do not see the item: you get its description, written by someone who looked carefully at its photos, and the "
    "shop's words. Lay out what they say into the fields below. "
    "Answer with raw JSON only, no code fence, no commentary.")


def _коди_тексту(сп, відступ, назви=False):
    """Рядки картки зі значеннями поля та їхніми означеннями; `назви` — ще й українська назва коду (`за_місцем.*.назви`)."""
    if "за_місцем" in сп:
        означення, укр = {}, {}
        for група in сп["за_місцем"].values():
            for код in група["коди"]:
                означення.setdefault(код, []).append(група["межі"][код])
                if назви and група.get("назви", {}).get(код):
                    укр.setdefault(код, група["назви"][код])
        return [f"{відступ}- {код}{f' ({укр[код]})' if код in укр else ''}: {'; '.join(dict.fromkeys(межі))}"
                for код, межі in означення.items()]
    if "коди" in сп:
        return [f"{відступ}- {к}: {сп['межі'][к]}" if сп["межі"].get(к) else f"{відступ}- {к}" for к in сп["коди"]]
    if "число" in сп:
        return [f"{відступ}a number ({сп['число']}); between two — {{\"uncertain\": [from, to]}}"]
    if "текст" in сп:
        пояснення = сп["текст"]
        return [f"{відступ}free text ({пояснення})" if isinstance(пояснення, str) else f"{відступ}free text"]
    return []


_ДЖЕРЕЛА_EN = {"фото": "photo", "крамниця": "shop's words", "код": "photo"}
# Другий крок кадрів не бачить: видиме він бере з опису.
_ДЖЕРЕЛА_ТАБЛИЦІ_EN = {"фото": "description", "крамниця": "shop's words", "код": "description"}


def _картка_поля(поле, таблиця=False, назви=False):
    """Пояснює моделі одне поле спільної картки запису; `таблиця` — картка другого кроку (видиме — з опису); `назви` —
    коди з українськими назвами (запит виду: що це за річ, каже підпис фото українською)."""
    о = ПОЛЯ[поле]
    сп = о["значення"]
    форма = "several" if о["кратність"] == "кілька" else "one"
    if поле == "dressiness":
        форма = 'range "from–to" on the scale below'
    elif сп.get("від_до"):
        форма = "range \"from–to\" on the scale below, or one step"
    elif "шкала" in сп:
        форма += " step of the scale below, \"from–to\" when it falls between two"
    назви = _ДЖЕРЕЛА_ТАБЛИЦІ_EN if таблиця else _ДЖЕРЕЛА_EN
    джерела = " or ".join(dict.fromkeys(назви[д] for д in о["джерела"] if д != "код" or len(о["джерела"]) == 1))
    т = [f"### {поле} ({форма}; from {джерела})", о["означення"]]
    if о.get("невідомо"):
        т.append(f"unknown: {о['невідомо']}")
    if о.get("не_певний"):
        т.append(f"uncertain: {о['не_певний']}")
    if таблиця and сп.get("загальні"):
        # Вид дає місце речі в образі (`місця_виду`); без кадрів опис не завжди розрізняє сусідні види (сережки-гвоздики
        # чи підвіски) — тоді загальний вид означення (`значення.загальні`), а не власне слово, з якого місця не взяти.
        т.append("The item's place in the outfit is read from kind, so write a listed code, or uncertain between "
                 "listed codes. When the description names only the general type and does not settle the listed kind, "
                 "write the general kind: " + ", ".join(сп["загальні"]) + ". Your own word only for an item that none "
                 "of the listed kinds describes.")
    if "речі" in сп:
        т.append('For a set, include a separate object for every part sold together, with its kind and slot; each '
                 'part is filled in separately afterwards.' if таблиця else
                 'For a set, include a separate object for every part sold together. Fill in its kind, warmth, '
                 'length, fit and all other fields by the same rules as for the whole item.')
    elif "реєстр" in сп:
        from . import відтінки
        т.append('A list of {"shade": <code>, "share": <0..1>}, the main shade first, at most 4. Only codes from '
                 "this register; no exact code — the nearest listed one. Shade codes by hue family — " + "; ".join(f"{р}: " + ", ".join(к) for р, к in відтінки.групи().items()) + ".")
    elif "частини" in сп:
        т.append(("A list of objects" if форма == "several" else "An object") + " with parts: "
                 + ", ".join(сп["частини"]) + ". Unknown part: \"unknown\".")
        for ч, чсп in сп["частини"].items():
            т.append(f"  {ч}:")
            т += _коди_тексту(чсп, "  ")
    else:
        т += _коди_тексту(сп, "", назви)
    return "\n".join(т)


# Що поле бере зі слів крамниці й як читати мірки — однаково для обох запитів із кодом (у картці покупки між двома
# частинами стоїть правило оцінок, яких другий крок не пише).
_ПРАВИЛА_ПОЛІВ = (
    "- In details, pockets, fastening and trim, include each explicitly stated feature of this item, even when "
    "hidden in the photos. For shop_season, include only the seasons named by the shop. In shop_measurements, "
    "use garment measurements, keeping model height and model size separate. Do not use the model's body "
    "measurements or treat a half-circumference as a circumference. Copy actual size labels, not units, "
    "and leave size unknown when the shop gives none.",
    "- For a set, include every part explicitly sold together in the shop listing, even if hidden under another "
    "part in the photos. Do not include items used only for styling.",
)
_ПРАВИЛА_МІРОК = (
    "- Record all stated fibres and percentages separately for the shell and lining in fiber. Fill in shine "
    "and surface from the visible finish, using close and overall views when available.",
    "- In shop_measurements, keep garment length, model_height and model_size as separate measurements. "
    "For shoes, include each stated measurement with its reference points and method. Use toe_shape, "
    "heel_back, vamp and shoe_straps to record how much of the foot is exposed.",
    "- Describe each handle and strap in handles so its carrying use can be read. Fill in belt_width and "
    "scarf_width when known. For headwear and gloves, record structure and warmth, with brim for headwear. "
    "For jewellery, include chain_length in shop_measurements when stated, the worn drop in drop, and the "
    "fastening type in fastening.means.",
)


@lru_cache(maxsize=1)
def підказка():
    """Спільна картка запису одним викликом із фото: зоровий запит покупки (`фото_покупки`) дає її моделі як
    «codebook» і читає відповідь `розібрати`. Каталог і гардероб пишуть запис двома кроками (`записати`)."""
    в = ВИЗНАЧЕННЯ
    стани = в["стани_en"]
    т = [СИСТЕМНИЙ, "",
         "=== ANSWER ===",
         '{"code": {<field>: <value>}, '
         '"from_shop": [<fields whose value comes from the shop\'s words>], '
         '"shop_says": {<visible field>: <the shop\'s value when it differs from the photo>}, '
         '"description": <text>}',
         "",
         "=== RULES ===",
         "- " + в["фото_і_крамниця_en"],
         "- Read the shop's title, description, attributes and size table before filling the fields. Use explicit "
         "product type, fabric name, construction details, pockets, fastenings and trim when the photos do not "
         "clearly contradict them. Mark the fields taken from the shop in from_shop. If a clear photo contradicts "
         "the shop, keep the photo's value and record the shop's value in shop_says.",
         *_ПРАВИЛА_ПОЛІВ,
         "- Assess warmth, dressiness and dressiness_basis for each part of a set as well as for the set. "
         "For every shoe with a shaft, read shoe_height from the upper edge against the leg at its worn position.",
         *_ПРАВИЛА_МІРОК,
         "- Use a listed code when it fits. If no code fits, use your own words for the value or part of a value. "
         "Use numbers for measurements and the listed steps for the warmth and dressiness ranges. "
         "Apply the colour register as specified in its field card.",
         f'- "unknown": {стани["unknown"]}.',
         f'- uncertain: {стани["uncertain"]}.',
         f'- "none": {стани["none"]}. Visible and absent (no print, no trim, no hood, no straps) is "none", never '
         '"unknown". Use "none" only if the shop explicitly states absence or the relevant area is visible and the '
         'feature is absent. An obscured, out-of-frame or indistinct area with no explicit shop statement is "unknown".',
         '- Use the same value format for "shop_says" as for that field (colour — a shade list).',
         "- A field of kind \"several\" takes a list. Use the range format in each field card. For warmth, use one code "
         "when the signs fit that step alone, or a \"from–to\" range when they fit two neighbouring steps.",
         '- Fill in every field for every item. Use "none" for a feature the item lacks or a property that does not '
         'apply, and "unknown" when the information is missing. Write "none" for an empty list.',
         f'- "description": {в["опис_en"]}',
         "",
         "=== FIELDS ==="]
    for поле in поля_моделі(None):
        т += [_картка_поля(поле), ""]
    return "\n".join(т[:-1]) + "\n"


def _слова_крамниці(слова_крамниці, таблиця):
    т = ["=== SHOP WORDS ===", слова_крамниці or "(none)"]
    if таблиця:
        т += ["", "=== SIZE TABLE (from the shop; rows separated by ';') ===", таблиця]
    return т


def повідомлення_опису(назва, фото_шт, частина=None):
    """Текст користувача першого кроку: назва речі — підпис фото, щоб модель знала, яку річ на кадрі продають; кадри
    додає виклик моделі. Тексту крамниці (опису, параметрів, складу, мірок) перший крок не бачить — його дістає другий
    (паспорт, пп.1, 12). `частина` — (вид, номер, з скількох): опис однієї частини комплекту, як окремої речі."""
    т = [f"The photo caption and {фото_шт} photo(s) of one item follow.", "",
         "=== PHOTO CAPTION ===", назва or "(none)"]
    if частина:
        вид, номер, всього = частина
        т += ["", "=== THIS ITEM ===",
              f'The caption names a set. Describe only part {номер} of {всього}, a "{вид}", as one item; the other '
              "pieces show only how it is worn."]
    т += ["", "Describe in English what you see of this item in the images."]
    return "\n".join(т)


def поля_таблиці():
    """Поля, які пише другий крок: усі поля моделі, крім оцінок (`ОЦІНКИ`), — кожне про кожну річ, без поділу за місцем
    (паспорт, п.5); вид і частини (`ВИД`) — його окремим запитом (`підказка_виду`), решта — запитом таблиці
    (`підказка_таблиці`)."""
    return tuple(п for п in поля_моделі(None) if п not in ОЦІНКИ)


def _відповідь_виду():
    return ('{"deciding": "<the words of the caption and of the description that decide the kind, quoted>", '
            '"code": {"kind": <value>, "parts": <value>}, '
            '"from_shop": [<fields whose value comes from the caption or the shop\'s words and not from the '
            'description>], '
            '"description_says": {<field>: <the description\'s value when it names another kind or other parts than '
            'the caption>}}')


def _відповідь_таблиці():
    return ('{"code": {<field>: <value>}, '
            '"from_shop": [<fields whose value comes from the shop\'s words and not from the description>], '
            '"shop_says": {<visible field>: <the shop\'s value when it differs from what the description says the '
            'photos show>}}')


def _правила_невідомого():
    return ("- \"unknown\": the description and the shop's words do not say it. Where they are silent, write "
            "\"unknown\"; do not guess from the kind of item.",
            '- uncertain: the description is not sure, or names two or three possible values; write {"uncertain": '
            '[a, b]} with those values, not one value.')


@lru_cache(maxsize=1)
def підказка_виду():
    """Системний текст другого кроку для виду й частин комплекту (`ВИД`): лише їхні картки."""
    т = [ВИД_СИСТЕМНИЙ, "", "=== ANSWER ===", _відповідь_виду(), "", "=== RULES ===",
         "- What the item is and which parts a set has, the photo caption says: the describer looked for that item in "
         "the photos. Write the code whose Ukrainian name or definition the caption's noun names; when the noun can "
         "name more than one code (шуба: coat or outer_jacket by length), write the one whose definition the "
         "description fits. When the description names a kind the caption's noun cannot name, or other parts, or "
         "says the named item is not in the photos, keep the caption's and write the description's in "
         "description_says. When the caption names no kind, take it "
         "from the description and the shop's words. Mark in from_shop a field whose value comes from the caption or "
         "the shop's words.",
         "- KIND FROM CAPTION, when the request has it, lists every code the caption's noun can name. Write exactly "
         "one of them in code.kind: the one whose definition the description fits best (length, cut, closure, shape, "
         "material, how it is worn); quote in deciding the description's words that tell them apart. The "
         "description's kind among them is this choice, not description_says.",
         _ПРАВИЛА_ПОЛІВ[1],
         '- parts: "none" when the listing sells one item.',
         *_правила_невідомого(),
         "",
         "=== FIELDS ==="]
    for поле in ВИД:
        т += [_картка_поля(поле, таблиця=True, назви=True), ""]
    return "\n".join(т[:-1]) + "\n"


def повідомлення_виду(опис, слова_крамниці, таблиця=None, частина=None, поза=None, назва=None, родина=None):
    """Текст користувача запиту виду: підпис фото (назва речі, з якою писано опис), опис, слова крамниці, таблиця
    мірок; `частина` — (вид, номер, з скількох); `поза` — вид попередньої відповіді, якого нема в переліку чи в родині
    (повторна спроба); `родина` — коди, які називає слово назви (`вид_назви`)."""
    т = [f"The photo caption, the description, the shop's words{' and size table' if таблиця else ''} of one item "
         "follow. You get no photos: the description was written from them.", "",
         "=== PHOTO CAPTION ===", назва or "(none)", "",
         "=== DESCRIPTION ===", опис, "", *_слова_крамниці(слова_крамниці, таблиця)]
    if частина:
        вид, номер, всього = частина
        т += ["", "=== THIS ITEM ===",
              f'The listing sells a set; the description is of part {номер} of {всього}, "{вид}". Name the kind of '
              'this piece alone, and do not write "parts".']
    if родина:
        т += ["", "=== KIND FROM CAPTION ===", ", ".join(родина)]
    if поза is not None and родина:
        т += ["", "=== NOTE ===",
              f"The kind {json.dumps(поза, ensure_ascii=False)} in your previous answer is not one of KIND FROM CAPTION. "
              "Write the one of them whose definition the description fits."]
    elif поза is not None:
        т += ["", "=== NOTE ===",
              f"The kind {json.dumps(поза, ensure_ascii=False)} in your previous answer is not a listed code. Write the "
              "listed code whose definition fits the item, uncertain between listed codes, the general kind, or "
              '"unknown".']
    т += ["", "=== CHECKLIST ===", "kind" if частина else ", ".join(ВИД)]
    return "\n".join(т)


def _вид_поза_переліком(вид):
    """Вид відповіді, з якого місця не взяти (власне слово моделі, а не код переліку чи загальний вид), — чи None."""
    if вид in (None, НЕВІДОМО) or _місце_відповіді({"kind": вид}) != НЕВІДОМО:
        return None
    return вид


# Правила полів для запиту таблиці: усі поля — про кожну річ, тож і правила йдуть усі (паспорт, п.5).
_ПРАВИЛА_ТАБЛИЦІ = (
    "- In details, pockets, fastening and trim, include each stated feature of this item, even when the description "
    "does not show it.",
    "- For shop_season, include only the seasons named by the shop.",
    "- In shop_measurements, use garment measurements, keeping garment length, model_height and model_size as "
    "separate measurements. Do not use the model's body measurements or treat a half-circumference as a "
    "circumference. Include each stated measurement with its reference points and method, and the chain length when "
    "stated. Copy actual size labels, not units, and leave size unknown when the shop gives none.",
    "- Record all stated fibres and percentages separately for the shell and lining in fiber.",
    "- Fill in shine and surface from the finish the description sees.",
    "- For every shoe with a shaft, read shoe_height from the upper edge against the leg at its worn position.",
    "- Use toe_shape, heel_back, vamp and shoe_straps to record how much of the foot is exposed.",
    "- Describe each handle and strap in handles so its carrying use can be read.",
    "- Fill in belt_width and scarf_width when known.",
    "- For headwear, record structure, with brim for headwear.",
    "- For jewellery, write the worn drop in drop and the fastening type in fastening.means.",
)


# Що каже мовчання опису (менеджер 11.12 16:51, наряд #5654): опис — уважний погляд на всю річ, тож видимого, якого він
# не називає, у речі нема («нема», а не «невідомо»); чого на фото не видно — лише зі слів крамниці. Лише таблиці: запит
# виду лишається той самий, тож зміна цих правил перечитує лише таблицю.
_ПРАВИЛА_МОВЧАННЯ = (
    '- "none": the item does not have the feature. The description is a careful look at the whole item, so a visible '
    "feature it does not name is not there: an item it gives in plain colours with no pattern named has print "
    '"none"; with no trim, detail, extra, pocket, hood, collar, lapel, strap, fastening or metal hardware named, those '
    'fields and metal_tone and hardware_tones are "none"; with no open back, bare shoulder, bare midriff, cutout or '
    'slit named, exposure is "none"; with no closure named, closure_point is "none"; a woven, leather or metal item '
    'has knit_gauge "none", a smooth one pile_height_mm "none"; a sole with no tread named has tread, tread_direction '
    'and tread_depth "none"; with no flaw named, condition is "none". A field about a part or a use this kind of item '
    'does not have is "none" too: tread or stride_room for earrings, hold_security for a top with straps or sleeves. '
    'So too when the description or the shop\'s words say the feature is absent. "none" is a value, not unknown.',
    "- When the description names anything a field describes, in any words, write it and not \"none\": a sleeveless "
    "cut, a bare midriff, an open heel, a keyhole or a slit is exposure; ties, a drawstring, elastic, a strap threaded "
    "through a slot or loop, an earring post or hook is fastening; jersey, rib or crochet is a knit, and a knit whose "
    'stitch size it does not give has knit_gauge "unknown".',
    '- "unknown": the description and the shop\'s words do not say it, and "none" does not follow from the '
    "description's silence. What a photo cannot show — fibre composition, lining, filling, water resistance, "
    "breathability, care, measurements, metal and its fineness or plating, sole material, the shop's season and "
    'occasion — comes only from the shop\'s words; where they are silent, write "unknown". So too a quality every '
    "item of this kind has (length, fit, thickness, sheerness, shine, drape, construction) that the description does "
    'not give, and a part the description says the photos do not show. Do not guess a value from the kind of item.',
    _правила_невідомого()[1],
)


@lru_cache(maxsize=1)
def підказка_таблиці():
    """Системний текст другого кроку з картками полів таблиці (`поля_таблиці`) без виду й частин (`ВИД`, їх читає
    `підказка_виду`), також префікс кешу моделі."""
    т = [ТАБЛИЦЯ_СИСТЕМНИЙ, "",
         "=== ANSWER ===",
         _відповідь_таблиці(),
         "",
         "=== RULES ===",
         "- The description says what the photos show. Visible features (kind, colour, print, cut, length, details) "
         "come from the description; when the shop's words say otherwise, keep the description's value and record "
         "the shop's value in shop_says. Invisible features (fibre composition, measurements, lining, filling, water "
         "resistance, metal fineness) come from the shop's words. Mark in from_shop the fields whose value comes from the shop's words.",
         *_ПРАВИЛА_ТАБЛИЦІ,
         "- The kind of the item is already read and stands under THIS ITEM; fill in the fields for that kind of "
         "item.",
         "- Use a listed code when it fits. If no code fits, use your own words for the value or part of a value. "
         "Use numbers for measurements. Apply the colour register as specified in its field card.",
         *_ПРАВИЛА_МОВЧАННЯ,
         '- Use the same value format for "shop_says" as for that field (colour — a shade list).',
         "- A field of kind \"several\" takes a list. Use the range format in each field card. Write \"none\" for an "
         "empty list.",
         '- Write every field of the CHECKLIST in "code", in its order, with a value, "none" or "unknown": a feature '
         'this item does not have is "none".',
         '- Before you answer, check each "unknown": keep it only for what a photo cannot show and the shop does not '
         "say, a quality every item of this kind has that the description does not give, or a part the description "
         'says it cannot see. A visible feature the description does not name is "none", also inside a list or an '
         'object: write "none", not entries whose every part is "unknown".',
         "",
         "=== FIELDS ==="]
    for поле in поля_таблиці():
        if поле not in ВИД:
            т += [_картка_поля(поле, таблиця=True), ""]
    return "\n".join(т[:-1]) + "\n"


def _рядки_знайденого(знайдене):
    """Вибір серед знайденого словником опису (`_знайдене`) — рядками запиту таблиці: поле (частина) з кількома
    значеннями й пункти переліку з частинами. Одного значення модель не бачить: його ставить код (`_за_знайденим`), а
    її власне значення того поля лишається звіркою словника (`модель_каже`)."""
    рядки = []
    for поле, к in знайдене.items():
        if isinstance(к, dict) and ПОЛЯ[поле]["кратність"] == "кілька":
            ч, коди = next(iter(к.items()))
            рядки.append(f"- {поле}: one entry for each {ч}: {', '.join(коди)}")
            continue
        частини = [(f"{поле}.{ч}", кч) for ч, кч in к.items()] if isinstance(к, dict) else [(поле, к)]
        рядки += [f"- {де}: one of {', '.join(коди)}" for де, коди in частини if len(коди) > 1]
    return рядки


def повідомлення_таблиці(опис, слова_крамниці, таблиця=None, частина=None, вид=None, знайдене=None):
    """Текст користувача другого кроку: опис першого кроку, слова крамниці, таблиця мірок, уже прочитаний вид (`вид`),
    знайдене кодом у словах опису (`знайдене`, `_знайдене`) і перелік полів; кадрів нема. `частина` — (вид, номер, з
    скількох): таблиця однієї частини комплекту з її опису."""
    т = [f"The description, the shop's words{' and size table' if таблиця else ''} of one item follow. You get no "
         "photos: the description was written from them.", "",
         "=== DESCRIPTION ===", опис, "", *_слова_крамниці(слова_крамниці, таблиця)]
    if частина:
        вид, номер, всього = частина
        т += ["", "=== THIS ITEM ===",
              f'The listing sells a set; the description is of part {номер} of {всього}, a "{вид}". Fill in the table '
              'for this piece alone, as one ordinary item, not for the set.']
    if вид is not None:
        т += ([] if частина else ["", "=== THIS ITEM ==="]) + [
            "Its kind: " + (вид if isinstance(вид, str) else json.dumps(вид, ensure_ascii=False)) + "."]
    рядки = _рядки_знайденого(знайдене or {})
    if рядки:
        т += ["", "=== READ FROM THE DESCRIPTION ===",
              "Code has read these values from the words of the description. Write the one the description means, or "
              "\"uncertain\" between them; write no value outside them. For a list field, write one entry for each value "
              "given and no other.",
              *рядки]
    т += ["", "=== CHECKLIST ===", ", ".join(п for п in поля_таблиці() if п not in ВИД)]
    return "\n".join(т)


# ---------------------------------------------------------------- читання окремих полів
СИСТЕМНИЙ_ПОЛІВ = ("You re-read named fields of the code record of one clothing or accessory item from a Ukrainian "
                   "online shop for a styling app, from the same photos and shop information as the full record. "
                   "Answer with raw JSON only, no code fence, no commentary.")


@lru_cache(maxsize=8)
def підказка_полів(поля):
    """Системний текст читання кількох полів запису (перечитання поля для каталогу, наряд #5787): ті самі картки полів і ті
    самі правила щодо фото, слів крамниці й «unknown», що й у `підказка`, але відповідь — лише названі поля. Означення поля
    одне: картку дає `_картка_поля`, як у повному записі."""
    в = ВИЗНАЧЕННЯ
    стани = в["стани_en"]
    т = [СИСТЕМНИЙ_ПОЛІВ, "",
         "=== ANSWER ===",
         '{"code": {' + ", ".join(f'"{п}": <value>' for п in поля) + "}}",
         "",
         "=== RULES ===",
         "- " + в["фото_і_крамниця_en"],
         "- Read the shop's title, description, attributes and size table before filling the fields. Use explicit "
         "product type, fabric name and construction details when the photos do not clearly contradict them.",
         "- For a set, assess the set as a whole unless the item message names one part of it.",
         f'- "unknown": {стани["unknown"]}.',
         f'- uncertain: {стани["uncertain"]}.',
         "",
         "=== FIELDS ==="]
    for поле in поля:
        т += [_картка_поля(поле), ""]
    return "\n".join(т[:-1]) + "\n"


def повідомлення_полів(поля, слова_крамниці, фото_шт, таблиця=None, частина=None):
    """Текст користувача для читання полів: слова крамниці, таблиця мірок, частина комплекту (як `повідомлення`) і перелік
    лише названих полів."""
    т = [f"Shop words{', size table' if таблиця else ''} and {фото_шт} photo(s) of one item follow.", "",
         "=== SHOP WORDS ===", слова_крамниці or "(none)"]
    if таблиця:
        т += ["", "=== SIZE TABLE (from the shop; rows separated by ';') ===", таблиця]
    if частина:
        вид, номер, всього = частина
        т += ["", "=== THIS ITEM ===",
              f'The listing sells a set. Read only part {номер} of {всього}, a "{вид}", as one ordinary item, not the set. '
              "The other pieces show only how it is worn."]
    т += ["", "=== CHECKLIST ===", 'Write every field below in "code", in this order, with a value or "unknown".',
          ", ".join(поля)]
    return "\n".join(т)


def прочитати_поля(поля, слова_крамниці, фото, модель, таблиця=None, частина=None):
    """Одне читання названих полів речі (чи її частини): ({поле: значення коду}, відповідь розібрана як запис). Місце не
    потрібне: поле читається за визначенням, а не за місцем (`розібрати` із `повний`)."""
    поля = tuple(поля)
    текст = модель(підказка_полів(поля), повідомлення_полів(поля, слова_крамниці, len(фото), таблиця, частина), фото)
    відповідь = розібрати(текст, None)
    return {п: відповідь["код"][п] for п in поля if п in відповідь["код"]}, відповідь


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
    значення поза формою не гасить поля): «не певний» з однаковими кандидатами — цей кандидат; порожній перелік поля
    «кілька» — «нема» (правило таблиці: «none» за порожній перелік), іншого — «невідомо»; об'єкт самих станів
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
    if isinstance(в, list) and not в:
        return _НЕМА[0] if кілька and "реєстр" not in сп else НЕВІДОМО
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
    а, б = sorted(межі)  # «від» вище за «до» — той самий проміжок між двома щаблями, написаний з іншого кінця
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


def _значення(сп, в, повний):
    """Значення частини чи простого поля зі станами."""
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
         for ч, x in в.items() if ч in сп["частини"]}
    if not о or all(x == НЕВІДОМО for x in о.values()):
        raise _Поза(f"об'єкт без жодної відомої частини: {в!r}")
    if повний:  # частина поза визначенням (`note`, `count`) лишається в повному записі як є; читач бере лише свої
        о.update((ч, x) for ч, x in в.items() if ч not in сп["частини"])
    return о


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
    if all(x["частка"] is None for x in відп):
        блоки = [відтінки.блок(x["код"]) for x in відп]
        if len({x["код"] for x in відп}) != len(відп):
            raise _Поза(f"код відтінку двічі: {в!r}")
        return [{"shade": б} for б in dict.fromkeys(блоки)]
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
    місце = в.get("slot") if в.get("slot") in місця else місця[0] if len(місця) == 1 else НЕВІДОМО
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
    return {"slot": місце, **код}, збої


def поле_запису(поле, в, місце, *, повний=False):
    """Одне поле відповіді моделі → (значення коду або None, збій або None).

    У повному записі зберігаються поля всіх місць і вільні слова в полях з переліком, шкалою й реєстром кольору, а
    значення поза визначенням не гасить поля (наряд #5654, абзац після п.6): пункт переліку, який не читається, випадає
    сам — прочитані поруч лишаються, а збій називає його. Для чинних читачів кожне поле перевіряється за місцем та
    визначенням."""
    if поле not in ПОЛЯ:
        return None, f"{поле}: поля нема у визначенні"
    if поле in ВИВЕДЕНІ:
        return None, f"{поле}: поле виводить код"
    if not повний and not діє(поле, місце):
        if в in _НЕМА or _стан(в):
            return None, None
        return None, f"{поле}: поле не для місця {місце}"
    о = ПОЛЯ[поле]
    сп = о["значення"]
    try:
        if поле == "heel_cm":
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
                return НЕВІДОМО, None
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
    if в in _НЕМА and поле in ПОЛЯ and {"шкала", "реєстр"} & ПОЛЯ[поле]["значення"].keys():
        return None, None
    значення, збій = поле_запису(поле, в, місце)
    if not збій:
        return значення, None
    повне, вада_форми = поле_запису(поле, в, місце, повний=True)
    сп = ПОЛЯ[поле]["значення"] if поле in ПОЛЯ else {}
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
                відомі.extend(прочитане)
        if відомі or вада_форми is None:
            return відомі or None, None
    elif isinstance(в, dict) and "частини" in сп:
        прочитане, вада = поле_запису(поле, _частини_читача(сп, в), місце)
        if вада is None:
            return прочитане, None
    if вада_форми is None:
        return None, None
    return значення, збій


def _частини_читача(сп, пункт):
    """Пункт з частинами без частин, яких читач не прочитає (`"placement": ["hem", "sleeves"]` — кілька значень частини
    «одне»): решта частин пункту лишається, як невідома частина. Головну частину (`what` деталі, `motif` принта) читач
    мусить прочитати — без неї пункт нічого не каже, і він випадає цілим."""
    if not isinstance(пункт, dict) or "частини" not in сп:
        return пункт
    прочитані = {}
    for ч, x in пункт.items():
        try:
            if ч in сп["частини"] and (x in _НЕМА or _значення(сп["частини"][ч], x, False) is not None):
                прочитані[ч] = x
        except _Поза:
            continue
    головна = next(iter(сп["частини"]))
    if головна in пункт and головна not in прочитані:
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


def розібрати(текст, місце):
    """Відповідь моделі → повний запис із кодом, джерелами, описом і збоями форми."""
    # Той самий читач, що на інших межах (`ядро.читач`): перший JSON-обʼєкт; огорожа й текст довкола — не вада.
    сире, _журнал, чому = читач.перший_обʼєкт(текст)
    if сире is None:
        return {"місце": місце, "код": {}, "крамниця": [], "крамниця_каже": {}, "опис": НЕВІДОМО,
                "збої": [f"*: не JSON: {чому}"]}
    код, збої, слова = {}, [], {}
    for поле, в in (сире.get("code") if isinstance(сире.get("code"), dict) else {}).items():
        значення, збій = поле_запису(поле, в, місце, повний=True)
        if збій:
            збої.append(збій)
        if значення is not None:
            код[поле] = значення
        if (збій or значення is None) and поле != "parts" and not _порожнє_слово(в):
            слова.setdefault("code", {})[поле] = в  # слово моделі, яке не лягло у форму поля, не губиться (п.7 паспорта)
    з_крамниці = [п for п in сире.get("from_shop") or [] if isinstance(п, str) and п in код
                  and "крамниця" in ПОЛЯ[п]["джерела"]] if isinstance(сире.get("from_shop"), list) else []
    крамниця = sorted({*з_крамниці, *(п for п in код if "фото" not in ПОЛЯ[п]["джерела"])},
                      key=_ПОРЯДОК.__getitem__)
    каже = {}
    for поле, в in (сире.get("shop_says") if isinstance(сире.get("shop_says"), dict) else {}).items():
        if _порожнє_слово(в):
            continue  # крамниця нічого не каже (`[]`, `unknown`) — ні слова, ні збою
        значення, збій = поле_запису(поле, в, місце, повний=True)
        if збій and поле not in ПОЛЯ:
            слова.setdefault("shop_says", {})[поле] = в  # слово крамниці під назвою поза визначенням — як є
            continue
        if збій and поле not in ВИВЕДЕНІ and поле not in ОЦІНКИ:
            # Слово крамниці поза формою поля — не збій: словника опису слова крамниці не мають (наряд #5654, абзац
            # після п.6), тож воно лишається як є.
            значення, збій = в, None
        if збій:
            збої.append(f"shop_says.{збій}")
            if not _порожнє_слово(в):
                слова.setdefault("shop_says", {})[поле] = в  # слово крамниці у відповіді моделі лишається як є
        elif значення not in (None, НЕВІДОМО) and значення != код.get(поле):
            каже[поле] = значення
    опис_каже = {}
    for поле, в in (сире.get("description_says") if isinstance(сире.get("description_says"), dict) else {}).items():
        if _порожнє_слово(в):
            continue
        значення, збій = поле_запису(поле, в, місце, повний=True)
        if збій:
            збої.append(f"description_says.{збій}")
            if not _порожнє_слово(в):
                слова.setdefault("description_says", {})[поле] = в
        elif значення not in (None, НЕВІДОМО) and значення != код.get(поле):
            опис_каже[поле] = значення
    опис = сире.get("description")
    запис = {"місце": місце, "код": код, "повний_запис": True, "крамниця": крамниця, "крамниця_каже": каже,
             "опис": опис if isinstance(опис, str) and опис and not опис.isspace() else НЕВІДОМО, "збої": збої}
    if опис_каже:
        запис["опис_каже"] = опис_каже  # сумнів опису щодо виду: записаний, а виду не міняє (наряд #5654, п.2)
    if слова:
        запис["слова"] = слова
    return запис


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


# ---------------------------------------------------------------- запис
def _місце_відповіді(код):
    """Місце речі без місця — з виду її відповіді (`місце`): вид одного місця — воно; кольє чи браслет без довжини на
    тілі та «не певний» між видами різних місць — `{"не_певний": [місця]}`; виду нема — «невідомо»."""
    вид = код.get("kind")
    if isinstance(вид, dict) and НЕ_ПЕВНИЙ in вид:
        де = tuple(dict.fromkeys(м for к in вид[НЕ_ПЕВНИЙ] for м in місця_виду(к)))
        return де[0] if len(де) == 1 else {НЕ_ПЕВНИЙ: list(де)} if де else НЕВІДОМО
    return місце(код)


def _без_пробілів_довкола(т):
    поч = next((і for і, знак in enumerate(т) if not знак.isspace()), len(т))
    кін = next((і for і in range(len(т), поч, -1) if not т[і - 1].isspace()), поч)
    return т[поч:кін]


def прочитати_опис(текст):
    """Відповідь першого кроку → опис чи None. Опис — проза: порожня відповідь, коротша за 40 знаків чи JSON-обʼєкт
    замість прози — не опис (модель заповнила форму, якої в запиті нема). Огорожу коду навколо прози (рядок «```» з
    міткою мови й «```» у кінці) знято; слів опису код не тлумачить (п.12)."""
    т = _без_пробілів_довкола(текст if isinstance(текст, str) else "")
    if т[:3] == "```":
        рядок = next((і for і, знак in enumerate(т) if знак == "\n"), len(т))
        т = т[рядок + 1:]
        while т[-3:] == "```":
            т = _без_пробілів_довкола(т[:-3])
        т = _без_пробілів_довкола(т)
    if len(т) < 40 or т[:1] == "{":
        return None
    return т


def описати(назва, фото, модель, частина=None):
    """Крок перший: кадри й назва речі → (опис чи None, викликів). Відповідь, що не опис, — одна нова спроба."""
    for спроб in (1, 2):
        опис = прочитати_опис(модель(ОПИС_СИСТЕМНИЙ, повідомлення_опису(назва, len(фото), частина), фото))
        if опис:
            return опис, спроб
    return None, спроб


def _прибрати(запис, поля):
    """Поля `поля` з коду, слів, джерел і слів крамниці запису."""
    for поле in поля:
        запис["код"].pop(поле, None)
        for де in запис.get("слова", {}).values():
            де.pop(поле, None)
    запис["крамниця"] = [п for п in запис["крамниця"] if п not in поля]
    запис["крамниця_каже"] = {п: в for п, в in запис["крамниця_каже"].items() if п not in поля}
    if "опис_каже" in запис:
        запис["опис_каже"] = {п: в for п, в in запис["опис_каже"].items() if п not in поля}
        if not запис["опис_каже"]:
            del запис["опис_каже"]


def _у_родині(вид, родина):
    """Чи вид відповіді — код родини слова назви чи непевний між її кодами."""
    if isinstance(вид, dict) and isinstance(вид.get(НЕ_ПЕВНИЙ), list):
        return set(вид[НЕ_ПЕВНИЙ]) <= set(родина)
    return вид in родина


def _прочитати_вид(місце, опис, слова_крамниці, модель, таблиця=None, частина=None, назва=None, родина=None):
    """Вид і частини комплекту → (запис лише з ними, викликів). `родина` — коди, які називає слово назви (`вид_назви`,
    наряд #5654 пп.2, 4): один код, крім набору, пише код без запиту («вид_з»: «назви»); кілька чи набір — модель обирає
    серед них за описом (і пише частини набору), відповідь поза родиною — одна нова спроба, далі — перший код родини зі
    збоєм. Без родини модель читає вид за підписом фото, описом і словами крамниці (`підказка_виду`); відповідь без
    виду чи з видом поза переліком — одна нова спроба (з цим видом у тексті)."""
    if родина and len(родина) == 1 and родина[0] != "set":
        запис_виду = розібрати(json.dumps({"code": {"kind": родина[0], "parts": "none"}, "from_shop": ["kind"]}),
                               місце)
        запис_виду["вид_з"] = "назви"
        _прибрати(запис_виду, [п for п in поля_моделі(None) if п not in (ВИД[:1] if частина else ВИД)])
        return запис_виду, 0
    поза = None
    for викликів in (1, 2):
        запис_виду = розібрати(модель(підказка_виду(), повідомлення_виду(опис, слова_крамниці, таблиця, частина, поза,
                                                                        назва, родина), ()), місце)
        вид = запис_виду["код"].get("kind")
        поза = вид if родина and "kind" in запис_виду["код"] and not _у_родині(вид, родина) else \
            _вид_поза_переліком(вид)
        if "kind" in запис_виду["код"] and поза is None:
            break
    if родина:
        запис_виду["вид_з"] = "родини назви"
        if поза is not None or "kind" not in запис_виду["код"]:
            запис_виду["збої"].append(f"kind: поза родиною назви ({', '.join(родина)}): "
                                     f"{json.dumps(вид, ensure_ascii=False)}")
            запис_виду["код"]["kind"] = родина[0]
    _прибрати(запис_виду, [п for п in поля_моделі(None) if п not in (ВИД[:1] if частина else ВИД)])
    return запис_виду, викликів


def описати_річ(місце_речі, слова_крамниці, фото, модель, таблиця=None, назва=None, вид_назви=None):
    """Лише перший крок на річ, без таблиці (прохід каталогу описами, наряд #5654): опис із кадрів і назви, вид і
    частини комплекту (`_прочитати_вид`) і опис кожної частини тими самими кадрами. Запис несе опис, частини запису з
    їхніми описами (`описи_запису` бере їх для другого кроку) і код лише з виду й частин; місце — як у `записати`."""
    опис, викликів = описати(назва, фото, модель)
    if опис is None:
        return {"місце": місце_речі if місце_речі is not None else НЕВІДОМО, "код": {}, "крамниця": [],
                "крамниця_каже": {}, "опис": НЕВІДОМО, "збої": ["*: опису нема: відповідь першого кроку — не опис"],
                "викликів": викликів, "джерело_місця": "каталог" if місце_речі is not None else "код"}
    запис, спроб = _прочитати_вид(місце_речі, опис, слова_крамниці, модель, таблиця, назва=назва,
                                  родина=вид_назви(назва) if вид_назви else None)
    запис.update({"опис": опис, "викликів": викликів + спроб})
    частини = запис["код"].get("parts")
    if isinstance(частини, list) and частини and all(isinstance(ч, dict) for ч in частини):
        опис_частин = []
        for н, ч in enumerate(частини, 1):
            опис_ч, спроб = описати(назва, фото, модель, частина=(_вид_частини(ч), н, len(частини)))
            запис["викликів"] += спроб
            опис_частин.append({"опис": опис_ч} if опис_ч else None)
            if опис_ч is None:
                запис["збої"].append(f"parts[{н}]: опису частини нема")
        запис["частини_запису"] = опис_частин
    return _місце_й_виведене(запис, місце_речі)


def _коди_знайденого(сп, кандидати, де, збої):
    """Кандидати словника → коди визначення (синонім — його код, шкала — щабель чи «від–до») без повторів; кандидат
    поза визначенням — збій запису, а не значення."""
    коди = []
    for x in кандидати if isinstance(кандидати, list) else [кандидати]:
        try:
            код = _одне(сп, x, False)
        except _Поза as помилка:
            збої.append(f"{де}: словник опису: {помилка}")
            continue
        if код not in коди:
            коди.append(код)
    return коди


def _знайдене(знайти, опис, місце_):
    """Що код знайшов у словах опису (`знайти(опис, місце)` — словник опису поза ядром, наряд #5654 п.4) → ({поле:
    [кандидати]} чи {поле: {частина: [кандидати]}}, збої): лише поля цього місця й значення їхнього визначення; для
    переліку з частинами (принт) — лише головна частина. Набір словник не читає: його опис — про всі частини разом, а
    кожну частину читають окремо. Слів ядро не читає — лише форму й місце знайденого."""
    if знайти is None or місце_ not in МІСЦЯ or місце_ == "комплект":
        return {}, []
    вихід, збої = {}, []
    сире = знайти(опис, місце_) or {}
    for поле in sorted((п for п in сире if п in ПОЛЯ and п not in ВИВЕДЕНІ and діє(п, місце_)), key=_ПОРЯДОК.__getitem__):
        к = сире[поле]
        сп = ПОЛЯ[поле]["значення"]
        if "частини" in сп:
            головна = next(iter(сп["частини"]))
            свої = (головна,) if ПОЛЯ[поле]["кратність"] == "кілька" else tuple(сп["частини"])
            частини = {ч: _коди_знайденого(сп["частини"][ч], кч, f"{поле}.{ч}", збої)
                       for ч, кч in (к.items() if isinstance(к, dict) else ()) if ч in свої}
            частини = {ч: кч for ч, кч in частини.items() if кч}
            if частини:
                вихід[поле] = частини
        elif ПОЛЯ[поле]["кратність"] != "кілька":
            коди = _коди_знайденого(сп, к, поле, збої)
            if коди:
                вихід[поле] = коди
    return вихід, збої


def _вибір(в, кандидати):
    """Значення поля за знайденим: одне — воно; кілька — вибір моделі серед них (чи її «не певний» між ними), а поза
    ними — «не певний» між знайденими, понад три — «невідомо»."""
    if len(кандидати) == 1:
        return кандидати[0]
    if в in кандидати:
        return в
    if isinstance(в, dict) and set(в) == {НЕ_ПЕВНИЙ} and all(x in кандидати for x in в[НЕ_ПЕВНИЙ]):
        return в
    return {НЕ_ПЕВНИЙ: list(кандидати)} if len(кандидати) <= 3 else НЕВІДОМО


def _за_знайденим(запис, знайдене):
    """Знайдене кодом в описі стає кодом запису (наряд #5654 п.4: розкладає код, модель на річ — лише там, де код не
    може, і тоді обирає серед знайденого). Перелік із частинами (принт) — пункт на кожне знайдене значення головної
    частини й лише на них; решту частин пункту дає модель. Поля з опису — `з_опису`, а не «крамниця»; інше значення
    моделі — `модель_каже`."""
    код = запис["код"]
    каже = {}
    for поле, к in знайдене.items():
        було = код.get(поле, НЕВІДОМО)
        if isinstance(к, dict) and ПОЛЯ[поле]["кратність"] == "кілька":
            головна, коди = next(iter(к.items()))
            пункти = [x for x in (було if isinstance(було, list) else ())
                      if isinstance(x, dict) and x.get(головна) in коди]
            стало = пункти + [{головна: з} for з in коди if all(x[головна] != з for x in пункти)]
        elif isinstance(к, dict):
            стало = dict(було) if isinstance(було, dict) and НЕ_ПЕВНИЙ not in було else {}
            for ч, кч in к.items():
                стало[ч] = _вибір(стало.get(ч), кч)
        else:
            стало = _вибір(було, к)
        if було != стало and було != НЕВІДОМО:
            каже[поле] = було
        код[поле] = стало
    if знайдене:
        запис["з_опису"] = list(знайдене)
        запис["крамниця"] = [п for п in запис["крамниця"] if п not in знайдене or "фото" not in ПОЛЯ[п]["джерела"]]
    if каже:
        запис["модель_каже"] = каже


def розкласти(місце, опис, слова_крамниці, модель, таблиця=None, частина=None, вид=None, знайти=None, назва=None,
              родина=None):
    """Крок другий: опис і слова крамниці без кадрів → (запис `розібрати` з цим описом, викликів). Спершу вид і частини
    комплекту окремим коротким запитом (`підказка_виду`; відповідь без виду — одна нова спроба), потім решта таблиці з
    уже відомим видом (`підказка_таблиці`: кожне поле про кожну річ; не JSON чи огризок — чотири поля й менше — одна нова
    спроба). `вид` — уже відомий вид (частина комплекту — з переліку частин набору): тоді запиту виду нема. Вид поза
    переліком (власне слово, з якого місця не взяти) — одна нова спроба з цим видом у тексті. Оцінок (`ОЦІНКИ`) другий крок не пише: якщо модель
    їх таки дала, у запис вони не йдуть — їх тримає чинний файл. `знайти(опис, місце)` — словник опису (наряд #5654
    п.4): знайдене ним у словах опису модель бачить у запиті й обирає серед нього (`_за_знайденим`); місце для нього —
    передане чи з прочитаного виду. `назва` — підпис фото, з яким писано опис: що це за річ, каже він (`підказка_виду`);
    `родина` — коди виду, які називає слово назви (`_прочитати_вид`)."""
    викликів = 0
    if вид is None:
        запис_виду, викликів = _прочитати_вид(місце, опис, слова_крамниці, модель, таблиця, частина, назва, родина)
    else:
        запис_виду = {"код": {"kind": вид}, "крамниця": [], "крамниця_каже": {}, "збої": []}
    вид = запис_виду["код"].get("kind", НЕВІДОМО)
    місце_опису = місце if місце in МІСЦЯ else _місце_відповіді(запис_виду["код"])
    знайдене, збої_знайденого = _знайдене(знайти, опис, місце_опису)
    for спроб in (1, 2):
        текст = повідомлення_таблиці(опис, слова_крамниці, таблиця, частина, вид, знайдене)
        запис = розібрати(модель(підказка_таблиці(), текст, ()), місце)
        if len(запис["код"]) > 4:  # відповідь не JSON дає порожній код
            break
    _прибрати(запис, (*ОЦІНКИ, *ВИД))
    запис["код"] = {**запис_виду["код"], **запис["код"]}
    запис["крамниця"] = sorted({*запис_виду["крамниця"], *запис["крамниця"]}, key=_ПОРЯДОК.__getitem__)
    запис["крамниця_каже"] = {**запис_виду["крамниця_каже"], **запис["крамниця_каже"]}
    запис.pop("опис_каже", None)
    if запис_виду.get("опис_каже"):
        запис["опис_каже"] = запис_виду["опис_каже"]
    if запис_виду.get("вид_з"):
        запис["вид_з"] = запис_виду["вид_з"]
    запис["збої"] = запис_виду["збої"] + запис["збої"] + збої_знайденого
    _за_знайденим(запис, знайдене)
    слова = {де: {**запис_виду.get("слова", {}).get(де, {}), **запис.get("слова", {}).get(де, {})}
             for де in {*запис_виду.get("слова", {}), *запис.get("слова", {})}}
    запис["слова"] = {де: сл for де, сл in слова.items() if сл}
    if not запис["слова"]:
        del запис["слова"]
    запис["опис"] = опис
    return запис, викликів + спроб


def _вид_частини(частина):
    """Вид частини з переліку набору — словами для опису частини: вид, «a or b» для непевного, інакше «part»."""
    вид = частина.get("kind")
    if isinstance(вид, str):
        return вид
    return " or ".join(вид[НЕ_ПЕВНИЙ]) if isinstance(вид, dict) and isinstance(вид.get(НЕ_ПЕВНИЙ), list) else "part"


def _прочитати_частину(модель, назва, слова_крамниці, фото, таблиця, частина, слот, опис=None, вид=None, знайти=None):
    """Одна частина комплекту — окремо, як річ (паспорт, п.1): опис тими самими кадрами й назвою (якщо його ще нема) і
    таблиця з нього та тексту крамниці. Вид частини — з переліку частин набору (`вид`), коли він там є. Поля частини беруться лише
    з її таблиці: з рівня набору в частину код нічого іншого не переносить."""
    місце = слот if слот in МІСЦЯ else None
    викликів = 0
    if опис is None:
        опис, викликів = описати(назва, фото, модель, частина=частина)
    if опис is None:
        return {"код": {}, "збої": ["опису частини нема"], "опис": НЕВІДОМО}, викликів
    запис, спроб = розкласти(місце, опис, слова_крамниці, модель, таблиця, частина,
                             вид if вид not in (None, НЕВІДОМО) else None, знайти, назва)
    return запис, викликів + спроб


def записати(місце_речі, слова_крамниці, фото, модель, таблиця=None, описи=None, назва=None, знайти=None,
             вид_назви=None):
    """Фото, назва й слова крамниці → запис {місце, код, крамниця, крамниця_каже, опис, збої, джерело_місця, викликів}.

    Два кроки (паспорт `Річ-запис-речі`, «Чинне зараз», п.1): `описати` — модель дивиться на кадри з назвою речі (підпис
    фото) й пише опис; тексту крамниці вона не бачить; `розкласти` — той опис і слова крамниці без кадрів стають
    таблицею коду. `модель(системний, користувацький, фото)`
    повертає текст відповіді; другий крок кличе її без кадрів. `описи` — уже написані описи цієї речі ({"опис": …,
    "частини": {"<номер>": …}}): тоді кадри вдруге не читають, а повторюють лише другий крок (зміна таблиці). Другого
    читання тієї самої речі для звірки чи зведення нема. Комплект: таблиця набору дає перелік частин (вид, місце), а
    кожну частину описують і розкладають окремо, один раз, як річ. Місце — каталожне; вид іншого місця лише позначає
    джерело місця «каталог». Якщо місце не передано, його визначає вид відповіді (`_місце_відповіді`). `знайти` —
    словник опису для другого кроку набору й кожної частини (`розкласти`); `вид_назви(назва)` — коди виду, які
    називає слово назви (словник назв поза ядром, `_прочитати_вид`)."""
    без_місця = місце_речі is None
    описи = описи or {}
    опис, викликів = (описи["опис"], 0) if описи.get("опис") else описати(назва, фото, модель)
    if опис is None:
        return {"місце": місце_речі if not без_місця else НЕВІДОМО, "код": {}, "крамниця": [], "крамниця_каже": {},
                "опис": НЕВІДОМО, "збої": ["*: опису нема: відповідь першого кроку — не опис"], "викликів": викликів,
                "джерело_місця": "код" if без_місця else "каталог"}
    запис, спроб = розкласти(місце_речі, опис, слова_крамниці, модель, таблиця, знайти=знайти, назва=назва,
                             родина=вид_назви(назва) if вид_назви else None)
    код = запис["код"]
    запис["викликів"] = викликів + спроб
    частини = код.get("parts")
    if isinstance(частини, list) and частини and all(isinstance(ч, dict) for ч in частини):
        нові, опис_частин = [], []
        описи_частин = описи.get("частини") or {}
        for н, ч in enumerate(частини, 1):
            чит, спроб = _прочитати_частину(модель, назва, слова_крамниці, фото, таблиця,
                                            (_вид_частини(ч), н, len(частини)),
                                            ч.get("slot"), описи_частин.get(str(н)), ч.get("kind"), знайти)
            запис["викликів"] += спроб
            if not set(чит["код"]) - set(ВИД):  # таблиця частини не прочиталась: вид і місце — з набору, збій — у запису
                запис["збої"].append(f"parts[{н}]: частину не прочитано: {'; '.join(чит['збої'])[:200]}")
                нові.append(ч)
                опис_частин.append({"опис": чит["опис"]} if чит["опис"] != НЕВІДОМО else None)
                continue
            запис["збої"] += [f"parts[{н}].{з}" for з in чит["збої"]]
            слот = ч.get("slot") if ч.get("slot") in МІСЦЯ else _місце_відповіді(чит["код"])
            слот = слот if isinstance(слот, str) else НЕВІДОМО
            нові.append({"slot": слот, **чит["код"]})
            if чит.get("слова"):
                запис.setdefault("слова", {}).setdefault("parts", {})[str(н)] = чит["слова"]
            опис_частин.append({"опис": чит["опис"],
                                **({"крамниця_каже": чит["крамниця_каже"]} if чит.get("крамниця_каже") else {})})
        код["parts"] = нові
        запис["частини_запису"] = опис_частин
    return _місце_й_виведене(запис, місце_речі)


def _місце_й_виведене(запис, місце_речі):
    """Місце з виду відповіді, коли його не передано, джерело місця й виведені поля (`вивести`)."""
    код = запис["код"]
    без_місця = місце_речі is None
    if без_місця:
        місце_речі = _місце_відповіді(код)
        запис["місце"] = місце_речі
    запис["джерело_місця"] = "код" if без_місця or місце(код) == місце_речі else "каталог"
    код.update(вивести(код, місце_речі))
    return запис


def з_відповіді(текст, місце_речі=None):
    """Відповідь одним викликом за спільною карткою (`підказка`: код, джерела й опис разом) → запис: розбір, місце з
    виду, виведені поля. Так читає зоровий запит покупки (`фото_покупки`); частини набору — як у відповіді."""
    return _місце_й_виведене(розібрати(текст, місце_речі), місце_речі)


def описи_запису(запис):
    """Описи першого кроку з готового запису ({"опис": …, "частини": {"<номер>": …}}) — для `записати(..., описи=…)`,
    коли міняється лише таблиця."""
    if not isinstance(запис, dict) or not isinstance(запис.get("опис"), str) or запис["опис"] == НЕВІДОМО:
        return {}
    частини = {str(н): ч["опис"] for н, ч in enumerate(запис.get("частини_запису") or (), 1)
               if isinstance(ч, dict) and isinstance(ч.get("опис"), str) and ч["опис"] != НЕВІДОМО}
    return {"опис": запис["опис"], **({"частини": частини} if частини else {})}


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
