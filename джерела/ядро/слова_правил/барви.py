"""Барви: слова теми 2 корпусу, які залежать від дня, портрета чи її речі. Самі барви рахує `готові_палітри`, видимий колір
складу — `величини/`; тут — що з цим знанням робити, коли вирішує смак."""
from ..величини.макіяж import є_річ_кольору_губ
from . import ВИБІР, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .умови import будь, є, місце_дня, нагода, своя, сказала, усі

# Її риса ясності, за якої приглушені барви — її (`колір_простір_риси`).
_М_ЯКА = "soft"
_БІЛЯ_ОБЛИЧЧЯ = ("верх", "сукня", "комплект", "верхній_шар")


def _вікна(д):
    """Вікна її палітри — раз на день: умову питають на кожен образ."""
    from .. import її_барви

    if "вікна_її" not in д.раз_на_день:
        д.раз_на_день["вікна_її"] = її_барви.вікна_ситуації(д.ситуація)
    вікна = д.раз_на_день["вікна_її"]
    return вікна if вікна is not None and вікна.відомі else None


def _вирок(річ, д):
    from .. import її_барви
    from ..кольори_схеми import колір_для_схеми

    вікна, колір, світлота = _вікна(д), колір_для_схеми(річ), річ.поля.get("світлота_кадру")
    if вікна is None or not колір:
        return None
    # Вирок залежить лише від кольору й світлоти в кадрі, а кольорів у пулі на порядок менше за речі.
    ключ = ("вирок_вікон", repr((колір.значення, колір.межі, світлота and світлота.межі)))
    if ключ not in д.раз_на_день:
        д.раз_на_день[ключ] = її_барви.вирок_вікон(річ, вікна)
    return д.раз_на_день[ключ]


def _поза_вікнами(річ, д):
    return _вирок(річ, д) == "ні"


def _є_за_вікнами(вироки, *місця):
    return lambda д, речі: any(р.слот in місця and _вирок(р, д) in вироки for р in речі)


def _м_яка(д, _речі):
    from ..її_барви import колорит

    риси = д.ситуація.риси_портрета
    ясність = колорит(риси).get("clarity") if риси else None
    return isinstance(ясність, dict) and _М_ЯКА in ясність.values()


def _помітний_макіяж(д, _речі):
    макіяж = д.ситуація.сказала["макіяж"].значення
    return isinstance(макіяж, dict) and макіяж.get("рівень") == "bold"


СЛОВА = (
    Слово("K-ACC-07",
          "Her own garment is outside her colours. Put a scarf or kerchief in one of her colours at the neck, so that it, not "
          "the garment, sits next to her face; set near_face on it.",
          усі(своя(_БІЛЯ_ОБЛИЧЧЯ, _поза_вікнами), _є_за_вікнами(("так", "невідомо"), "шарф")), (СКЛАДАННЯ,)),
    Слово("K-COND-04",
          "She will be seen from a distance on stage: let the whole silhouette and one large clear colour carry the look; small "
          "echoes of her eye colour will not read.",
          будь(сказала("роль", "speaker"), місце_дня("conference", "presentation"))),
    Слово("K-MUA-01",
          "Do not repeat her exact lip colour on a large garment; use a neighbouring shade or a small echo, unless a "
          "head-to-lips monochrome is the deliberate idea.",
          є_річ_кольору_губ, (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-PAL-08",
          "If the occasion demands a colour that is not hers, keep it away from her face or break it there with her own white, a "
          "scarf or metal, and keep her natural light-dark contrast.",
          будь(нагода("mourning"), місце_дня("funeral"), сказала("письмовий_код"))),
    Слово("K-PAL-12",
          "She wants impact but her colouring is soft: create drama with light-dark contrast, rich texture and shine, not with "
          "bright saturated colour.",
          усі(сказала("намір", "statement", "editorial", "fashion_forward"), _м_яка)),
    Слово("K-PAL-16",
          "A borderline colour becomes hers beside muted pieces on her own warm or cool side; do not surround it with the "
          "opposite side.",
          _є_за_вікнами(("невідомо",), *_БІЛЯ_ОБЛИЧЧЯ, "шарф")),
    Слово("R-CHEV-11",
          "If her own piece looks faded or dull, revive it with a clearly contrasting neighbour in hue or lightness rather than "
          "replacing it.",
          своя(_БІЛЯ_ОБЛИЧЧЯ + ("низ",))),
    Слово("R-CHEV-16",
          "A glossy saturated fabric right under the face throws its own colour onto chin and neck. If that tint is unwelcome, "
          "take the matte version or open the neckline.",
          є(_БІЛЯ_ОБЛИЧЧЯ, "shine", "glossy", "mirror"), (РЕМОНТ, ВИБІР)),
    Слово("R-MUA-04",
          "Her makeup is already the loud accent. Keep clothes and jewellery near the face quieter and let one feature lead, "
          "unless she asked for a bold look all over.",
          _помітний_макіяж),
)


def _чужа_біля_обличчя(дія):
    """Колір поза її палітрою біля обличчя, який забарвлює його саме так (R-CHEV-13, R-CHEV-19)."""
    def умова(д, річ):
        from ..її_барви import забарвлює_обличчя

        return (річ.слот in (*_БІЛЯ_ОБЛИЧЧЯ, "шарф") and _поза_вікнами(річ, д)
                and забарвлює_обличчя(річ, д.ситуація.риси_портрета) == дія)
    return умова


ПОЗНАЧКИ = (
    Позначка("K-PAL-09", "colour outside her palette", _чужа_біля_обличчя(None)),
    Позначка("K-PAL-09", "off-palette colour, tints her face more", _чужа_біля_обличчя("дужче")),
    Позначка("K-PAL-09", "off-palette colour, tints her face less", _чужа_біля_обличчя("м'якше")),
)
