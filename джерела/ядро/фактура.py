"""Фактура речі з запису: рельєф (тема 1 §6.4, R-TEX-01), блиск (там само, R-TEX-02) і пухнастий ворс як об'єм (тема 11,
K-OUT-22). Без певної відповіді запису — None («не знаю»).

Річ із новим записом читається його словами (`поверхня`, `рельєф`, `блиск`, `матеріал`); внутрішні назви класів
(`matte`, `ribbed`…) — ті самі, якими суд образу порівнює й речі з давнім записом. Блиск лише в дрібних місцях не
робить одяг, взуття чи сумку блискучою поверхнею; прикраса вся дрібна, тож її блиск — її власний.
"""
from .місце_речі import ДОБІР
from .правила_речі.основа import кандидати, код, носії

# R-TEX-01: щаблі 0–1 (гладке, дрібна структура) — тиха поверхня, 2–3 (виразний, панівний рельєф) — рельєфна.
_РЕЛЬЄФ = {"none": "гладке", "subtle": "гладке", "distinct": "рельєфне", "dominant": "рельєфне"}
# K-OUT-22: «хутро, штучне хутро, тедді, букле — усе з вираженим ворсом» — пухнастий (`fluffy`) і петлистий (`looped`).
_ВОРСИСТЕ = ("fluffy", "looped")
_ХУТРО = ("fur", "faux_fur", "shearling")
# Ворс на краях — оздоба: хутряний комір, манжети чи облямівка ширини самому пальту не додають.
_ОЗДОБА = frozenset(("neckline", "hood", "cuffs", "hem", "edge", "pockets"))
# R-TEX-02: «0 matte · 1 soft lustre · 2 pronounced · 3 mirror or sequin» за класом запису (`shine`).
РІВНІ_БЛИСКУ = {"matte": 0, "silky": 1, "glossy": 2, "mirror": 3, "sparkly": 3}
ВИРАЖЕНИЙ_БЛИСК = 2
_БЛИСКУЧИЙ_МАТЕРІАЛ = ("metal", "patent_leather")
# Слова нового запису → ті самі класи.
_БЛИСК_СЛІВ = {"matte": "matte", "faint": "silky", "shiny": "glossy", "mirror": "mirror"}
_РЕЛЬЄФ_СЛІВ = {"flat": "гладке", "faint": "гладке", "visible": "рельєфне", "strong": "рельєфне"}
_ПОВЕРХНЯ_СЛІВ = {
    "smooth": "smooth", "ribbed": "ribbed", "knit pattern": "textured", "openwork": "openwork",
    "short pile": "short_pile", "fluffy": "fluffy", "looped": "looped", "finely quilted": "quilted",
    "puffer quilted": "quilted", "embossed": "embossed", "grained": "grained",
}
# K-MAT-04: «metal, sequins, patent, satin, lurex».
_БЛИСКУЧІ_СЛОВА = frozenset(("satin or silk", "sequins", "lurex", "patent leather", "metal"))
_ХУТРЯНІ_СЛОВА = frozenset(("fur", "shearling"))


def рівні_блиску(класи):
    """Можливі щаблі блиску за класами запису; порожньо — запис мовчить або каже клас поза шкалою."""
    класи = frozenset(класи)
    return frozenset(РІВНІ_БЛИСКУ[к] for к in класи) if класи <= РІВНІ_БЛИСКУ.keys() else frozenset()


def _складові(річ, поле):
    значення = код(річ, поле)
    return [с for с in значення if isinstance(с, dict)] if isinstance(значення, (list, tuple)) else []


def _слова(річ, ключ):
    """Слова відповіді нового запису (у комплекті — на всіх його речах); () — не знаємо."""
    названі = {}
    for запис in носії(річ):
        відповідь = запис[ключ]
        if not відповідь.знаємо or not відповідь.слова:
            return ()
        названі.update(dict.fromkeys(відповідь.слова))
    return tuple(названі)


def _матеріали_зверху(річ):
    """Матеріали, які новий запис називає на лиці речі."""
    return {слово for запис in носії(річ) for пункт in запис.матеріали if "outside" in пункт["where"].слова
            for слово in пункт["what"].слова}


def класи_блиску(річ):
    """Можливі класи блиску (`shine`) за записом; () — запис мовчить."""
    if річ.запис is None:
        return кандидати(річ, "shine")
    if річ.слот not in ДОБІР["прикраси"] and _слова(річ, "shine.where") == ("small areas",):
        return ("matte",)
    if _слова(річ, "shine.sparkles") == ("yes",):
        return ("sparkly",)
    return tuple(_БЛИСК_СЛІВ[с] for с in _слова(річ, "shine.amount"))


def поверхня(річ):
    """Можливі класи поверхні (`surface`) за записом; () — запис мовчить."""
    if річ.запис is None:
        return кандидати(річ, "surface")
    слова = _слова(річ, "surface")
    # «інше:» — поверхня, якої перелік не називає: якої вона, код не знає.
    if not all(с in _ПОВЕРХНЯ_СЛІВ for с in слова):
        return ()
    return tuple(dict.fromkeys(_ПОВЕРХНЯ_СЛІВ[с] for с in слова))


def виразність_поверхні_мовчить(річ):
    """Чи запис нічого не каже про виразність рельєфу."""
    if річ.запис is None:
        return not кандидати(річ, "surface_prominence")
    return not _слова(річ, "relief")


def _блискучий_матеріал(річ):
    """Чи напевно зроблено річ із того, що корпус лічить блиском: метал, лак, атлас, люрекс, суцільні паєтки."""
    if річ.запис is not None:
        return bool(_матеріали_зверху(річ) & _БЛИСКУЧІ_СЛОВА)
    if код(річ, "material") in _БЛИСКУЧИЙ_МАТЕРІАЛ or код(річ, "fabric_type") == "satin":
        return True
    return any(н.get("fiber") == "metallic_yarn" and н.get("part") == "shell" for н in _складові(річ, "fiber")) or any(
        д.get("what") == "sequins" and д.get("where") == "all_over" for д in _складові(річ, "details"))


def блиск_речі(річ, класи=None):
    """Можливі щаблі блиску речі: K-MAT-04 лічить блиском і сам матеріал («metal, sequins, patent, satin, lurex»), тож
    його м'який відсвіт — уже виражений блиск; матове лишається матовим. `класи` — блиск видимої ділянки, коли він
    не той, що в записі речі."""
    рівні = рівні_блиску(класи_блиску(річ) if класи is None else класи)
    if 1 in рівні and 0 not in рівні and _блискучий_матеріал(річ):
        return frozenset(max(щ, ВИРАЖЕНИЙ_БЛИСК) for щ in рівні)
    return рівні


def блищить(річ):
    """Чи має річ виражений блиск: True / False; None — запис мовчить або вагається."""
    рівні = блиск_речі(річ)
    if not рівні:
        return None
    return True if min(рівні) >= ВИРАЖЕНИЙ_БЛИСК else False if max(рівні) < ВИРАЖЕНИЙ_БЛИСК else None


def рельєф(річ):
    """«гладке» / «рельєфне»; None — запис мовчить або вагається між ними."""
    if річ.запис is None:
        щаблі = {_РЕЛЬЄФ.get(в) for в in кандидати(річ, "surface_prominence")}
    else:
        щаблі = {_РЕЛЬЄФ_СЛІВ[с] for с in _слова(річ, "relief")}
    return щаблі.pop() if len(щаблі) == 1 else None


def пухнастий_обєм(річ):
    """K-OUT-22: виражений ворс додає ширини не менше за вільний крій, тож така річ верху — об'ємна. True / False;
    None — запис не каже, ворс лежить лише на частині корпуса чи це начіс. `fluffy` пише й начісану вовну, тож ворсом
    його лічимо в хутрі чи кошлатому (`dominant`, «дуже»). Міліметри ворсу не чекаємо: досить категорії поверхні та її
    виразності. Оздобу хутром новий запис пише деталлю, а не поверхнею речі."""
    if річ.запис is not None:
        return _пухнастий_за_записом(річ)
    вид = код(річ, "surface")
    if вид is None:
        return None
    if вид not in _ВОРСИСТЕ:
        return False
    місця = set(кандидати(річ, "surface_zone"))
    if місця and місця <= _ОЗДОБА:
        return False
    if місця - {"all_over"}:
        return None
    вираз = рельєф(річ)
    if вираз != "рельєфне":
        return None if вираз is None else False
    начіс = вид == "fluffy" and код(річ, "material") not in _ХУТРО and код(річ, "surface_prominence") != "dominant"
    return None if начіс else True


def _пухнастий_за_записом(річ):
    види = поверхня(річ)
    if not види:
        return None
    ворсисті = [в for в in види if в in _ВОРСИСТЕ]
    if len(ворсисті) != len(види):
        return None if ворсисті else False
    вираз = рельєф(річ)
    if вираз != "рельєфне":
        return None if вираз is None else False
    начіс = ("fluffy" in види and not _матеріали_зверху(річ) & _ХУТРЯНІ_СЛОВА
             and _слова(річ, "relief") != ("strong",))
    return None if начіс else True
