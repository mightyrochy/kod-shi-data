"""Колір складеного образу: чим гармонія кольорів тримається в обраній схемі й коли кольори гучні (теми 2 і 4 корпусу).
Що з цього видно на складеному, рахують `величини/{кольори,барви_образу,обіцянка_схеми}` і `опори`; тут — порада до
складання, коли код ще не знає, які речі вона поставить поруч. Крок світлоти сусідніх кольорів (K-PAL-04) каже
`дані/правила.json` — там само, де його перевірка."""
from itertools import combinations

from slots import ВЕЛИКІ_ПОВЕРХНІ

from ..величини.барви_образу import (ГУЧНИХ_НАЙБІЛЬШЕ, ОДНА_ПРИГЛУШЕНА, гама_барви, гучний, її_гучні_речі, її_колор_блок,
                                     протилежні)
from ..відтінки import ВІДТІНКИ
from ..кольори_схеми import коди_кольору, колір_для_схеми
from ..намір import прочитати as _намір
from . import ВИБІР, РЕМОНТ, СКЛАДАННЯ, Слово
from .умови import будь, місце_дня, нагода, намір, сказала, усі, її_контраст


def _схема(*коди):
    """Для дня обрано одну з цих схем."""
    return lambda д, _речі: д.вхід_схеми.схема is not None and д.вхід_схеми.схема.код in коди


def _акцент_плану(д, _речі):
    схема = д.вхід_схеми.схема
    return bool(схема is not None and схема.кольори and схема.кольори.get("акцент"))


def _гучні_коди(речі):
    """Певний насичений відтінок кожної гучної речі; метал прикраси — не барва."""
    коди = (коди_кольору(колір) for р in речі if (колір := колір_для_схеми(р)) is not None)
    return [к for (к, *решта) in filter(None, коди) if not решта and гучний(к)]


def _три_гучні(д, речі):
    """Із речей можна скласти образ із трьома гучними, а гучності чи тональної схеми вона сама не обирала."""
    return not її_гучні_речі(д) and len(_гучні_коди(речі)) > ГУЧНИХ_НАЙБІЛЬШЕ


def _ролі_схеми(д, _речі):
    """Схема дня має акцент — свій чи взятої палітри: є що розподілити між основою, підтримкою й акцентом. У її
    колор-блоці плями рівної ваги (K-PAL-07), тож ролей нема."""
    if її_колор_блок(д):
        return False
    кольори = getattr(д.вхід_схеми.схема, "кольори", None) or {}
    return bool(кольори.get("акцент") or (кольори.get("взяті") or {}).get("accent"))


def _різна_насиченість(д, речі):
    """Серед речей є і насичені, і приглушені барви, а схема не велить приглушити саме одну з двох (K-PAL-05) і вона не
    просила колор-блоку: його чисті барви називає K-PAL-07."""
    схема = д.вхід_схеми.схема
    if її_колор_блок(д) or схема is None or not схема.кольори or схема.код in ОДНА_ПРИГЛУШЕНА:
        return False
    гами = {гама_барви(к) for р in речі if (колір := колір_для_схеми(р)) is not None
            for к in коди_кольору(колір) if к in ВІДТІНКИ}
    return {"насичені", "приглушені"} <= гами


_жалоба = будь(нагода("mourning"), місце_дня("funeral"))
_сміливий = намір("statement")
# K-KOH-05: «Business formal: suit, restrained colours».
_стримані_кольори = будь(_жалоба, сказала("письмовий_код", "business_formal"))


def _ясність(д):
    """Ясність її рис (`clear`, `mid_chroma`, `soft`); None — не знаємо."""
    from ..її_барви import колорит

    риси = д.ситуація.риси_портрета
    ясність = колорит(риси).get("clarity") if риси else None
    return ясність["value"] if isinstance(ясність, dict) else None


def _барви_вільні(д, речі):
    """Кольорову пораду дає код, а не вона: її схема, тихий задум, жалоба й код зі стриманими кольорами сильніші."""
    схема = д.вхід_схеми.схема
    return not (схема is not None and схема.її_вибір or _намір(д.ситуація).тихо or _стримані_кольори(д, речі))


def _самі_нейтралі(д, речі):
    """K-COMP-03, BREAKS: ясному колориту самі нейтралі бліді. Схема дня з кольором на великих речах про це вже дбає."""
    схема = д.вхід_схеми.схема
    return _ясність(д) == "clear" and _барви_вільні(д, речі) and (
        схема is None or not схема.кольори or схема.код == "neutrals_plus_accent")


def _колор_блок(д, речі):
    """K-PAL-07: її прохання; сміливий намір чи високий контраст рис. Без прохання радимо, лише коли знаємо її контраст і
    ясність (без них сміливість — у формі й фактурі, K-IO-03) і чистих великих речей двох родин є з чого взяти. М'якому
    колориту сміливість дає світлота, а не насиченість (K-PAL-12)."""
    if її_колор_блок(д):
        return True
    if _ясність(д) in (None, "soft") or not її_контраст(д) or not _барви_вільні(д, речі):
        return False
    if not (_сміливий(д, речі) or її_контраст(д) == ["high"]):
        return False
    return len({ВІДТІНКИ[к]["родина"] for к in _гучні_коди(р for р in речі if р.слот in ВЕЛИКІ_ПОВЕРХНІ)}) > 1


def _намір_уваги(д, _речі):
    задум = _намір(д.ситуація)
    return задум.тихо or задум.помітно


def _гучна_протилежна_пара(_д, речі):
    коди = _гучні_коди(р for р in речі if р.слот in ВЕЛИКІ_ПОВЕРХНІ)
    return any(протилежні(а, б) for а, б in combinations(set(коди), 2))


СЛОВА = (
    Слово("K-COL-02",
          "At most two strongly saturated items, accessories, frames and vivid dyed hair included; the rest muted.",
          _три_гучні, (СКЛАДАННЯ,)),
    Слово("K-COL-03",
          "One colour family head to toe needs two or three clearly different lightness steps and varied textures; if her "
          "contrast is high, make the steps wide.",
          _схема("tonal"), (СКЛАДАННЯ,)),
    Слово("K-PAL-07",
          "Colour blocking, asked for or as a bold option: two or three clean colour families in large plain areas of equal "
          "weight, smaller if her contrast is low; no print, the rest quiet.",
          _колор_блок, (СКЛАДАННЯ, РЕМОНТ, ВИБІР)),
    Слово("K-COMP-03",
          "Colour roles: base largest, a neutral or the palette's dark or light beside it, accent smallest; up to three colour "
          "families, neutrals aside.",
          _ролі_схеми, (СКЛАДАННЯ,)),
    Слово("K-COMP-03-CLEAR",
          "Her colouring is clear: neutrals alone look flat on her, however far apart in lightness. Bring in real hues, close in "
          "lightness.",
          _самі_нейтралі, (СКЛАДАННЯ,)),
    Слово("K-COMP-04",
          "Match intensity before hue: all muted or all clear, near in lightness; only the accent differs, on purpose.",
          _різна_насиченість, (СКЛАДАННЯ,)),
    Слово("K-COMP-05",
          "Repeat the accent colour at one more separate place, or make it the single deliberate focus; avoid a lone stray "
          "accent.",
          _акцент_плану, (СКЛАДАННЯ, ВИБІР)),
    Слово("K-PAL-05",
          "Opposite colours: mute one of the two or keep it small; for soft colouring mute both.",
          _схема("muted_complementary", "triad"), (СКЛАДАННЯ,)),
    Слово("R-CHEV-10",
          "Two large vivid pieces in opposite hues read loud; neighbouring hues read quiet. Use the pair when she wants to be "
          "noticed; for a quiet day mute one of them or make it small.",
          усі(_намір_уваги, _гучна_протилежна_пара), (СКЛАДАННЯ,)),
)
