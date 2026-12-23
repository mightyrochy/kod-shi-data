"""Прикраси й аксесуари: слова теми 10 (і K-CRA-07 теми 4) — навіщо аксесуар і як його носити, та одна позначка рядка
(K-PAL-11: метал проти її підтону). Чи є в складеному вирок, рахують `величини/{край_кольє,метали}`; тут — те, що вирішує
смак. Тон металу, масштаб, місце кольє, криси й форму хустки вже називає опис речі, тож позначками їх не дублюємо.

Пул несе всі види прикрас щодня, тож вузькі умови — це день, її слово чи склад образу (`запити` без складання), а не сама
наявність речі. Окуляри й годинник бувають лише на її прохання — у пулі чи доповненням, яке назвала стилістка.
K-ACC-01 складання — разом із K-MEN-19 (робочий день), K-ACC-12 (однобічний акцент) і K-JEW-03 (тихий камінь: робочий,
жалобний чи її тихий день); у холод
шарф у ньому не згадано, бо там він тепло, а не прикраса (K-WEA-02, `верхній_шар`). K-CRA-07 — разом із K-PAL-11: метал її
підтону названо. K-JEW-01 до складання не йде: збіг країв бачить суд (`величини/край_кольє`), і ремонт його знімає.
Чого тут нема: K-INT-04 — у `нагода`; K-SCL-01 і K-JEW-02 чекають масштабу рис, якого ми не питаємо й не
оцінюємо (рішення менеджера 21.12); K-EYE-03 і K-FCE-04 — оправи з портрета, якої в профілі ще нема; K-CRA-11 уже в
договорі картки (`запит.договір_картки`)."""
from ..величини.схема import її_обране
from ..придатність import ТЕПЛО_СМУГИ
from . import ОПИС, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .умови import будь, жалоба, є, є_пункт, запис, нагода, намір, погода, певно, сказала, тихо, усі

_ПРИКРАСИ = ("прикраси", "сережки", "кольє", "браслет", "каблучка", "брошка")
_З_МЕТАЛОМ = (*_ПРИКРАСИ, "пояс", "сумка")
_ПІД_КОЛЬЄ = ("верх", "сукня", "комплект")
_ПОРАДА = (ОПИС,)
_ХУСТКИ = ("хустка", "бандана")
# Метал запису → метал портрета (`її_барви.МЕТАЛИ_ПРИКРАС`); рожевого, мідного й темного корпус підтонові не приписує.
_МЕТАЛ_ПОРТРЕТА = {"золотий": "gold", "срібний": "silver"}


def _два_тони(_д, речі):
    """Серед прикрас, поясів і сумок є два певні тони металу: є що повторити чи змішати."""
    return len({тон for річ in речі if річ.слот in _З_МЕТАЛОМ for тон in запис(річ)["метал"].слова}) >= 2


def _на_місці(місце):
    """Серед речей є річ цього місця таблиці: годинник чи окуляри, яких серед місць ядра нема."""
    return lambda _д, речі: any(місце in запис(річ).місця for річ in речі)


def _металева_брошка(_д, речі):
    return any(р.слот == "брошка" and є_пункт(запис(р).матеріали, "метал", де=("зверху",)) for р in речі)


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
    свої = {_МЕТАЛ_ПОРТРЕТА.get(тон) for тон in запис(річ)["метал"].слова}
    if not свої or None in свої:
        return False
    метали = _метал_портрета(д)
    return bool(метали) and свої.isdisjoint(метали)


_ДІЛОВА = будь(нагода("work", "job_interview"), сказала("письмовий_код", "business_casual", "business_formal"))
# K-JEW-03: тихий великий камінь найпотрібніший, коли вона просить тихого чи в жалобу.
_ТИХА_ПРИКРАСА = будь(тихо, жалоба)


def _аксесуар(д):
    шарф = "" if погода(*ТЕПЛО_СМУГИ)(д, ()) else " Scarf last."
    робота = " Work: few, a watch counts;" if _ДІЛОВА(д, ()) else ""
    камінь = " a clear stone on a thin band is quiet." if робота else (
        " A clear stone on a thin band is quiet." if _ТИХА_ПРИКРАСА(д, ()) else "")
    return ("An accessory fills one gap: colour by her face, waist, focus, one-sided accent. A heavy bag balances a full "
            f"hem; belts need a fitted or tucked line, not a short torso with no waist.{шарф}{робота}{камінь}")


def _її_акцент(д, _речі):
    """K-ACC-13: акцентний колір дня вона обрала в палітрі сама; обраний стилісткою — не її прохання."""
    return "accent" in її_обране(д.ситуація)


def _метали(д):
    метал = " or ".join(_метал_портрета(д))
    return f"Metal: {f'{метал} for her undertone; ' if метал else ''}one or two tones, each repeated in buckle, bag or jewellery."


СЛОВА = (
    # K-ACC-01 з K-ACC-08 і передумовою пояса (K-ACC-02 каже про неї повніше, коли пояс уже в образі): «навіщо цей
    # аксесуар». Масштаб проти решти деталей — K-COMP-02, `нагода`.
    Слово("K-ACC-01",
          _аксесуар, є((*_ПРИКРАСИ, "пояс", "шарф")), (СКЛАДАННЯ,)),
    Слово("K-CRA-07",
          _метали, _два_тони, (СКЛАДАННЯ,)),
    Слово("K-JEW-01",
          "Necklace clearly above or below the neckline edge.",
          усі(є("кольє"), є(_ПІД_КОЛЬЄ)), (РЕМОНТ,)),
    # K-ACC-12 з K-ACC-06.
    Слово("K-ACC-12",
          "One-sided enlivens: scarf or brooch at neck, hair, shoulder, waist, wrist, bag; scarf as top; one bold earring.",
          будь(є("шарф"), є("брошка")), (РЕМОНТ,)),
    Слово("K-CRA-04",
          "Drop an accessory or layer that adds no warmth, cover, use or interest; if the look turns plain, swap in a "
          "quieter one.",
          є((*_ПРИКРАСИ, "пояс", "шарф", "верхній_шар")), (РЕМОНТ,)),
    Слово("K-CRA-12",
          "A scarf's size decides the tie: 90 cm wraps the head, 70 ties at the hairline, 100 covers shoulders, narrow "
          "suits neck, hair, wrist, bag. Offer options with trade-offs; one knot is quiet, two bold. Size unknown: a neck "
          "knot.",
          є("шарф", "вид", *_ХУСТКИ), (РЕМОНТ,)),
    Слово("K-ACC-09",
          "Pin a metal brooch through a seam, fold, lapel or second layer, so it does not drag thin cloth; on thin knit use a "
          "magnet.",
          усі(_металева_брошка, є(_ПІД_КОЛЬЄ, "товщина", "тонка")), (РЕМОНТ, ОПИС)),
    Слово("K-ACC-13",
          "If she wants her accent to read clearer, move or drop the piece that competes with it and say what changes. A repeat "
          "may be deliberate; there is no minus-one rule.",
          будь(намір("statement"), _її_акцент), (РЕМОНТ,)),
    Слово("K-HAT-02",
          "A brim wider than her cheekbones is a strong horizontal by the face: check in a mirror. Stiff brims read "
          "dressier.",
          є("головний_убір", "доповнення.криси", "широкі"), (РЕМОНТ,)),
    Слово("K-MEN-19",
          "Business: spare jewellery; a watch counts as a piece, a wedding ring does not.",
          усі(_ДІЛОВА, будь(є(_ПРИКРАСИ), _на_місці("годинник"))), (РЕМОНТ,)),
    # K-EYE-01 з K-EYE-02 і K-EYE-04 — що їй звірити на собі: це порада картки, а не вибір речі.
    Слово("K-EYE-01",
          "Glasses: tell her to check frame width, bridge and temple length when trying on, sunglasses also for coverage; leave "
          "lenses to an optician. Frame shape is her taste, echoing or contrasting her features, never advice by face shape.",
          _на_місці("окуляри"), _ПОРАДА),
    Слово("K-WCH-01",
          "A watch fits by the length between its lugs, not the diameter: she checks they stay within her wrist and the case "
          "slides under her cuff.",
          _на_місці("годинник"), _ПОРАДА),
    Слово("K-WCH-02",
          "A watch on a steel bracelet suits satin and crepe, on a leather strap linen and cotton.",
          _на_місці("годинник"), (СКЛАДАННЯ,)),
)

ПОЗНАЧКИ = (Позначка("K-PAL-11", "metal against her undertone", _метал_проти_підтону),)
