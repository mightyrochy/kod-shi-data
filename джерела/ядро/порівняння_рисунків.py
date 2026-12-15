"""Порівняння видимих рисунків (тема 1 §6.3, тема 4 K-COL-10).

Одна роль у всьому образі, окремі свідчення для кожної пари. Кайма може дати
перегук форм без жодної опори для висновку про її колір чи розмір.
"""
from dataclasses import dataclass
from itertools import combinations
from math import isfinite

from .барви_складу import відтінок
from .палітра_рисунка import барви, домінанта
from .запис import ПОЛЯ
from .правила_речі.основа import код
from .рисунок import може_бути_тлом

_МОТИВИ = ПОЛЯ["print"]["значення"]["частини"]["motif"]["коди"]
_МАСШТАБ = {к: i for i, к in enumerate(ПОЛЯ["print"]["значення"]["частини"]["scale"]["коди"])}
_ФОРМА = {"angles": "angular", "curves": "curved"}


@dataclass(frozen=True)
class Зіставлення:
    вхід: tuple
    опори: tuple
    зауваження: tuple


def _масштаб(а, б, однакові):
    """R-PRN-03. Перевага розміру мотиву. Періоди зіставні тільки між собою.
    ×2 — м'яка домовленість корпусу, без заборони або вимоги змінити образ.
    За класами можна засвідчити рознесені класи (рішення 06.12), не відношення у см.
    """
    for ключ in ("motif_size_cm", "repeat_cm"):
        пара = а.get(ключ), б.get(ключ)
        if all(type(в) in (int, float) and isfinite(в) and в > 0 for в in пара):
            досить = max(пара) >= 2 * min(пара) if однакові else max(пара) > min(пара)
            return досить, {ключ: list(пара)}
    класи = а.get("scale"), б.get("scale")
    if not all(isinstance(к, str) and к in _МАСШТАБ for к in класи):
        return None, {}
    проміжок = abs(_МАСШТАБ[класи[0]] - _МАСШТАБ[класи[1]])
    if проміжок > 1 or (проміжок and not однакові):
        return True, {"scales": list(класи)}
    return None, {"scales": list(класи)}


def _розрізнення(а, б):
    """Другу умову R-PRN-03 підтверджує будь-яка одна з трьох незалежних відмінностей."""
    from .свідчення_барви import розкид_осі
    from .світлота import крок as _крок

    поверхні = код(а.річ, "surface"), код(б.річ, "surface")
    if None not in поверхні and поверхні[0] != поверхні[1]:
        return "texture"
    барви = домінанта(а), домінанта(б)
    if None not in барви:
        перша, друга = map(відтінок, барви)
        if _крок(перша, друга) == "так":
            return "value"
        межі = розкид_осі(перша, друга, "C")
        if межі and межі[0] > 0:
            return "chroma"
    return None


def _пара(а, б, брак, опори, зауваження):
    адреси = а.ід, б.ід
    мотиви = [р.запис.get("motif") for р in (а, б)]
    if not all(isinstance(м, str) and м in _МОТИВИ for м in мотиви):
        брак.add("мотив рисунка")
        return
    однакові = мотиви[0] == мотиви[1]
    форми = [р.запис.get("geometry") for р in (а, б)]
    if not однакові and форми[0] == форми[1] and isinstance(форми[0], str) and форми[0] in _ФОРМА:
        опори.append(("print_shapes_echo_keep", {"shape": _ФОРМА[форми[0]], "prints": мотиви}, адреси))
    кольори = [frozenset(к for к, _ in пари) if (пари := барви(р)) else None for р in (а, б)]
    if None in кольори:
        брак.add("колір рисунка")
    elif разом := sorted(кольори[0] & кольори[1]):
        опори.append(("print_colour_echo", {"shades": разом}, адреси))
    else:
        # Відсутність збігу кодів не доводить відсутності зв'язку споріднених відтінків.
        брак.add("спільна барва рисунків")
    розрив, факти = _масштаб(а.запис, б.запис, однакові)
    if розрив is None:
        брак.add("розмір мотиву або період повтору" if однакові else "масштаб рисунка")
    if розрив is False:
        зауваження.append(("print_family_close" if однакові else "print_same_size", факти, адреси))
    if однакові:
        ознака = _розрізнення(а, б)
        if not ознака:
            брак.add("світлота, хрома або фактура рисунка")
        elif розрив:
            опори.append(("print_family_separated", {**факти, "difference": ознака}, адреси))
    elif розрив:
        опори.append(("print_different_scale", факти, адреси))


def зіставити(вигляд):
    """Невідома третя річ лишає питання відкритим, але не стирає відому пару."""
    видимі, можливі = [], set()
    опори, зауваження = [], []
    брак = {"візерунок"} if вигляд.поза_каталогом else set()
    for р in вигляд.рисунки:
        if р.тло:
            опори.append(("print_quiet_background", {}, (р.ід,)))
            continue
        можливі.add(р.ід)
        if р.запис is None:
            брак.add("візерунок")
        elif р.видно != "так":
            брак.add("видимість рисунка")
        else:
            видимі.append(р)
    if len(можливі) + вигляд.поза_каталогом < 2:
        return Зіставлення((False, ()), tuple(опори), ())
    if len({р.ід for р in видимі}) > 1:
        ведуть = tuple(sorted({р.ід for р in видимі if р.роль == "lead"}))
        if len(ведуть) > 1:
            зауваження.append(("print_several_leads", {}, ведуть))
        elif not ведуть and not брак and all(р.роль == "support" for р in видимі):
            зауваження.append(("print_no_lead", {}, tuple(sorted(можливі))))
        elif not ведуть or any(р.роль not in ("lead", "support") for р in видимі):
            брак.add("домінанта рисунків")
        if any(може_бути_тлом(р.запис) and р.роль not in ("lead", "support") for р in видимі):
            брак.add("роль рисунка в образі")
        for а, б in combinations(sorted(видимі, key=lambda р: (р.ід, str(р.запис.get("motif")))), 2):
            if а.ід != б.ід:
                _пара(а, б, брак, опори, зауваження)
    стан = (None, tuple(sorted(брак))) if брак else (True, ())
    return Зіставлення(стан, tuple(опори), tuple(зауваження))


def вхід(речі, вдягнено=None, поза_каталогом=0):
    """Самостійна перевірка без рахунку всього образу."""
    from .поверхні import прочитати

    return зіставити(прочитати(речі, вдягнено, поза_каталогом)).вхід
