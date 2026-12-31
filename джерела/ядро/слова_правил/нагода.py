"""Її стиль і нагода: слова тем 3–6, 12 і 13 корпусу, які кодом не рахуються (#6730).

Спільне для кожного образу — два речення: один фокус (K-COMP-02; у ньому ж K-CRA-02, т3 §8, масштаб деталей K-SIL-06,
акцент двічі або фокусом, K-COMP-05, і друга половина K-COL-08: найсвітліше, найяскравіше чи блискуче — туди, куди вона
хоче, щоб дивились: названу зону каже ще `постать.py`) і різні образи з вибором
саме для неї, де формула — лише початок (K-VAR-01; у ньому ж K-SYS-09 і K-COMP-07). Ведучий стиль (K-REG-01; у ньому ж
K-KOH-04) — лише там, де стилі речей чужі. Жест носіння — одне слово: він зсуває ошатність (K-CRA-05) і щонайбільше один
(K-CRA-03), а чоловікові — до двох (K-MEN-14); чує його ремонт і картка, де пишуть, як носити: відповідь складання
такого поля не має. Вечір щабля в словах не додає: норму вечора вже дає `драбина.смуга_норми` (K-KOH-06).
Мінімум інтересу (K-INT-04; у ньому ж «спершу фактура», K-COMP-06) — коли вона не просить тихого, а образ може лишитися
чи лишився без жодного джерела (у складеному джерелом є й прикраса, шарф, взуття та сумка, K-ACC-06); інакше те саме
речення під T6-3.5 — коли тихі її риси, або коли день тихий, а серед речей є і гладке, і рельєфне. Решта приходить лише
того дня, про який говорить: рідкісна подія, дрес-код, танці, стиль чи намір, які вона назвала сама. Події, перевірок чи
ключів заради рідкісного дня код не заводить: звичай знає стилістка, а слово нагадує межу.

Чоловікові (`кому=ЧОЛОВІК`, #7493) код нагоди, весілля, жалоби, храму й стилю каже його річ за річчю: K-KOH-05 — частини саме
того коду, який названо (K-MEN-10), K-REG-10…22 — склад свого стилю (K-MEN-73…84, 24). Де коду й стилю він не назвав, основу
дає нагода: робота (K-MEN-54), співбесіда чи виступ (55), гість на весіллі (56), побачення (58), вихід (59), решта днів
— буденне (68); у спеку — без светра й шару (51). Рівня дня не знаємо — K-MEN-11. Банк це, ІТ чи цех, Ситуація не каже,
тож слово дає моделі обидва боки.

Чого тут нема: слів про три слова її профілю (т6 §1.3, §4.7) і про «не хочу виглядати як…» (т6 §1.5a) — такого поля
нема; K-REG-03 — довіра до стилю стоїть у рядку речі; K-REG-04 (мода без джерела) — у «Чесній мові картки»
(`картка.py`); яскравий макіяж (т6 §3.5) веде `барви.py`; лінії тіла (т3 §12) не знаємо."""
from .. import питання_речі
from ..барви_складу import барви_запису, точка_речі
from ..величини.відкритість import зони_складу
from ..величини.третя_річ import БУДЕННІ, інтерес_речі
from ..відтінки import ВІДТІНКИ, ділянки_точки
from ..драбина import смуга_щабля
from ..кольори_схеми import гама_коду, нейтраль_барви, світлота_коду
from ..місце_речі import ПРИКРАСИ
from ..правила_речі.відкритість import ЛІМІТ_ДНЯ, відкриті_зони
from ..правила_речі.рух import танцює
from ..правила_речі.чоловічі import чорний_костюм
from ..правила_речі.основа import щаблі
from ..поняття import НЕВІДОМО
from ..правила_речі.реєстри import РЕЄСТРИ, названі_стилі, чужі
from ..стать import ЖІНКА, ЧОЛОВІК
from ..фактура import блищить, поверхня, рельєф
from . import ВИБІР, ОПИС, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .барви import _помітний_макіяж
from .матеріали import _ПАЛЬТОВІ
from .умови import (_значення, будь, є, є_пункт, жалоба, запис, лише_місця, місце_дня, нагода, назвала_стиль, намір, не,
                    носії, певно, взяті_кольори, погода, сказала, тихо, усі, її_контраст)

_НА_СКЛАДЕНОМУ = (РЕМОНТ, ВИБІР)
_ОДЯГ = ("верх", "низ", "сукня", "комплект", "верхній_шар")
_СМІЛИВІ = ("statement", "editorial", "fashion_forward")
# Буденна будова, яка стає джерелом інтересу, коли запис ставить її головною.
_ШИТТЯ = tuple(що for що in БУДЕННІ if що not in ("insert", "gathers", "wide cuff", "piping or edging", "turn-up",
                                                  "shaping seam"))
# Ворс — фактура (K-COMP-06); короткий ворс пальтової вовни — її звичайна поверхня.
_ВОРС, _ВИСОКИЙ_ВОРС = {"short_pile", "fluffy", "looped"}, {"fluffy", "looped"}
_ВЕЧІРНІ_КОДИ = ("black_tie_optional", "black_tie", "creative_black_tie", "white_tie")
# Коди, для яких K-KOH-05 називає вбрання; решту (black tie optional, festive, semi-formal…) каже лише слово господаря.
_КОДИ_ЗІ_СКЛАДНИКАМИ = ("white_tie", "black_tie", "cocktail", "business_formal", "smart_casual", "business_casual")
_ЗАПРАВЛЯЮТЬ = ("shirt", "blouse", "tunic", "t-shirt", "polo", "long-sleeve tee", "fine roll-neck", "sweater", "sweatshirt", "hoodie", "cardigan",
                "blazer")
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
_його_день = сказала("роль", "main_person")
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
    return {стиль for стиль, сила in запис(річ).стилі if сила == "clearly" and стиль in РЕЄСТРИ}


def _чужі_стилі(_д, речі):
    """Чи є дві речі, чиї певні стилі одне одному чужі."""
    стилі = {frozenset(с) for р in речі if (с := _реєстри(р))}
    return any(чужі(а, б) for а in стилі for б in стилі)


def _стиль_не_названо(д, речі):
    """K-REG-01: стилі чужі, а котрий веде — не сказано. Названий нею веде сам, і чуже йому каже слово його картки."""
    return not названі_стилі(д) and _чужі_стилі(д, речі)


def _головна_деталь(річ):
    """Чи запис ставить головною деталь, яка не лише шиє, застібає чи тримає: люверси, ажурну вставку, збірки балона,
    великий манжет, кант, вилогу, корсетні шви. Зав'язка — така деталь деінде, ніж пояс на талії чи шнур капюшона."""
    return any(д["seen"].є("main") is True and (
        д["what"].є(*_ШИТТЯ) is False or д["what"].є("tie or cord") is True and not _пояс_чи_шнур(н, д))
        for н in носії(річ) for д in н.деталі)


def _пояс_чи_шнур(н, д):
    return (д["where"].є("waist") is not False
            or н["collar.type"].є("hood") is not False and д["where"].є("collar", "front") is not False)


def _ворс(річ):
    """Чи річ напевно ворсиста: оксамит, замша, мохер, хутро; коротко ворсована пальтова вовна — ні."""
    види, тканини = set(поверхня(річ)), [п["what"] for н in носії(річ) for п in н.матеріали
                                         if п["where"].є("outside") is not False]
    if any(т.є("velvet") is True for т in тканини):
        return True
    return bool(види) and види <= _ВОРС and (
        види <= _ВИСОКИЙ_ВОРС or all(т.є(*_ПАЛЬТОВІ) is False for т in тканини))


def _має_інтерес(річ):
    """K-INT-04: оздоба, головна деталь, рисунок, рельєф, ворс, блиск чи барва, що не нейтраль. Чого запис не каже, за
    джерело не беремо."""
    return (інтерес_речі(річ) == "так" or _головна_деталь(річ)
            or any(р["what"].є("melange") is False for н in носії(річ) for р in н.рисунки)
            or рельєф(річ) == "рельєфне" or _ворс(річ) or блищить(річ) is True
            or any(нейтраль_барви(б).роль == "ні" for б in барви_запису(річ)))


def _помітна_прикраса(річ):
    """K-ACC-06: прикраса чи шарф, що певно не губиться, — джерело інтересу й без кольору та рисунка."""
    return річ.слот in (*ПРИКРАСИ, "шарф") and запис(річ)["presence.strength"].від("noticeable") is True


def _без_інтересу(_д, речі):
    """Чи може образ із цих речей лишитися без джерела інтересу: на кожному місці одягу є річ без нього. У складеному
    образі річ на місці одна, тож джерелом є й те, що вже поруч з одягом: прикраса, шарф, взуття, сумка."""
    місця = {}
    for р in речі:
        if р.слот in _ОДЯГ:
            місця.setdefault(р.слот, []).append(not _має_інтерес(р))
    складено = all(len(ряд) == 1 for ряд in місця.values())
    return bool(місця) and all(any(ряд) for ряд in місця.values()) and not (
        складено and any(_має_інтерес(р) or _помітна_прикраса(р) for р in речі))


def _інтерес(д):
    if намір(*_СМІЛИВІ)(д, ()):
        return ("Give two sources of interest, one of them shape or register; the other may be texture, colour, "
                "craft, an accessory or a gesture.")
    # Поруч T6-3.5B чи R-MUA-04 уже кажуть «simple shapes», «not one more accent»: прикраси й барви тут не радимо.
    решта = ("then shape or craft, before colour or print" if будь(_тихий_день, _виразна, _помітний_макіяж)(д, ())
             else "then shape, palette colour, craft, accessory")
    return f"Give one thing worth looking at: texture first, smooth against raised, {решта}."


def _гладке_й_рельєфне(_д, речі):
    return {"гладке", "рельєфне"} <= {рельєф(р) for р in речі}


def _тональна(д, _речі):
    схема = д.вхід_схеми.схема
    return схема is not None and схема.код == "tonal"


# K-COMP-06: «in a conservative context» — стриманий день, тихий намір чи стиль, або одноколірна схема.
_тихий_день = будь(_тональна, тихо, нагода("work", "job_interview", "mourning"),
                   назвала_стиль("minimalism", "quiet luxury"))


def _світла(річ):
    """Чи основний колір світлий і не насичений: вимір із фото старший, без нього — слова запису."""
    if точка := точка_речі(річ):
        коди = ділянки_точки(tuple(точка))
        return bool(коди) and _СВІТЛІ.issuperset(коди)
    основні = [к for н in носії(річ) for к in н.кольори if к["amount"].є("main") is True]
    return any(к["lightness"].до("light") is True and к["purity"].є("clear", "vivid") is not True for к in основні)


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
    return any(р.слот in _ОДЯГ and "ukrainian ethno" in _реєстри(р)
               and any(є_пункт(з.деталі, "embroidery") for з in (запис(р), *запис(р).речі)) for р in речі)


def _кросівки_задано(д, речі):
    """Кросівки чи кеди є серед речей, і їх задав її день: багато ходить, вони її власні або вона їх назвала."""
    види = ("sneakers", "plimsolls")
    є_пара = [р for р in речі if р.слот == "взуття" and певно(р, "kind", *види)]
    названо = any(set(види).intersection(_значення(п["her_wish"].get("kind"))) for п in getattr(д, "бажання", ()))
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
        and є(("верх", "верхній_шар"), "kind", *_ЗАПРАВЛЯЮТЬ)(д, речі)


def _кілька_цілей(д, _речі):
    """Її цілі дня: увага (мета про весь образ чи намір), постать (зони з метою про них — одна ціль), зручність,
    доречність та довша лінія."""
    from ..мета_дня import мета_дня
    from ..намір import прочитати

    м, задум = мета_дня(д.ситуація), прочитати(д.ситуація)
    важливо = set(м.важливо) | {ціль for намір_, ціль in _НАМІР_ЦІЛЛЮ if намір_ in задум.наміри}
    return bool(задум.увага) + bool(м.зони or м.мета and not задум.увага) + len(важливо) > 1


# Намір → той самий пріоритет дня (`мета_дня.важливо`).
_НАМІР_ЦІЛЛЮ = (("comfort_first", "comfort"), ("context_optimal", "strict"))


# Щаблі драбини словами питання «рівень», від найпростішого.
_РІВНІ = питання_речі.слова("dressiness")
_ЩАБЕЛЬ = {слово: номер for номер, слово in enumerate(_РІВНІ)}


def _ошатніша_сукня(д, речі):
    """Чи є сукня, ошатна для цього дня: її найбуденніший щабель вищий за найвищий щабель нагоди, і то на два або від
    `smart`. Охайна сукня буденного дня нарядною не є."""
    from ..під_день import смуги_нагоди

    стелі = [щаблі(с)[1] for _, с in смуги_нагоди(д)]
    if not стелі:
        return False
    стеля = max(стелі)
    ошатна = max(стеля + 1, min(стеля + 2, _ЩАБЕЛЬ["smart"]))
    return ошатна <= _ЩАБЕЛЬ["ceremonial"] and any(
        запис(р)["dressiness"].від(_РІВНІ[ошатна]) is True for р in речі if р.слот == "сукня")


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
            н["stride"].є("restricted") is None for н in носії(р) if {"dress", "jumpsuit", "bottom"}.intersection(н.місця))
        or р.слот == "взуття" and запис(р)["stays put"].є("may slip") is None for р in речі)


def _вечірній_блиск(річ):
    """K-KOH-06: певно дзеркальний чи іскристий одяг або іскристі взуття й сумка."""
    одяг = річ.слот in _ОДЯГ
    return any((одяг or річ.слот in ("взуття", "сумка")) and н["shine.sparkles"].є("yes") is True
               or одяг and н["shine.amount"].є("mirror") is True for н in носії(річ))


def _блиск_при(світло):
    """Світла дня не знаємо — те саме кажемо умовою, а не вгадуємо пори."""
    return lambda д, річ: д.ситуація.виведено["світло"].значення == світло and _вечірній_блиск(річ)


def _якби_вдень(д):
    """K-KOH-10: частини дня вона не назвала, тож межу зон кажемо умовою."""
    return bool((д.частини.get("відкритість") or {}).get("якби_вдень"))


def _дві_зони(д, річ):
    return _якби_вдень(д) and len(відкриті_зони(річ, д)) > ЛІМІТ_ДНЯ


def _понад_день(д, речі):
    return _якби_вдень(д) and len(зони_складу(речі, д)[0]) > ЛІМІТ_ДНЯ


def _помітний_намір(д, _речі):
    from ..намір import прочитати

    return прочитати(д.ситуація).помітно


def _ошатний_вечір(д, _речі):
    """Вечірній етап, чия норма — `formal` і вище."""
    from .. import драбина
    from ..під_день import смуги_нагоди

    ошатно = щаблі(смуга_щабля("formal"))[0]
    етапи = _значення(д.ситуація.сказала["етапи"])
    return any(номер is not None and драбина.вечір(етапи[номер].частина_дня) and щаблі(с)[0] >= ошатно
               for номер, с in смуги_нагоди(д))


def вечірні_рукавички(д, речі):
    """K-GLV-02: вечірні рукавички (запис каже formal чи вище) на вечір `formal` і вище. Там вони — частина вбрання, а не
    сміливе: `пул` їх сміливими не лічить."""
    return (any(р.слот == "рукавички" and запис(р)["dressiness"].від("formal") is not False
                and запис(р)["dressiness"].слова for р in речі)
            and (сказала("письмовий_код", *_ВЕЧІРНІ_КОДИ)(д, речі) or _ошатний_вечір(д, речі)))


def _сам_обрав(річ, д):
    """K-MEN-72: річ він назвав сам, або вона вже його."""
    return річ.чия is not None or bool(д.звірка.названа(річ))


def _довгі_його_рукавички(д, речі):
    """K-GLV-02 чоловікові — лише про довгі рукавички, яких він хоче сам: до смокінга вони короткі."""
    return вечірні_рукавички(д, [р for р in речі if р.слот == "рукавички" and _сам_обрав(р, д)
                                 and певно(р, "accessory.length", "below elbow", "elbow", "longer")])


def _відкриває_не_шортами(річ):
    """K-MEN-72: спідниця, сукня, відкриті плечі чи спина. Самі шорти й майка чоловікові — звичайне літо."""
    return any(н["kind"].є("skirt", "skort") is True or "dress" in н.місця
               or н["neckline.shape"].є("off shoulder", "one shoulder", "halter", "strapless") is True
               or н["back"].є("open to shoulder blades", "open to waist", "below waist") is True
               for н in носії(річ))


# K-MEN-10: що вдягає чоловік за названим кодом; кожен рядок — лише свій код.
_ЧОЛОВІЧИЙ_КОД = {
    "white_tie": "White tie: black tailcoat, braided trousers, white wing-collar shirt with cufflinks, white waistcoat and "
                 "white bow tie, patent shoes, long black socks.",
    "black_tie": "Black tie: black or midnight dinner suit, white evening shirt, black bow tie, patent or polished plain "
                 "shoes, thin black socks; no belt.",
    "creative_black_tie": "Creative black tie: a dinner suit with one liberty, such as a velvet or coloured jacket, a black shirt "
                          "or a patterned bow tie.",
    "black_tie_optional": "Black tie optional: a dinner suit, or a dark suit with a white shirt and a quiet tie.",
    "business_formal": "Business formal: dark suit, shirt, tie, leather shoes, dark socks.",
    "cocktail": "Cocktail: dark suit, shirt, leather shoes; a tie he can take off.",
    "semi_formal": "Semi-formal: dark suit, shirt, leather shoes; a tie he can take off.",
    "festive": "Festive: dark suit or one special blazer, shirt, leather shoes; colour or texture in one piece.",
    "business_casual": "Business casual: blazer or fine knit, shirt or polo, chinos or wool trousers, loafers or derbies.",
    "smart_casual": "Smart casual: blazer, collared shirt, chinos or flannel trousers, leather shoes; whole dark jeans only where "
                    "the place is relaxed.",
    "dressy_casual": "Dressy casual: blazer or good sweater, shirt or polo, trousers or dark jeans.",
    "casual": "Casual: clean whole jeans or chinos, plain T-shirt, polo or shirt, clean shoes.",
}
_СМОКІНГ = " A black suit with a bow tie is not a dinner suit."


def _частини_коду(д):
    код, = _значення(д.ситуація.сказала["письмовий_код"])
    return _ЧОЛОВІЧИЙ_КОД[код] + (_СМОКІНГ if код in ("black_tie", "creative_black_tie") else "")


_код_названо = сказала("письмовий_код")
_вечірній_код = сказала("письмовий_код", *_ВЕЧІРНІ_КОДИ)


def _гість_на_весіллі(д):
    """K-MEN-56 і K-KOH-08: білим не ходить лише костюм; без коду — ще й основа гостя."""
    if _код_названо(д, ()):
        return "A white shirt is right at a wedding, a white suit only if the couple asks."
    if погода("warm", "hot")(д, ()) and not _вечір(д, ()):
        return ("Wedding guest: a lighter or linen suit by day, navy or grey by evening; light shirt, tie, leather shoes; a white "
                "suit only if the couple asks.")
    return "Wedding guest: navy or grey suit, light shirt, tie, leather shoes; a white suit only if the couple asks."


def _нареченому(д):
    """K-MEN-56: склад костюма — лише коли коду не названо; названий код каже свій."""
    return "If he is the groom: one step above the guests, level with the bride" + (
        "." if _код_названо(д, ()) else "; a grey or navy suit with a waistcoat, white shirt.")


# День без коду й названого стилю: основу дає нагода (K-MEN-54…59, 68). Стиль, який він назвав, має своє слово.
_без_коду = не(_код_названо)
_на_вибір_дня = усі(_без_коду, не(жалоба), lambda д, _речі: not названі_стилі(д))
_співбесіда = будь(нагода("job_interview"), місце_дня("job_interview", "presentation"), сказала("роль", "candidate", "speaker"))
_робота = будь(нагода("work"), місце_дня("office", "office_corporate", "office_creative", "conference"))
_побачення = нагода("date")
_УРОЧИСТІ_МІСЦЯ = ("opera_premiere", "fine_dining")
# K-MEN-11, BREAKS: пляж, пікнік і свято просто неба — без піджака; театр і урочиста подія в парку його лишають.
_не_до_піджака = будь(лише_місця("beach"), усі(
    лише_місця("beach", "park", "playground", "walk", "sport"), не(нагода("theatre", "formal_event"))))
_вихід = усі(не(_не_до_піджака), будь(
    нагода("theatre", "celebration", "formal_event"),
    місце_дня("theatre", "restaurant_upscale", "festive_dinner", *_УРОЧИСТІ_МІСЦЯ)))
_лише_своє = будь(нагода("sport", "home"), місце_дня("sport", "home", "beach"))
_урочисто = усі(не(_не_до_піджака), будь(нагода("formal_event"), місце_дня(*_УРОЧИСТІ_МІСЦЯ)))
# Одне вбрання на весь день: основу дає найвимогливіший етап, а не кожен свою.
_ОСНОВИ = (("інше слово", будь(_весілля, _храм, _співбесіда)), ("вихід", _урочисто), ("робота", місце_дня("office_corporate")),
           ("побачення", усі(_побачення, не(_робота))), ("робота", _робота), ("вихід", _вихід), ("своє", _лише_своє))


def _основа(назва):
    return lambda д, речі: next((н for н, чи in _ОСНОВИ if чи(д, речі)), "буденне") == назва


_спека = погода("hot")


_СТИЛІ_З_БАРВАМИ = {"streetwear", "sporty", "preppy", "rock", "minimalism"}


def _просить_палітру(бажання):
    """Один тон лягає на звичну основу. «Люблю колір» приходить усіма барвними родинами разом."""
    from ..вимоги import кольори, лише_колір
    from ..клітинка_кольору import БЕЗ_ЧИСТОТИ
    from ..умови_речі import вимога

    родини = set()
    for прохання in filter(лише_колір, бажання):
        if вимога(прохання):
            return True
        for колір in кольори(прохання):
            названі = колір.get("colours.family", ())
            if not названі and {"clear", "vivid"}.intersection(колір.get("colours.purity", ())):
                return True
            родини.update(названі)
    # Для суто ахроматичного прохання лишаємо вибір з усіх схем, щоб не загубити названий білий чи чорний.
    return bool(родини) and len(родини - БЕЗ_ЧИСТОТИ) != 1


def своя_палітра(д):
    """K-MEN-16, BREAKS. Коли колір визначає всю палітру, і набір, і слова нагоди відступають."""

    return bool(сказала("письмовий_код", "black_tie", "white_tie")(д, ()) or жалоба(д, ())
                or названі_стилі(д) & _СТИЛІ_З_БАРВАМИ or _просить_палітру(д.бажання))


def основа_палітри(ситуація):
    """Та сама нагода до складання образу, поки відомі тільки день і слова чоловіка."""
    from types import SimpleNamespace
    from ..вимоги import бажання

    д = SimpleNamespace(ситуація=ситуація, бажання=бажання(ситуація))
    if своя_палітра(д):
        return None
    if _код_названо(д, ()):
        return "буденне" if сказала("письмовий_код", "casual")(д, ()) else "основне"
    return "буденне" if _основа("буденне")(д, ()) else "основне"


def _слово_про_барви(д, типові, акцент="one accent in the chosen palette"):
    """Для готової палітри важлива доза, самі відтінки в неї вже є."""
    схема = д.вхід_схеми.схема
    if своя_палітра(д) or схема and (схема.її_вибір or схема.її_гама):
        return ""
    return акцент if взяті_кольори(д) else типові


def _барви_основи(д):
    барви = _слово_про_барви(д, "navy, grey, white")
    return "; " + барви if барви else ""


def _буденна_основа(д):
    барви = _слово_про_барви(д, "Navy, grey, white, light blue, one accent", "One accent in the chosen palette")
    барви = f" {барви}." if барви else ""
    чим = "top" if _спека(д, ()) else "layer"
    return f"No style named: easy everyday pieces; outfits differ in {чим}, trousers and shoes.{барви}"


def _робота_без_краватки(д):
    if місце_дня("office_corporate")(д, ()):
        return "Corporate office: navy or grey suit, shirt, tie, leather shoes and bag, dark socks."
    if _спека(д, ()):
        return (f"Work: shirt or knit polo, light chinos, loafers{_барви_основи(д)}. IT: the same with trainers; manual work: "
                "sturdy clothes.")
    return (f"Work: soft blazer or fine sweater, shirt or polo, chinos, loafers{_барви_основи(д)}. IT: jeans, trainers; manual "
            "work: sturdy clothes.")


def _на_побачення(д):
    низ_і_верх = ("chinos or linen trousers, shirt or knit polo" if _спека(д, ()) else
                  "dark jeans or chinos, shirt or knit polo, jacket or overshirt")
    return f"Date: {низ_і_верх}, clean shoes; no tie. His signature piece stays."


def _вийти(д):
    if _урочисто(д, ()):
        return "Formal evening: a suit, or a blazer with classic trousers; shirt, leather shoes."
    if _спека(д, ()):
        return "Light chinos or linen trousers, shirt or knit polo, leather shoes; no sportswear."
    return "Dark jeans or chinos, shirt or fine sweater, blazer, leather shoes; no sportswear."


def _лише_сидить(д, _речі):
    return set(_значення(д.ситуація.сказала["рух"])) == {"sit"}


def _рівень_невідомий(д, _речі):
    from ..під_день import смуги_нагоди

    return not смуги_нагоди(д)


def _чорний_костюм(_д, речі):
    return any(map(чорний_костюм, речі))


def _непомітно(д, речі):
    """K-MEN-67: сховатись хоче він сам; назвав зони — просив прикрити їх, і про них каже K-MEN-30."""
    from ..мета_дня import мета_дня

    return тихо(д, речі) and not мета_дня(д.ситуація).зони


def _середня_ошатність(д, _речі):
    """K-MEN-38: етап дня приймає щабель `neat` — офіс без костюма, вечерю, побачення."""
    from ..під_день import смуги_нагоди

    return any(низ <= _ЩАБЕЛЬ["neat"] <= верх for низ, верх in (щаблі(с) for _, с in смуги_нагоди(д)))


# Де склад уже сказано й полу місця нема.
_день_костюма = будь(жалоба, _співбесіда, _весілля, _храм, _урочисто, місце_дня("office_corporate"), _вечірній_код,
                     сказала("письмовий_код", "business_formal", "cocktail", "semi_formal"))
_вуличне = назвала_стиль("streetwear", "sporty", "rock", "workwear", "outdoor")
_ПРОСТА_ПАРА = ("sneakers", "plimsolls")


def _мілітарі(д, речі):
    """K-MEN-60: він хоче робочого чи гірського стилю, або камуфляж просить чи вже має в образі."""
    if назвала_стиль("workwear", "outdoor")(д, речі):
        return True
    камуфляж = [р for р in речі if any(є_пункт(н.рисунки, "camouflage") for н in носії(р))]
    місця = [р.слот for р in речі]
    return bool(камуфляж) and (len(місця) == len(set(місця)) or any(_сам_обрав(р, д) for р in камуфляж))


_мало_інтересу = усі(не(тихо), будь(намір(*_СМІЛИВІ), _без_інтересу))

СЛОВА = (
    # Спільне для кожного образу.
    Слово("K-COMP-02",
          "One focus per look, her named piece first; lightest, brightest or shiniest where she wants the eye. Print, "
          "jewellery, bag and coarse texture keep one scale; accent colour is focus or comes twice."),
    Слово("K-REG-01",
          "One style leads, another is a quote; related or asked-for mixes: free.",
          _стиль_не_названо),
    Слово("K-VAR-01",
          "Looks differ in silhouette, colour idea or mood, not by bag; fit any formula to her words, colouring or goal.",
          запити=(СКЛАДАННЯ,)),
    Слово("K-CRA-03",
          "How it is worn shifts the look: tucked or buttoned is stricter, rolled sleeves or an open collar easier: at most one "
          "such gesture, toward her occasion.",
          усі(_вбрання_носять_по_різному, не(_строгий_день)), (РЕМОНТ, ОПИС), кому=ЖІНКА),
    # K-MEN-14: чоловікові — до двох жестів разом.
    Слово("K-CRA-03",
          "How it is worn shifts the look: tucked or buttoned is stricter; an open collar, rolled sleeves or turned-up hems "
          "easier: at most two of them, toward his occasion.",
          усі(_вбрання_носять_по_різному, не(_строгий_день)), (РЕМОНТ, ОПИС), кому=ЧОЛОВІК),
    Слово("K-CRA-03B",
          "A strict occasion: worn tucked and buttoned, and say so; no careless gesture.",
          усі(_вбрання_носять_по_різному, _строгий_день), (РЕМОНТ, ОПИС)),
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
          _у_гостях, кому=ЖІНКА),
    Слово("K-KOH-08",
          _гостю("As a guest: never smarter than whoever the day is for; no black suit with a black tie.",
                 "If he is a guest: never smarter than whoever the day is for; no black suit with a black tie."),
          _у_гостях, кому=ЧОЛОВІК),
    Слово("K-KOH-08B",
          _гостю("At a wedding, no white or ivory as the main colour unless the couple asks.",
                 "If she is a guest, no white or ivory as the main colour unless the couple asks."),
          усі(_у_гостях, _весілля), кому=ЖІНКА),
    # У ньому ж K-MEN-56 про гостя; наречений — окремо.
    Слово("K-KOH-08B",
          _гість_на_весіллі,
          усі(_у_гостях, _весілля), кому=ЧОЛОВІК),
    Слово("K-MEN-56",
          _нареченому,
          усі(_весілля, _його_день), кому=ЧОЛОВІК),
    Слово("K-OCC-01",
          "Funeral or mourning: dark, quiet colours, scarf and bag too; no shine near the face. Follow the family's custom; if "
          "she says the loss is distant or long past, this eases. Never question her timing.",
          жалоба, кому=ЖІНКА),
    Слово("K-OCC-01",
          "Funeral or mourning: dark suit, or dark blazer and trousers; white shirt, plain dark tie, closed shoes; no "
          "shine. The family's custom wins; a distant or old loss eases it. Never question his timing.",
          жалоба, кому=ЧОЛОВІК),
    Слово("K-OCC-01-CARD",
          "Funeral or mourning: follow the family's custom; if she says the loss is distant or long past, this eases. Never "
          "question her timing.",
          жалоба, (ОПИС,), кому=ЖІНКА),
    Слово("K-OCC-01-CARD",
          "Funeral or mourning: hat off in church and at the farewell. Follow the family's custom; a distant or old loss "
          "eases this. Never question his timing.",
          жалоба, (ОПИС,), кому=ЧОЛОВІК),
    Слово("T5-1",
          "Some services ask for a covered head, shoulders or arms, or other shoes. Follow what she or the hosts said; if nothing "
          "is said, offer a removable layer or a scarf.",
          _храм, кому=ЖІНКА),
    # K-MEN-57: у християнському храмі чоловік голови не покриває, а відкриває.
    Слово("T5-1",
          "A service: long trousers, covered shoulders, clean closed shoes; hat off in a Christian church, another faith "
          "has its own rule. Follow what he or the hosts said.",
          _храм, кому=ЧОЛОВІК),
    Слово("K-KOH-05",
          "White tie: floor length. Black tie: floor length or impeccable midi. Cocktail: knee to midi, heels or elegant shoes. "
          "Business formal: suit, restrained colours, closed shoes. Business casual: one tailored piece; smart casual: the same "
          "with refined shoes.",
          сказала("письмовий_код", *_КОДИ_ЗІ_СКЛАДНИКАМИ), кому=ЖІНКА),
    Слово("K-KOH-05",
          _частини_коду,
          _код_названо, кому=ЧОЛОВІК),
    Слово("K-MEN-10",
          "If this outfit lacks a part of the evening code, say which and offer hire; a black suit with a bow tie is not "
          "a dinner suit.",
          _вечірній_код, (ОПИС,), кому=ЧОЛОВІК),
    Слово("K-MEN-23",
          "A part of this code the pool lacks: name it in additions; no lookalike, such as a black blazer for a dinner "
          "jacket.",
          _вечірній_код, (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    # Основа дня, коли коду й стилю він не назвав.
    Слово("K-MEN-54",
          _робота_без_краватки,
          усі(_на_вибір_дня, _основа("робота")), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-MEN-55",
          "Interview or talk: one step above their daily wear. IT: dark jeans, shirt. Workshop: chinos, boots. Else navy or grey "
          "suit, white shirt, plain tie.",
          усі(_без_коду, не(жалоба), _співбесіда), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-MEN-58",
          _на_побачення,
          усі(_на_вибір_дня, _основа("побачення")), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-MEN-59",
          _вийти,
          усі(_на_вибір_дня, _основа("вихід")), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-MEN-45",
          "Beach: swim shorts to mid-thigh, over them a linen shirt or a polo; for town, hotel or dinner he changes into linen "
          "trousers or ordinary shorts.",
          усі(_на_вибір_дня, місце_дня("beach")), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    # K-MEN-68 із барвами K-MEN-16; одну мову образу (K-MEN-69) каже спільне K-REG-01.
    Слово("K-MEN-68",
          _буденна_основа,
          усі(_на_вибір_дня, _основа("буденне"), не(_непомітно)), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    # K-MEN-11 несе й `драбина.стеля_норми`; чоловікові слово каже ще, чим саме піднятись.
    Слово("K-MEN-11",
          "How smart it is, is not known: one step smarter, by a blazer or tie he can take off.",
          усі(_без_коду, _рівень_невідомий, будь(_вихід, місце_дня("conference", "school_parents_meeting")),
              не(_побачення), не(жалоба)),
          (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-MEN-13",
          "By day a black suit is for mourning or a code: take navy or charcoal. His own black one: white shirt, a tie in "
          "colour.",
          усі(_без_коду, будь(_робота, _співбесіда, _весілля), не(_вечір), не(жалоба),
              не(назвала_стиль("minimalism", "rock", "dramatic")), _чорний_костюм), (РЕМОНТ,), кому=ЧОЛОВІК),
    Слово("K-MEN-38",
          "Where a T-shirt is too plain and a shirt too much: a fine knit polo.",
          усі(погода("warm", "hot"), будь(_середня_ошатність, _побачення), не(_день_костюма), не(_вуличне),
              є("верх", "kind", "polo")), (СКЛАДАННЯ, ВИБІР), кому=ЧОЛОВІК),
    Слово("K-MEN-49",
          "If jeans, a shirt and trainers look plainer than this day, change the shoes first, to boots or loafers, not the top.",
          усі(будь(_середня_ошатність, _побачення, _вихід), не(_день_костюма), не(_вуличне), не(_кросівки_задано),
              не(лише_місця("cafe", "park", "walk")), не(місце_дня("office_creative")),
              є(("низ",), "kind", "jeans"), є("верх", "kind", "shirt"), є("взуття", "kind", *_ПРОСТА_ПАРА)),
          (РЕМОНТ,), кому=ЧОЛОВІК),
    Слово("K-MEN-36",
          "He sits long: a waist that neither presses nor slips, nothing bulky behind. If he said wheelchair: sleeves "
          "clear of the wheels, a wide or zipped leg.",
          _лише_сидить, (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-KOH-05B",
          "The host's words about dress win.",
          сказала("письмовий_код")),
    Слово("T5-5",
          "The invitation says festive: bring one colour of the season, as close to her palette as it comes.",
          сказала("письмовий_код", "festive")),
    Слово("K-GLV-02",
          "Evening gloves: the shorter the sleeve, the longer the glove; its edge must not stop at the elbow or the widest part of "
          "the arm.",
          вечірні_рукавички, кому=ЖІНКА),
    Слово("K-GLV-02",
          "Long evening gloves: the shorter the sleeve, the longer the glove; its edge must not stop at the elbow or the "
          "widest part of the arm.",
          _довгі_його_рукавички, кому=ЧОЛОВІК),
    Слово("K-KOH-10",
          "Two bare zones (legs, neckline, shoulders or back) suit an evening; by day or at work show one. If her hour is not "
          "said, say this look is for the evening or close one.",
          _понад_день, _НА_СКЛАДЕНОМУ, кому=ЖІНКА),
    Слово("K-KOH-10",
          "Two bare zones (legs, neckline, shoulders or back) suit an evening; by day or at work show one. If his hour is "
          "not said, say this look is for the evening or close one.",
          усі(_понад_день, lambda _д, речі: any(map(_відкриває_не_шортами, речі))), _НА_СКЛАДЕНОМУ, кому=ЧОЛОВІК),
    Слово("R-PC-05",
          "A colour by her face also signals: dark can read as authority, red draws attention. Use the signal only if it serves "
          "what she wants today.",
          будь(нагода("job_interview", "date", "formal_event", "celebration", "wedding_guest"),
               місце_дня("conference", "presentation"), сказала("письмовий_код"), _помітний_намір)),
    Слово("K-PUR-03",
          "She will dance: every look must let her step wide and raise her arms. Where stride or hold is unknown, do not "
          "claim the look allows it.",
          _танець_невідомо),
    Слово("T6-3.3",
          "If her shoes are trainers by need or her own choice, do not pull the rest into sportswear: build dressier pieces she "
          "likes around them, so that the shoes look chosen.",
          усі(_кросівки_задано, не(назвала_стиль("sporty", "streetwear", "outdoor")), не(нагода("sport")))),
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
          "Build at least half of the outfits mostly from items priced \"hers\", her own: start from her pieces that go "
          "together, and add a shop item only for a kind where none of hers is warm enough or goes with the look. Keep "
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
    Слово("K-MEN-67",
          "He wants to stay unnoticed: pieces he is used to, quiet colours, one new to him at most.",
          усі(_непомітно, _на_вибір_дня, не(будь(_весілля, _співбесіда, _храм))), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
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
          _хоче_стиль("classic"), кому=ЖІНКА),
    Слово("K-REG-10",
          "He wants classic: navy blazer, grey wool trousers, collared shirt, wool coat, leather shoes; precise fit; "
          "navy, grey, camel, white. No cargo or chunky trainers, no tie with a casual jacket.",
          _хоче_стиль("classic"), кому=ЧОЛОВІК),
    Слово("R-SYN-02",
          "Her style should last: large pieces whole in form, no arbitrary detail; trend only in one small piece.",
          _хоче_стиль("classic", "minimalism", "quiet luxury"), (СКЛАДАННЯ,)),
    Слово("K-REG-11",
          "She wants minimalism: few pieces, clean lines, smooth cloth, hardly any shine, at most one accent colour, but a "
          "clear difference in texture or lightness. No loud print, ruffles or sequins.",
          _хоче_стиль("minimalism"), кому=ЖІНКА),
    Слово("K-REG-11",
          "He wants minimalism: plain straight pieces in two or three colours, fine cloth, clean trainers or loafers; all "
          "black is fine. No logo or big print; if bland, change texture or silhouette.",
          _хоче_стиль("minimalism"), кому=ЧОЛОВІК),
    Слово("K-REG-12",
          "She wants preppy: navy, white, burgundy, hunter green; blazer, polo, cable knit, loafers, one or two such pieces among "
          "plain ones, never the whole uniform. No technical fabric, shapeless oversize or black as the base.",
          _хоче_стиль("preppy"), кому=ЖІНКА),
    Слово("K-REG-12",
          "He wants preppy: navy blazer, oxford shirt, chinos, cable or shetland knit, polo, loafers; navy, khaki, green, "
          "burgundy; stripe and check belong. Not the whole uniform; no technical fabric or all black.",
          _хоче_стиль("preppy"), кому=ЧОЛОВІК),
    Слово("K-REG-13",
          "She wants streetwear: trainers are the focus, a roomy top goes over a wide or a slim bottom, graphics and logos belong. "
          "No oxfords, pumps or classic coat over a hoodie unless declared.",
          _хоче_стиль("streetwear"), кому=ЖІНКА),
    Слово("K-REG-13",
          "He wants streetwear: hoodie or loose T-shirt, bomber or work jacket, wide trousers, retro or chunky trainers; "
          "logos and graphics belong. No oxfords, skinny jeans or classic coat unless he asks.",
          _хоче_стиль("streetwear"), кому=ЧОЛОВІК),
    Слово("K-REG-14",
          "She wants workwear: straight relaxed cut, no waist shaping, working pockets; denim, canvas, flannel or corduroy in "
          "indigo, khaki, brown, ecru or rust; solid shoes. No shine, silk, thin wool or pointed toes.",
          _хоче_стиль("workwear"), кому=ЖІНКА),
    Слово("K-REG-14",
          "He wants workwear: sturdy jacket, flannel or chambray, straight denim, heavy boots; roomy, wear may show; "
          "indigo, khaki, brown, ecru. No shine, pointed toe or suit wool.",
          _хоче_стиль("workwear"), кому=ЧОЛОВІК),
    Слово("K-REG-15",
          "She wants athleisure: a close bottom with a loose top or a full track suit, neutrals and one bright accent, technical "
          "trainers. Never heels; parka or puffer, not a wool coat. On a dressy occasion only one sporty piece.",
          _хоче_стиль("sporty"), кому=ЖІНКА),
    Слово("K-REG-15",
          "He wants city sport: two sporty pieces at most, the rest ordinary: hoodie or half-zip, straight joggers, plain "
          "trainers, neutral colours. A full track suit only if he asks; no racing print.",
          _хоче_стиль("sporty"), кому=ЧОЛОВІК),
    Слово("K-REG-16",
          "She wants romantic: soft drape, lace or satin, light powdery colours, a soft waist; size any flower to the other visible "
          "details. No chunky trainers, cargo or technical fabric.",
          _хоче_стиль("romantic"), кому=ЖІНКА),
    Слово("K-REG-16",
          "He wants romantic: a soft suit or wide trousers with one soft detail: silk shirt, open knit, embroidered "
          "flower; powder, cream, black. Pearls, skirt or ruffles only if he named them.",
          _хоче_стиль("romantic"), кому=ЧОЛОВІК),
    Слово("K-REG-17",
          "She wants boho: loose long layers, natural texture, earthy colours, several jewellery pieces; move or drop one only if it "
          "fights the accent she wants. No structured blazer, chrome shine or pointed toe.",
          _хоче_стиль("boho"), кому=ЖІНКА),
    Слово("K-REG-17",
          "He wants boho: linen shirt, loose trousers, suede, a leather bracelet, sandals or suede boots; sand, "
          "terracotta, olive; one embroidered or patterned piece. No technical fabric, stiff suit or fringe.",
          _хоче_стиль("boho"), кому=ЧОЛОВІК),
    Слово("K-REG-18",
          "She wants rock: dark colours, leather or denim, rough texture and heavy shoes lead. No pastel, silk, pumps or preppy "
          "neatness, and not every piece from the costume.",
          _хоче_стиль("rock"), кому=ЖІНКА),
    Слово("K-REG-18",
          "He wants rock: leather jacket, black or dark slim jeans, plain or band T-shirt, heavy boots; rips belong. "
          "Blacks of one depth or clearly apart; no big jacket over baggy jeans.",
          _хоче_стиль("rock"), кому=ЧОЛОВІК),
    Слово("K-REG-19",
          "She wants quiet luxury: fine material, precise fit, smooth texture, tone on tone in beige, cream, camel, navy, grey or "
          "white. No visible logo, synthetic shine, loud print or trend piece as the focus.",
          _хоче_стиль("quiet luxury"), кому=ЖІНКА),
    Слово("K-REG-19",
          "He wants quiet luxury: cashmere or fine knit, loose pleated trousers, a good coat, knit polo, loafers, a plain "
          "watch; dark and neutral tones, soft tailoring. No logo, shine or tight fit.",
          _хоче_стиль("quiet luxury"), кому=ЧОЛОВІК),
    Слово("K-REG-20",
          "She wants gorpcore: a roomy shell or fleece over a functional bottom, trail shoes, earthy colours and one signal accent. "
          "No tailoring, romantic pieces or pumps.",
          _хоче_стиль("outdoor"), кому=ЖІНКА),
    Слово("K-REG-20",
          "He wants gorpcore or techwear: shell, fleece, technical trousers, trail shoes, working layers; earthy or "
          "bright, for techwear matt black without cotton. No tailoring.",
          _хоче_стиль("outdoor"), кому=ЧОЛОВІК),
    Слово("K-REG-21",
          "She wants drama: structured lines, big scale, black and one strong accent; no pastel, small print or soft drape. "
          "On a low-contrast face use texture and scale, not black on white.",
          _хоче_стиль("dramatic"), кому=ЖІНКА),
    Слово("K-REG-21",
          "He wants drama: long asymmetric coat, wide or draped trousers, heavy shoes; shades and textures of black "
          "instead of colour. Through the whole look, not one such piece in a plain outfit.",
          _хоче_стиль("dramatic"), кому=ЧОЛОВІК),
    Слово("K-REG-22",
          "She wants Ukrainian ethno: one embroidered piece on a plain modern base; boho, classic or minimalist pieces go with it.",
          _хоче_стиль("ukrainian ethno"), (СКЛАДАННЯ,), кому=ЖІНКА),
    Слово("K-REG-22",
          "He wants Ukrainian ethno: one embroidered shirt on a plain modern base: jeans or chinos daily, dark classic "
          "trousers and leather shoes for a holiday; a soft open blazer, no tie.",
          _хоче_стиль("ukrainian ethno"), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-MEN-24",
          "The embroidered Ukrainian piece is this outfit's one focus: plain modern base, minimal other jewellery, no folk-costume "
          "set.",
          усі(_є_вишите_вбрання, не(жалоба)), (*_НА_СКЛАДЕНОМУ, ОПИС)),
    Слово("K-MEN-60",
          "Unless he serves: no regulation camouflage, insignia, shoulder boards or state emblems, nor copies; plain "
          "olive and khaki are fine. His own uniform or keepsake stays.",
          _мілітарі, кому=ЧОЛОВІК),
)
ПОЗНАЧКИ = (
    Позначка("K-KOH-06", "evening shine by day", _блиск_при("daylight")),
    Позначка("K-KOH-06", "evening shine if worn by day", _блиск_при(НЕВІДОМО)),
    Позначка("K-KOH-10", "two bare zones: for evening, not by day", _дві_зони, кому=ЖІНКА),
    Позначка("K-KOH-10", "two bare zones: for evening, not by day",
             lambda д, річ: _дві_зони(д, річ) and _відкриває_не_шортами(річ), кому=ЧОЛОВІК),
)
