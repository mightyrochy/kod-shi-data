"""Прикраси й аксесуари: слова теми 10 (і K-CRA-07 теми 4) — навіщо аксесуар і як його носити.
Чи є в складеному вирок, рахують `величини/{край_кольє,метали}`; тут — те, що вирішує смак. Тон металу, масштаб, місце
кольє, криси й форму хустки вже називає опис речі, тож позначками їх не дублюємо.

Пул несе всі види прикрас щодня, тож вузькі умови — це день, її слово чи склад образу (`запити` без складання), а не сама
наявність речі. Окуляри й годинник бувають лише на її прохання — у пулі чи доповненням, яке назвала стилістка.
K-ACC-01 складання — разом із K-MEN-19 (робочий день) і K-ACC-12 (однобічний акцент); у холод шарф у ньому не згадано, бо
там він тепло, а не прикраса (K-WEA-02, `верхній_шар`). K-CRA-07 — разом із K-PAL-11: її метал — порада, від якої
стилістка може відступити, тож річ позначки не має. Металу, сказаного на цей день (плитка чи прохання), тут не
повторюємо: його веде добір. K-JEW-01 до складання не йде: збіг країв бачить суд (`величини/край_кольє`), ремонт знімає.
Чого тут нема: K-INT-04 — у `нагода`; K-SCL-01 і K-JEW-02 чекають масштабу рис, якого ми не питаємо й не
оцінюємо (рішення менеджера 21.12); K-EYE-03 і K-FCE-04 — оправи з портрета, якої в профілі ще нема; K-CRA-11 уже в
договорі картки (`запит.договір_картки`).

Чоловікові (`кому=ЧОЛОВІК`, #7493) пояс — не талія, а пара взуттю (K-ACC-01 з K-MEN-14), хустка живе під коміром (K-ACC-12,
K-CRA-12), шапка — за пальтом (K-HAT-02 з K-MEN-63; у холод уже при виборі, K-MEN-64). Чого запис словом не зве (метелик,
хустинка в кишені), те називає саме слово, а не умова."""
from ..величини.схема import її_обране
from ..придатність import ТЕПЛО_СМУГИ
from ..стать import ЖІНКА, ЧОЛОВІК
from . import ОПИС, РЕМОНТ, РОЗМОВА, СКЛАДАННЯ, Слово
from .нагода import _весілля, _сам_обрав, _співбесіда
from .умови import (будь, є, є_пункт, жалоба, запис, місце_дня, нагода, намір, не, носії, певно, погода, сказала, усі)

_ПРИКРАСИ = ("прикраси", "сережки", "кольє", "браслет", "каблучка", "брошка")
_З_МЕТАЛОМ = (*_ПРИКРАСИ, "пояс", "сумка")
_ПІД_КОЛЬЄ = ("верх", "сукня", "комплект")
_З_КАМЕНЕМ = (*_ПРИКРАСИ, "волосся")
_ПОРАДА = (ОПИС,)
_ХУСТКИ = ("square scarf", "bandana")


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


def _її_метал(ситуація):
    """(метали, чи назвала сама): за її словом у профілі, а без нього — за підтоном портрета. Порожньо — не знаємо чи
    метал на день вона просила: його веде добір."""
    from внутрішня_мова import МЕТАЛ

    from ..знання import метал_її_прикрас
    from ..палітра_дня import портрет_для_стилістки
    from ..поняття import НЕВІДОМО

    сказано = ситуація.сказала["прикраси"].значення != НЕВІДОМО or метал_її_прикрас(ситуація)
    самозвіт = (getattr(ситуація, "план_палітри", None) or {}).get("самозвіт") or {}
    return () if сказано else tuple(портрет_для_стилістки(ситуація).get("metal") or ()), самозвіт.get("метал") in МЕТАЛ


_ДІЛОВА = будь(нагода("work", "job_interview"), сказала("письмовий_код", "business_casual", "business_formal"))


def _аксесуар(д):
    шарф = "" if погода(*ТЕПЛО_СМУГИ)(д, ()) else " Scarf last."
    робота = " Work: few, a watch counts." if _ДІЛОВА(д, ()) else ""
    return ("Accessories fill one gap: colour by her face, waist, focus, one-sided accent. A heavy bag balances a full "
            f"hem; belts need a fitted or tucked line, not a short torso with no waist.{шарф}{робота}")


def _його_аксесуар(д, речі):
    """K-ACC-01 чоловікові: K-MEN-14 (пояс), K-MEN-64 з K-MEN-63 (холод) і K-MEN-17 (біля обличчя) — кожне лише тоді, коли така
    річ є. Міру прикрас каже K-MEN-19, сережки — лише його слово (K-MEN-72)."""
    є_місце = {р.слот for р in речі}.__contains__
    холод = погода(*ТЕПЛО_СМУГИ)(д, ())
    джинси = any(р.слот == "низ" and певно(р, "kind", "jeans") for р in речі)
    return " ".join(частина for частина, чи in (
        (f"Belt in his shoes' colour family{', any with jeans' if джинси else ''}.", є_місце("пояс")),
        ("Thin dark hat with a wool coat, thick with a puffer.", холод and є_місце("головний_убір")),
        ("Gloves brown, black with black shoes.", холод and є_місце("рукавички")),
        ("A scarf may be the one colour when the rest is quiet.", холод and є_місце("шарф") and not жалоба(д, ())),
        ("Near his face a collar, tie or scarf.", є_місце("шарф") and not холод)) if чи)


def _її_акцент(д, _речі):
    """K-ACC-13: акцентний колір дня вона обрала в палітрі сама; обраний стилісткою — не її прохання."""
    return "accent" in її_обране(д.ситуація)


def _метали(д):
    метали, назвала = _її_метал(д.ситуація)
    її = f"{' or '.join(метали)} {'by her own word' if назвала else 'for her undertone'}, as advice; " if метали else ""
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


# Те саме чоловікові: топ, пояс і бант із хустки — лише на його прохання.
_ЙОГО_ОДНОБІЧНІ = (
    (_зав_язується, "small scarf under the collar, on the bag or as a bandana"),
    (_довгий_шарф, "long scarf over one shoulder"),
    (lambda річ: річ.слот == "брошка", "brooch on the lapel"),
)


def _його_однобічне(_д, речі):
    місця = "; ".join(як for умова, як in _ЙОГО_ОДНОБІЧНІ if any(умова(р) for р in речі))
    return f"One-sided enlivens: {місця}."


_костюм = є("комплект", "kind", "trouser suit")
_З_КОСТЮМОМ = будь(_костюм, є("верхній_шар", "kind", "blazer"))


def _темний_костюм(д, речі):
    """K-MEN-17: темний костюм із костюмної тканини. Світлий, лляний чи бавовняний живе без краватки."""
    return any(є_пункт(н.матеріали, "wool suiting", "smooth suiting", where=("outside",))
               and any(к["amount"].є("main") is True and к["lightness"].є("dark", "very dark") is True for к in н.кольори)
               for р in речі if р.слот == "комплект" for н in носії(р))


_краватка = є(None, "kind", "necktie")


def _довга_краватка(_д, речі):
    """K-MEN-17: ширина, кінчик і вузол — не про метелика; спільне слово виду в них одне."""
    return any(н["kind"].є("necktie") is True and н["kind"].є("bow tie") is not True for р in речі for н in носії(р))


# K-MEN-17: де краватка належить дню — за кодом, а без коду за нагодою.
_день_краватки = будь(
    жалоба, сказала("письмовий_код", "business_formal", "black_tie_optional", "cocktail", "semi_formal"),
    усі(не(сказала("письмовий_код")), будь(_співбесіда, _весілля, місце_дня("office_corporate"))))
# Смокінг і фрак — не темний костюм із краваткою: їх каже K-KOH-05.
_метелик = сказала("письмовий_код", "black_tie", "creative_black_tie", "white_tie")


def _без_краватки(д):
    """K-MEN-17; на весіллі чорна краватка — прощальна (K-MEN-13)."""
    if _день_краватки(д, ()):
        яка = "a plain one, not black" if _весілля(д, ()) and not жалоба(д, ()) else "a plain dark one"
        return f"This day asks for a tie with the dark suit: {яка}."
    return ("A dark suit without a tie looks unfinished: a polo or fine sweater instead of the shirt, or a white linen "
            "pocket square.")


def _крислатий(д, речі):
    """K-HAT-01, K-MEN-63: серед речей є крислатий капелюх, якого він не назвав і не має."""
    return any(р.слот == "головний_убір" and певно(р, "kind", "brimmed hat") and not _сам_обрав(р, д) for р in речі)


# K-EYE-02: одне речення і картці з окулярами, і розмові.
_ОПРАВА = "Frame shape is her taste, echoing or contrasting her features, never advice by face shape."

СЛОВА = (
    # K-ACC-01 з K-ACC-08 і передумовою пояса (K-ACC-02 каже про неї повніше, коли пояс уже в образі): «навіщо цей
    # аксесуар». Масштаб проти решти деталей — K-COMP-02, `нагода`.
    Слово("K-ACC-01",
          _аксесуар, є((*_ПРИКРАСИ, "пояс", "шарф")), (СКЛАДАННЯ,), кому=ЖІНКА),
    Слово("K-ACC-01",
          _його_аксесуар, lambda д, речі: bool(_його_аксесуар(д, речі)), (СКЛАДАННЯ,), з_речей=True, кому=ЧОЛОВІК),
    Слово("K-CRA-07",
          _метали, _два_тони, (СКЛАДАННЯ,)),
    Слово("K-JEW-01",
          "Necklace clearly above or below the neckline edge.",
          усі(є("кольє"), є(_ПІД_КОЛЬЄ)), (РЕМОНТ,)),
    Слово("K-ACC-12",
          _однобічне, lambda _д, речі: any(умова(р) for умова, _ in _ОДНОБІЧНІ for р in речі), (РЕМОНТ,),
          з_речей=True, кому=ЖІНКА),
    Слово("K-ACC-12",
          _його_однобічне, lambda _д, речі: any(умова(р) for умова, _ in _ЙОГО_ОДНОБІЧНІ for р in речі), (РЕМОНТ,),
          з_речей=True, кому=ЧОЛОВІК),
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
          _серед(("шарф",), "kind", *_ХУСТКИ), (РЕМОНТ,), кому=ЖІНКА),
    Слово("K-CRA-12",
          "A small scarf: at his neck under the collar or on the bag, a bandana also on the head. Other ways only if he "
          "asks.",
          _серед(("шарф",), "kind", *_ХУСТКИ), (РЕМОНТ,), кому=ЧОЛОВІК),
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
          _серед(("головний_убір",), "accessory.brim", "wide"), (РЕМОНТ,), кому=ЖІНКА),
    Слово("K-HAT-02",
          "Thin dark hat with a wool coat, thick with a puffer; no cap with a suit; off indoors and in church.",
          є("головний_убір"), (РЕМОНТ,), кому=ЧОЛОВІК),
    Слово("K-MEN-62",
          "With a suit or classic coat a briefcase or leather bag in hand, not a backpack or belt bag; only for a heavy load "
          "or a bike a plain dark backpack.",
          усі(є("сумка", "kind", "backpack", "belt bag"), будь(_З_КОСТЮМОМ, є("верхній_шар", "kind", "coat"))),
          (РЕМОНТ,), кому=ЧОЛОВІК),
    Слово("K-MEN-17",
          "Tie: as wide as the lapel, plain or with a small pattern, tip at the belt, small knot, collar buttoned.",
          _довга_краватка, (РЕМОНТ, ОПИС), кому=ЧОЛОВІК),
    # Той самий колір — K-ACC-10.
    Слово("K-MEN-18",
          "Pocket square: never the tie's cloth or exact colour; if unsure, white linen.",
          усі(_краватка, є("нагрудна_хустка")), (СКЛАДАННЯ, РЕМОНТ, ОПИС), кому=ЧОЛОВІК),
    Слово("K-MEN-17.absent",
          _без_краватки,
          усі(_темний_костюм, _костюм, не(_краватка), не(_метелик)), (РЕМОНТ,), кому=ЧОЛОВІК),
    Слово("K-MEN-63",
          "A brimmed hat only if he named one.",
          _крислатий, (СКЛАДАННЯ, РЕМОНТ), кому=ЧОЛОВІК),
    Слово("K-MEN-19",
          "Business: spare jewellery; a watch counts as a piece, a wedding ring does not.",
          усі(_ДІЛОВА, будь(є(_ПРИКРАСИ), _на_місці("watch"))), (РЕМОНТ,), кому=ЖІНКА),
    Слово("K-MEN-19",
          "With a suit or at work: a watch and one more piece at most; wedding ring, cross and keepsake do not count.",
          усі(будь(_ДІЛОВА, _З_КОСТЮМОМ), будь(є(_ПРИКРАСИ), _на_місці("watch"))), (РЕМОНТ,), кому=ЧОЛОВІК),
    # K-EYE-01 з K-EYE-04 — що їй звірити на собі: це порада картки, а не вибір речі.
    Слово("K-EYE-01",
          "Glasses: tell her to check frame width, bridge and temple length when trying on, sunglasses also for coverage; leave "
          "lenses to an optician. " + _ОПРАВА,
          _на_місці("glasses"), _ПОРАДА),
    # «Яка оправа мені личить» — питання розмови; своєї теми оправа там не має, тож іде з посадкою і барвами обличчя.
    Слово("K-EYE-02",
          "Glasses: " + _ОПРАВА, запити=(РОЗМОВА,)),
    Слово("K-WCH-01",
          "A watch fits by the length between its lugs, not the diameter: she checks they stay within her wrist and the case "
          "slides under her cuff.",
          _на_місці("watch"), _ПОРАДА),
    Слово("K-WCH-02",
          "A watch on a steel bracelet suits satin and crepe, on a leather strap linen and cotton; slim under a buttoned cuff.",
          _на_місці("watch"), (СКЛАДАННЯ, РЕМОНТ)),
)
