"""Одна покупка може дати тріаді один полюс у кожному можливому складі."""
from dataclasses import replace
from fractions import Fraction

from slots import ВЕЛИКІ_ПОВЕРХНІ

from . import кольори_схеми, поверхні
from .відтінки import ВІДТІНКИ
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ
from .правила_речі.основа import склади
from .запис import місце_частини


def _повні_барви(річ):
    факт = (річ.код or {}).get("colour")
    барви = факт.значення if факт else None
    if not isinstance(барви, (list, tuple)) or not барви:
        return ()
    частки = [б.get("share") for б in барви]
    if not all(type(ч) in (int, float) and 0 < ч <= 1 for ч in частки):
        return ()
    return tuple(б.get("shade") for б in барви) if sum(Fraction(str(ч)) for ч in частки) == 1 else ()


def _стани(склад, частини, групи, загальні):
    if not склад or len(склад) != len(частини):
        return (None,) * len(групи), False
    рядки = []
    видимі = False
    for запис, частина in zip(склад, частини, strict=True):
        if частина.елемент == "ні":
            continue
        місце = місце_частини(запис)
        if місце in (None, НЕВІДОМО, "комплект"):
            рядки.append((None,) * len(групи))
        elif місце in ВЕЛИКІ_ПОВЕРХНІ:
            видно = частина.елемент == "так"
            видимі |= видно
            факт = кольори_схеми.колір_для_схеми(частина.річ)
            полюси = tuple(кольори_схеми.несе_полюс(факт, г) for г in групи)
            рядки.append(tuple(
                стан if (видно or стан is False) and (загальний is None or стан == загальний) else None
                for стан, загальний in zip(полюси, загальні, strict=True)))
    if not рядки:
        return None, False
    return tuple(True if True in кол else None if None in кол else False for кол in zip(*рядки)), видимі


def рядок(річ, речі, вигляд, вдягнено, групи):
    """Певні й можливі полюси покупки та певна видимість великої поверхні."""
    частини = вигляд.частини(річ.ід)
    if частини and all(ч.елемент == "ні" for ч in частини):
        return None, False
    барви = _повні_барви(річ)
    загальні = (None,) * len(групи)
    if барви and all(isinstance(к, str) and к in ВІДТІНКИ for к in барви):
        загальні = tuple(
            False if all(кольори_схеми.несе_полюс({"color": к}, г) is False for к in барви)
            else True if len(барви) == 1 else None for г in групи)
    elif len(барви) == 1:
        return (None,) * len(групи), False

    parts = (річ.код or {}).get("parts")
    можливі = []
    for склад in склади(річ):
        поверхні_складу = частини
        if склад and parts is not None and parts.значення == НЕ_ПЕВНИЙ:
            варіант = replace(річ, код={**річ.код, "parts": replace(parts, значення=склад, межі=None)})
            речі_складу = tuple(варіант if р is річ else р for р in речі)
            поверхні_складу = поверхні.прочитати(речі_складу, вдягнено, рисунки=False).частини(річ.ід)
        можливі.append(_стани(склад, поверхні_складу, групи, загальні))

    if all(ряд is None for ряд, _ in можливі):
        return None, False
    рядки = [ряд if ряд is not None else (False,) * len(групи) for ряд, _ in можливі]
    певні = tuple(кол[0] if all(в is кол[0] for в in кол) else None for кол in zip(*рядки))
    колір_цілого = кольори_схеми.колір_для_схеми(річ)
    певні = tuple(стан if стан is not False or (загальний is False or
                  (not барви and кольори_схеми.несе_полюс(колір_цілого, група) is False)) else None
                  for стан, загальний, група in zip(певні, загальні, групи, strict=True))
    return певні, all(видно for _, видно in можливі)


def видимий_аксесуар(річ, вигляд, сім_я):
    """Певна мала частина комплекту може пояснити, де є барва за браку великої."""
    барви = _повні_барви(річ)
    if барви and not any(isinstance(к, str) and к in ВІДТІНКИ
                         and кольори_схеми.несе_сім_ю({"color": к}, сім_я) is True for к in барви):
        return False
    можливі = склади(річ)
    частини = вигляд.частини(річ.ід)
    if len(можливі) != 1 or len(можливі[0]) != len(частини):
        return False
    return any(ч.елемент == "так" and місце_частини(запис) not in (*ВЕЛИКІ_ПОВЕРХНІ, None, НЕВІДОМО)
               and кольори_схеми.несе_сім_ю(кольори_схеми.колір_для_схеми(ч.річ), сім_я) is True
               for запис, ч in zip(можливі[0], частини, strict=True))
