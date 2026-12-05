"""Пошук покупки за перевіреними значеннями записів каталогу."""
from collections import Counter

from . import запис, відтінки
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ


def _значення(поле):
    return запис.ПОЛЯ[поле]["значення"]


_ВИДИ = frozenset(код for місце in _значення("kind")["за_місцем"].values() for код in місце["коди"])
_ПРІЗВИСЬКА = frozenset(_значення("nickname")["виведено"])
_ПОЛЯ = {"item_type": "kind", "colour": "colour", "length": "length", "cut": "silhouette", "pattern": "print",
         "texture": "surface", "shine": "shine", "trim": "trim", "material": "material", "fabric_type": "fabric_type"}
_ЧАСТИНИ = {"print": "motif", "trim": "what"}


def _коди(поле):
    if поле == "kind":
        return sorted(_ВИДИ | _ПРІЗВИСЬКА)
    if поле == "colour":
        return sorted(відтінки.РОДИНИ | відтінки.ВІДТІНКИ.keys())
    сп = _значення(поле)
    if поле in _ЧАСТИНИ:
        return ["none", *сп["частини"][_ЧАСТИНИ[поле]]["коди"]]
    return сп["коди"]


_ОПИСИ = {
    "item_type": "Garment or accessory kind or a specific nickname from the record.",
    "colour": "Main colour: a colour family or a precise shade code from the record.",
    "length": "Hem landmark on the body, for example mid_thigh for mini or mid_calf for midi.",
    "cut": "Shape of the garment.",
    "pattern": "Motif in the fabric, or none if she expressly asks for a solid item.",
    "texture": "Surface relief of the material.",
    "shine": "Reflection of light; for sequins use trim=sequins.",
    "trim": "Added embellishment. Sequins are sequins; rhinestones and other shine are different.",
    "material": "Main material.",
    "fabric_type": "Specific kind of fabric.",
}
ПАРАМЕТРИ = {ключ: {"type": "string", "enum": _коди(поле), "description": _ОПИСИ[ключ]}
             for ключ, поле in _ПОЛЯ.items()}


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
    if збій or значення in (НЕВІДОМО, НЕ_ПЕВНИЙ) or isinstance(значення, dict) and НЕ_ПЕВНИЙ in значення:
        return None
    return значення


def знайти(каталог, опис):
    """Рядки, які відповідають усім заданим кодам, і лічба записів із браком потрібного коду."""
    if not isinstance(опис, dict) or not опис:
        raise ValueError("find_item: describe at least one property")
    for ключ, значення in опис.items():
        if ключ not in ПАРАМЕТРИ or значення not in ПАРАМЕТРИ[ключ]["enum"]:
            raise ValueError(f"find_item: unsupported value for {ключ}")

    вид = опис.get("item_type")
    ознаки = {ключ: (_ПОЛЯ[ключ], значення) for ключ, значення in опис.items() if ключ != "item_type"}
    варіанти, без_коду = [], Counter()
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
        збіги = {}
        for ключ, (поле, шукане) in ознаки.items():
            if місце in запис.МІСЦЯ and not запис.діє(поле, місце):
                збіги[ключ] = False
                continue
            значення = _прочитати(код, поле, місце)
            if значення is None:
                без_коду[ключ] += 1
            збіги[ключ] = значення is not None and _відповідає(поле, значення, шукане)
        if all(збіги.values()):
            варіанти.append(р)
    return варіанти, dict(без_коду)
