"""Пошук покупки в каталозі: справжні речі від найближчої до її слів (#6978).

Шукану річ модель описує тими самими умовами, що й названу, бажану чи відмовлену в розмові (`умови_речі`): другого
словника для пошуку нема. Код лічить вид, ціну й відстань до названих ознак; чи річ справді та, яку вона має на думці,
вирішує модель. Ознака, якої запис не дає чи дає іншою, речі не викидає, а відсуває: точний збіг казав «нема» про речі,
які в крамниці є.
"""
from collections import Counter
from math import log
from typing import NamedTuple

from . import питання_речі, пул, розміри, умови_речі
from .вимоги import місця
from .договір_розмови import ЗАПИС_ПОСИЛАННЯ
from .поняття import НЕВІДОМО
from .річ_таблиці import ІНШЕ, КОМПЛЕКТ, СПИСКИ
from .умови_речі import Збіг

# Відповіді, за якими річ видно: їх несе рядок найближчої речі, і ними різняться картки знайденого (`вигляд`).
_ВИГЛЯД = ("colours.family", "colours.lightness", "hem", "fit.top", "fit.hips", "toward hem", "pattern.what",
           "surface", "shine.amount", "details.what", "material.what")
# Чим річ схожа на іншу, крім вигляду: форма взуття, сумки й прикраси. Решту («тепла», «святкова») вона назве сама.
_СХОЖА = ("kind", *_ВИГЛЯД, "shoe.top ends at", "shoe.heel height", "shoe.toe shape", "bag.shape", "bag.size",
          "jewellery.scale", "jewellery.hangs to")
_ПРО_ЦЕ = ("kind", "place")
ПОЗА_СЛОВНИКОМ = "beyond_record"
# Колір вона каже звичною назвою, і запис має таку саму («camel», «cream»): родина й світлота зводять кемел до
# коричневого, а кремове до білого, і «бежеве» губило кожну четверту бежеву річ.
НАЗВИ_КОЛЬОРУ, _НАЗВА = "colour_names", "colours.plain name"
БЕЗ = "without"
# Її розмір: пари, якої в ньому певно нема, вона не побачить (`розміри.продає`).
РОЗМІР = "size"
# Чия річ — слово крамниці (`<vendor>`) чи сама крамниця: запис за фото цього не знає.
ЧИЄ = "made_by"
# Сусіднє, яке ще звуть її словом (кремове для «бежевого»), іде після названого, а не впереміш із ним.
КРАЙ, НАЗВИ_КРАЮ = "edge", "edge_colour_names"
_НАЗВИ = {"type": "array", "minItems": 1, "items": {"type": "string", "enum": [*питання_речі.слова(_НАЗВА)]}}
ПАРАМЕТРИ = {
    "record": {**ЗАПИС_ПОСИЛАННЯ,
               "description": "the item she looks for: вид or місце when she names one, and every quality she names that has a key"},
    НАЗВИ_КОЛЬОРУ: {**_НАЗВИ,
                    "description": "the colour she looks for: every name in the list of a shade that is exactly what her word "
                                   "names, not only its translation; record then has no colours.family and no "
                                   "colours.lightness"},
    НАЗВИ_КРАЮ: {**_НАЗВИ, "description": "names of the neighbouring shades that some people would still call by her word: such "
                                          "items come after the exact ones"},
    КРАЙ: {**ЗАПИС_ПОСИЛАННЯ,
           "description": "for keys of record, their neighbouring answers that some people would still call by her word: such "
                          "items come after the exact ones"},
    ПОЗА_СЛОВНИКОМ: {"type": "object", "additionalProperties": False, "required": ["what"], "properties": {
        "what": {"type": "string", "minLength": 1,
                 "description": "the item she means, in plain English, with what no answer of any key says and what it "
                                "looks like"},
        "lists": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": [*СПИСКИ]},
                  "description": "the lists of the record where a describer would write of it; left out for the shape, cut or "
                                 "look of the whole item"}},
        "description": "only when she names a thing no answer of any key says: a reader then goes through the describers' own "
                       "words and picks the items that are it, among those that fit record; so record still has every key "
                       "that is true of it"},
    # «Без акрилу» перелік решти волокон не каже: вовна з акрилом у ньому теж є.
    БЕЗ: {"type": "array", "minItems": 1, "items": ЗАПИС_ПОСИЛАННЯ,
          "description": "what the item must not be or have, one entry for each thing she rules out; never list in record all "
                         "that is left instead"},
    ЧИЄ: {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1},
          "description": "the brand or the shop whose items she wants, when she names one: its name in Latin letters as on "
                         "its label; it never goes in beyond_record"},
    РОЗМІР: {"type": "object", "additionalProperties": False, "minProperties": 1, "properties": {
        "letters": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": [*розміри.ЛІТЕРИ]}},
        **{система: {"type": "array", "minItems": 1, "items": {"type": "number", "minimum": від, "maximum": до}}
           for система, (від, до) in розміри.МЕЖІ.items()}},
        "description": "her own size of clothes or shoes: give it with every search for clothes or shoes once she has named it, "
                       "in this message, earlier in conversation or in her_profile, so that she need not repeat it; every "
                       "system she named, as she named it: ua is the ordinary number of clothes, eu only when she says it is "
                       "European, jeans the waist number of jeans; never worked out from her measurements or from another "
                       "system; for somebody else, their size"},
    # Межа ціни — не відповідь запису, а число з її слів: відбирається за ціною картки.
    "max_price": {"type": "integer", "minimum": 1,
                  "description": "Highest price in hryvnias, only when she names a limit; for cheaper than a "
                                 "shown item, below that item's price"}}


def _ціна(р):
    """Ціна картки в гривнях; 0 чи нічого — крамниця ціни не дає (`фід_розбір.чиста_ціна`)."""
    ціна = р.get("ціна")
    return ціна if isinstance(ціна, (int, float)) and not isinstance(ціна, bool) and ціна > 0 else None


def чиє_рядка(р):
    """Бренд і крамниця речі — ті, що їх дає крамниця."""
    return tuple(в for в in (р.get("бренд"), р.get("магазин")) if в)


class Знахідка(NamedTuple):
    рядок: dict
    близькість: tuple      # менша — ближча до сказаного
    інше: tuple            # названі ознаки, які в речі не такі
    не_сказано: tuple      # названі ознаки, про які запис мовчить
    певна: bool = True     # ні вид, ні ознака не стоять між названим і сусіднім (`Збіг.МЕЖА`)
    вид: str | None = None  # котрий із кількох названих видів


_ПОПЕРЕДУ = ("max_price",)
# Запис не каже, чи не порушує річ відмови, про яку вона сказала раніше, а не в цьому пошуку.
ВІДМОВА = "her_refusal"


def _перевірити_слова(запис):
    for ключ, названі in запис.items():
        if not названі or ключ != умови_речі.СКЛАД and not set(названі) <= set(умови_речі.СЛОВНИК.get(ключ, ())):
            raise ValueError(f"find_item: unsupported value for record.{ключ}")


def _без(опис):
    """Чого в речі не має бути — умови тієї самої мови, що й відмова дня (`умови_речі.порушує`)."""
    без = опис.get(БЕЗ) or ()
    if not isinstance(без, (list, tuple)) or not all(isinstance(умови, dict) and умови for умови in без):
        raise ValueError("find_item: unsupported value for without")
    for умови in без:
        _перевірити_слова(умови)
    return без


def поза_словником(опис):
    """Назване, чого словник не має: `(що саме, у яких списках запису про це писали б)`; не назвала — None."""
    поза = опис.get(ПОЗА_СЛОВНИКОМ)
    if поза is None:
        return None
    if (not isinstance(поза, dict) or set(поза) - {"what", "lists"} or not isinstance(поза.get("what"), str)
            or not поза["what"] or not isinstance(поза.get("lists", ()), (list, tuple))
            or not set(поза.get("lists", ())) <= set(СПИСКИ)):
        raise ValueError(f"find_item: unsupported value for {ПОЗА_СЛОВНИКОМ}")
    return поза["what"], tuple(поза.get("lists", ()))


def вільні_слова(запис, списки=()):
    """Що модель написала про річ своїми словами: рядок `more` і назви пунктів названих списків. Не писала — порожньо."""
    частини = [(ч.ще, *(п.назва for список in списки for п in ч.списки.get(список) or ())) for ч in (запис, *запис.речі)]
    return "; ".join(dict.fromkeys(с for ч in частини for с in ч if с))


def _прочитати_опис(опис):
    """Аргументи `find_item` → (умови виду, решта умов — за питаннями, межа ціни чи None, сусіднє). Слово
    поза переліком чи порожній опис — `ValueError`. Виду вона могла й не назвати («щось червоне з шовку»)."""
    запис = опис.get("record") if isinstance(опис, dict) else None
    без = _без(опис) if isinstance(опис, dict) else ()
    поза = поза_словником(опис) if isinstance(опис, dict) else None
    назви = опис.get(НАЗВИ_КОЛЬОРУ) if isinstance(опис, dict) else None
    край = (опис.get(КРАЙ) or {}) if isinstance(опис, dict) else {}
    # «дешевше», «без шовку» — теж опис
    без_запису = isinstance(опис, dict) and (опис.get("max_price") or без or поза or назви or опис.get(ЧИЄ)
                                               or опис.get(РОЗМІР))
    if запис is None and без_запису:
        запис = {}
    if not isinstance(запис, dict) or not запис and not без_запису:
        raise ValueError("find_item: name at least one key of record")
    if not isinstance(край, dict):
        raise ValueError(f"find_item: unsupported value for {КРАЙ}")
    _перевірити_слова(запис)
    _перевірити_слова(край)
    if назви is not None:
        for ключ in (НАЗВИ_КОЛЬОРУ, НАЗВИ_КРАЮ):
            слова = опис.get(ключ, ())
            if (not isinstance(слова, (list, tuple)) or not слова and ключ in опис
                    or not set(слова) <= set(питання_речі.слова(_НАЗВА))):
                raise ValueError(f"find_item: unsupported value for {ключ}")
        запис = {**{к: с for к, с in запис.items() if к not in ("colours.family", "colours.lightness")}, _НАЗВА: назви}
        край = {**край, _НАЗВА: опис.get(НАЗВИ_КРАЮ, ())}
    чиє = опис.get(ЧИЄ, ())
    if not isinstance(чиє, (list, tuple)) or not all(isinstance(н, str) and н for н in чиє):
        raise ValueError(f"find_item: unsupported value for {ЧИЄ}")
    if РОЗМІР in опис:
        розміри.перевірити(опис[РОЗМІР])
    ціна = опис.get("max_price")
    if ціна is not None and (type(ціна) is not int or ціна < 1) or set(опис) - ПАРАМЕТРИ.keys():
        raise ValueError("find_item: unsupported arguments")
    # Частини одного списку — про один його пункт, обсяг усієї речі — про всі її зони; інші ключі — кожен сам.
    решта, разом = {}, {*СПИСКИ, *(("fit",) if умови_речі.уся_річ(запис) else ())}
    for ключ, названі in запис.items():
        if ключ not in _ПРО_ЦЕ:
            питання = питання_речі.ВІДПОВІДІ.get(ключ, {}).get("питання")
            решта.setdefault(питання if питання in разом else ключ, {})[ключ] = названі
    край = {к: [с for с in край[к] if с not in запис[к]] for к in край if к in запис}
    return {к: запис[к] for к in _ПРО_ЦЕ if запис.get(к)}, решта, ціна, {к: с for к, с in край.items() if с}


def _родини(запис, назви):
    """Родини тих кольорів речі, що звуться названою назвою."""
    return {с for ч in запис.речі or (запис,) for к in ч.кольори if not set(назви).isdisjoint(к["plain name"].слова)
            for с in к["family"].слова}


# Де колір видно як колір самої речі, а не оздоби, підошви чи підкладки.
_САМА_РІЧ = ("base", "second base", "pattern", "top part", "bottom part", "sleeves")
_ВИДНО = ("main", "noticeable")


def _уся_такого_кольору(запис, умови):
    """Чи річ на вигляд названого кольору вся. Чорно-біла в зебру має й молочну основу, та «молочним» її не назве ніхто."""
    частини = {питання_речі.ВІДПОВІДІ[к]["частина"]: слова for к, слова in умови.items()}
    if {"where", "amount"} & частини.keys():
        return True

    def чужий(колір):
        return (колір["where"].є(*_САМА_РІЧ) and колір["amount"].є(*_ВИДНО)
                and any(колір[ч].знаємо and set(колір[ч].слова).isdisjoint(слова) for ч, слова in частини.items()))
    return any(not any(map(чужий, ч.кольори)) for ч in запис.речі or (запис,))


def _рисунок_видно(запис, умови):
    """Чи названий рисунок укриває річ і видний на ній: ні квітка на рукаві, ні чорне мереживо — ще не «в квіточку»."""
    if {"pattern.where", "pattern.spot", "pattern.contrast"} & умови.keys():
        return True
    свої = [п for ч in запис.речі or (запис,) for п in ч.списки.get("pattern") or ()
            if not set(п["what"].слова).isdisjoint(умови.get("pattern.what", ()))]
    return not свої or any((not п["where"].знаємо or п["where"].є("all over")) and п["contrast"].слова != ("quiet",)
                           for п in свої)


def _зветься(запис, умови, край):
    """Чи картка назве якийсь колір речі названим словом або сусіднім. Запис вагається між двома назвами («шоколадні чи
    бордові») — картка каже першу (`назва_речі.слово_кольору`), і на «бордові» така річ не та. Відтінок поза переліком
    назв судить родина (`_звірити`)."""
    назви = {ІНШЕ, *умови[_НАЗВА], *край.get(_НАЗВА, ())}
    решта = {питання_речі.ВІДПОВІДІ[к]["частина"]: слова for к, слова in умови.items() if к != _НАЗВА}
    рядки = [к for ч in запис.речі or (запис,) for к in ч.кольори]
    return not рядки or any(next(iter(к["plain name"].слова), ІНШЕ) in назви for к in рядки
                            if all(к[частина].є(*слова) is not False for частина, слова in решта.items()))


def _звірити(запис, умови, край, рисунок_названо):
    """Наскільки річ така, як названо: сусіднє (`край`) і те, що на речі лише подекуди, — `Збіг.МЕЖА`, після точного."""
    if _НАЗВА in умови and not _зветься(запис, умови, край):
        return Збіг.НІ
    збіг = умови_речі.звірити(запис, умови)
    if збіг is Збіг.ТАК:
        if (_НАЗВА in умови or "colours.family" in умови) and not рисунок_названо and not _уся_такого_кольору(запис, умови):
            return Збіг.МЕЖА
        return збіг if _рисунок_видно(запис, умови) else Збіг.МЕЖА
    ще = {к: [*умови[к], *край[к]] for к in умови if к in край}
    if ще:
        збіг = max(збіг, min(Збіг.МЕЖА, умови_речі.звірити(запис, {**умови, **ще})))
    # Відтінку, якого в переліку назв нема («other: taupe»), називає лише родина: «коричневе» — і таупове з коричневих.
    if збіг < Збіг.МЕЖА and _НАЗВА in умови and (родини := _родини(запис, (ІНШЕ,)).intersection(умови[_НАЗВА])):
        без_назви = {к: с for к, с in умови.items() if к != _НАЗВА}
        збіг = max(збіг, min(Збіг.МЕЖА, умови_речі.звірити(запис, {**без_назви, "colours.family": sorted(родини)})))
    return збіг


def _звірити_вид(запис, про_це, край):
    """Вид чи місце. Назване лише місце, а виду річ не має («сумка» — і ремінець до неї), — після справжніх сумок."""
    збіг = _звірити(запис, про_це, край, False)
    if збіг is Збіг.ТАК and "kind" not in про_це and all(ч["kind"].слова == (ІНШЕ,) for ч in запис.речі or (запис,)):
        return Збіг.МЕЖА
    return збіг


def _далекість_кольору(запис, умови, родини):
    """Наскільки інший колір: спершу родина, далі решта названого про нього. `родини` — якої родини назване звичною
    назвою (`_родини` знайденого)."""
    інші = [к for к, названі in умови_речі.колір(умови).items()
            if умови_речі.звірити(запис, {к: названі}) is Збіг.НІ]
    if _НАЗВА in інші and родини:
        чужа = умови_речі.звірити(запис, {"colours.family": sorted(родини)}) is Збіг.НІ
    else:
        чужа = "colours.family" in інші
    return (чужа, len(інші))


_КОШТУЄ = {Збіг.ТАК: 0, Збіг.МЕЖА: .5, Збіг.НЕ_ЗНАЄМО: 1, Збіг.НІ: 2}


def _названі_кольори(запис, назви):
    """Кольори речі, які звуться названою назвою, — умовами її прохання: «чорну» каже про чорне сильніше за «без
    чорного»."""
    частини = ("family", "lightness", "purity", "undertone")
    return tuple({f"colours.{ч}": к[ч].слова for ч in частини if к[ч].слова}
                 for р in запис.речі or (запис,) for к in р.кольори if not set(назви).isdisjoint(к["plain name"].слова))


def знайти(каталог, опис, відмови=None):
    """Опис → (точні, ближчі, лічба): речі, що мають усе назване; решта речей того самого виду, для кожної з яких видно,
    чого в ній не так; `of_kind` — скільки речей виду, `без_коду` — скільки записів мовчить про ознаку (для журналу).
    Речі з тим, що вона виключила (`БЕЗ`) чи від чого відмовилась раніше (`відмови` дня; крім того, що зараз сама
    просить, `умови_речі.чинні`), нема ні там, ні там.

    Речі, якої крамниця в її розмірі певно не має (`РОЗМІР`), теж нема; розмірів крамниця не каже — річ серед ближчих.

    Близькість: спершу ціна в межі, далі решта названого — що рідша ознака серед речей цього виду, то дорожче її
    втратити (чорних спідниць багато, з паєтками мало); мовчання запису коштує половину, сусідня сходинка — чверть;
    з речей іншого кольору ближча та, що тієї самої родини."""
    про_це, ознаки, межа, край = _прочитати_опис(опис)
    без = _без(опис)
    назви = опис.get(НАЗВИ_КОЛЬОРУ) or ()
    її_відмови = умови_речі.чинні(відмови, {**(опис.get("record") or {}), **({_НАЗВА: назви} if назви else {})})
    де, комплект = місця(про_це | {"kind": [*про_це["kind"], *край["kind"]]} if "kind" in край else про_це), умови_речі.про_комплект(про_це)
    рисунок = any(питання_речі.ВІДПОВІДІ.get(к, {}).get("питання") == "pattern" or к == "pattern" for к in ознаки)
    речі, без_коду, мають, виключено, відмовлено, не_той, родини = [], Counter(), Counter(), 0, 0, 0, set()
    чиї = set(опис.get(ЧИЄ) or ())
    види = про_це["kind"] if len(про_це.get("kind", ())) > 1 else ()
    for р in каталог:
        if not isinstance(р, dict) or р.get("без_показу") or not р.get("id"):
            continue
        if де and р.get("слот") not in (None, НЕВІДОМО, *де):
            continue
        запис = пул.прочитана(р).запис
        збіг = Збіг.НЕ_ЗНАЄМО if запис is None else _звірити_вид(запис, про_це, край) if про_це else Збіг.ТАК
        if запис is None or збіг < Збіг.МЕЖА:
            без_коду["kind"] += запис is None
            continue
        if КОМПЛЕКТ in запис.місця and про_це and not комплект:  # просила спідницю, а не костюм із нею
            continue
        порушує = max((умови_речі.порушує(запис, "речі", умови) for умови in без), default=Збіг.НІ)
        if порушує >= Збіг.МЕЖА:
            виключено += 1
            continue
        просить = _названі_кольори(запис, назви) if її_відмови and назви else ()
        проти = max((умови_речі.порушує(запис, *в, просила=просить) for в in її_відмови), default=Збіг.НІ)
        if проти >= Збіг.МЕЖА:
            відмовлено += 1
            continue
        розмір = розміри.продає(запис, опис[РОЗМІР]) if опис.get(РОЗМІР) else None
        if розмір is Збіг.НІ:
            не_той += 1
            continue
        стан = {ключ: _КОШТУЄ[_звірити(запис, умови, край, рисунок)] for ключ, умови in ознаки.items()}
        if збіг is Збіг.МЕЖА:  # «черевики чи туфлі»
            стан["kind"] = _КОШТУЄ[збіг]
        if порушує is Збіг.НЕ_ЗНАЄМО:
            стан[БЕЗ] = 1
        if проти is Збіг.НЕ_ЗНАЄМО:
            стан[ВІДМОВА] = 1
        if розмір is Збіг.НЕ_ЗНАЄМО:
            стан[РОЗМІР] = 1
        if чиї:   # бренду не дають двадцять крамниць: там його не знаємо, а не «інший»
            стан[ЧИЄ] = 0 if чиї & {*чиє_рядка(р)} else 2 if р.get("бренд") else 1
        ціна = _ціна(р)
        if межа is not None:
            стан["max_price"] = 1 if ціна is None else 0 if ціна <= межа else 2
        мають.update(к for к, коштує in стан.items() if коштує < 1)
        без_коду.update(к for к, коштує in стан.items() if коштує == 1)
        if стан.get("colours") == 0:
            родини |= _родини(запис, ознаки["colours"].get(_НАЗВА, ()))
        речі.append((р, ціна, стан, запис,
                     next((в for в in _слова(запис, "kind") if в in види), None)))

    точні, ближчі = [], []
    for р, ціна, стан, запис, вид in речі:
        далі = sum(с * log((len(речі) + 1) / (мають[к] + 1)) for к, с in стан.items() if к not in _ПОПЕРЕДУ)
        близькість = (стан.get("max_price", 0), round(далі, 6), _далекість_кольору(запис, ознаки.get("colours", {}), родини),
                      (ціна or 0) if стан.get("max_price") else 0)
        знахідка = Знахідка(р, близькість, tuple(к for к, с in стан.items() if с == 2),
                            tuple(к for к, с in стан.items() if с == 1), _КОШТУЄ[Збіг.МЕЖА] not in стан.values(), вид)
        (ближчі if знахідка.інше or знахідка.не_сказано else точні).append(знахідка)
    return точні, ближчі, {"of_kind": len(речі) + виключено + відмовлено + не_той, "відмовлено": відмовлено,
                            "не_той_розмір": не_той, "без_коду": dict(+без_коду)}


def за_описом(точні, ближчі, прочитане):
    """Знайдене за словником після читання вільних слів → (точні, ближчі). `прочитане` — {ід: `Збіг`} з відповіді моделі:
    ТАК — річ саме така, НІ — опис каже інше. Близька до названого і та, якої не читано, лишаються ближчими."""
    скільки = len(точні) + len(ближчі)
    рідкість = log((скільки + 1) / (sum(з is Збіг.ТАК for з in прочитане.values()) + 1))
    стають, далі = [], []
    for з in (*точні, *ближчі):
        збіг = прочитане.get(з.рядок["id"], Збіг.НЕ_ЗНАЄМО)
        if збіг is not Збіг.ТАК:
            ціна, відстань, *решта = з.близькість
            куди = "інше" if збіг is Збіг.НІ else "не_сказано"
            з = з._replace(близькість=(ціна, round(відстань + _КОШТУЄ[збіг] * рідкість, 6), *решта),
                           **{куди: (*getattr(з, куди), ПОЗА_СЛОВНИКОМ)})
        (далі if з.інше or з.не_сказано else стають).append(з)
    return стають, далі


def мають_назване(каталог, опис, відмови=None):
    """Речі, що мають усе назване, а нема жодної — ті, чий запис про назване мовчить: → (рядки, про що мовчать). Річ,
    у якій назване інше, — не та, яку вона просить."""
    точні, ближчі, _ = знайти(каталог, опис, відмови)
    if точні:
        return [з.рядок for з in точні], ()
    мовчать = [з for з in ближчі if not з.інше and "max_price" not in з.не_сказано]
    return [з.рядок for з in мовчать], tuple(sorted({к for з in мовчать for к in з.не_сказано}))


def місце_названої(опис):
    """Одне місце образу, про яке каже опис, або None: вона назвала кілька чи жодного."""
    де = місця(_прочитати_опис(опис)[0])
    return next(iter(де)) if len(де) == 1 else None


def _слова(запис, ключ):
    """Що запис каже на цей ключ: у списку — слова кожного його пункту, у комплекті — кожної речі."""
    опис = питання_речі.ВІДПОВІДІ.get(ключ)
    if запис is None or опис is None:
        return ()
    вихід = []
    for ч in запис.речі or (запис,):
        носії = ч.списки.get(опис["питання"], ()) if опис["питання"] in СПИСКИ else None
        for в in [ч[ключ]] if носії is None else [п[опис["частина"]] for п in носії]:
            вихід += [с for с in в.слова if с != ІНШЕ] if в.знаємо else ()
    return tuple(dict.fromkeys(вихід))


def відповіді(запис, ключі):
    """{ключ: слова запису} — лише ті ключі, на які запис відповідає."""
    return {ключ: list(слова) for ключ in ключі if (слова := _слова(запис, ключ))}


def схожа(запис, опис, ключі=_СХОЖА):
    """Опис пошуку «такої самої»: річ, яку вона бачить, а поверх — те, що вона хоче інакше («таку саму, але довшу»).
    Просить іншого кольору чи матеріалу — старий не тягнеться за новим жодною своєю частиною."""
    названо = (*(опис.get("record") or {}), *((_НАЗВА,) if опис.get(НАЗВИ_КОЛЬОРУ) else ()))
    інакше = {п for к in названо if (п := питання_речі.ВІДПОВІДІ.get(к, {}).get("питання")) in СПИСКИ}
    є = {ключ: слова for ключ, усі in відповіді(запис, ключі).items()
         if питання_речі.ВІДПОВІДІ[ключ]["питання"] not in інакше and (слова := [с for с in усі if с in умови_речі.СЛОВНИК.get(ключ, ())])}
    return {**опис, "record": {**є, **(опис.get("record") or {})}}


def за_близькістю(каталог, запис, опис, той_самий_вид=True):
    """{ід: місце в черзі} речей каталогу — від найближчої до її речі `запис` в усьому, чого вона не просила змінити.
    Річ іншого виду чи без запису — остання."""
    ключі = (*(к for к in _СХОЖА if той_самий_вид or к != "kind"), "warms", "dressiness")
    точні, ближчі, _ = знайти(каталог, схожа(запис, опис, ключі))
    місце = {з.рядок["id"]: і for і, з in enumerate(sorted((*точні, *ближчі), key=lambda з: з.близькість))}
    return {р["id"]: місце.get(р["id"], len(місце)) for р in каталог}


def вигляд(р):
    """За чим річ видно — {(ключ, слово)} з її запису. Чого запис не каже, того нема."""
    return frozenset((ключ, слово) for ключ in _ВИГЛЯД for слово in _слова(р.запис, ключ))


def рядок_речі(запис, названі=(), списки=None):
    """Річ, яку модель зважує серед найближчих, — {ключ: слова}: вигляд і те, що вона назвала. Назвала те, чого словник не
    має, — ще й вільні слова опису (`вільні_слова`, `списки`): за ними її й обрано."""
    слова = вільні_слова(запис, списки) if списки is not None and запис is not None else ""
    є = розміри.перелік(запис) if запис is not None else ()
    return {**відповіді(запис, dict.fromkeys((*названі, *_ВИГЛЯД))), **({"sizes": є} if є else {}), **({"in_words": слова} if слова else {})}


def названі(опис):
    """Ключі, які вона назвала в пошуку, крім виду."""
    return tuple(к for умови in _прочитати_опис(опис)[1].values() for к in умови)
