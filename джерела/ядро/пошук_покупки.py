"""Пошук покупки в каталозі: справжні речі від найближчої до її слів (#6978).

Код лічить вид, ціну й відстань до названих ознак; чи річ справді та, яку вона має на думці, вирішує модель. Ознака, якої
запис не дає чи дає іншою, речі не викидає, а відсуває: записи каталогу неповні, і точний збіг кодів казав «нема» про
речі, які в крамниці є.
"""
from collections import Counter
from functools import lru_cache
from math import log
from typing import NamedTuple

from . import запис, відтінки, картка_речі
from .вимір_кольору import de00
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, НЕ_СТОСУЄТЬСЯ


def _значення(поле):
    return запис.ПОЛЯ[поле]["значення"]


_ВИДИ_МІСЦЯ = {місце: frozenset(види["коди"]) for місце, види in _значення("kind")["за_місцем"].items()}
_ПОЛЯ = {
    "item_type": ("kind", "Garment or accessory kind."),
    "exact_type": ("nickname", "Narrower type she names; other: no code for it."),
    "colour": ("colour", "Main colour. brown, red, orange, yellow, olive, green, blue, violet and pink mean any shade of it; "
                         "every other name is that colour alone."),
    "length": ("length", "Landmark on the body at which the hem ends."),
    "cut": ("silhouette", "Shape of the garment."),
    "pattern": ("print", "Motif in the fabric, or none if she expressly asks for a solid item."),
    "texture": ("surface", "Surface relief of the material."),
    "shine": ("shine", "How much light the surface reflects."),
    "trim": ("details", "Construction detail or added embellishment. Use its exact code even when it also reflects light."),
    "material": ("material", "Main material."),
    "fabric_type": ("fabric_type", "Specific kind of fabric."),
}
# Колір шукають звичною назвою, як його й записано, або цілою родиною, коли відтінку вона не назвала. Родин, яких жінка
# словом не каже, серед них нема: на сіре, чорне, бірюзове й лаймове є назви.
_ЦІЛІ_РОДИНИ = відтінки.РОДИНИ - {"achromatic", "blue_green", "yellow_green"}
ІНШИЙ_ТИП = "other"   # вужчий вид, якого жоден код не каже (бомбер): запис мовчить про нього в кожній речі
_ЧАСТИНИ = {"print": "motif", "details": "what"}


def _коди(поле):
    if поле == "kind":
        return sorted(frozenset().union(*_ВИДИ_МІСЦЯ.values()))
    if поле == "nickname":
        return [*sorted(_значення(поле)["виведено"]), ІНШИЙ_ТИП]
    if поле == "colour":
        return [*картка_речі.КОЛЬОРИ, *sorted(_ЦІЛІ_РОДИНИ - картка_речі.КОЛЬОРИ.keys())]
    сп = _значення(поле)
    if поле in _ЧАСТИНИ:
        return ["none", *сп["частини"][_ЧАСТИНИ[поле]]["коди"]]
    return сп["коди"]


ПАРАМЕТРИ = {ключ: {"type": "string", "enum": _коди(поле), "description": опис}
             for ключ, (поле, опис) in _ПОЛЯ.items()}
# Межа ціни — не код запису, а число з її слів: відбирається за ціною картки, а не за записом речі.
ПАРАМЕТРИ["max_price"] = {"type": "integer", "minimum": 1,
                          "description": "Highest price in hryvnias, only when she names a limit; for cheaper than a "
                                         "shown item, below that item's price"}


def _коди_ознаки(поле, значення):
    """Записане значення поля → коди, за якими річ шукають: колір — родиною, частини рисунка й деталей — кожна."""
    if поле == "colour" and isinstance(значення, (list, tuple)):
        return (відтінки.ВІДТІНКИ[значення[0]["shade"]]["родина"],)
    if поле in _ЧАСТИНИ and isinstance(значення, (list, tuple)):
        return tuple(частина.get(_ЧАСТИНИ[поле]) for частина in значення)
    return (значення,)


def _lab(колір):
    """Точка записаного кольору: за звичною назвою, а в давньому записі, що її не має, — за відтінком."""
    назва = колір.get("name")
    return tuple((картка_речі.КОЛЬОРИ[назва] if назва in картка_речі.КОЛЬОРИ else відтінки.ВІДТІНКИ[колір["shade"]])["lab"])


@lru_cache(maxsize=None)
def _різниця(lab, назва):
    return de00(lab, tuple(картка_речі.КОЛЬОРИ[назва]["lab"]))


@lru_cache(maxsize=None)
def _назви_відтінка(код):
    """Звичні назви, до яких належить відтінок давнього запису, найближча перша; нема такої — найближча з усіх."""
    назви = [н for н, к in картка_речі.КОЛЬОРИ.items() if к["shade"] == код]
    lab = tuple(відтінки.ВІДТІНКИ[код]["lab"])
    return tuple(sorted(назви or картка_речі.КОЛЬОРИ, key=lambda н: _різниця(lab, н)))[:len(назви) or 1]


def _назви(колір):
    """Звичні назви записаного кольору: своя, а в давньому записі — ті, до яких належить його відтінок."""
    return (колір["name"],) if колір.get("name") in картка_речі.КОЛЬОРИ else _назви_відтінка(колір["shade"])


def _відповідає(поле, значення, шукане):
    """Чи код дає запитану ознаку напевне. Колір — та сама назва; сусідню показує відстань (`_звірити`)."""
    if поле == "colour" and isinstance(значення, list):
        if шукане in _ЦІЛІ_РОДИНИ:
            return відтінки.ВІДТІНКИ[значення[0]["shade"]]["родина"] == шукане
        return шукане in _назви(значення[0])
    if поле in _ЧАСТИНИ and isinstance(значення, list):
        return any(частина.get(_ЧАСТИНИ[поле]) == шукане for частина in значення)
    return значення == шукане


def _прочитати(код, поле, місце):
    значення, збій = запис.поле_запису(поле, код[поле], місце) if поле in код else (None, None)
    if збій or значення in (НЕВІДОМО, НЕ_ПЕВНИЙ, НЕ_СТОСУЄТЬСЯ) or isinstance(значення, dict) and НЕ_ПЕВНИЙ in значення:
        return None
    return значення


def _ціна(р):
    """Ціна картки в гривнях; 0 чи нічого — крамниця ціни не дає (`фід_розбір.чиста_ціна`)."""
    ціна = р.get("ціна")
    return ціна if isinstance(ціна, (int, float)) and not isinstance(ціна, bool) and ціна > 0 else None


class Знахідка(NamedTuple):
    рядок: dict
    близькість: tuple      # менша — ближча до сказаного
    інше: tuple            # названі ознаки, які в речі не такі
    не_сказано: tuple      # названі ознаки, про які запис мовчить


_ПОПЕРЕДУ = ("max_price", "exact_type")


def _перевірити(опис):
    if not isinstance(опис, dict) or not опис.get("item_type"):
        raise ValueError("find_item: item_type is required")
    for ключ, значення in опис.items():
        параметр = ПАРАМЕТРИ.get(ключ)
        if параметр is None:
            придатне = False
        elif "enum" in параметр:
            придатне = isinstance(значення, str) and значення in параметр["enum"]
        else:
            придатне = type(значення) is int and значення >= параметр["minimum"]
        if not придатне:
            raise ValueError(f"find_item: unsupported value for {ключ}")


def _звірити(код, місце, опис, ціна):
    """Одна річ проти названих ознак → ({ознака: чи така; None — запис мовчить}, різниця кольору)."""
    стан, різниця = {}, 0
    for ключ, шукане in опис.items():
        if ключ == "item_type":
            continue
        if ключ == "max_price":
            стан[ключ] = None if ціна is None else ціна <= шукане
            continue
        if ключ == "exact_type":
            # прізвисько виводиться лише з повного запису: нема його — запис мовчить, а не «це не тренч»
            прізвисько = None if шукане == ІНШИЙ_ТИП else запис.прізвисько(код)
            стан[ключ] = None if прізвисько is None else прізвисько == шукане
            continue
        поле = _ПОЛЯ[ключ][0]
        if місце in запис.МІСЦЯ and not запис.діє(поле, місце):
            стан[ключ] = False
            continue
        значення = _прочитати(код, поле, місце)
        стан[ключ] = None if значення is None else _відповідає(поле, значення, шукане)
        if ключ == "colour" and стан[ключ] is False and шукане not in _ЦІЛІ_РОДИНИ:
            різниця = round(_різниця(_lab(значення[0]), шукане))
    return стан, різниця


def знайти(каталог, опис):
    """Опис → (точні, ближчі, лічба): речі, що мають усе назване; решта речей того самого виду, для кожної з яких видно,
    чого в ній не так; `of_kind` — скільки речей виду, `без_коду` — скільки записів мовчить про ознаку (для журналу).

    Близькість: спершу ціна в межі, далі вужчий вид (тренч іншого кольору, а не червоне пальто замість червоного
    тренча), далі решта названого — що рідша ознака серед речей цього виду, то дорожче її втратити (чорних спідниць
    багато, з паєтками мало); мовчання запису коштує половину; інший колір тим ближчий, чим менша різниця для ока."""
    _перевірити(опис)
    вид = опис["item_type"]
    речі, без_коду, мають = [], Counter(), Counter()
    for р in каталог:
        if not isinstance(р, dict) or р.get("без_показу") or not р.get("id"):
            continue
        мітки = р.get("мітки_речі")
        мітки = мітки if isinstance(мітки, dict) else {}
        код = мітки.get("код")
        код = код if isinstance(код, dict) else {}
        місце = мітки.get("місце") or р.get("слот")
        вид_речі = _прочитати(код, "kind", місце)
        if вид_речі != вид:
            без_коду["item_type"] += вид_речі is None
            continue
        ціна = _ціна(р)
        стан, різниця = _звірити(код, місце, опис, ціна)
        мають.update(к for к, так in стан.items() if так)
        без_коду.update(к for к, так in стан.items() if так is None)
        речі.append((р, ціна, стан, різниця))

    точні, ближчі = [], []
    for р, ціна, стан, різниця in речі:
        коштує = {к: 0 if так else (1 if так is None else 2) for к, так in стан.items()}
        далі = sum(с * log((len(речі) + 1) / (мають[к] + 1)) for к, с in коштує.items() if к not in _ПОПЕРЕДУ)
        близькість = (*(коштує.get(к, 0) for к in _ПОПЕРЕДУ), round(далі, 6), різниця,
                      (ціна or 0) if коштує.get("max_price") else 0)
        знахідка = Знахідка(р, близькість, tuple(к for к, с in коштує.items() if с == 2),
                            tuple(к for к, с in коштує.items() if с == 1))
        (ближчі if знахідка.інше or знахідка.не_сказано else точні).append(знахідка)
    return точні, ближчі, {"of_kind": len(речі), "без_коду": dict(+без_коду)}


def вигляд(річ):
    """Ознаки, за якими річ видно й шукають, — {(поле, код)} з її запису; колір — родиною. Чого запис не каже, того нема."""
    вих = set()
    for поле, _ in _ПОЛЯ.values():
        факт = (річ.код or {}).get(поле)
        значення = факт.значення if факт is not None else None
        if поле in ("kind", "nickname") or значення in (None, НЕВІДОМО, НЕ_ПЕВНИЙ):
            continue
        вих.update((поле, str(к)) for к in _коди_ознаки(поле, значення))
    return frozenset(вих)


def коди_вигляду(код):
    """Ознаки запису, за якими шукають, — {параметр: код} без мовчання: рядок речі, яку модель зважує серед найближчих."""
    вих = {}
    for ключ, (поле, _) in _ПОЛЯ.items():
        факт = (код or {}).get(поле)
        значення = факт.значення if факт is not None else None
        if поле in ("kind", "nickname") or значення in (None, НЕВІДОМО, НЕ_ПЕВНИЙ):
            continue
        if поле == "colour" and isinstance(значення, (list, tuple)):
            вих[ключ] = list(dict.fromkeys(_назви(к)[0] for к in значення))
        else:
            коди = [str(к) for к in _коди_ознаки(поле, значення) if к not in (None, НЕВІДОМО, "none")]
            if коди:
                вих[ключ] = коди if поле in _ЧАСТИНИ else коди[0]
    return вих
