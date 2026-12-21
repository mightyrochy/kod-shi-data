"""Видимі носії полюсів у кожному можливому складі покупки."""
from dataclasses import replace
from fractions import Fraction

from . import кольори_схеми, поверхні
from .відтінки import ВІДТІНКИ
from .поняття import НЕ_ПЕВНИЙ
from .правила_речі.основа import склади


def _повні_барви(річ):
    факт = (річ.код or {}).get("colour")
    барви = факт.значення if факт else None
    if not isinstance(барви, (list, tuple)) or not барви:
        return ()
    частки = [б.get("share") for б in барви]
    if not all(type(ч) in (int, float) and 0 < ч <= 1 for ч in частки):
        return ()
    return tuple(б.get("shade") for б in барви) if sum(Fraction(str(ч)) for ч in частки) == 1 else ()


def _рядок(річ, видно, групи, дозволені=None):
    колір = кольори_схеми.колір_для_схеми(річ)
    if колір is None:
        return None
    if дозволені is None:
        дозволені = (True,) * len(групи)
    коди = кольори_схеми.коди_кольору(колір)
    факт = (річ.код or {}).get("colour")
    первинне = факт.значення if факт is not None else None
    названі = tuple(ч.get("shade") for ч in первинне) if isinstance(первинне, (list, tuple)) else ()
    if len(названі) > 1:
        коди = названі
    відомі = all(isinstance(к, str) and к in ВІДТІНКИ for к in коди)
    if названі and any("share" in ряд for ряд in первинне) and not _повні_барви(річ):
        return None, (None,) * len(групи)
    стани = []
    for група, дозволено in zip(групи, дозволені, strict=True):
        if len(названі) > 1:
            збіги = {кольори_схеми.несе_полюс({"color": к}, група)
                     if isinstance(к, str) and к in ВІДТІНКИ else None for к in названі}
            стан = next(iter(збіги)) if len(збіги) == 1 else None
        else:
            стан = кольори_схеми.несе_полюс(колір, група)
        if стан is True and (not видно or not дозволено):
            стан = None
        стани.append(стан)
    return tuple(sorted(set(коди))) if відомі and коди else None, tuple(стани)


def варіанти(річ, речі, вигляд, вдягнено, групи):
    """Рядок на видиму або потенційно видиму частину, окремо для кожного складу."""
    if річ.слот != "комплект":
        видно = вигляд.видимість_кольору[річ.ід]
        if видно == "так" and вигляд.видимість[річ.ід] != "так":
            видно = "невідомо"
        ряд = _рядок(річ, видно == "так", групи) if видно != "ні" else None
        return (((), False),) if ряд is None else (((ряд,), видно == "так" and None not in ряд[1]),)

    частини = вигляд.частини(річ.ід)
    if частини and all(ч.елемент == "ні" for ч in частини):
        return (((), False),)
    барви = _повні_барви(річ)
    дозволені = None
    if барви:
        відомі = all(isinstance(к, str) and к in ВІДТІНКИ for к in барви)
        дозволені = tuple(відомі and any(кольори_схеми.несе_полюс({"color": к}, г) is True for к in барви)
                          for г in групи)
    parts = (річ.код or {}).get("parts")
    можливі = []
    for склад in склади(річ):
        if not склад:
            можливі.append((((None, (None,) * len(групи)),), False))
            continue
        поверхні_складу = частини
        if parts is not None and parts.значення == НЕ_ПЕВНИЙ:
            варіант = replace(річ, код={**річ.код, "parts": replace(parts, значення=склад, межі=None)})
            речі_складу = tuple(варіант if р is річ else р for р in речі)
            поверхні_складу = поверхні.прочитати(речі_складу, вдягнено, рисунки=False).частини(річ.ід)
        спостереження = [(ч, ряд) for ч in поверхні_складу if ч.елемент != "ні"
                        if (ряд := _рядок(ч.річ, ч.видно == "так", групи, дозволені)) is not None]
        рядки = tuple(ряд for _, ряд in спостереження)
        адресувати = any(ч.видно == "так" and None not in стани for ч, (_, стани) in спостереження)
        if барви and рядки:
            усі_частини = [ряд[1] for ч in поверхні_складу
                           if (ряд := _рядок(ч.річ, True, групи)) is not None]
            спір = tuple(None if загальний and all(ряд[і] is False for ряд in усі_частини) else False
                         for і, загальний in enumerate(дозволені))
            if None in спір:
                рядки += ((None, спір),)
                адресувати = False
        можливі.append((рядки, адресувати))
    return tuple(можливі)
