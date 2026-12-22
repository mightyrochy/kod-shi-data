"""Її стиль і нагода: слова тем 3–6, 12 і 13 корпусу, які кодом не рахуються (#6730).

Спільне для кожного образу — три речення: один задум із ведучим стилем (K-COMP-02; у ньому ж K-CRA-02, K-REG-01, K-KOH-04 і
т3 §8), один жест носіння (K-CRA-03) і різні образи з вибором саме для неї (K-VAR-01; у ньому ж K-SYS-09). Мінімум
інтересу (K-INT-04) — коли вона не просить тихого, а образ може лишитися без жодного джерела.
Решта приходить лише того дня, про який говорить: рідкісна подія, дрес-код, танці, стиль чи намір, які вона назвала сама.
Події, перевірок чи ключів заради рідкісного дня код не заводить: звичай знає стилістка, а слово нагадує межу.

Чого тут нема: слів про три слова її профілю (т6 §1.3, §4.7) і про «не хочу виглядати як…» (т6 §1.5a) — такого поля нема;
K-REG-03 — довіра до стилю стоїть у рядку речі; K-REG-04 (мода без джерела) — у «Чесній мові картки» (`картка.py`); т6 §3.5 про
контрастні риси — міри контрасту корпус не дає, а яскравий макіяж веде `барви.py`."""
from ..барви_складу import відтінки
from ..величини.третя_річ import інтерес_речі
from ..відтінки import ВІДТІНКИ
from ..кольори_схеми import гама_коду, нейтраль_коду, світлота_коду
from ..правила_речі.рух import танцює
from ..правила_речі.реєстри import реєстри_запису
from ..правила_речі.основа import кандидати, смуга, щаблі
from ..фактура import рельєф
from . import ВИБІР, ОПИС, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .барви import _помітний_макіяж
from .умови import _значення, будь, є, місце_дня, нагода, назвала_стиль, не, сказала, тихо, усі

_НА_СКЛАДЕНОМУ = (РЕМОНТ, ВИБІР)
_ОДЯГ = ("верх", "низ", "сукня", "комплект", "верхній_шар")
_СМІЛИВІ = ("statement", "editorial", "fashion_forward")
_СВІТСЬКІ = ("celebration", "date", "theatre", "formal_event", "wedding_guest")
_ВЕЧІРНІ_КОДИ = ("black_tie_optional", "black_tie", "creative_black_tie", "white_tie")
_ЗАПРАВЛЯЮТЬ = ("shirt", "blouse", "pullover", "t_shirt", "cardigan", "jacket")


def _реєстри(річ):
    return {стиль for стиль, довіра in реєстри_запису(річ) if довіра != "low"}


def _різні_стилі(_д, речі):
    """Чи є дві речі з певними стилями, які не мають спільного."""
    стилі = {frozenset(с) for р in речі if (с := _реєстри(р))}
    return any(а.isdisjoint(б) for а in стилі for б in стилі)


def _має_інтерес(річ):
    """K-INT-04: оздоба, рисунок, рельєф чи барва, що не нейтраль. Чого запис не каже, за джерело не беремо."""
    return (інтерес_речі(річ) == "так" or any(п != "none" for п in кандидати(річ, "print"))
            or рельєф(річ) == "рельєфне" or any(нейтраль_коду(к).роль == "ні" for к in відтінки(річ)))


def _без_інтересу(_д, речі):
    """Чи може образ із цих речей лишитися без джерела інтересу: на кожному місці одягу є річ без нього. У складеному
    образі річ на місці одна, тож це каже, що джерела в одязі нема зовсім."""
    місця = {}
    for р in речі:
        if р.слот in _ОДЯГ:
            місця[р.слот] = місця.get(р.слот) or not _має_інтерес(р)
    return bool(місця) and all(місця.values())


def _вечір(д, _речі):
    from .. import драбина

    return any(драбина.вечір(е.частина_дня) for е in _значення(д.ситуація.сказала["етапи"]))


def _етапи_різної_ошатності(д, _речі):
    return len({смуга_етапу for _, смуга_етапу in д.нагоди}) > 1


def _кілька_цілей(д, _речі):
    from ..мета_дня import мета_дня

    м = мета_дня(д.ситуація)
    return bool(м.мета) + bool(м.зони) + len(set(м.важливо)) > 1


def _ошатна_сукня(д, речі):
    """Чи є сукня, чий найбуденніший щабель — уже найвищий щабель нагоди."""
    from ..під_день import смуги_нагоди

    стелі = [щаблі(с)[1] for _, с in смуги_нагоди(д)]
    межі = [м for р in речі if р.слот == "сукня" and (м := смуга(р.поля["ошатність"].значення))]
    return bool(стелі) and any(щаблі(м)[0] >= max(стелі) for м in межі)


def _м_який_контраст(д, _речі):
    """Чи світлота її шкіри й волосся певно та сама; міри «низького контрасту» корпус не дає, тож іншого не стверджуємо."""
    from ..її_барви import колорит

    риси = д.ситуація.риси_портрета
    глибини = [((колорит(риси).get(риса) or {}).get("depth") or {}).get("value") for риса in ("skin", "hair")] \
        if риси else [None]
    return None not in глибини and len(set(глибини)) == 1


def _танець_невідомо(д, речі):
    """Танцює, а запис одягу чи взуття про крок або тримкість мовчить."""
    return танцює(д) and any(
        р.слот in ("сукня", "низ", "комплект") and not кандидати(р, "stride_room")
        or р.слот == "взуття" and not кандидати(р, "hold_security") for р in речі)


def _чорний_костюм(_д, речі):
    def чорна(р):
        колір = р.поля["колір"].значення if "колір" in р.поля else None
        return isinstance(колір, dict) and колір.get("color") == "black"

    return any(р.слот == "комплект" and "classic" in _реєстри(р) and чорна(р) for р in речі)


# Білі й світлі коди словника (т6 §3.7): слово коду не темне й не насичене, а вся його ділянка не темніша за світло-сірий —
# «світло-коричневий» чи «світло-оливковий» світлим вбранням не є.
_СВІТЛІ = frozenset(код for код, в in ВІДТІНКИ.items() if в["межі"][0] >= ВІДТІНКИ["light_gray"]["межі"][0]
                    and світлота_коду(код) in ("світлі", None) and гама_коду(код) != "насичені")
_де_їдять = будь(
    нагода("wedding_guest", "celebration"),
    місце_дня("house_party", "festive_dinner", "wedding", "restaurant_casual", "restaurant_upscale", "fine_dining", "bar"))


def _світле_вбрання(_д, речі):
    """Велика річ, яку за столом не знімають, — біла чи світла."""
    def світла(р):
        колір = р.поля["колір"].значення if "колір" in р.поля else None
        return isinstance(колір, dict) and колір.get("color") in _СВІТЛІ

    return any(р.слот in ("сукня", "комплект", "верх", "низ") and світла(р) for р in речі)


def _блиск_удень(д, річ):
    """K-KOH-06: певно дзеркальний чи іскристий одяг або іскристі взуття й сумка при денному світлі."""
    if д.ситуація.виведено["світло"].значення != "daylight":
        return False
    блиск = set(кандидати(річ, "shine"))
    фокус = {"sparkly", "mirror"} if річ.слот in _ОДЯГ else {"sparkly"} if річ.слот in ("взуття", "сумка") else set()
    return bool(блиск) and блиск <= фокус


СЛОВА = (
    # Спільне для кожного образу.
    Слово("K-COMP-02",
          "Start each look from the one piece that carries its idea, a garment she named first; let the rest support it, with no "
          "second piece as loud. One style register leads; another may appear as a single quote.",
          _різні_стилі),
    Слово("K-CRA-03",
          "Give one wearing gesture the pieces allow (front tuck, pushed sleeves, open collar) in worn.words; never three.",
          є(("верх", "верхній_шар"), "kind", *_ЗАПРАВЛЯЮТЬ)),
    Слово("K-VAR-01",
          "Looks differ in silhouette, colour idea or mood, not by a bag. Each has one choice from her words, colouring or "
          "goal, not just neutrals plus an accent.",
          не(тихо), (СКЛАДАННЯ,)),
    Слово("K-INT-04",
          "A look needs interest: texture, shape, colour, craft, register, accessory, gesture; fashion-forward two, one "
          "being shape or register.",
          усі(не(тихо), будь(сказала("намір", *_СМІЛИВІ), _без_інтересу)), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-COMP-07",
          "She wants a quiet look. A proven formula (one-colour column in varied texture, neutrals with one calm accent) is only "
          "a start: adapt it to her and her day and check it is not bland.",
          тихо, (СКЛАДАННЯ,)),
    Слово("T6-3.5",
          "Her own colouring is soft, so the clothes may carry the interest: one texture, shape or palette colour worth looking "
          "at.",
          усі(_м_який_контраст, не(_помітний_макіяж), не(тихо), не(сказала("намір", *_СМІЛИВІ)), не(нагода("mourning"))),
          (СКЛАДАННЯ,)),
    # Нагода.
    Слово("K-KOH-08",
          "She is a guest: no white, ivory or near-white as the main colour at a wedding, and not the loudest look in the room, "
          "unless the hosts ask otherwise. Their wording comes first.",
          будь(нагода("wedding_guest"), усі(сказала("роль", "guest"),
                                             будь(нагода("celebration", "formal_event"), місце_дня("wedding")))),
          (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС)),
    Слово("K-OCC-01",
          "Funeral or mourning: dark, quiet, covered clothes, no large bright or pale areas, no shine near the face. Follow the "
          "family's custom; never question how long she mourns.",
          будь(нагода("mourning"), місце_дня("funeral")), (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС)),
    Слово("T5-1",
          "The place has a dress rule: cover what it asks in every look. A removable layer or scarf may do it; say so.",
          будь(нагода("church"), місце_дня("church_service"))),
    Слово("K-KOH-05",
          "Meet the stated dress code by its components: length, shoe type, tailoring and colour restraint, not only its "
          "dressiness. The host's wording overrides the general code.",
          сказала("письмовий_код")),
    Слово("T5-5",
          "The invitation says festive: bring one festive colour from her palette or a touch of shine.",
          сказала("письмовий_код", "festive")),
    Слово("K-GLV-02",
          "Evening gloves: the shorter the sleeve, the longer the glove, so that no accidental strip of arm shows between them.",
          усі(сказала("письмовий_код", *_ВЕЧІРНІ_КОДИ), є("рукавички"))),
    Слово("K-KOH-06",
          "For an evening social event go one step dressier than by day; her role and the host's words set how much.",
          усі(нагода(*_СВІТСЬКІ), _вечір)),
    Слово("K-CRA-05",
          "Wearing shifts formality: tucked and buttoned reads stricter, open with sleeves rolled reads easier. Use it to fit one "
          "outfit to both parts of her day and write it in worn.words.",
          _етапи_різної_ошатності),
    Слово("K-MEN-13",
          "For daytime business, navy or charcoal tailoring reads softer than a full black suit. Only a hint: her palette and "
          "taste come first.",
          усі(нагода("work", "job_interview"), не(_вечір), _чорний_костюм)),
    Слово("R-PC-05",
          "Separate two reasons for a colour: how it sits by her face and what it signals. Dark can read as authority, red draws "
          "attention; use the signal only if it serves what she wants today.",
          нагода("job_interview", "date", "formal_event")),
    Слово("K-PUR-03",
          "She will dance: every look must let her step wide and raise her arms. Where stride_room or hold_security is unknown, "
          "check the photo and say you are not sure.",
          _танець_невідомо),
    Слово("T6-3.3",
          "Her shoes are set by a lot of walking, not by taste: do not pull the rest into sportswear; build dressier pieces she "
          "likes around them, so that the shoes look chosen.",
          усі(сказала("рух", "walk_a_lot"), є("взуття", "kind", "sneakers", "plimsolls"), не(назвала_стиль("athleisure")),
              не(нагода("sport")))),
    Слово("T6-3.4C",
          "The dress sits at the dressy edge of her day: bring it down with simpler jewellery and shoes and calm makeup; for "
          "depth add texture, not another colour or focus.",
          _ошатна_сукня, (*_НА_СКЛАДЕНОМУ, ОПИС)),
    Слово("T6-3.7C",
          "A white or light main garment goes out for the evening or where people eat and drink: one advice sentence may "
          "suggest a stain-remover pen in her bag.",
          усі(будь(_вечір, _де_їдять), _світле_вбрання, є("сумка")), (ОПИС,)),
    # Її гардероб: її забута річ — така ж добра відповідь, як нова (R-USE-08); «спершу своє» нема — рішення #6820.
    Слово("T6-1.4B",
          "Items priced \"hers\" are already in her wardrobe. A look built on one of them is as good an answer as a new one. When "
          "you add shop items to it, prefer those that also go with her other pieces here.",
          lambda _д, речі: any(р.з_гардероба for р in речі), (СКЛАДАННЯ,)),
    # Її намір.
    Слово("K-KOH-03",
          "If you break the register, do it once, for example trainers with tailoring: echo that piece elsewhere, keep the rest "
          "impeccable, put it in deliberate and say why.",
          усі(сказала("намір", *_СМІЛИВІ), не(сказала("письмовий_код")))),
    Слово("K-CRA-08",
          "She asked for a current look: put one clearly current piece on a lasting base. A whole outfit in this season's shapes "
          "dates fast and reads as costume.",
          сказала("намір", "fashion_forward")),
    Слово("K-REG-21",
          "Her colouring has low contrast: build drama through texture, scale and sculptural line, not stark black against white.",
          усі(сказала("намір", *_СМІЛИВІ), _м_який_контраст)),
    Слово("T8-E.3",
          "She named several aims: serve all of them in each look; none outranks another unless she said so. If they clash, say "
          "what you gave up and why.",
          _кілька_цілей, (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС)),
    # Стиль, який вона назвала сама (K-REG-02).
    Слово("K-REG-10",
          "She wants classic: clean tailoring, quiet colour, precise fit; chunky trainers only as the single quote.",
          назвала_стиль("classic")),
    Слово("R-SYN-02",
          "Classic should last: keep large pieces calm in cut and colour, and put anything trendy into one small piece.",
          назвала_стиль("classic"), (СКЛАДАННЯ,)),
    Слово("K-REG-11",
          "She wants minimalism: few pieces and clean lines, but always one clear difference in texture or lightness; no loud "
          "print or trim.",
          назвала_стиль("minimalism")),
    Слово("K-REG-12",
          "She wants preppy: one or two preppy pieces mixed with plain ones, never the full school-uniform set.",
          назвала_стиль("preppy")),
    Слово("K-REG-13",
          "She wants streetwear: let the shoes be the focus and balance one oversized volume with a closer one.",
          назвала_стиль("streetwear")),
    Слово("K-REG-14",
          "She wants workwear: matte sturdy cloth, patch pockets, solid round-toe shoes; no shine, silk or pointed toes.",
          назвала_стиль("workwear")),
    Слово("K-REG-15",
          "She wants athleisure: keep it sleek and non-gym; on a dressy occasion use only one sporty piece, without heels.",
          назвала_стиль("athleisure")),
    Слово("K-REG-16",
          "She wants romantic: soft drape and one flower or ruffle accent, sized to the other visible details; the rest quiet.",
          назвала_стиль("romantic")),
    Слово("K-REG-17",
          "She wants boho: layered natural textures and several jewellery pieces are the point; do not strip them to one accent.",
          назвала_стиль("boho")),
    Слово("K-REG-18",
          "She wants rock: one or two rock pieces, a biker jacket or heavy boots, inside another register, not the full costume.",
          назвала_стиль("rock_grunge")),
    Слово("K-REG-19",
          "She wants quiet luxury: let fine material and precise fit speak; no visible logo or synthetic shine.",
          назвала_стиль("quiet_luxury")),
    Слово("K-REG-22",
          "Make one embroidered Ukrainian piece the only focus: plain modern base, a blazer if she likes, minimal other "
          "jewellery, no folk-costume set.",
          lambda _д, речі: any("ukrainian_ethno" in _реєстри(р) for р in речі)),
)

ПОЗНАЧКИ = (
    Позначка("K-KOH-06", "evening shine by day", _блиск_удень),
)
