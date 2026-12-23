"""Колір складеного образу: чим гармонія кольорів тримається в обраній схемі й коли кольори гучні (теми 2 і 4 корпусу).
Що з цього видно на складеному, рахують `величини/{кольори,барви_образу,обіцянка_схеми}` і `опори`; тут — порада до
складання, коли код ще не знає, які речі вона поставить поруч.

K-COMP-03 — разом із K-PAL-06 і K-COND-05, одним словом: ролі названо кольорами палітри дня, які справді є серед речей
запиту, а решту кольорів веде пора року. Акцент — навмисний, чи то дрібна річ, чи одна велика (K-COMP-05); на кожній великій
він уже основа. Є він у меншості видів речей — слово називає ці види: без того стилістка обіцяла б акцент, якого нема чим
поставити. Те саме міряє суд (`величини/барви_образу`). Лічбу родин кольору («≤3» — число фольклорне) й пору року, обидві —
підказки, слово каже, поки вміщається. Світлоту
сусідів каже K-CON-01 (`барви`) за її обличчям, тож K-COMP-04 — лише про насиченість; в одній сім'ї кольору за низького
контрасту — K-COL-03, одним реченням. Пара й тріада — обіцянка кожного свого кольору
(K-COL-03, `величини/обіцянка_схеми`): слово каже її до складання, коли є чим її здійснити. K-COMP-05 (акцент двічі або як єдиний
фокус) — у K-COMP-02 (`нагода`). K-COL-02 слова не має: третю гучну річ бачить суд (`величини/барви_образу`,
`outfit_saturated_hues_over_two`), і ремонт її міняє."""
from collections import Counter
from itertools import combinations

from slots import ВЕЛИКІ_ПОВЕРХНІ

from ..величини.барви_образу import ОДНА_ПРИГЛУШЕНА, гама_барви, гучний, її_колор_блок, протилежні, рівна_сила
from ..відтінки import ВІДТІНКИ
from ..кольори_схеми import взяте_речі, коди_кольору, колір_для_схеми, полюси_речі
from ..намір import прочитати as _намір
from . import ВИБІР, НАЙДОВШЕ, РЕМОНТ, СКЛАДАННЯ, Слово
from .барви import за_порою
from .умови import (близькі_кроки, будь, взяті_кольори, жалоба, намір, несуть_акцент, ролі_схеми, сказала, усі,
                    її_контраст)


def _схема(*коди):
    """Для дня обрано одну з цих схем."""
    return lambda д, _речі: д.вхід_схеми.схема is not None and д.вхід_схеми.схема.код in коди


def _гучні_речі(речі):
    """(річ, відтінок) кожної речі з одним певним насиченим відтінком; метал прикраси — не барва."""
    коди = ((р, коди_кольору(колір)) for р in речі if (колір := колір_для_схеми(р)) is not None)
    return [(р, к[0]) for р, к in коди if к and len(к) == 1 and гучний(к[0])]


def _гучні_коди(речі):
    return [к for _, к in _гучні_речі(речі)]


def _кроки_однієї_сімʼї(д):
    кроки = "two or three close lightness steps" if близькі_кроки(д, ()) else "two or three lightness steps she can see"
    return f"One colour family head to toe needs {кроки} and varied textures."


def _усі_кольори_є(д, речі):
    """Пара чи тріада, кожен колір якої є серед речей запиту: чого нема чим поставити, слово не просить."""
    кольори = getattr(д.вхід_схеми.схема, "кольори", None) or {}
    групи = кольори.get("групи") or ()
    несуть = {г for р in речі if (колір := колір_для_схеми(р)) is not None for г in полюси_речі(кольори, колір)}
    return bool(групи) and несуть.issuperset(групи)


def _є(взяті, роль, речі):
    """Чи несе колір цієї частини взятої палітри хоч одна з речей."""
    return роль in взяті and any(роль in взяте_речі({"взяті": взяті}, колір_для_схеми(р)) for р in речі)


def _місця_акценту(речі, акцентні):
    """Види речей, у яких є акцент, багатші — перші, коли таких видів менше, ніж решти; інакше він і так під рукою."""
    from ..пул import СЛОТИ

    види = Counter(СЛОТИ[р.слот] for р in акцентні)
    return [в for в, _ in види.most_common()] if 2 * len(види) < len({р.слот for р in речі}) else []


def _ролі(д, речі):
    взяті, акцентні = взяті_кольори(д), несуть_акцент(д, речі)
    основа = взяті["base"] if _є(взяті, "base", [р for р in речі if р.слот in ВЕЛИКІ_ПОВЕРХНІ]) else "the scheme's base"
    поруч = " or ".join(взяті[р] for р in ("dark", "light") if _є(взяті, р, речі)) or "a neutral"
    текст = f"Lead with {основа} on large pieces, {поруч} beside it"
    if акцентні:
        місця = _місця_акценту(речі, акцентні)
        акцент = f"accent {взяті['accent']}" if "accent" in взяті else "the accent"
        текст += (f"; in every outfit {акцент} on purpose: small or one large piece, not every large one"
                  + (f" (here only {', '.join(місця)})" if місця else ""))
    пора = за_порою(д)
    for підказка in ("At most three colour families, neutrals aside",
                     пора and f"Other colours: her {пора} ones this season"):
        if підказка and len(текст) + len(підказка) + 3 <= НАЙДОВШЕ:
            текст += f". {підказка}"
    return f"{текст}."


def _різна_насиченість(д, речі):
    """Серед речей є і насичені, і приглушені барви, а схема не велить приглушити саме одну з двох (K-PAL-05) і вона не
    просила колор-блоку: його чисті барви називає K-PAL-07."""
    схема = д.вхід_схеми.схема
    if її_колор_блок(д) or схема is None or not схема.кольори or схема.код in ОДНА_ПРИГЛУШЕНА:
        return False
    гами = {гама_барви(к) for р in речі if (колір := колір_для_схеми(р)) is not None
            for к in коди_кольору(колір) if к in ВІДТІНКИ}
    return {"насичені", "приглушені"} <= гами


_сміливий = намір("statement")
# K-KOH-05: «Business formal: suit, restrained colours».
_стримані_кольори = будь(жалоба, сказала("письмовий_код", "business_formal"))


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
    гучні = _гучні_речі(р for р in речі if р.слот in ВЕЛИКІ_ПОВЕРХНІ)
    return any(протилежні(а, б) and рівна_сила((р, (а,)), (с, (б,))) for (р, а), (с, б) in combinations(гучні, 2))


СЛОВА = (
    Слово("K-COL-03",
          _кроки_однієї_сімʼї, _схема("tonal"), (СКЛАДАННЯ,)),
    Слово("K-COL-03-ALL",
          "Every outfit shows each of the scheme_colours.colours, on different visible items; scheme_colour says which an item "
          "carries. One of them may be small. Leave a colour out only when her day gives a reason.",
          _усі_кольори_є, (СКЛАДАННЯ,)),
    Слово("K-PAL-04",
          "Neighbouring colours need a visible lightness step between them; never two neighbours of the same depth.",
          _схема("analogous"), (СКЛАДАННЯ,)),
    Слово("K-PAL-07",
          "Colour blocking, asked for or as a bold option: two or three clean colour families in large plain areas of equal "
          "weight, smaller if her contrast is low; no print, the rest quiet.",
          _колор_блок, (СКЛАДАННЯ, РЕМОНТ, ВИБІР)),
    Слово("K-COMP-03",
          _ролі, ролі_схеми, (СКЛАДАННЯ,), з_речей=True),
    Слово("K-COMP-03-CLEAR",
          "Her colouring is clear: neutrals alone look flat on her, however far apart in lightness. Bring in real hues, close in "
          "lightness.",
          _самі_нейтралі, (СКЛАДАННЯ,)),
    Слово("K-COMP-04",
          "Match intensity before hue: all muted or all clear; only the accent differs, on purpose.",
          _різна_насиченість, (СКЛАДАННЯ,)),
    Слово("K-PAL-05",
          "Opposite colours: mute one of the two or keep it small; for soft colouring mute both.",
          _схема("muted_complementary", "triad"), (СКЛАДАННЯ,)),
    Слово("R-CHEV-10",
          "Two large vivid pieces in equally strong opposite hues read loud; neighbouring hues read quiet. Use the pair when she wants to be "
          "noticed; for a quiet day mute one of them or make it small.",
          усі(_намір_уваги, _гучна_протилежна_пара), (СКЛАДАННЯ,)),
)
