"""Колір складеного образу: чим гармонія кольорів тримається в обраній схемі й коли кольори гучні (теми 2 і 4 корпусу).
Що з цього видно на складеному, рахують `величини/{кольори,барви_образу,обіцянка_схеми}` і `опори`; тут — порада до
складання, коли код ще не знає, які речі вона поставить поруч. Крок світлоти сусідніх кольорів (K-PAL-04) каже
`дані/правила.json` — там само, де його перевірка."""
from functools import lru_cache
from itertools import combinations

from slots import ВЕЛИКІ_ПОВЕРХНІ

from .. import тон_пари
from ..барви_складу import відтінок
from ..величини.барви_образу import ОДНА_ПРИГЛУШЕНА, гама_барви, гучний, її_колор_блок, протилежні
from ..відтінки import ВІДТІНКИ
from ..кольори_схеми import коди_кольору, колір_для_схеми
from ..намір import прочитати as _намір
from . import ВИБІР, РЕМОНТ, СКЛАДАННЯ, Слово
from .умови import усі


def _схема(*коди):
    """Для дня обрано одну з цих схем."""
    return lambda д, _речі: д.вхід_схеми.схема is not None and д.вхід_схеми.схема.код in коди


def _акцент_плану(д, _речі):
    схема = д.вхід_схеми.схема
    return bool(схема is not None and схема.кольори and схема.кольори.get("акцент"))


def _гучні_коди(речі):
    """Певні насичені відтінки речей; метал прикраси — не барва."""
    коди = {коди_кольору(колір) for р in речі if (колір := колір_для_схеми(р)) is not None}
    return sorted(к for (к, *решта) in filter(None, коди) if not решта and гучний(к))


@lru_cache(maxsize=None)
def _різні_тони(а, б):
    return тон_пари.висновок((відтінок(а),), (відтінок(б),)).один == "ні"


def _три_гучні(д, речі):
    """Із речей можна скласти три насичені барви напевно різних тонів, а колор-блоку вона не просила."""
    if її_колор_блок(д):
        return False
    return any(all(_різні_тони(а, б) for а, б in combinations(трійка, 2))
               for трійка in combinations(_гучні_коди(речі), 3))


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


def _колор_блок(д, _речі):
    return її_колор_блок(д)


def _намір_уваги(д, _речі):
    задум = _намір(д.ситуація)
    return задум.тихо or задум.помітно


def _гучна_протилежна_пара(_д, речі):
    коди = _гучні_коди(р for р in речі if р.слот in ВЕЛИКІ_ПОВЕРХНІ)
    return any(протилежні(а, б) for а, б in combinations(коди, 2))


СЛОВА = (
    Слово("K-COL-02",
          "Keep to one or two strongly saturated colours in an outfit; let the rest be neutral or muted.",
          _три_гучні, (СКЛАДАННЯ,)),
    Слово("K-COL-03",
          "One colour family head to toe needs two or three clearly different lightness steps and varied textures; if her "
          "contrast is high, make the steps wide.",
          _схема("tonal"), (СКЛАДАННЯ,)),
    Слово("K-PAL-07",
          "She asked for colour blocking: two or three clean colour families in large plain areas of roughly equal weight, "
          "with no print; everything else stays quiet.",
          _колор_блок, (СКЛАДАННЯ, РЕМОНТ, ВИБІР)),
    Слово("K-COMP-03",
          "Give colours roles: the base on the largest pieces, a neutral or the palette's dark or light as support beside it, the "
          "accent on the smallest area.",
          _ролі_схеми, (СКЛАДАННЯ,)),
    Слово("K-COMP-04",
          "Keep the colours at one saturation level, all muted or all clear; let only the accent differ, on purpose.",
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
