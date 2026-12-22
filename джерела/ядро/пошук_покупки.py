"""Пошук покупки за перевіреними значеннями записів каталогу."""
from collections import Counter

from . import запис, відтінки
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, НЕ_СТОСУЄТЬСЯ


def _значення(поле):
    return запис.ПОЛЯ[поле]["значення"]


_ВИДИ = frozenset(код for місце in _значення("kind")["за_місцем"].values() for код in місце["коди"])
_ПРІЗВИСЬКА = frozenset(_значення("nickname")["виведено"])
_ПОЛЯ = {
    "item_type": ("kind", "Garment or accessory kind or a specific nickname from the record."),
    "colour": ("colour", "Main colour: a colour family or a precise shade code from the record."),
    "length": ("length", "Landmark on the body at which the hem ends."),
    "cut": ("silhouette", "Shape of the garment."),
    "pattern": ("print", "Motif in the fabric, or none if she expressly asks for a solid item."),
    "texture": ("surface", "Surface relief of the material."),
    "shine": ("shine", "How much light the surface reflects."),
    "trim": ("details", "Construction detail or added embellishment. Use its exact code even when it also reflects light."),
    "material": ("material", "Main material."),
    "fabric_type": ("fabric_type", "Specific kind of fabric."),
}
_ЧАСТИНИ = {"print": "motif", "details": "what"}


def _коди(поле):
    if поле == "kind":
        return sorted(_ВИДИ | _ПРІЗВИСЬКА)
    if поле == "colour":
        return sorted(відтінки.РОДИНИ | відтінки.ВІДТІНКИ.keys())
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


def _відповідає(поле, значення, шукане):
    """Чи код дає запитану ознаку напевне."""
    if поле == "colour" and isinstance(значення, list):
        основний = значення[0]["shade"]
        return шукане in (основний, відтінки.ВІДТІНКИ[основний]["родина"])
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


def знайти(каталог, опис):
    """Рядки, які відповідають усім заданим кодам і межі ціни, лічба записів із браком потрібного коду і що є ближче.

    `ближче`: `closer` — для кожної названої ознаки (і межі ціни), скільки речей знайдеться без неї й які коди цієї
    ознаки в них є (для ціни — найменша); `of_kind` — скільки всього речей названого виду; `without_price` — скільки
    речей відповідають усім кодам, але не можуть бути зважені за ціною, бо крамниця її не дає. Усе — тим самим
    проходом каталогу."""
    if not isinstance(опис, dict) or not опис:
        raise ValueError("find_item: describe at least one property")
    for ключ, значення in опис.items():
        параметр = ПАРАМЕТРИ.get(ключ)
        if параметр is None or (значення not in параметр["enum"] if "enum" in параметр else
                                type(значення) is not int or значення < параметр["minimum"]):
            raise ValueError(f"find_item: unsupported value for {ключ}")

    вид, межа = опис.get("item_type"), опис.get("max_price")
    ознаки = {ключ: (_ПОЛЯ[ключ][0], значення) for ключ, значення in опис.items()
              if ключ not in ("item_type", "max_price")}
    варіанти, без_коду = [], Counter()
    без_ознаки = {ключ: [0, Counter()] for ключ in ознаки}
    без_межі, без_ціни, цього_виду = [0, None], 0, 0
    for р in каталог:
        if not isinstance(р, dict) or р.get("без_показу") or not р.get("id"):
            continue
        мітки = р.get("мітки_речі")
        мітки = мітки if isinstance(мітки, dict) else {}
        код = мітки.get("код")
        код = код if isinstance(код, dict) else {}
        місце = мітки.get("місце") or р.get("слот")
        if вид:
            вид_речі = _прочитати(код, "kind", місце)
            if вид_речі is None:
                без_коду["item_type"] += 1
                continue
            if вид in _ПРІЗВИСЬКА and вид != вид_речі:
                if вид != запис.прізвисько(код):
                    continue
            elif вид != вид_речі:
                continue
        цього_виду += 1
        не_так, записане = [], {}
        for ключ, (поле, шукане) in ознаки.items():
            if місце in запис.МІСЦЯ and not запис.діє(поле, місце):
                не_так.append(ключ)
                continue
            значення = _прочитати(код, поле, місце)
            if значення is None:
                без_коду[ключ] += 1
            else:
                записане[ключ] = значення
            if значення is None or not _відповідає(поле, значення, шукане):
                не_так.append(ключ)
        ціна = _ціна(р)
        if межа is not None and (ціна is None or ціна > межа):
            не_так.append("max_price")
        if not не_так:
            варіанти.append(р)
        elif не_так == ["max_price"]:
            без_межі[0] += 1
            if ціна is None:
                без_ціни += 1
            else:
                без_межі[1] = ціна if без_межі[1] is None else min(без_межі[1], ціна)
        elif len(не_так) == 1:
            ключ = не_так[0]
            без_ознаки[ключ][0] += 1
            if ключ in записане:
                без_ознаки[ключ][1].update(set(_коди_ознаки(ознаки[ключ][0], записане[ключ]))
                                           & set(ПАРАМЕТРИ[ключ]["enum"]))

    closer = [{"without": ключ, "found": число,
               "values": [к for к, _ in sorted(коди.items(), key=lambda пара: (-пара[1], пара[0]))]}
              for ключ, (число, коди) in без_ознаки.items() if число]
    if без_межі[0]:
        closer.append({"without": "max_price", "found": без_межі[0],
                       **({"lowest_price": round(без_межі[1])} if без_межі[1] is not None else {})})
    return варіанти, dict(без_коду), {"closer": closer, "of_kind": цього_виду, "without_price": без_ціни}


def вигляд(річ):
    """Ознаки, за якими річ видно й шукають, — {(поле, код)} з її запису; колір — родиною. Чого запис не каже, того нема."""
    вих = set()
    for поле, _ in _ПОЛЯ.values():
        факт = (річ.код or {}).get(поле)
        значення = факт.значення if факт is not None else None
        if поле == "kind" or значення in (None, НЕВІДОМО, НЕ_ПЕВНИЙ):
            continue
        вих.update((поле, str(к)) for к in _коди_ознаки(поле, значення))
    return frozenset(вих)
