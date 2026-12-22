"""Прикраси й аксесуари: слова теми 10 (і K-CRA-07 теми 4) — навіщо аксесуар і як його носити, та одна позначка рядка
(K-PAL-11: метал проти її підтону). Чи є в складеному вирок, рахують `величини/{край_кольє,метали}`; тут — те, що вирішує
смак. Тон металу, масштаб, місце кольє, криси й форму хустки вже називає опис речі, тож позначками їх не дублюємо.

Пул несе всі види прикрас щодня, тож вузькі умови — це день, її слово чи склад образу (`запити` без складання), а не сама
наявність речі. Окуляри й годинник бувають лише на її прохання — у пулі чи доповненням, яке назвала стилістка.
Чого тут нема: K-INT-04 — у `нагода`; K-SCL-01 і K-JEW-02 чекають масштабу рис, якого ми не питаємо й не
оцінюємо (рішення менеджера 21.12); K-EYE-03 і K-FCE-04 — оправи з портрета, якої в профілі ще нема; K-CRA-11 уже в
договорі картки (`запит.договір_картки`)."""
from ..правила_речі import основа
from . import ВИБІР, ОПИС, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .умови import будь, є, нагода, сказала, усі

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


_ДІЛОВА = будь(нагода("work", "job_interview"), сказала("письмовий_код", "business_casual", "business_formal"))


СЛОВА = (
    # K-ACC-01 з K-ACC-08: «навіщо цей аксесуар». Масштаб проти решти деталей — K-SIL-06, `матеріали`.
    Слово("K-ACC-01",
          "Jewellery, scarf or belt only for what the look lacks: face colour, waist, focus, warmth, asymmetry, weight "
          "against a full hem. Scarf last; belt over a fitted or tucked line.",
          є((*_ПРИКРАСИ, "пояс", "шарф")), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-CRA-07",
          "One or two metal tones, each repeated on buckle, bag hardware or jewellery; a stray one looks accidental.",
          _два_тони, (СКЛАДАННЯ,)),
    Слово("K-JEW-01",
          "Necklace clearly above or below the neckline edge.",
          усі(є("кольє"), є(_ПІД_КОЛЬЄ)), (СКЛАДАННЯ, РЕМОНТ)),
    # K-ACC-12 з K-ACC-06.
    Слово("K-ACC-12",
          "One-sided enlivens: scarf or brooch at neck, hair, shoulder, waist, wrist, bag; scarf as a top; one bold "
          "earring.",
          будь(є("шарф"), є("брошка")), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-JEW-03",
          "A transparent stone on a thin band looks lighter than an opaque one on a wide band.",
          _камені_різні, (СКЛАДАННЯ,)),
    Слово("K-CRA-04",
          "Drop an accessory or layer that adds no warmth, cover, use or interest; if the look turns plain, swap in a "
          "quieter one instead.",
          є((*_ПРИКРАСИ, "пояс", "шарф", "верхній_шар")), (РЕМОНТ,)),
    Слово("K-CRA-12",
          "A scarf's size decides the tie: 90 cm wraps the head, 70 ties at the hairline, 100 covers shoulders, narrow "
          "suits neck, hair, wrist, bag. Offer options with trade-offs; one knot is quiet, two bold. Size unknown: a neck "
          "knot.",
          є("шарф", "kind", *_ХУСТКИ), (РЕМОНТ, ВИБІР)),
    Слово("K-ACC-09",
          "Pin a metal brooch through a seam, fold, lapel or second layer, so it does not drag thin cloth; on thin knit use a "
          "magnet.",
          усі(є("брошка", "material", "metal"), є(_ПІД_КОЛЬЄ, "thickness", "thin")), (РЕМОНТ, ВИБІР, ОПИС)),
    Слово("K-ACC-13",
          "If she wants her accent to read clearer, move or drop the piece that competes with it and say what changes. A repeat "
          "may be deliberate; there is no minus-one rule.",
          сказала("намір", "statement")),
    Слово("K-HAT-02",
          "A brim wider than her cheekbones is a strong horizontal by the face: check in a mirror. Stiff brims read "
          "dressier.",
          є("головний_убір", "brim", "wide"), (РЕМОНТ, ВИБІР)),
    Слово("K-MEN-19",
          "Business: spare jewellery; a watch counts as a piece, a wedding ring does not.",
          усі(_ДІЛОВА, будь(є(_ПРИКРАСИ), _вид("watch"))), (СКЛАДАННЯ, РЕМОНТ)),
    # K-EYE-01 з K-EYE-02 і K-EYE-04; K-WCH-01 з K-WCH-02.
    Слово("K-EYE-01",
          "Glasses: tell her to check frame width, bridge and temple length when trying on, sunglasses also for coverage; leave "
          "lenses to an optician. Frame shape is her taste, echoing or contrasting her features, never advice by face shape.",
          _вид("glasses"), _УСЮДИ),
    Слово("K-WCH-01",
          "A watch fits by the length between its lugs, not the diameter: she checks they stay within her wrist and the case "
          "slides under her cuff. A steel bracelet suits satin and crepe, a leather strap linen and cotton.",
          _вид("watch"), _УСЮДИ),
)

ПОЗНАЧКИ = (Позначка("K-PAL-11", "metal against her undertone", _метал_проти_підтону),)
