"""Взуття, панчохи, сумки (тема 10): те, що вирішує стилістка, а не код. Кожне слово доречне лише за речей і дня, для яких
корпус його каже; на звичайний день з них доходять два-три речення.

Колготок у каталозі нема, тож стилістка називає їх доповненням — тут вона дістає, якої щільності й кольору (K-HOS-01,
K-HOS-02); у тому ж слові — теплий шар ніг під штанами в мороз (K-WEA-07). K-SHO-01, край і взуття — один вибір, тема 10
розписує за довжиною й вагою тканини низу (II.2, K-SHO-02, K-SHO-10): це й каже слово «т10 §II.2». Довшу лінію взуттям
(K-SHO-04) веде K-SIL-04 (`постать`). Край сумки на ремені код не рахує: ні зріст, ні довжина ременя його не дають (K-ACC-04), тож це вибір сумки.
Виріз туфлі й край халяви проти шкіри судить `величини.ноги`."""
from . import ОПИС, Позначка, РЕМОНТ, СКЛАДАННЯ, Слово
from .умови import будь, є, намір, погода, сказала, усі
from ..мета_дня import мета_дня
from ..правила_речі.основа import кандидати, положення
from ..величини.ноги import ХОЛОДНО_НОГАМ

# Подоли штанів, за яких щиколотку між штанами й взуттям видно, і повна довжина.
_ЗАКОРОТКІ = ("mid_calf", "below_knee")
_ПОВНІ = ("foot", "floor")
_ХОВАЄ_ХАЛЯВУ = {"ankle", *_ПОВНІ}
_СТЕГНА = "hips"
_АКЦЕНТ = ("statement", "editorial", "fashion_forward")


def _довша_лінія(д, _речі):
    return мета_дня(д.ситуація).вище


def _око_від_стегон(д, _речі):
    return _СТЕГНА in мета_дня(д.ситуація).зони


def _сумку_названо(д, _речі):
    """Вона назвала сумку (бажання чи річ) чи сама сказала, що хоче помітний образ."""
    from ..запис import місце

    if any(місце(п.get("her_wish") or {}) == "сумка" or {"bag_size", "carry"} & set(п.get("her_wish") or {})
           for п in д.бажання):
        return True
    return намір(*_АКЦЕНТ)(д, _речі)


def _враження_чи_дрес_код(д, речі):
    """Форма носка — ознака враження, а не ошатність: говорити про неї є сенс, коли вона сама просить помітний образ чи
    назвала письмову вимогу до одягу. Довшу лінію з гострим носком каже K-SIL-04."""
    return намір(*_АКЦЕНТ)(д, речі) or сказала("письмовий_код")(д, речі)


def _гострий_носок(_д, речі):
    return any(р.слот == "взуття" and кандидати(р, "toe_shape") == ("pointed",) for р in речі)


def _спідниця_в_холод(д, речі):
    return погода(*ХОЛОДНО_НОГАМ)(д, речі) and будь(є("сукня"), є("низ", "kind", "skirt"))(д, речі)


def _ноги_в_холод(д, речі):
    """K-HOS-01 і K-WEA-07: спідниця чи сукня в прохолоду або штани (і комплект) у мороз."""
    return _спідниця_в_холод(д, речі) or усі(погода("frost", "deep_frost"), є(("низ", "комплект")))(д, речі)


def _щиколотку_видно(д, речі):
    return any(р.слот == "низ" and кандидати(р, "kind") == ("trousers",)
               and set(кандидати(р, "length")) & set(_ЗАКОРОТКІ) for р in речі)


def _ботильйони_під_спідницею(д, речі):
    """Халява, що кінчається на щиколотці, ділить ногу, видиму під подолом: її край зводять колготки."""
    return (_спідниця_в_холод(д, речі) and any(р.слот == "взуття" and кандидати(р, "shoe_height") == ("ankle",) for р in речі)
            and any(р.слот in ("сукня", "низ") and (рівні := set(положення(р, "length"))) and not рівні & _ХОВАЄ_ХАЛЯВУ
                    for р in речі))


СЛОВА = (
    Слово("K-SHO-12",
          "Toe shape is a quiet cue, not formality: a pointed toe carries the line on, a round or square one ends it and reads "
          "softer or sturdier.",
          усі(_враження_чи_дрес_код, є("взуття", "toe_shape", "pointed", "square", "round", "almond", "open")), (СКЛАДАННЯ,)),
    # Форму носка картка бачить фактом `toe`; тут — що вона робить для лінії, про яку жінка просила.
    Слово("K-SHO-12-CARD",
          "She asked for a longer line and the pointed toe carries it on: give that as the reason for the shoes, not as a sign of "
          "dressiness.",
          усі(_довша_лінія, _гострий_носок), (ОПИС,)),
    Слово("K-HOS-01",
          "Legs, in additions: under a skirt or dress name tights, sheer for light cloth, dense for wool, knit or leather, in "
          "the shoe's tone to lengthen or the clothes' to calm; in frost, warm tights under trousers not recorded as warm.",
          _ноги_в_холод, (СКЛАДАННЯ,)),
    Слово("K-HOS-02",
          "Under cropped trousers the socks show: let them continue the trousers or the shoes in tone.",
          _щиколотку_видно, (СКЛАДАННЯ,)),
    Слово("K-HOS-02-FIX",
          "An ankle boot cuts the leg under a skirt: before changing the pair, add opaque tights in the boot's own colour.",
          _ботильйони_під_спідницею, (РЕМОНТ,)),
    Слово("т10 §II.2",
          "Hem and shoes are one choice: a clean gap or a clean meeting, no accidental strip. Well above the knee, flats or an "
          "ankle boot. Heavy cloth takes a shoe with weight, light cloth a light one.",
          усі(є("взуття"), є(("низ", "сукня", "комплект"))), (СКЛАДАННЯ,)),
    Слово("K-ACC-04",
          "A long-strap bag draws a line where its bottom lands: she wants the eye away from her hips, so prefer a short drop "
          "or a hand-held bag to one ending at the hips.",
          усі(_око_від_стегон, є("сумка", "carry", "crossbody", "on_shoulder")), (СКЛАДАННЯ,)),
    Слово("K-ACC-05",
          "Bag scale is a choice against the outfit and her intent: a large bag draws the eye, a mini one recedes.",
          усі(_сумку_названо, є("сумка")), (СКЛАДАННЯ,)),
)


def _розмір(код):
    def коли(д, річ):
        return річ.слот == "сумка" and кандидати(річ, "bag_size") == (код,) and _сумку_названо(д, ())
    return коли


ПОЗНАЧКИ = tuple(Позначка("K-ACC-05", f"{код} bag", _розмір(код)) for код in ("mini", "small", "medium", "large"))
