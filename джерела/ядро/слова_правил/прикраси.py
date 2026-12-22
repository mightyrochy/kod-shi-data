"""Прикраси й аксесуари: слова теми 10 (і K-CRA-07 теми 4) — навіщо аксесуар і як його носити, та одна позначка рядка
(K-PAL-11: метал проти її підтону). Чи є в складеному вирок, рахують `величини/{край_кольє,метали}`; тут — те, що вирішує
смак. Тон металу, масштаб, місце кольє, криси й форму хустки вже називає опис речі, тож позначками їх не дублюємо.

Пул несе всі види прикрас щодня, тож вузькі умови — це день, її слово чи склад образу (`запити` без складання), а не сама
наявність речі. Окуляри й годинник бувають лише на її прохання — у пулі чи доповненням, яке назвала стилістка.
Чого тут нема: K-INT-04 веде «Її стиль і нагода»; K-SCL-01 і K-JEW-02 чекають масштабу рис, якого ми не питаємо й не
оцінюємо (рішення менеджера 21.12); K-EYE-03 і K-FCE-04 — оправи з портрета, якої в профілі ще нема; K-CRA-11 уже в
договорі картки (`запит.договір_картки`)."""
from ..правила_речі import основа
from . import ВИБІР, ОПИС, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .умови import будь, є, нагода, назвала_стиль, не, погода, сказала, тихо, усі

_ПРИКРАСИ = ("прикраси", "сережки", "кольє", "браслет", "каблучка", "брошка")
_З_МЕТАЛОМ = (*_ПРИКРАСИ, "пояс", "сумка")
_ПІД_КОЛЬЄ = ("верх", "сукня", "комплект")
_УСЮДИ = (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС)
_ХУСТКИ = ("kerchief", "triangle_scarf")
# Тон металу запису → метал портрета (`її_барви.МЕТАЛИ_ПРИКРАС`); рожевий, мідний і чорний корпус підтонові не приписує.
_МЕТАЛ_ТОНУ = {"yellow": "gold", "white": "silver"}


def _два_тони(_д, речі):
    """Серед прикрас, поясів і сумок є два певні тони металу: є що повторити чи змішати."""
    тони = set()
    for річ in речі:
        тон = основа.код(річ, "metal_tone") if річ.слот in _З_МЕТАЛОМ else None
        if тон in ("yellow", "white", "rose", "copper", "black"):
            тони.add(тон)
    return len(тони) >= 2


def _вид(*коди):
    """Серед речей є річ виду з `коди` (годинник, окуляри: місця «інше», якого в переліку місць запису нема)."""
    def умова(_д, речі):
        return any(основа.код(річ, "kind") in коди for річ in речі)
    return умова


def _метал_портрета(д):
    """Метали за її підтоном (`її_барви.колорит`), коли металу вона сама не назвала; раз на день. () — не знаємо."""
    from ..знання import метал_її_прикрас
    from ..палітра_дня import портрет_для_стилістки
    from ..поняття import НЕВІДОМО

    if "метал_портрета" not in д.раз_на_день:
        план = getattr(д.ситуація, "план_палітри", None) or {}
        названа = ((план.get("самозвіт") or {}).get("метал") or д.ситуація.сказала["прикраси"].значення != НЕВІДОМО
                   or метал_її_прикрас(д.ситуація))
        д.раз_на_день["метал_портрета"] = () if названа else tuple(портрет_для_стилістки(д.ситуація).get("metal") or ())
    return д.раз_на_день["метал_портрета"]


def _метал_проти_підтону(д, річ):
    if річ.слот not in _ПРИКРАСИ:
        return False
    тон = _МЕТАЛ_ТОНУ.get(основа.код(річ, "metal_tone"))
    метали = _метал_портрета(д) if тон else ()
    return bool(метали) and тон not in метали


def _камені_різні(_д, речі):
    """Серед прикрас є камінь певно прозорий і камінь певно непрозорий: є з чого обрати легше."""
    стани = {камінь.get("transparency") for річ in речі if річ.слот in _ПРИКРАСИ
             for камінь in основа.код(річ, "settings") or () if isinstance(камінь, dict)}
    return {"transparent", "opaque"} <= стани


_СМІЛИВА = сказала("намір", "statement", "editorial", "fashion_forward")
_ДІЛОВА = будь(нагода("work", "job_interview"), сказала("письмовий_код", "business_casual", "business_formal"))
# Сонячний чи ошатний день (K-HAT-02).
_СОНЯЧНИЙ_ЧИ_ОШАТНИЙ = будь(
    погода("warm", "hot"), нагода("wedding_guest", "formal_event", "theatre", "celebration"),
    сказала("письмовий_код", "semi_formal", "festive", "cocktail", "black_tie_optional", "black_tie",
            "creative_black_tie", "white_tie"))


СЛОВА = (
    # K-ACC-01 з K-ACC-08 і K-SIL-06: «навіщо цей аксесуар».
    Слово("K-ACC-01",
          "Jewellery, scarf or belt is construction: give each outfit the job it lacks (colour by the face, waist line, "
          "focus, warmth) in a scale that suits print, bag and knit; none if nothing is missing.",
          є((*_ПРИКРАСИ, "пояс", "шарф")), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-CRA-07",
          "Repeat one metal tone on buckle, bag hardware and jewellery, or mix two with each repeated; a stray metal reads "
          "as an accident.",
          _два_тони, (СКЛАДАННЯ,)),
    Слово("K-JEW-01",
          "Keep a necklace clearly above or clearly below the neckline edge, never on it; say where in worn.words.",
          усі(є("кольє"), є(_ПІД_КОЛЬЄ)), (СКЛАДАННЯ, РЕМОНТ)),
    # K-ACC-12 з K-ACC-06.
    Слово("K-ACC-12",
          "One-sided placing enlivens a plain look: a scarf or brooch at neck, hair, waist, bag or one shoulder, or one bold "
          "earring. Say where in worn.words.",
          будь(є("шарф"), є("брошка")), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-JEW-03",
          "To show yet stay quiet: a transparent stone on a thin band looks lighter than an opaque one of its size.",
          усі(будь(тихо, назвала_стиль("minimalism", "quiet_luxury")), _камені_різні), (СКЛАДАННЯ,)),
    Слово("K-CRA-04",
          "Drop an accessory or layer that adds no warmth, cover, use or interest; if the look turns plain, swap a loud one "
          "for a quieter one.",
          усі(є((*_ПРИКРАСИ, "пояс", "шарф"), скільки=3), не(_СМІЛИВА), не(назвала_стиль("boho"))), (РЕМОНТ,)),
    Слово("K-CRA-12",
          "Tie a kerchief only as its size allows; when the size is not stated, offer a neck knot as an option.",
          є("шарф", "kind", *_ХУСТКИ), (РЕМОНТ, ВИБІР)),
    Слово("K-ACC-09",
          "Pin a metal brooch through a seam, fold, lapel or second layer, so it does not drag thin cloth.",
          усі(є("брошка", "material", "metal"), є(_ПІД_КОЛЬЄ, "thickness", "thin")), (РЕМОНТ, ВИБІР, ОПИС)),
    Слово("K-ACC-13",
          "She wants one strong accent: keep it and quiet only the pieces that compete with it. Do not strip jewellery by "
          "habit; there is no minus-one rule.",
          _СМІЛИВА),
    Слово("K-HAT-02",
          "A wide brim is a strong horizontal by the face and becomes the focus: keep earrings and collar quieter; a stiff "
          "crown reads dressier than a soft one.",
          усі(_СОНЯЧНИЙ_ЧИ_ОШАТНИЙ, є("головний_убір", "brim", "wide"))),
    Слово("K-MEN-19",
          "Business setting: keep jewellery spare; a watch counts as one of the pieces, a wedding ring does not.",
          усі(_ДІЛОВА, будь(є(_ПРИКРАСИ), _вид("watch"))), (СКЛАДАННЯ, РЕМОНТ)),
    # K-EYE-01 з K-EYE-02 і K-EYE-04; K-WCH-01 з K-WCH-02.
    Слово("K-EYE-01",
          "Glasses: tell her to check the frame width and temple length when trying on, and leave lenses to an optician. Frame "
          "shape is her taste, contrasting or echoing her features; never advise by face shape.",
          _вид("glasses"), _УСЮДИ),
    Слово("K-WCH-01",
          "A watch fits by the length between its lugs, not the diameter: she checks the lugs stay within her wrist; a slim "
          "case slides under a buttoned cuff for dressy wear.",
          _вид("watch"), _УСЮДИ),
)

ПОЗНАЧКИ = (Позначка("K-PAL-11", "metal against her undertone", _метал_проти_підтону),)
