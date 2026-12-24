"""Прикраси й аксесуари: слова теми 10 (і K-CRA-07 теми 4) — навіщо аксесуар і як його носити, та позначка рядка
(K-PAL-11: метал проти її підтону чи не той, що вона назвала в профілі). Чи є в складеному вирок, рахують `величини/{край_кольє,метали}`; тут — те, що вирішує
смак. Тон металу, масштаб, місце кольє, криси й форму хустки вже називає опис речі, тож позначками їх не дублюємо.

Пул несе всі види прикрас щодня, тож вузькі умови — це день, її слово чи склад образу (`запити` без складання), а не сама
наявність речі. Окуляри й годинник бувають лише на її прохання — у пулі чи доповненням, яке назвала стилістка.
K-ACC-01 складання — разом із K-MEN-19 (робочий день) і K-ACC-12 (однобічний акцент); у холод шарф у ньому не згадано, бо
там він тепло, а не прикраса (K-WEA-02, `верхній_шар`). K-CRA-07 — разом із K-PAL-11: її метал названо як перевагу. Металу,
сказаного на цей день (плитка чи прохання), тут не повторюємо: його веде добір. K-JEW-01 до складання не йде: збіг країв бачить суд (`величини/край_кольє`), і ремонт його знімає.
Чого тут нема: K-INT-04 — у `нагода`; K-SCL-01 і K-JEW-02 чекають масштабу рис, якого ми не питаємо й не
оцінюємо (рішення менеджера 21.12); K-EYE-03 і K-FCE-04 — оправи з портрета, якої в профілі ще нема; K-CRA-11 уже в
договорі картки (`запит.договір_картки`)."""
from ..величини.схема import її_обране
from ..придатність import ТЕПЛО_СМУГИ
from . import ОПИС, РЕМОНТ, РОЗМОВА, СКЛАДАННЯ, Позначка, Слово
from .умови import будь, є, є_пункт, запис, нагода, намір, носії, погода, сказала, усі

_ПРИКРАСИ = ("прикраси", "сережки", "кольє", "браслет", "каблучка", "брошка")
_З_МЕТАЛОМ = (*_ПРИКРАСИ, "пояс", "сумка")
_ПІД_КОЛЬЄ = ("верх", "сукня", "комплект")
_З_КАМЕНЕМ = (*_ПРИКРАСИ, "волосся")
_ПОРАДА = (ОПИС,)
_ХУСТКИ = ("square scarf", "bandana")
# Метал запису → метал портрета (`її_барви.МЕТАЛИ_ПРИКРАС`); рожевого, мідного й темного корпус підтонові не приписує.
_МЕТАЛ_ПОРТРЕТА = {"gold": "gold", "silver": "silver"}


def _два_тони(_д, речі):
    """Серед прикрас, поясів і сумок є два певні тони металу: є що повторити чи змішати."""
    return len({тон for річ in речі if річ.слот in _З_МЕТАЛОМ for тон in запис(річ)["metal"].слова}) >= 2


def _на_місці(місце):
    """Серед речей є річ цього місця таблиці: годинник чи окуляри, яких серед місць ядра нема."""
    return lambda _д, речі: any(місце in запис(річ).місця for річ in речі)


def _серед(місця, ключ, *слова):
    """Одне зі слів — серед названих: «medium / wide» — уже й wide. Для поради, яку досить можливості."""
    return lambda _д, речі: any(_має(річ, ключ, *слова) for річ in речі if річ.слот in місця)


def _має(річ, ключ, *слова):
    return any((відповідь := н[ключ]).знаємо and set(слова).intersection(відповідь.слова)
               for н in (запис(річ), *носії(річ)))


def _металева_брошка(_д, речі):
    return any(р.слот == "брошка" and є_пункт(запис(р).матеріали, "metal", where=("outside",)) for р in речі)


def _її_метал(д):
    """(метали, чи назвала сама): за її словом у профілі, а без нього — за підтоном портрета; раз на день. Порожньо — не
    знаємо чи метал на день вона просила: його веде добір."""
    from внутрішня_мова import МЕТАЛ

    from ..знання import метал_її_прикрас
    from ..палітра_дня import портрет_для_стилістки
    from ..поняття import НЕВІДОМО

    if "її_метал" not in д.раз_на_день:
        сказано = д.ситуація.сказала["прикраси"].значення != НЕВІДОМО or метал_її_прикрас(д.ситуація)
        самозвіт = (getattr(д.ситуація, "план_палітри", None) or {}).get("самозвіт") or {}
        д.раз_на_день["її_метал"] = (() if сказано else tuple(портрет_для_стилістки(д.ситуація).get("metal") or ()),
                                     самозвіт.get("метал") in МЕТАЛ)
    return д.раз_на_день["її_метал"]


def _не_її_метал(сама):
    """Прикраса певно не того металу, що їй до лиця (`сама` — False) чи що вона назвала (True)."""
    def умова(д, річ):
        if річ.слот not in _ПРИКРАСИ:
            return False
        свої = {_МЕТАЛ_ПОРТРЕТА.get(тон) for тон in запис(річ)["metal"].слова}
        if not свої or None in свої:
            return False
        метали, назвала = _її_метал(д)
        return назвала is сама and bool(метали) and свої.isdisjoint(метали)
    return умова


_ДІЛОВА = будь(нагода("work", "job_interview"), сказала("письмовий_код", "business_casual", "business_formal"))


def _аксесуар(д):
    шарф = "" if погода(*ТЕПЛО_СМУГИ)(д, ()) else " Scarf last."
    робота = " Work: few, a watch counts." if _ДІЛОВА(д, ()) else ""
    return ("Accessories fill one gap: colour by her face, waist, focus, one-sided accent. A heavy bag balances a full "
            f"hem; belts need a fitted or tucked line, not a short torso with no waist.{шарф}{робота}")


def _її_акцент(д, _речі):
    """K-ACC-13: акцентний колір дня вона обрала в палітрі сама; обраний стилісткою — не її прохання."""
    return "accent" in її_обране(д.ситуація)


def _метали(д):
    метали, назвала = _її_метал(д)
    її = f"{' or '.join(метали)} {'by her own word' if назвала else 'for her undertone'}; " if метали else ""
    return f"Metal: {її}one or two tones, each repeated: buckle, bag, jewellery."


def _зав_язується(річ):
    """Хустка, бандана чи вузька стрічка: її зав'язують де завгодно. Краватка, комір і снуд місця не міняють."""
    return річ.слот == "шарф" and (_має(річ, "kind", *_ХУСТКИ) or _має(річ, "accessory.size", "ribbon")
                                   and not _має(річ, "kind", "necktie"))


def _довгий_шарф(річ):
    return річ.слот == "шарф" and not _зав_язується(річ) and _має(річ, "kind", "long scarf", "stole")


# K-ACC-12 з K-ACC-06: де сидить однобічний акцент — за тим, що саме є в образі.
_ОДНОБІЧНІ = (
    (_зав_язується, "square scarf or ribbon at neck, hair, shoulder, waist, wrist, bag, or as a top"),
    (_довгий_шарф, "long scarf over one shoulder"),
    (lambda річ: річ.слот == "брошка", "brooch on one side"),
)


def _однобічне(_д, речі):
    місця = "; ".join(як for умова, як in _ОДНОБІЧНІ if any(умова(р) for р in речі))
    return f"One-sided enlivens: {місця}; one bold earring."


# K-EYE-02: одне речення і картці з окулярами, і розмові.
_ОПРАВА = "Frame shape is her taste, echoing or contrasting her features, never advice by face shape."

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
    Слово("K-ACC-12",
          _однобічне, lambda _д, речі: any(умова(р) for умова, _ in _ОДНОБІЧНІ for р in речі), (РЕМОНТ,), з_речей=True),
    Слово("K-JEW-03",
          "Same size, a clear stone on a fine chain or band looks lighter than an opaque one.",
          _серед(_З_КАМЕНЕМ, "jewellery.stone", "clear", "opaque"), (СКЛАДАННЯ,)),
    Слово("K-CRA-04",
          "Drop an accessory or layer that adds no warmth, cover, use or interest; if the look turns plain, swap in a "
          "quieter one.",
          є((*_ПРИКРАСИ, "пояс", "шарф", "верхній_шар")), (РЕМОНТ,)),
    Слово("K-CRA-12",
          "A scarf's size decides the tie: small (70 cm) hairline, neck, wrist, bag; medium (90) wraps the head; large (100) "
          "covers shoulders. Offer options with trade-offs; one knot is quiet, two bold. Size unknown: a neck knot.",
          _серед(("шарф",), "kind", *_ХУСТКИ), (РЕМОНТ,)),
    Слово("K-ACC-09",
          "Pin a metal brooch through a seam, fold, lapel or second layer, so it does not drag thin cloth; on thin knit use a "
          "magnet.",
          усі(_металева_брошка, _серед(_ПІД_КОЛЬЄ, "thickness", "thin")), (РЕМОНТ, ОПИС)),
    Слово("K-ACC-13",
          "If she wants her accent to read clearer, move or drop the piece that competes with it and say what changes. A repeat "
          "may be deliberate; there is no minus-one rule.",
          будь(намір("statement"), _її_акцент), (РЕМОНТ,)),
    Слово("K-HAT-02",
          "A brim wider than her cheekbones is a strong horizontal by the face: check in a mirror. Stiff brims read "
          "dressier.",
          _серед(("головний_убір",), "accessory.brim", "wide"), (РЕМОНТ,)),
    Слово("K-MEN-19",
          "Business: spare jewellery; a watch counts as a piece, a wedding ring does not.",
          усі(_ДІЛОВА, будь(є(_ПРИКРАСИ), _на_місці("watch"))), (РЕМОНТ,)),
    # K-EYE-01 з K-EYE-04 — що їй звірити на собі: це порада картки, а не вибір речі.
    Слово("K-EYE-01",
          "Glasses: tell her to check frame width, bridge and temple length when trying on, sunglasses also for coverage; leave "
          "lenses to an optician. " + _ОПРАВА,
          _на_місці("glasses"), _ПОРАДА),
    # «Яка оправа мені личить» — питання розмови; своєї теми оправа там не має, тож іде з посадкою і барвами обличчя.
    Слово("K-EYE-02",
          "Glasses: " + _ОПРАВА, запити=(РОЗМОВА,), теми=("size_fit", "her_colours")),
    Слово("K-WCH-01",
          "A watch fits by the length between its lugs, not the diameter: she checks they stay within her wrist and the case "
          "slides under her cuff.",
          _на_місці("watch"), _ПОРАДА),
    Слово("K-WCH-02",
          "A watch on a steel bracelet suits satin and crepe, on a leather strap linen and cotton; slim under a buttoned cuff.",
          _на_місці("watch"), (СКЛАДАННЯ, РЕМОНТ)),
)

ПОЗНАЧКИ = (
    Позначка("K-PAL-11", "metal against her undertone", _не_її_метал(сама=False)),
    Позначка("K-PAL-11", "not the metal she named", _не_її_метал(сама=True)),
)
