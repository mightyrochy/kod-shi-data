"""Взуття, панчохи, сумки (тема 10): те, що вирішує стилістка, а не код. Кожне слово доречне лише за речей і дня, для яких
корпус його каже; на звичайний день з них доходять два-три речення.

Колготок у каталозі нема, тож стилістка називає їх доповненням — тут вона дістає, якої щільності й кольору (K-HOS-01,
K-HOS-02) — під спідницею, сукнею й шортами однаково, самими чи в комплекті; у тому ж слові — теплий шар ніг у мороз
(K-WEA-07). K-SHO-01, край і взуття — один вибір, тема 10 розписує за довжиною й вагою тканини низу (II.2, K-SHO-02,
K-SHO-10): це й каже слово «т10 §II.2». Довшу лінію взуттям (K-SHO-04) веде K-SIL-04 (`постать`). Край сумки на ремені
код не рахує: ні зріст, ні довжина ременя його не дають (K-ACC-04), тож це вибір сумки.
K-SHO-16 — порада наперед, а не «не»: корпус велить назвати ціну підбора, а вибір лишити їй. Крок і тримкість того ж дня
каже K-P0-01 (`постать`).
Виріз туфлі й край халяви проти шкіри судить `величини.ноги`; тут — умова, коли колготок чи шкіри ніхто не назвав."""
from . import ОПИС, Позначка, РЕМОНТ, СКЛАДАННЯ, Слово
from .. import питання_речі as таблиця
from ..величини import ноги
from ..величини.ноги import ХОЛОДНО_НОГАМ
from ..мета_дня import мета_дня
from ..правила_речі.основа import просить
from ..під_день import ПЛАСКА_ДО_СМ
from .умови import є, запис, намір, не, носії, певно, погода, сказала, усі

_ВІДКРИТИЙ_НИЗ = ("skirt", "skort", "shorts", "bike shorts")
_ШТАНИ = ("jeans", "trousers", "joggers", "culottes")
_СТЕГНА = "hips"
_ЛИТКА = "widest calf"
_АКЦЕНТ = ("statement", "editorial", "fashion_forward")


def _довша_лінія(д, _речі):
    return мета_дня(д.ситуація).вище


def _важить_край_сумки(д, _речі):
    мета = мета_дня(д.ситуація)
    return _СТЕГНА in мета.зони or мета.вище


def _край_сумки(д):
    мета = мета_дня(д.ситуація)
    чого = " and ".join((*(("the eye away from her hips",) if _СТЕГНА in мета.зони else ()),
                         *(("a longer line",) if мета.вище else ())))
    return (f"A long-strap bag draws a line where its bottom lands: she wants {чого}, so prefer a short drop or a hand-held "
            "bag to one ending at the hips.")


def _край_взуття(який):
    """Високий виріз чи халява на видимій нозі, коли вона просить довшої лінії (`ноги.Лінія.край`)."""
    return lambda д, речі: ноги.виміряти(речі, д, вдягнено=д.вдягнено).лінія.край == який


def _сумку_названо(д, _речі):
    """Вона назвала сумку (бажання чи річ) чи сама сказала, що хоче помітний образ."""
    return any(_про_сумку(п.get("her_wish") or {}) for п in д.бажання) or намір(*_АКЦЕНТ)(д, _речі)


def _про_сумку(бажання):
    """Бажання — {ключ відповіді таблиці: слова}."""
    return ("bag" in бажання.get("place", ()) or bool(set(таблиця.ВИДИ["bag"]).intersection(бажання.get("kind", ())))
            or any(таблиця.ВІДПОВІДІ.get(ключ, {}).get("питання") == "bag" for ключ in бажання))


def _враження_чи_дрес_код(д, речі):
    """Форма носка — ознака враження, а не ошатність: говорити про неї є сенс, коли вона сама просить помітний образ чи
    назвала письмову вимогу до одягу. Довшу лінію з гострим носком каже K-SIL-04."""
    return намір(*_АКЦЕНТ)(д, речі) or сказала("письмовий_код")(д, речі)


def _гострий_носок(_д, речі):
    return any(р.слот == "взуття" and певно(р, "shoe.toe shape", "pointed") for р in речі)


def _носок_видно(_д, речі):
    return any(р.слот == "взуття" and (запис(р)["shoe.toe shape"].знаємо or певно(р, "shoe.toes", "open"))
               for р in речі)


def _відкриває_ноги(річ):
    """Сукня (з нею й комбінезон), спідниця чи шорти — самі чи в комплекті: ноги під ними вкривають колготки."""
    return річ.слот == "сукня" or річ.слот in ("низ", "комплект") and any(
        "dress" in ч.місця or ч["kind"].є(*_ВІДКРИТИЙ_НИЗ) is True for ч in носії(річ))


def _відкриті_ноги_в_холод(д, речі):
    return погода(*ХОЛОДНО_НОГАМ)(д, речі) and any(_відкриває_ноги(р) for р in речі)


def _ноги_в_холод(д, речі):
    """K-HOS-01 і K-WEA-07: спідниця, сукня чи шорти в прохолоду або штани (і комплект) у мороз."""
    return _відкриті_ноги_в_холод(д, речі) or усі(погода("frost", "deep_frost"), є(("низ", "комплект")))(д, речі)


def _щиколотку_видно(д, речі):
    """Штани, що кінчаються між коліном і щиколоткою: між ними й взуттям видно ногу."""
    return any(р.слот == "низ" and певно(р, "kind", *_ШТАНИ) and запис(р)["hem"].від("below knee") is True
               and запис(р)["hem"].до("below calf") is True for р in речі)


def _ботильйони_під_спідницею(д, речі):
    """Ботильйон — халява до щиколотки чи трохи вище, але нижче литки — ділить ногу, видиму між ним і подолом: край
    зводять колготки."""
    if not _відкриті_ноги_в_холод(д, речі):
        return False
    пари = [р for р in речі if р.слот == "взуття" and певно(р, "shoe.top ends at", "ankle", "below calf")]
    подоли = [запис(р)["hem"] for р in речі if _відкриває_ноги(р)]
    return any(край.до("below calf" if певно(р, "shoe.top ends at", "ankle") else "widest calf") is True
               for р in пари for край in подоли)


СЛОВА = (
    Слово("K-SHO-12",
          "Toe shape is a quiet cue, not formality: a pointed toe carries the line on, a round or square one ends it and reads "
          "softer or sturdier.",
          усі(_враження_чи_дрес_код, _носок_видно), (СКЛАДАННЯ,)),
    # Форму носка картка бачить фактом `toe`; тут — що вона робить для лінії, про яку жінка просила.
    Слово("K-SHO-12-CARD",
          "She asked for a longer line and the pointed toe carries it on: give that as the reason for the shoes, not as a sign of "
          "dressiness.",
          усі(_довша_лінія, _гострий_носок), (ОПИС,)),
    Слово("K-HOS-01",
          "Additions: tights under a skirt, dress or shorts, sheer for light cloth, dense for wool, knit, leather, in "
          "the shoe's tone to lengthen, the clothes' to calm; in frost dense, warm, also under trousers not warm by row.",
          _ноги_в_холод, (СКЛАДАННЯ,)),
    Слово("K-HOS-02",
          "Cropped trousers show the socks: in the tone of the trousers or shoes.",
          _щиколотку_видно, (СКЛАДАННЯ,)),
    Слово("K-HOS-02-FIX",
          "An ankle boot cuts a bare leg, but tights join the two: do not change the pair for that.",
          усі(_ботильйони_під_спідницею, не(_край_взуття(ноги.УМОВНИЙ))), (РЕМОНТ,)),
    # K-SHO-07 і K-SHO-08 на складеному: що поруч із краєм, склад не каже — умова; у тон — опора картці. Певний край
    # каже заява `величини.ноги`.
    Слово("K-SHO-08",
          "This closed shoe or boot edge cuts the longer leg line she wants unless the tights or skin beside it are close in "
          "tone: a condition to mention, not a reason to change the pair.",
          _край_взуття(ноги.УМОВНИЙ), (РЕМОНТ, ОПИС)),
    Слово("K-SHO-08-TONE",
          "The shoe edge is close in tone to the leg beside it, so the longer line she wants runs on: a reason for the shoes.",
          _край_взуття(ноги.У_ТОН), (ОПИС,)),
    Слово("т10 §II.2",
          "Hem and shoes, one choice: a clean gap or meeting, no strip; well above the knee, flats or ankle boots; weighty "
          "shoes for heavy cloth, light for light.",
          усі(є("взуття"), є(("низ", "сукня", "комплект"))), (СКЛАДАННЯ,)),
    Слово("K-ACC-04",
          _край_сумки, усі(_важить_край_сумки, є("сумка", "bag.carried", "crossbody", "on shoulder")), (СКЛАДАННЯ,)),
    Слово("K-ACC-05",
          "Bag scale is a choice against the outfit and her intent: a large bag draws the eye, a mini one recedes.",
          усі(_сумку_названо, є("сумка")), (СКЛАДАННЯ,)),
)


def _розмір(слово):
    return lambda д, річ: річ.слот == "сумка" and певно(річ, "bag.size", слово) and _сумку_названо(д, ())


# «До 3 см» може бути й пласким, тож підбором певно не є; «рівна платформа» підбора не має.
_ПІДБОРИ = ("wedge", "block", "tapered", "stiletto")
_ВИЩЕ_ПЛАСКОГО = ("3–5", "5–8", "over 8")


def _на_підборі(річ):
    """Чи пара певно на підборі: см крамниці старші за сходинку запису."""
    крамниця = запис(річ).крамниця
    if крамниця.підбор_см is not None:
        висока = крамниця.підбор_см > ПЛАСКА_ДО_СМ
    else:
        висока = певно(річ, "shoe.heel height", *_ВИЩЕ_ПЛАСКОГО)
    return висока and певно(річ, "shoe.heel", *_ПІДБОРИ)


def _підбор_на_ногах(д, річ):
    """K-SHO-16: вона сказала, що багато ходитиме чи стоятиме. Попросила підбор сама — ціну знає."""
    return (річ.слот == "взуття" and сказала("рух", "walk_a_lot", "stand")(д, ()) and _на_підборі(річ)
            and not any(просить(річ, д, "shoe.heel", слово) for слово in _ПІДБОРИ))


def _халява_на_литці(д, річ):
    """K-SHO-05: найширше місце литки — серед названих сходинок. Видимий певний край судить `величини.край_халяви`."""
    край = запис(річ)["shoe.top ends at"]
    return (річ.слот == "взуття" and край.знаємо and _ЛИТКА in край.слова
            and not просить(річ, д, "shoe.top ends at", _ЛИТКА))


ПОЗНАЧКИ = (
    Позначка("K-SHO-05", "shaft ends by widest calf", _халява_на_литці),
    Позначка("K-SHO-16", "heel on a day long on her feet", _підбор_на_ногах),
    *(Позначка("K-ACC-05", f"{розмір} bag", _розмір(слово)) for слово, розмір in (
        ("tiny", "mini"), ("small", "small"), ("medium", "medium"), ("large", "large"))),
)
