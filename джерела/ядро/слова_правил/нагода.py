"""Її стиль і нагода: слова тем 3–6, 12 і 13 корпусу, які кодом не рахуються (#6730).

Спільне для кожного образу — два речення: один фокус (K-COMP-02; у ньому ж K-CRA-02, т3 §8, масштаб деталей K-SIL-06 і
акцент двічі або фокусом, K-COMP-05) і різні образи з вибором саме для неї, де формула — лише початок (K-VAR-01; у ньому
ж K-SYS-09 і K-COMP-07). Ведучий стиль (K-REG-01; у ньому ж K-KOH-04) — лише там, де стилі речей чужі. Жест носіння —
одне слово: він зсуває ошатність (K-CRA-05) і щонайбільше один (K-CRA-03). Вечір щабля в словах не додає: норму вечора
вже дає `драбина.смуга_норми` (K-KOH-06). K-MEN-13 — чоловіче правило, жінці його не кажемо. Мінімум інтересу (K-INT-04;
у ньому ж «спершу фактура», K-COMP-06) — коли вона не просить тихого, а образ може лишитися без жодного джерела; інакше
те саме речення під T6-3.5 — коли тихі її риси, або коли день тихий, а серед речей є і гладке, і рельєфне.
Решта приходить лише того дня, про який говорить: рідкісна подія, дрес-код, танці, стиль чи намір, які вона назвала сама.
Події, перевірок чи ключів заради рідкісного дня код не заводить: звичай знає стилістка, а слово нагадує межу.

Чого тут нема: слів про три слова її профілю (т6 §1.3, §4.7) і про «не хочу виглядати як…» (т6 §1.5a) — такого поля нема;
K-REG-03 — довіра до стилю стоїть у рядку речі; K-REG-04 (мода без джерела) — у «Чесній мові картки» (`картка.py`);
яскравий макіяж (т6 §3.5) веде `барви.py`; лінії тіла (т3 §12) не знаємо."""
from .. import питання_речі
from ..барви_складу import барви_запису, точка_факту
from ..величини.третя_річ import інтерес_речі
from ..відтінки import ВІДТІНКИ, ділянки_точки
from ..драбина import смуга_щабля
from ..кольори_схеми import гама_коду, нейтраль_барви, світлота_коду
from ..правила_речі.рух import танцює
from ..правила_речі.основа import щаблі
from ..правила_речі.реєстри import РЕЄСТРИ, названі_стилі, чужі
from ..фактура import рельєф
from . import ВИБІР, ОПИС, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .барви import _помітний_макіяж
from .умови import (_значення, будь, є, є_пункт, жалоба, запис, місце_дня, нагода, назвала_стиль, намір, не, носії, певно,
                    сказала, тихо, усі, її_контраст)

_НА_СКЛАДЕНОМУ = (РЕМОНТ, ВИБІР)
_ОДЯГ = ("верх", "низ", "сукня", "комплект", "верхній_шар")
_СМІЛИВІ = ("statement", "editorial", "fashion_forward")
_ВЕЧІРНІ_КОДИ = ("black_tie_optional", "black_tie", "creative_black_tie", "white_tie")
# Коди, для яких K-KOH-05 називає вбрання; решту (black tie optional, festive, semi-formal…) каже лише слово господаря.
_КОДИ_ЗІ_СКЛАДНИКАМИ = ("white_tie", "black_tie", "cocktail", "business_formal", "smart_casual", "business_casual")
_ЗАПРАВЛЯЮТЬ = ("сорочка", "блуза", "туніка", "футболка", "поло", "лонгслів", "водолазка", "светр", "світшот", "худі", "кардиган",
                "жакет")
_храм = будь(нагода("church"), місце_дня("church_service"))

_не_купує = сказала("купівля", "own_first")


def _її_речі(_д, речі):
    return any(р.з_гардероба for р in речі)


def _хоче_стиль(*стилі):
    """Вона назвала стиль, і день його приймає: за жалоби барви й настрій дає K-OCC-01."""
    return усі(назвала_стиль(*стилі), не(жалоба))


# Де норма не лишає місця свідомому зламу: код названо, жалоба чи храм.
_СУВОРО = будь(сказала("письмовий_код"), жалоба, _храм)
# Свято, де вона не господиня; на своєму святі й на своєму весіллі (головна героїня чи господиня) заборон гості нема.
# Ролі не названо — гостя це чи наречена, код не знає: слово каже «If she is a guest» (`_гостю`).
_ГОСТЯ = ("guest", "close_family", "acquaintance")
_її_свято = сказала("роль", "main_person", "host")
_весілля = будь(нагода("wedding_guest"), місце_дня("wedding"))
_у_гостях = усі(не(_її_свято), будь(
    нагода("wedding_guest"),
    усі(сказала("роль", *_ГОСТЯ), будь(нагода("celebration", "formal_event"), місце_дня("wedding"))),
    усі(нагода("celebration"), не(сказала("роль")))))


def _гостю(коли_гостя, коли_невідомо):
    return lambda д: коли_гостя if сказала("роль")(д, ()) else коли_невідомо


# Білі й світлі коди словника (т6 §3.7c): слово коду не темне й не насичене, а вся його ділянка не темніша за
# світло-сірий — «світло-коричневий» чи «світло-оливковий» світлим вбранням не є.
_СВІТЛІ = frozenset(код for код, в in ВІДТІНКИ.items() if в["межі"][0] >= ВІДТІНКИ["light_gray"]["межі"][0]
                    and світлота_коду(код) in ("світлі", None) and гама_коду(код) != "насичені")
_де_їдять = будь(
    нагода("wedding_guest", "celebration"),
    місце_дня("house_party", "festive_dinner", "wedding", "restaurant_casual", "restaurant_upscale", "fine_dining", "bar"))


def _реєстри(річ):
    """Стилі, які річ має ясно: слід стилю («трохи») чужості не доводить, як і стиль, про який корпус картки не має."""
    return {стиль for стиль, сила in запис(річ).стилі if сила == "ясно" and стиль in РЕЄСТРИ}


def _чужі_стилі(_д, речі):
    """Чи є дві речі, чиї певні стилі одне одному чужі."""
    стилі = {frozenset(с) for р in речі if (с := _реєстри(р))}
    return any(чужі(а, б) for а in стилі for б in стилі)


def _стиль_не_названо(д, речі):
    """K-REG-01: стилі чужі, а котрий веде — не сказано. Названий нею веде сам, і чуже йому каже слово його картки."""
    return not названі_стилі(д) and _чужі_стилі(д, речі)


def _має_інтерес(річ):
    """K-INT-04: оздоба, рисунок, рельєф чи барва, що не нейтраль. Чого запис не каже, за джерело не беремо."""
    return (інтерес_речі(річ) == "так" or any(р["що"].є("меланж") is False for н in носії(річ) for р in н.рисунки)
            or рельєф(річ) == "рельєфне" or any(нейтраль_барви(б).роль == "ні" for б in барви_запису(річ)))


def _без_інтересу(_д, речі):
    """Чи може образ із цих речей лишитися без джерела інтересу: на кожному місці одягу є річ без нього. У складеному
    образі річ на місці одна, тож це каже, що джерела в одязі нема зовсім."""
    місця = {}
    for р in речі:
        if р.слот in _ОДЯГ:
            місця[р.слот] = місця.get(р.слот) or not _має_інтерес(р)
    return bool(місця) and all(місця.values())


def _інтерес(д):
    if намір(*_СМІЛИВІ)(д, ()):
        return ("Give the look two sources of interest, one of them shape or register; the other may be texture, colour, "
                "craft, an accessory or a gesture.")
    решта = ("then shape or craft, before colour or print" if _тихий_день(д, ())
             else "then shape, a palette colour, craft or an accessory")
    return f"Give the look one thing worth looking at: texture first, smooth against raised, {решта}."


def _гладке_й_рельєфне(_д, речі):
    return {"гладке", "рельєфне"} <= {рельєф(р) for р in речі}


def _тональна(д, _речі):
    схема = д.вхід_схеми.схема
    return схема is not None and схема.код == "tonal"


# K-COMP-06: «in a conservative context» — стриманий день, тихий намір чи стиль, або одноколірна схема.
_тихий_день = будь(_тональна, тихо, нагода("work", "job_interview", "mourning"),
                   назвала_стиль("мінімалізм", "тиха розкіш"))


def _світла(річ):
    """Чи основний колір світлий і не насичений: вимір із фото старший, без нього — слова запису."""
    if точка := точка_факту(річ.поля.get("колір")):
        коди = ділянки_точки(tuple(точка))
        return bool(коди) and _СВІТЛІ.issuperset(коди)
    основні = [к for н in носії(річ) for к in н.кольори if к["скільки"].є("основний") is True]
    return any(к["світлота"].до("світлий") is True and к["чистота"].є("чистий", "кричущий") is not True for к in основні)


def _вечір(д, _речі):
    from .. import драбина

    return any(драбина.вечір(е.частина_дня) for е in _значення(д.ситуація.сказала["етапи"]))


def _світле_вбрання(_д, речі):
    """Велика річ, яку за столом не знімають, — біла чи світла."""
    return any(р.слот in ("сукня", "комплект", "верх", "низ") and _світла(р) for р in речі)


def _взуття_іншого_стилю(д, речі):
    """Стиль взуття певно чужий кожній речі одягу зі стилем. Назвала стиль вона — лише взуття того самого стилю: інше її
    стиль може й забороняти («Never heels» спорт-шику), і захищати його нема чого."""
    названі = названі_стилі(д)
    взуття = [с for р in речі if р.слот == "взуття" and (с := _реєстри(р)) and (not названі or названі & с)]
    одяг = [с for р in речі if р.слот in _ОДЯГ and (с := _реєстри(р))]
    return bool(одяг) and any(all(чужі(с, о) for о in одяг) for с in взуття)


def _є_вишите_вбрання(_д, речі):
    """Одяг українського етностилю, чий запис певно каже вишивку: сам стиль мають і лосини з друком."""
    return any(р.слот in _ОДЯГ and "український етно" in _реєстри(р)
               and any(є_пункт(з.деталі, "вишивка") for з in (запис(р), *запис(р).речі)) for р in речі)


def _кросівки_задано(д, речі):
    """Кросівки чи кеди є серед речей, і їх задав її день: багато ходить, вони її власні або вона їх назвала."""
    види = ("кросівки", "кеди")
    є_пара = [р for р in речі if р.слот == "взуття" and певно(р, "вид", *види)]
    названо = any(set(види).intersection(_значення(п["her_wish"].get("вид"))) for п in getattr(д, "бажання", ()))
    return bool(є_пара) and (названо or "walk_a_lot" in _значення(д.ситуація.сказала["рух"])
                             or any(р.чия is not None for р in є_пара))


def _строгий_день(д, _речі):
    """Норма кожного етапу строга (`formal` і вище); невідомий щабель строгим не є."""
    from ..під_день import смуги_нагоди

    межі = [щаблі(с) for _, с in смуги_нагоди(д)]
    строго = щаблі(смуга_щабля("formal"))[0]
    return bool(межі) and all(низ >= строго for низ, _ in межі)


def _вбрання_носять_по_різному(д, речі):
    """K-CRA-03 і K-CRA-05: заправлене, застебнуте чи підкочене зсуває ошатність. Спорт на весь день, жалоба й храм про це
    не просять; невідомий щабель мовчати не велить."""
    етапи = _значення(д.ситуація.сказала["етапи"])
    спорт = all("sport" in (е.подія, е.місце) for е in етапи) if етапи else нагода("sport")(д, речі)
    return not спорт and not жалоба(д, речі) and not _храм(д, речі) \
        and є(("верх", "верхній_шар"), "вид", *_ЗАПРАВЛЯЮТЬ)(д, речі)


def _кілька_цілей(д, _речі):
    """Її цілі дня: увага (мета чи помітний намір — одна вісь), зони, зручність та інші пріоритети."""
    from ..мета_дня import мета_дня
    from ..намір import прочитати

    м, задум = мета_дня(д.ситуація), прочитати(д.ситуація)
    важливо = set(м.важливо) | ({"comfort"} if "comfort_first" in задум.наміри else set())
    return bool(м.мета or задум.помітно) + bool(м.зони) + len(важливо) > 1


# Щаблі драбини словами питання «рівень», від найпростішого.
_РІВНІ = питання_речі.слова("рівень")


def _ошатніша_сукня(д, речі):
    """Чи є сукня, чий найбуденніший щабель уже вищий за найвищий щабель нагоди."""
    from ..під_день import смуги_нагоди

    стелі = [щаблі(с)[1] for _, с in смуги_нагоди(д)]
    if not стелі:
        return False
    стеля, рівні = _РІВНІ[max(стелі)], [запис(р)["рівень"] for р in речі if р.слот == "сукня"]
    return any(в.від(стеля) is True and стеля not in в.слова for в in рівні)


def _спокійна(д, _речі):
    """т6 §3.5: контраст її обличчя низький або на межі з середнім. Без портрета обидві половини правила мовчать."""
    return "low" in її_контраст(д) and "high" not in її_контраст(д)


def _виразна(д, _речі):
    """т6 §3.5, «strong personal contrast»: контраст її обличчя високий за обома визначеннями K-CON-01, не на межі."""
    return list(її_контраст(д)) == ["high"]


def _танець_невідомо(д, речі):
    """Танцює, а запис одягу чи взуття про крок або тримкість мовчить чи вагається."""
    return танцює(д) and any(
        р.слот in ("сукня", "низ", "комплект") and any(
            н["крок"].є("вузький") is None for н in носії(р) if {"сукня", "комбінезон", "низ"}.intersection(н.місця))
        or р.слот == "взуття" and запис(р)["тримається"].є("може сповзти") is None for р in речі)


def _блиск_удень(д, річ):
    """K-KOH-06: певно дзеркальний чи іскристий одяг або іскристі взуття й сумка при денному світлі."""
    if д.ситуація.виведено["світло"].значення != "daylight":
        return False
    одяг = річ.слот in _ОДЯГ
    return any((одяг or річ.слот in ("взуття", "сумка")) and н["блиск.іскриться"].є("так") is True
               or одяг and н["блиск.скільки"].є("дзеркальне") is True for н in носії(річ))


_мало_інтересу = усі(не(тихо), будь(намір(*_СМІЛИВІ), _без_інтересу))

СЛОВА = (
    # Спільне для кожного образу.
    Слово("K-COMP-02",
          "One focus per look: her named piece first, where she wants the eye. Print, bag, jewellery and coarse texture keep one "
          "scale around it; an accent colour is that focus or comes twice."),
    Слово("K-REG-01",
          "One style leads, another is a quote; a mix she asks for and related styles are free.",
          _стиль_не_названо),
    Слово("K-VAR-01",
          "Make the looks differ in silhouette, colour idea or mood, not by a bag; fit any formula to her words, colouring or "
          "goal.",
          запити=(СКЛАДАННЯ,)),
    Слово("K-CRA-03",
          "Tucked and buttoned is stricter, rolled sleeves or open collar easier: at most one gesture, toward her "
          "occasion, in worn.words.",
          усі(_вбрання_носять_по_різному, не(_строгий_день)), (РЕМОНТ,)),
    Слово("K-CRA-03B",
          "A strict occasion: tucked and buttoned is stricter, so say it in worn.words; no careless gesture.",
          усі(_вбрання_носять_по_різному, _строгий_день), (РЕМОНТ,)),
    Слово("K-INT-04",
          _інтерес, _мало_інтересу, (СКЛАДАННЯ, РЕМОНТ)),
    Слово("T6-3.5",
          _інтерес,
          усі(не(_мало_інтересу),
              будь(усі(_тихий_день, _гладке_й_рельєфне),
                   усі(_спокійна, не(_помітний_макіяж), не(тихо), не(намір(*_СМІЛИВІ)), не(жалоба)))),
          (СКЛАДАННЯ,)),
    Слово("T6-3.5B",
          "Her own colouring is striking, so she can be the focus: let the clothes support her with simple shapes, not compete.",
          усі(_виразна, не(намір(*_СМІЛИВІ)), не(жалоба)), (СКЛАДАННЯ,)),
    # Нагода.
    Слово("K-KOH-08",
          _гостю("As a guest: do not outshine the hosts, nor wear all black where it reads as mourning.",
                 "If she is a guest: do not outshine the hosts, nor wear all black where it reads as mourning."),
          _у_гостях),
    Слово("K-KOH-08B",
          _гостю("At a wedding, no white or ivory as the main colour unless the couple asks.",
                 "If she is a guest, no white or ivory as the main colour unless the couple asks."),
          усі(_у_гостях, _весілля)),
    Слово("K-OCC-01",
          "Funeral or mourning: dark, quiet colours, scarf and bag too; no shine near the face. Follow the family's custom; if "
          "she says the loss is distant or long past, this eases. Never question her timing.",
          жалоба),
    Слово("K-OCC-01-CARD",
          "Funeral or mourning: follow the family's custom; if she says the loss is distant or long past, this eases. Never "
          "question her timing.",
          жалоба, (ОПИС,)),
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
          "She will dance: every look must let her step wide and raise her arms. Where stride or hold is unknown, do not "
          "claim the look allows it.",
          _танець_невідомо),
    Слово("T6-3.3",
          "If her shoes are trainers by need or her own choice, do not pull the rest into sportswear: build dressier pieces she "
          "likes around them, so that the shoes look chosen.",
          усі(_кросівки_задано, не(назвала_стиль("спортивний", "вуличний", "похідний")), не(нагода("sport")))),
    Слово("T6-3.2B",
          "Shoes from another register, such as trainers with tailoring or heels with denim, can read as her intention and add "
          "character. Do not replace them for that alone.",
          усі(_взуття_іншого_стилю, не(_СУВОРО)), _НА_СКЛАДЕНОМУ),
    Слово("T6-3.4C",
          "The dress is dressier than her day: bring it down with plainer jewellery and shoes; for depth add texture, not "
          "another colour or focus.",
          _ошатніша_сукня, (РЕМОНТ,)),
    Слово("T6-3.4C-CARD",
          "The dress is dressier than her day: advise simple hair and calm makeup to bring it down.",
          _ошатніша_сукня, (ОПИС,)),
    # Олівець — не річ складу: пораду дає лише картка, і лише коли є сумка, куди його покласти.
    Слово("T6-3.7C",
          "Light clothes for an evening or a meal: in one advice sentence, suggest a stain-remover pen in this bag. "
          "Add no item to the outfit.",
          усі(будь(_вечір, _де_їдять), _світле_вбрання, є("сумка")), (ОПИС,)),
    # Її гардероб (R-USE-08; рішення менеджера 23.12, #7033): її річ стоїть там, де пасує до решти образу; строкатий образ
    # зі свого гірший за гарний із двома покупками. Каталог на її місці лишається: без нього стилістка писала «теплий
    # светр» словом. Коли вона не хоче купувати, своє сильніше, а докуповують лише те, чого бракує.
    Слово("T6-1.4B",
          "Items priced \"hers\" are in her wardrobe. Build the looks on them: for each kind take one of hers whenever it is "
          "warm enough and matches the look in colour and style; else a shop item that also suits her other pieces. Keep "
          "nothing that makes a look patchy.",
          усі(_її_речі, не(_не_купує)), (СКЛАДАННЯ,)),
    Слово("T6-1.4C",
          "She does not want to buy new things. Items priced \"hers\" are in her wardrobe: for each kind take one of hers "
          "whenever it suits the day and goes with the look, and a shop item only where none of hers does.",
          усі(_її_речі, _не_купує), (СКЛАДАННЯ,)),
    # Її намір.
    Слово("K-KOH-03",
          "If you break the register, do it once, for example trainers with tailoring: repeat that piece elsewhere or let it be the "
          "focus, keep the rest impeccable, put it in deliberate and say why.",
          усі(намір(*_СМІЛИВІ), не(_СУВОРО)), (СКЛАДАННЯ, РЕМОНТ)),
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
          _кілька_цілей),
    Слово("T8-E.3-CARD",
          "She named several aims; none outranks another unless she said so. If they clash, say what you gave up and why.",
          _кілька_цілей, (ОПИС,)),
    # Стиль, який вона назвала сама (K-REG-02): силует, матеріал, барви й несумісне картки стилю теми 13.
    Слово("K-REG-10",
          "She wants classic: structured top, straight or slightly tapered leg, matte cloth, precise fit, quiet colours and one "
          "accent. Chunky trainers only as the single quote; no cargo, graphic print or technical fabric.",
          _хоче_стиль("класика")),
    Слово("R-SYN-02",
          "Her style should last: large pieces whole in form, no arbitrary detail; trend only in one small piece.",
          _хоче_стиль("класика", "мінімалізм", "тиха розкіш"), (СКЛАДАННЯ,)),
    Слово("K-REG-11",
          "She wants minimalism: few pieces, clean lines, smooth cloth, hardly any shine, at most one accent colour, but a "
          "clear difference in texture or lightness. No loud print, ruffles or sequins.",
          _хоче_стиль("мінімалізм")),
    Слово("K-REG-12",
          "She wants preppy: one or two preppy pieces mixed with plain ones, never the full school-uniform set.",
          _хоче_стиль("преппі")),
    Слово("K-REG-13",
          "She wants streetwear: trainers are the focus, a roomy top goes over a wide or a slim bottom, graphics and logos belong. "
          "No oxfords, pumps or classic coat over a hoodie unless declared.",
          _хоче_стиль("вуличний")),
    Слово("K-REG-14",
          "She wants workwear: straight relaxed cut, no waist shaping, working pockets; denim, canvas, flannel or corduroy in "
          "indigo, khaki, brown, ecru or rust; solid shoes. No shine, silk, thin wool or pointed toes.",
          _хоче_стиль("робітничий")),
    Слово("K-REG-15",
          "She wants athleisure: a close bottom with a loose top or a full track suit, neutrals and one bright accent, technical "
          "trainers. Never heels; parka or puffer, not a wool coat. On a dressy occasion only one sporty piece.",
          _хоче_стиль("спортивний")),
    Слово("K-REG-16",
          "She wants romantic: soft drape, lace or satin, light powdery colours, a soft waist; size any flower to the other visible "
          "details. No chunky trainers, cargo or technical fabric.",
          _хоче_стиль("романтичний")),
    Слово("K-REG-17",
          "She wants boho: loose long layers, natural texture, earthy colours, several jewellery pieces; move or drop one only if it "
          "fights the accent she wants. No structured blazer, chrome shine or pointed toe.",
          _хоче_стиль("бохо")),
    Слово("K-REG-18",
          "She wants rock: dark colours, leather or denim, rough texture and heavy shoes lead. No pastel, silk, pumps or preppy "
          "neatness, and not every piece from the costume.",
          _хоче_стиль("рок")),
    Слово("K-REG-19",
          "She wants quiet luxury: fine material, precise fit, smooth texture, tone on tone in beige, cream, camel, navy, grey or "
          "white. No visible logo, synthetic shine, loud print or trend piece as the focus.",
          _хоче_стиль("тиха розкіш")),
    Слово("K-REG-20",
          "She wants gorpcore: a roomy shell or fleece over a functional bottom, trail shoes, earthy colours and one signal accent. "
          "No tailoring, romantic pieces or pumps.",
          _хоче_стиль("похідний")),
    Слово("K-REG-21",
          "She wants drama: structured lines, big scale, black and one strong accent; no pastel, small print or soft drape. "
          "On a low-contrast face use texture and scale, not black on white.",
          _хоче_стиль("драматичний")),
    Слово("K-REG-22",
          "She wants Ukrainian ethno: one embroidered piece on a plain modern base; boho, classic or minimalist pieces go with it.",
          _хоче_стиль("український етно"), (СКЛАДАННЯ,)),
    Слово("K-MEN-24",
          "The embroidered Ukrainian piece is this outfit's one focus: plain modern base, minimal other jewellery, no folk-costume "
          "set.",
          усі(_є_вишите_вбрання, не(жалоба)), (*_НА_СКЛАДЕНОМУ, ОПИС)),
)
ПОЗНАЧКИ = (
    Позначка("K-KOH-06", "evening shine by day", _блиск_удень),
)
