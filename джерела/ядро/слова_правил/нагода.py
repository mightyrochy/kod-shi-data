"""Її стиль і нагода: слова тем 3–6, 12 і 13 корпусу, які кодом не рахуються (#6730).

Спільне для кожного образу — два речення: один фокус (K-COMP-02; у ньому ж K-CRA-02 і т3 §8) і різні образи з вибором саме
для неї, де формула — лише початок (K-VAR-01; у ньому ж K-SYS-09 і K-COMP-07). Ведучий стиль (K-REG-01; у ньому ж
K-KOH-04) — лише там, де стилі речей чужі. Жест носіння — одне слово: він зсуває ошатність (K-CRA-05) і щонайбільше один
(K-CRA-03). Вечір щабля в словах не додає: норму вечора вже дає `драбина.смуга_норми` (K-KOH-06). K-MEN-13 — чоловіче правило,
жінці його не кажемо. Мінімум інтересу (K-INT-04) — коли вона не просить тихого, а образ може лишитися без жодного джерела.
Решта приходить лише того дня, про який говорить: рідкісна подія, дрес-код, танці, стиль чи намір, які вона назвала сама.
Події, перевірок чи ключів заради рідкісного дня код не заводить: звичай знає стилістка, а слово нагадує межу.

Чого тут нема: слів про три слова її профілю (т6 §1.3, §4.7) і про «не хочу виглядати як…» (т6 §1.5a) — такого поля нема;
K-REG-03 — довіра до стилю стоїть у рядку речі; K-REG-04 (мода без джерела) — у «Чесній мові картки» (`картка.py`); т6 §3.5 про
контрастні риси — міри контрасту корпус не дає, а яскравий макіяж веде `барви.py`; лінії тіла (т3 §12) не знаємо."""
from ..барви_складу import відтінки
from ..величини.третя_річ import інтерес_речі
from ..відтінки import ВІДТІНКИ
from ..драбина import смуга_щабля
from ..кольори_схеми import гама_коду, нейтраль_коду, світлота_коду
from ..правила_речі.рух import танцює
from ..правила_речі.основа import кандидати, розгорнути, смуга, щаблі
from ..правила_речі.реєстри import названі_стилі, реєстри_запису
from ..річ import носії
from ..фактура import рельєф
from . import ВИБІР, ОПИС, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .барви import _помітний_макіяж
from .умови import _значення, будь, є, місце_дня, нагода, назвала_стиль, намір, не, сказала, тихо, усі

_НА_СКЛАДЕНОМУ = (РЕМОНТ, ВИБІР)
_ОДЯГ = ("верх", "низ", "сукня", "комплект", "верхній_шар")
_СМІЛИВІ = ("statement", "editorial", "fashion_forward")
_ВЕЧІРНІ_КОДИ = ("black_tie_optional", "black_tie", "creative_black_tie", "white_tie")
# Коди, для яких K-KOH-05 називає вбрання; решту (black tie optional, festive, semi-formal…) каже лише слово господаря.
_КОДИ_ЗІ_СКЛАДНИКАМИ = ("white_tie", "black_tie", "cocktail", "business_formal", "smart_casual", "business_casual")
_ЗАПРАВЛЯЮТЬ = ("shirt", "blouse", "pullover", "t_shirt", "cardigan", "jacket")
# Стилі-сусіди: їх корпус змішує вільно (тема 13, ч. III, «когерентні» пари).
_СУСІДИ = frozenset(map(frozenset, (
    ("classic", "minimalism"), ("classic", "quiet_luxury"), ("classic", "preppy"), ("preppy", "workwear"),
    ("workwear", "boho"), ("streetwear", "athleisure"), ("streetwear", "gorpcore"), ("minimalism", "quiet_luxury"),
    ("ukrainian_ethno", "boho"), ("ukrainian_ethno", "classic"))))
_жалоба = будь(нагода("mourning"), місце_дня("funeral"))
_храм = будь(нагода("church"), місце_дня("church_service"))


def _хоче_стиль(*стилі):
    """Вона назвала стиль, і день його приймає: за жалоби барви й настрій дає K-OCC-01."""
    return усі(назвала_стиль(*стилі), не(_жалоба))


# Де норма не лишає місця свідомому зламу: код названо, жалоба чи храм.
_СУВОРО = будь(сказала("письмовий_код"), _жалоба, _храм)
# Свято, де вона не господиня; на своєму святі й на своєму весіллі заборон гості нема.
_ГОСТЯ = ("guest", "close_family", "acquaintance")
_весілля = будь(нагода("wedding_guest"), місце_дня("wedding"))
_у_гостях = будь(
    нагода("wedding_guest"),
    усі(сказала("роль", *_ГОСТЯ), будь(нагода("celebration", "formal_event"), місце_дня("wedding"))),
    усі(нагода("celebration"), не(сказала("роль"))))


def _реєстри(річ):
    return {стиль for стиль, довіра in реєстри_запису(річ) if довіра != "low"}


def _чужі(а, б):
    """Два набори стилів не мають ні спільного, ні сусідів."""
    return bool(а and б) and not any(х == у or frozenset((х, у)) in _СУСІДИ for х in а for у in б)


def _чужі_стилі(_д, речі):
    """Чи є дві речі, чиї певні стилі одне одному чужі."""
    стилі = {frozenset(с) for р in речі if (с := _реєстри(р))}
    return any(_чужі(а, б) for а in стилі for б in стилі)


def _стиль_не_названо(д, речі):
    """K-REG-01: стилі чужі, а котрий веде — не сказано. Названий нею веде сам, і чуже йому каже слово його картки."""
    return not названі_стилі(д) and _чужі_стилі(д, речі)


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


def _взуття_іншого_стилю(д, речі):
    """Стиль взуття певно чужий кожній речі одягу зі стилем. Назвала стиль вона — лише взуття того самого стилю: інше її
    стиль може й забороняти («Never heels» спорт-шику), і захищати його нема чого."""
    названі = названі_стилі(д)
    взуття = [с for р in речі if р.слот == "взуття" and (с := _реєстри(р)) and (not названі or названі & с)]
    одяг = [с for р in речі if р.слот in _ОДЯГ and (с := _реєстри(р))]
    return bool(одяг) and any(all(_чужі(с, о) for о in одяг) for с in взуття)


def _є_вишите_вбрання(_д, речі):
    """Одяг українського етностилю, чий запис певно каже вишивку: сам стиль мають і лосини з друком."""
    return any(р.слот in _ОДЯГ and "ukrainian_ethno" in _реєстри(р)
               and any(розгорнути(деталь, "what") == ("embroidery",)
                       for н in носії(р) for деталь in кандидати(н, "details") if isinstance(деталь, dict)) for р in речі)


def _кросівки_задано(д, речі):
    """Кросівки чи кеди є серед речей, і їх задав її день: багато ходить, вони її власні або вона їх назвала."""
    види = {"sneakers", "plimsolls"}
    є_пара = [р for р in речі if р.слот == "взуття" and види.intersection(кандидати(р, "kind"))]
    названо = any(види.intersection(_значення(п["her_wish"].get("kind"))) for п in getattr(д, "бажання", ()))
    return bool(є_пара) and (названо or "walk_a_lot" in _значення(д.ситуація.сказала["рух"])
                             or any(р.чия is not None for р in є_пара))


def _жест_до_речі(д, речі):
    """K-CRA-03 і K-CRA-05: жест носіння зсуває ошатність, і він щонайбільше один у кожному образі. Не просять його спорт,
    строга нагода, жалоба й храм — коли такий увесь день; невідомий щабель мовчати не велить."""
    from ..під_день import смуги_нагоди

    if _жалоба(д, речі) or _храм(д, речі):
        return False
    етапи = _значення(д.ситуація.сказала["етапи"])
    спорт = all("sport" in (е.подія, е.місце) for е in етапи) if етапи else нагода("sport")(д, речі)
    межі = [щаблі(с) for _, с in смуги_нагоди(д)]
    строго = щаблі(смуга_щабля("formal"))[0]
    return not спорт and not (межі and all(низ >= строго for низ, _ in межі))


def _кілька_цілей(д, _речі):
    """Її цілі дня: увага (мета чи помітний намір — одна вісь), зони, зручність та інші пріоритети."""
    from ..мета_дня import мета_дня
    from ..намір import прочитати

    м, задум = мета_дня(д.ситуація), прочитати(д.ситуація)
    важливо = set(м.важливо) | ({"comfort"} if "comfort_first" in задум.наміри else set())
    return bool(м.мета or задум.помітно) + bool(м.зони) + len(важливо) > 1


def _ошатніша_сукня(д, речі):
    """Чи є сукня, чий найбуденніший щабель уже вищий за найвищий щабель нагоди."""
    from ..під_день import смуги_нагоди

    стелі = [щаблі(с)[1] for _, с in смуги_нагоди(д)]
    межі = [м for р in речі if р.слот == "сукня" and (м := смуга(р.поля["ошатність"].значення))]
    return bool(стелі) and any(щаблі(м)[0] > max(стелі) for м in межі)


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
          "One focus per look: her named piece first, where she wants the eye, off a zone she hides."),
    Слово("K-REG-01",
          "One style leads, another is a quote; a mix she asks for and related styles are free.",
          _стиль_не_названо),
    Слово("K-VAR-01",
          "Looks differ in silhouette, colour idea or mood, not by a bag. A formula is a start: fit it to her words, "
          "colouring or goal, never bland.",
          запити=(СКЛАДАННЯ,)),
    Слово("K-CRA-03",
          "Tucked and buttoned is stricter, rolled sleeves or open collar easier: at most one gesture, toward her "
          "occasion, in worn.words.",
          усі(_жест_до_речі, є(("верх", "верхній_шар"), "kind", *_ЗАПРАВЛЯЮТЬ))),
    Слово("K-INT-04",
          "A look needs interest: texture, shape, colour, craft, register, accessory, gesture; fashion-forward two, one "
          "being shape or register.",
          усі(не(тихо), будь(намір(*_СМІЛИВІ), _без_інтересу)), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("T6-3.5",
          "Her own colouring is soft, so the clothes may carry the interest: one texture, shape or palette colour worth looking "
          "at.",
          усі(_м_який_контраст, не(_помітний_макіяж), не(тихо), не(намір(*_СМІЛИВІ)), не(_жалоба)),
          (СКЛАДАННЯ,)),
    # Нагода.
    Слово("K-KOH-08",
          "As a guest: do not outshine the hosts, nor wear all black where it reads as mourning.",
          _у_гостях, (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС)),
    Слово("K-KOH-08B",
          "At a wedding, no white or ivory as the main colour unless the couple asks.",
          усі(_у_гостях, _весілля), (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС)),
    Слово("K-OCC-01",
          "Funeral or mourning: quiet clothes in black or another dark shade, no large bright or pale areas, no shine near the "
          "face. Follow the family's custom; if she says the loss is distant or long past, this eases. Never question her timing.",
          _жалоба, (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС)),
    Слово("T5-1",
          "Some services ask for a covered head, shoulders or arms, or other shoes. Follow what she or the hosts said; if nothing "
          "is said, offer a removable layer or a scarf.",
          _храм),
    Слово("K-KOH-05",
          "White tie: floor length. Black tie: floor length or impeccable midi. Cocktail: knee to midi, heels or elegant shoes. "
          "Business formal: suit, restrained colours, closed shoes. Business casual: one tailored piece; smart casual: the same "
          "with refined shoes.",
          сказала("письмовий_код", *_КОДИ_ЗІ_СКЛАДНИКАМИ)),
    Слово("K-KOH-05B",
          "The host's words about dress win.",
          сказала("письмовий_код")),
    Слово("T5-5",
          "The invitation says festive: bring one colour of the season, as close to her palette as it comes.",
          сказала("письмовий_код", "festive")),
    Слово("K-GLV-02",
          "Evening gloves: the shorter the sleeve, the longer the glove; its edge must not stop at the elbow or the widest part of "
          "the arm.",
          усі(сказала("письмовий_код", *_ВЕЧІРНІ_КОДИ), є("рукавички"))),
    Слово("R-PC-05",
          "Separate two reasons for a colour: how it sits by her face and what it signals. Dark can read as authority, red draws "
          "attention; use the signal only if it serves what she wants today.",
          нагода("job_interview", "date", "formal_event")),
    Слово("K-PUR-03",
          "She will dance: every look must let her step wide and raise her arms. Where stride_room or hold_security is unknown, "
          "check the photo and say you are not sure.",
          _танець_невідомо),
    Слово("T6-3.3",
          "If her shoes are trainers by need or her own choice, do not pull the rest into sportswear: build dressier pieces she "
          "likes around them, so that the shoes look chosen.",
          усі(_кросівки_задано, не(назвала_стиль("athleisure", "streetwear", "gorpcore")), не(нагода("sport")))),
    Слово("T6-3.2B",
          "Shoes from another register, such as trainers with tailoring or heels with denim, can read as her intention and add "
          "character. Do not replace them for that alone.",
          усі(_взуття_іншого_стилю, не(_СУВОРО)), _НА_СКЛАДЕНОМУ),
    Слово("T6-3.4C",
          "The dress is dressier than her day: bring it down with simple hair, calm makeup and plainer jewellery and shoes; for "
          "depth add texture, not another colour or focus.",
          _ошатніша_сукня, (*_НА_СКЛАДЕНОМУ, ОПИС)),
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
          "If you break the register, do it once, for example trainers with tailoring: repeat that piece elsewhere or let it be the "
          "focus, keep the rest impeccable, put it in deliberate and say why.",
          усі(намір(*_СМІЛИВІ), не(_СУВОРО))),
    Слово("K-CRA-08",
          "She asked for a current look: put one clearly current piece on a lasting base. A whole outfit in this season's shapes "
          "dates fast and reads as costume.",
          намір("fashion_forward")),
    Слово("T3-22",
          "For her bold look you may borrow one move: take a piece away, hold volume off the body, soften tailoring, borrow from "
          "menswear, show the construction, or add one debatable piece.",
          усі(намір(*_СМІЛИВІ), не(_СУВОРО)), (СКЛАДАННЯ,)),
    Слово("T8-E.3",
          "She named several aims: serve all of them in each look; none outranks another unless she said so. If they clash, say "
          "what you gave up and why.",
          _кілька_цілей, (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС)),
    # Стиль, який вона назвала сама (K-REG-02): силует, матеріал, барви й несумісне картки стилю теми 13.
    Слово("K-REG-10",
          "She wants classic: structured top, straight or slightly tapered leg, matte cloth, precise fit, quiet colours and one "
          "accent. Chunky trainers only as the single quote; no cargo, graphic print or technical fabric.",
          _хоче_стиль("classic")),
    Слово("R-SYN-02",
          "Her style should last: large pieces whole in form, no arbitrary detail; trend only in one small piece.",
          _хоче_стиль("classic", "minimalism", "quiet_luxury"), (СКЛАДАННЯ,)),
    Слово("K-REG-11",
          "She wants minimalism: few pieces, clean lines, smooth cloth, hardly any shine, at most one accent colour, but a "
          "clear difference in texture or lightness. No loud print, ruffles or sequins.",
          _хоче_стиль("minimalism")),
    Слово("K-REG-12",
          "She wants preppy: one or two preppy pieces mixed with plain ones, never the full school-uniform set.",
          _хоче_стиль("preppy")),
    Слово("K-REG-13",
          "She wants streetwear: trainers are the focus, a roomy top goes over a wide or a slim bottom, graphics and logos belong. "
          "No oxfords, pumps or classic coat over a hoodie unless declared.",
          _хоче_стиль("streetwear")),
    Слово("K-REG-14",
          "She wants workwear: straight relaxed cut, no waist shaping, working pockets; denim, canvas, flannel or corduroy in "
          "indigo, khaki, brown, ecru or rust; solid shoes. No shine, silk, thin wool or pointed toes.",
          _хоче_стиль("workwear")),
    Слово("K-REG-15",
          "She wants athleisure: a close bottom with a loose top or a full track suit, neutrals and one bright accent, technical "
          "trainers. Never heels; parka or puffer, not a wool coat. On a dressy occasion only one sporty piece.",
          _хоче_стиль("athleisure")),
    Слово("K-REG-16",
          "She wants romantic: soft drape, lace or satin, light powdery colours, a soft waist; size any flower to the other visible "
          "details. No chunky trainers, cargo or technical fabric.",
          _хоче_стиль("romantic")),
    Слово("K-REG-17",
          "She wants boho: loose long layers, natural texture, earthy colours, several jewellery pieces; move or drop one only if it "
          "fights the accent she wants. No structured blazer, chrome shine or pointed toe.",
          _хоче_стиль("boho")),
    Слово("K-REG-18",
          "She wants rock: dark colours, leather or denim, rough texture and heavy shoes lead. No pastel, silk, pumps or preppy "
          "neatness, and not every piece from the costume.",
          _хоче_стиль("rock_grunge")),
    Слово("K-REG-19",
          "She wants quiet luxury: fine material, precise fit, smooth texture, tone on tone in beige, cream, camel, navy, grey or "
          "white. No visible logo, synthetic shine, loud print or trend piece as the focus.",
          _хоче_стиль("quiet_luxury")),
    Слово("K-REG-20",
          "She wants gorpcore: a roomy shell or fleece over a functional bottom, trail shoes, earthy colours and one signal accent. "
          "No tailoring, romantic pieces or pumps.",
          _хоче_стиль("gorpcore")),
    Слово("K-REG-21",
          "She wants drama: structured lines, big scale, black and one strong accent; no pastel, small print or soft drape. "
          "On a low-contrast face use texture and scale, not black on white.",
          _хоче_стиль("dramatic")),
    Слово("K-REG-22",
          "She wants Ukrainian ethno: one embroidered piece on a plain modern base; boho, classic or minimalist pieces go with it.",
          _хоче_стиль("ukrainian_ethno"), (СКЛАДАННЯ,)),
    Слово("K-MEN-24",
          "The embroidered Ukrainian piece is this outfit's one focus: plain modern base, minimal other jewellery, no folk-costume "
          "set.",
          усі(_є_вишите_вбрання, не(_жалоба)), (*_НА_СКЛАДЕНОМУ, ОПИС)),
)
ПОЗНАЧКИ = (
    Позначка("K-KOH-06", "evening shine by day", _блиск_удень),
)
