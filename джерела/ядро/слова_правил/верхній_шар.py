"""Верхній шар: як його обирати за її зоною чи морозом і як носити (тема 11, тема 12 про жакет, K-WEA-02).

Що рахує код, тут не повторюють: краї, місце для светра й об'єм — `величини/{краї_шарів,шар_під_шаром}`, стан піл —
`величини/носіння_верхнього_шару`, черга за її зоною й примірка — `правила_речі/верхній_одяг`. Слова про носіння йдуть
туди, де образ уже складено й де відповідь може їх виконати: у ремонт і опис. Вибір образу не міняє, тож дістає лише те,
чим образи різняться (K-OUT-32, K-MEN-02). Опис радить лише те, що в образі є: шарфа чи пояса, якого нема, не називає.

Чоловікові (`кому`): пальта не підперезують і на плечі не накидають, двобортне носять застібнутим, а піджак веде вибір.
K-MEN-46 — разом із K-MEN-39 (рукав і комір сорочки під піджаком), K-MEN-43 (низ на гумці, карго) і другою половиною K-MEN-20
(куртка на піджак не йде); перша, довжина пальта, — у K-OUT-02. K-MEN-01 — разом із K-MEN-27: плечей кравець не переробить,
тож це одна порада про купівлю.
"""
from сценарій import МОРОЗНІ_СМУГИ, СИЛЬНИЙ_ВІТЕР

from .. import придатність
from ..величини import краї_шарів, шар_під_шаром
from ..мета_дня import мета_дня
from ..поверхні import може_мати_верхній_шар
from ..правила_речі.основа import розгорнути
from ..правила_речі.погода import прикраса_шиї
from ..річ import частини
from ..стать import ЖІНКА, ЧОЛОВІК
from . import ВИБІР, ОПИС, РЕМОНТ, РОЗМОВА, СКЛАДАННЯ, Позначка, Слово
from .нагода import _співбесіда
from .умови import (без_рисунка, будь, жалоба, запис, місце_дня, нагода, назвала_стиль, не, носії, певно, погода, сказала,
                    усі, є, є_пункт)

_ШАР = "верхній_шар"
# Поли розводять, коли тепла вистачає й так (K-OUT-01, K-OUT-32: «не мороз»; холод — застібнуто, `стан_піл`).
_М_ЯКО = погода("cool", "mild", "warm")
_ХОЛОД = погода("cold", *МОРОЗНІ_СМУГИ)
_ЛАЦКАНИ = ("lapels", "peak lapels")
_ВІДКЛАДНИЙ = (*_ЛАЦКАНИ, "shirt", "rounded fold-over")
_СТЬОБАНА = ("finely quilted", "puffer quilted")
# Верхній одяг: жакет, кардиган, жилет, кімоно й накидка — теж верхній шар, але не він.
_КУРТКИ = ("biker jacket", "bomber", "denim jacket", "windbreaker", "jacket", "shirt jacket")
_ДОВГІ = ("coat", "trench", "raincoat", "puffer", "parka", "fur coat", "shearling coat")
_ВЕРХНЄ = (*_ДОВГІ, *_КУРТКИ)
_СУКНІ_Й_СПІДНИЦІ = ("dress", "sundress", "shirt dress", "blazer dress", "sweater dress", "sheath dress", "slip dress", "skirt",
                     "skort")
_ПИШНИЙ_РУКАВ = ("puffed at top", "puffed throughout")
_ШИРОКИЙ_РУКАВ = (*_ПИШНИЙ_РУКАВ, "wide", "flared to wrist")
# K-MEN-02: тканини, з яких жакет буденний; фланель тут не названо: з неї шиють і костюми.
_БУДЕННА_ТКАНИНА = ("denim", "corduroy", "suede")
_ТРИКОТАЖ = ("fine jersey", "sweater knit", "sweatshirt fabric", "fleece")
# K-MEN-46: гладка костюмна тканина, з якою піджак — верх від костюма.
_КОСТЮМНА_ТКАНИНА = ("wool suiting", "smooth suiting")
_ВІД_КОСТЮМА = ("suit jacket", "dinner jacket")
# K-MEN-20: короткі куртки, з-під яких піджак визирає.
_КОРОТКІ_КУРТКИ = ("biker jacket", "bomber", "denim jacket", "windbreaker")
_ПІД_ПРОСТІБКОЮ = frozenset({"shoulders", "arms", "bust", "belly", "back", "hips"})


def _факт(д, поле):
    ситуація = д.ситуація
    факт = ситуація.сказала.get(поле) or ситуація.виведено.get(поле)
    return () if факт is None else розгорнути(факт.значення)


def _вітер(д, _речі=()):
    return СИЛЬНИЙ_ВІТЕР in _факт(д, "смуга_вітру")


def _зони(д):
    """Зони, від яких вона просила відвести погляд."""
    return мета_дня(д.ситуація).зони


def _просить_стегна(д, _речі):
    """K-OUT-39 для стегон додає ширини вгорі, тож мовчить, коли вона відводить погляд і від плечей."""
    return "hips" in _зони(д) and "shoulders" not in _зони(д)


def _просить_плечей(д, речі):
    """K-MEN-34, K-MEN-09: він сам хоче показати плечі або відводить погляд від стегон; широких плечей код не ховає."""
    return "shoulders" in мета_дня(д.ситуація).показати or _просить_стегна(д, речі)


def _просить_менше_об_єму(д, _речі):
    """K-OUT-25: простібка додає об'єму там, де її шар закриває зону, від якої вона відводить погляд."""
    return bool(_ПІД_ПРОСТІБКОЮ.intersection(_зони(д)))


def _хоче_лінії_талії(д, _речі):
    """Окремого слова «покажи талію» розмова не має: мета «лестити» — найближче, що вона каже сама."""
    return мета_дня(д.ситуація).мета == "flatter" and "belly" not in _зони(д)


def _хоче_довшої_лінії(д, _речі):
    return мета_дня(д.ситуація).вище and "bust" not in _зони(д)


def _шар(вимога):
    return lambda _д, речі: any(р.слот == _ШАР and вимога(р) for р in речі)


def _шар_чи_костюм(вимога):
    """Верхній шар — окремий або той, що в комплекті."""
    return lambda _д, речі: any(ч.слот == _ШАР and вимога(ч) for р in речі for ч in частини(р) or (р,))


def _свій_короткий(д, речі):
    """K-MEN-02: крамниця шиє короткий жакет таким за задумом, тож куцим буває лише власний."""
    return _шар_чи_костюм(_короткий_жакет)(д, [р for р in речі if р.чия is not None])


def _на(місця, вимога):
    return lambda _д, речі: any(р.слот in місця and вимога(р) for р in речі)


def _зріст_відомий(д, _речі):
    """Її зріст відомий: межі високої й невисокої корпус лишає спірними, тож числа слово не каже."""
    return isinstance(д.профіль, dict) and bool(д.профіль.get("зріст"))


def _без_шарфа(_д, речі):
    return not any(р.слот == "шарф" for р in речі)


def _є_пояс(річ):
    """Чи є в речі свій пояс: так, ні, None."""
    відповідь = запис(річ)["own belt.is"].є("none")
    return None if відповідь is None else not відповідь


def _пальто(річ):
    """K-OUT-02: пальто чи тренч, а інший верхній одяг — коли сягає середини стегна."""
    return певно(річ, "kind", "coat", "trench") or (
        певно(річ, "kind", *_ДОВГІ) and запис(річ)["hem"].від("mid-thigh") is True)


def _довге_гладке(річ):
    """K-OUT-10: однобортне пальто нижче коліна без рисунка, пояса, стьобання, лінії талії, лацканів, капюшона й хутра на
    комірі — одне суцільне полотно. «Довге» корпус лишає без числа."""
    з = запис(річ)
    return (_пальто(річ) and певно(річ, "closure.front", "single-breasted") and без_рисунка(річ) and _є_пояс(річ) is False
            and з["hem"].від("below knee") is True and з["collar.type"].є(*_ЛАЦКАНИ, "shawl", "hood", "fur") is False
            and з["surface"].є(*_СТЬОБАНА) is not True and з["waistline"].є("none") is not False)


def _свій_шар_сперечається(д, речі):
    """K-OUT-11: край її власного пальта збігся чи майже збігся з подолом під ним (K-OUT-03) або це випадок самого
    корпусу — пальто до середини стегна над міді, — а замінити його нічим."""
    свої = {р.ід: р for р in речі if р.слот == _ШАР and р.чия is not None}
    if not свої:
        return False
    if any(іди[0] in свої for _, іди in краї_шарів.виміряти(речі, д, вдягнено=д.вдягнено).близькі):
        return True
    міді = any(р.слот in ("сукня", "низ") and певно(р, "kind", *_СУКНІ_Й_СПІДНИЦІ) and запис(р)["hem"].від("below knee")
               and запис(р)["hem"].до("below calf") for р in речі)
    return міді and any(певно(р, "kind", *_ВЕРХНЄ) and "mid-thigh" in запис(р)["hem"].слова for р in свої.values())


def _плащ_із_пряжкою(річ):
    return певно(річ, "kind", "trench") and _є_пояс(річ) is True and певно(річ, "own belt.type", "buckle")


def _м_який_пояс(річ):
    """K-OUT-19: пальто чи плащ із поясом-зав'язкою: пряжки нема, а кінці розстебнутого пальта висять."""
    return (певно(річ, "kind", "coat", "trench", "raincoat") and _є_пояс(річ) is True
            and певно(річ, "own belt.type", "tie"))


def _двобортне(пояс):
    """K-OUT-35: двобортний шар, чий пояс `пояс(річ)` — чи його нема."""
    return _шар(lambda р: певно(р, "closure.front", "double-breasted") and пояс(р))


def _висока_стійка(річ):
    """K-OUT-13: комір, що сам закриває шию; нижчої стійки ні закрити доверху, ні підняти."""
    return певно(річ, "collar.type", "stand", "turtleneck") and певно(річ, "collar.height", "to chin")


def _подовжує_шию(річ):
    """K-OUT-13: комір-стійка; K-OUT-12: поли, що сходяться нижче грудей, — глибокий V."""
    return певно(річ, "collar.type", "stand") or запис(річ)["closure.top point"].від("under bust") is True


def _стьобане(річ):
    return певно(річ, "surface", *_СТЬОБАНА)


def _об_ємне_без_талії(річ):
    """K-OUT-26: пуховик чи інша об'ємна верхня річ, у якої нема ні пояса, ні лінії талії."""
    return (певно(річ, "kind", *_ВЕРХНЄ) and (_стьобане(річ) or певно(річ, "fit.top", "voluminous"))
            and певно(річ, "waistline", "none") and _є_пояс(річ) is False)


def _наповнювач(*названо):
    """K-OUT-27: стьобаний верхній шар, чий наповнювач крамниця каже одним із `названо`; без них — не каже зовсім.

    Стилістка наповнювача з фото не вгадує, тож відповідь тут — лише факт крамниці: названий ним самим чи волокном складу.
    Шар без підкладки наповнювача не має: стьобані в нього лише вставки."""
    def так(річ):
        if not _стьобане(річ) or not певно(річ, "kind", *_ВЕРХНЄ, "vest"):
            return False
        крамниця = запис(річ).крамниця
        if названо:
            return крамниця.наповнювач in названо
        return (крамниця.наповнювач is None and крамниця.підкладка != "none"
                and all(в.частина != "filling" for в in крамниця.склад))
    return так


def _тримає_пояс(річ):
    """K-OUT-08: пальто чи куртку закриває пояс — самий чи на запаху, хоч би там був ще ґудзик, — і светр під них лізе."""
    чим = запис(річ)["closure.with"]
    return (певно(річ, "kind", *_ВЕРХНЄ) and _є_пояс(річ) is True and "chunky sweater" in запис(річ)["fits under"].слова
            and (певно(річ, "closure.front", "wrap") or чим.знаємо and set(чим.слова) <= {"belt", "tie"}))


def _вузький_шар(річ):
    """K-OUT-32: рукав вузький, а стан тілом або пускає під себе лише топ."""
    return певно(річ, "sleeve volume", "narrow", "straight") and (
        певно(річ, "fit.top", "fitted") or певно(річ, "fits under", "only a tank or cami"))


def _пишний_рукав(річ):
    """K-OUT-32: рукав пишний або широкий чи розширений і зібраний — ліхтарик, присборений у манжет."""
    return певно(річ, "sleeve volume", *_ПИШНИЙ_РУКАВ) or (
        певно(річ, "sleeve volume", *_ШИРОКИЙ_РУКАВ) and є_пункт(запис(річ).деталі, "gathers", where=("sleeve", "cuff")))


def _накинути_можна(річ):
    """K-OUT-33: на плечах тримається пальто чи жакет із вшивним рукавом і відкладним коміром; м'яке й пуховик — ні."""
    return (певно(річ, "kind", "coat", "trench", "blazer") and певно(річ, "shoulder", "natural", "padded")
            and певно(річ, "collar.type", *_ВІДКЛАДНИЙ) and not певно(річ, "holds shape", "drapes") and not _стьобане(річ))


def _жакет(річ):
    return певно(річ, "kind", "blazer") and певно(річ, "collar.type", *_ЛАЦКАНИ)


def _короткий_жакет(річ):
    """K-MEN-02: жакет до найширшого місця стегон чи вище або без записаного краю; край, який запис бачить і на
    талії, — укорочений за задумом."""
    край = запис(річ)["hem"]
    return _піджак(запис(річ)) and край.до("waist") is not True and "waist" not in край.слова and (
        not край.знаємо or край.до("widest hips") is True)


def _буденний_жакет(річ):
    """K-MEN-02: жорстка будова й гостре плече чужі жакетові з буденної тканини; м'який і зі спущеним плечем уже такий."""
    плече = запис(річ)["shoulder"].слова
    return (_піджак(запис(річ)) and "padded" in плече and "dropped" not in плече
            and "holds" in запис(річ)["holds shape"].слова
            and not є_пункт(запис(річ).матеріали, *_КОСТЮМНА_ТКАНИНА, where=("outside",)) and є_пункт(запис(річ).матеріали, *_БУДЕННА_ТКАНИНА, where=("outside",)))


def _сорочка_з_довгим_рукавом(річ):
    """Ткана сорочка: трикотажний комір і рукав K-MEN-06 виймає."""
    з = запис(річ)
    return (певно(річ, "kind", "shirt", "blouse", "tunic") and певно(річ, "collar.type", "shirt")
            and з["sleeve"].від("wrist") is True and not є_пункт(з.матеріали, *_ТРИКОТАЖ, where=("outside",)))


def _заправлена(д, річ, речі):
    """Чи заправлена вона в низ; None — не знаємо. Складений образ мовчить про видимий край, а схованим зве і заправлений, і
    той, що під верхнім шаром: під шаром і доки образу нема, каже крій."""
    if д.вдягнено:
        if (д.вдягнено.get(річ.ід) or {}).get("hem_visible") != "no":
            return False
        if not any(може_мати_верхній_шар(р) for р in речі):
            return True
    край = запис(річ)["shirt hem"]
    return False if край.є("to wear out") is True else True if край.є("to tuck in") is True else None


def _сорочка_до_застібання(д, річ, речі):
    """K-MEN-06: сорочка, яку застібають під шию й на зап'ястку. Курортний комір, запонки, вільна навипуск і та, що
    спереду не розстібається, — поза правилом."""
    з = запис(річ)
    return (річ.слот == "верх" and з["kind"].є("shirt", "blouse", "tunic", "shirt jacket") is True
            and з["kind"].є("shirt jacket") is not True
            and з["collar.type"].є("shirt", "stand") is True and з["collar.type"].є("camp") is not True
            and з["sleeve"].від("wrist") is True and not є_пункт(з.матеріали, *_ТРИКОТАЖ, where=("outside",))
            and з["closure.front"].є("does not open") is not True and з["closure.top point"].до("upper chest") is not False
            and з["shirt cuff"].є("for cufflinks") is not True
            and not (з["fit.top"].від("loose") is True and _заправлена(д, річ, речі) is False))


def _посадка_сорочки(д, речі):
    """K-MEN-06: шва на краю плеча не радять спущеному плечу, запас на стегнах — лише тій, що прилягає й
    певно заправлена."""
    сорочки = [р for р in речі if _сорочка_до_застібання(д, р, речі)]
    шов = " seams sit on the shoulder edge," * all(
        запис(р)["shoulder"].є("natural", "padded") is not False for р in сорочки)
    стегна = "; room at the hips keeps it tucked" * any(
        запис(р)["fit.top"].є("fitted") is True and _заправлена(д, р, речі) is True for р in сорочки)
    return (f"A shirt fits when two fingers go inside the closed collar,{шов} the front does not gape seated, snug cuffs "
            f"hold sleeves slightly longer than the arm; if only the neck is tight, another fit or brand{стегна}.")


def _піджак(з):
    """Вид чоловічої таблиці каже це сам; спільне «blazer» — лише з лацканами."""
    return (з["kind"].є("tailored jacket", *_ВІД_КОСТЮМА) is True
            or з["kind"].є("blazer") is True and з["collar.type"].є(*_ЛАЦКАНИ) is True)


def _піджаки(речі):
    """Записи піджаків серед речей — окремих і тих, що в костюмі."""
    return [н for р in речі for н in носії(р) if _піджак(н)]


def _від_костюма(з):
    """K-MEN-46: верх від костюма — за видом; запис спільної таблиці такого виду не мав, тож там каже гладка тканина."""
    вид = з["kind"].є(*_ВІД_КОСТЮМА)
    return вид is True or (вид is None and _піджак(з)
                           and є_пункт(з.матеріали, *_КОСТЮМНА_ТКАНИНА, where=("outside",)))


def _відкриває_сідниці(д, річ):
    """K-MEN-03: піджак певно до кісток таза; коротший, до талії, і в стилі dramatic — вкорочений за задумом."""
    край = запис(річ)["hem"]
    return (not назвала_стиль("dramatic")(д, ()) and _піджак(запис(річ)) and край.до("waist") is not True
            and край.до("hip bones") is True)


# K-MEN-46: сюди джинсів не вдягають зовсім, тож і піджака до них не радимо.
_БЕЗ_ДЖИНСІВ = будь(
    жалоба, нагода("wedding_guest", "formal_event"), місце_дня("office_corporate", "wedding", "opera_premiere", "fine_dining"),
    сказала("письмовий_код", "white_tie", "black_tie", "creative_black_tie", "black_tie_optional", "business_formal",
            "cocktail", "semi_formal", "festive"))


def _костюмний_із_джинсами(_д, речі):
    return any(певно(р, "kind", "jeans") for р in речі) and any(_від_костюма(запис(р)) for р in речі)


def _літня_сорочка_під_піджаком(_д, речі):
    """K-MEN-39: під піджаком ткана сорочка, чий рукав не сягає ліктя або комір курортний."""
    return bool(_піджаки(речі)) and any(
        певно(р, "kind", "shirt") and (запис(р)["sleeve"].до("above elbow") is True or певно(р, "collar.type", "camp"))
        for р in речі)


def _буденний_низ(з):
    """K-MEN-43: карго, джогери й пояс на самій гумці; шнурок поруч зі шльовками класичних штанів не псує."""
    тримає = з["trousers held by"]
    return (з["kind"].є("joggers") is True or є_пункт(з.деталі, "cargo pocket")
            or тримає.є("elastic or drawstring") is True and тримає.є("belt loops") is not True)


def _буденний_низ_до_піджака(_д, речі):
    return bool(_піджаки(речі)) and any(р.слот == "низ" and _буденний_низ(запис(р)) for р in речі)


def _комір_на_ґудзиках(_д, речі):
    """K-MEN-06: без краватки під піджаком комір на ґудзиках не падає під лацкани."""
    return (bool(_піджаки(речі)) and not any(певно(р, "kind", "necktie", "bow tie") for р in речі)
            and any(р.слот == "верх" and певно(р, "collar.type", "button-down") for р in речі))


def _куртка_на_піджак(д, речі):
    """K-MEN-20: у мороз куртку поверх костюма вдягають заради тепла. Просту куртку судить край: до стегон — коротка."""
    return (д.погода not in МОРОЗНІ_СМУГИ and bool(_піджаки(речі))
            and any(р.слот == _ШАР and (
                певно(р, "kind", *_КОРОТКІ_КУРТКИ)
                or певно(р, "kind", "jacket", *_КОРОТКІ_КУРТКИ) and запис(р)["hem"].до("widest hips") is True) for р in речі))


def _светр_до_піджака(види, *товщина):
    """K-MEN-41: чи є серед речей і піджак, і такий светр. Де день просить костюма чи краватки, светр їх не заступає."""
    def обоє(_д, речі):
        return bool(_піджаки(речі)) and any(
            р.слот == "верх" and певно(р, "kind", *види) and (not товщина or певно(р, "thickness", *товщина)) for р in речі)
    return усі(обоє, не(_БЕЗ_ДЖИНСІВ), не(_співбесіда))


_ПІДЖАК = ((усі(_костюмний_із_джинсами, не(_БЕЗ_ДЖИНСІВ)), "with jeans a textured tailored jacket, not a suit jacket"),
           (усі(_буденний_низ_до_піджака, не(назвала_стиль("streetwear", "sporty"))), "no elastic waist or cargo pockets"),
           (_літня_сорочка_під_піджаком, "under it a long-sleeved shirt, no camp collar"),
           (усі(_комір_на_ґудзиках, не(_БЕЗ_ДЖИНСІВ), не(_співбесіда)), "with no tie a button-down collar stays under the lapels"),
           (_куртка_на_піджак, "over it a coat, no short jacket"),
           (_светр_до_піджака(("sweater",), "thick"), "a chunky sweater replaces it"),
           (_светр_до_піджака(("fine roll-neck",)), "a fine roll-neck stands in for shirt and tie"))


def _про_піджак(д, речі):
    """Лише те, що ці речі дають зробити не так."""
    return f"His blazer: {'; '.join(слова for умова, слова in _ПІДЖАК if умова(д, речі))}."


def _застібає_піджак(_д, речі):
    """K-MEN-26: однобортний піджак на сорочці чи з костюма; буденний на футболці можна й не застібати, а над низькою
    посадкою його носять розстебнутим (K-MEN-08)."""
    return (any(н["closure.front"].є("single-breasted") is True for н in _піджаки(речі))
            and any(р.слот == "комплект" or _сорочка_з_довгим_рукавом(р) for р in речі)
            and not any(певно(р, "rise", "low") for р in речі))


def _не_вміщає(д, речі):
    """K-OUT-06: під застебнутим шаром річ, яка в нього не влазить."""
    вимір = шар_під_шаром.виміряти(речі, д, вдягнено=д.вдягнено)
    return any(код == шар_під_шаром._ТІСНО for код, *_ in вимір.заяви)


_ПИШНИЙ_ПІД_ВУЗЬКИМ = усі(_на(("верх", "сукня"), _пишний_рукав), _шар(_вузький_шар))
_ДОВГЕ_ГЛАДКЕ = усі(_без_шарфа, _шар(_довге_гладке))


def _легкий_шарф(д, речі):
    """K-WEA-08: серед речей є шарф, який цього холодного дня лише прикрашає."""
    return д.погода in придатність.ТЕПЛО_СМУГИ and any(прикраса_шиї(р, д.погода) for р in речі)


def _тепло_першим(д):
    if д.погода in МОРОЗНІ_СМУГИ:
        return ("In frost the coat is the outfit: choose a warm coat worn closed and warm boots first. Add a hat, warm scarf or "
                "gloves where she spends real time outdoors, or where they make the look; door to door she can do "
                "without. Warmth, not proportion, sets the coat's length; a light scarf only decorates.")
    return "In the cold a light scarf only decorates: where her neck needs cover take a warm one."


_ТАЛІЯ = усі(_хоче_лінії_талії, _шар(_об_ємне_без_талії))

СЛОВА = (
    # K-WEA-02 з K-WEA-08 і K-OUT-01: у холод шарф — тепло, а не прикраса; у мороз довжину пальта вирішує теж воно.
    Слово("K-WEA-02", _тепло_першим, усі(будь(погода(*МОРОЗНІ_СМУГИ), _легкий_шарф), _шар(lambda р: True)), (СКЛАДАННЯ,)),
    Слово("K-OUT-39", "She wants less focus on her hips: outerwear with defined shoulders, a wide collar or fur trim at the "
          "neck balances them.",
          усі(_просить_стегна, _шар(lambda р: True)), кому=ЖІНКА),
    Слово("K-OUT-39", "He wants his shoulders to lead or less focus on his hips: a coat or blazer with a set-in, lightly padded "
          "shoulder, not a raglan, over straight, darker trousers.",
          усі(_просить_плечей, _шар(lambda р: True)), кому=ЧОЛОВІК),
    # Розмір секцій каже опис речі, який стилістка бачить; напрям стьожки корпус лишає спірним. Вужчі секції стискають
    # наповнювач (K-OUT-17), тож тепло перше.
    Слово("K-OUT-25", "She wants less focus on an area this layer covers: among quilted coats warm enough for the day, narrow "
          "sections add less volume than big puffy ones.",
          усі(_просить_менше_об_єму, _шар(_стьобане)), (СКЛАДАННЯ, РЕМОНТ, ВИБІР)),
    # Межу холоду K-OUT-02 бере з K-OUT-01: у мороз довжину вирішує тепло. М'якшої погоди верхній шар — не пальто.
    Слово("K-OUT-02", "Coat hem by height: petite, short, mid-thigh for warmth; average, just above the knee; tall, below it, "
          "waisted, not belted.",
          усі(погода("cold", "cool"), _зріст_відомий, _шар(_пальто)), (СКЛАДАННЯ,), кому=ЖІНКА),
    Слово("K-OUT-02", "His handiest coat ends just above the knee and is longer than the blazer under it.",
          усі(погода("cold", "cool"), _шар(_пальто)), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-OUT-10", "A long plain single-breasted coat worn closed can look like one heavy block: break it with a scarf, a "
          "visible collar or an open front.", усі(_М_ЯКО, _ДОВГЕ_ГЛАДКЕ), (РЕМОНТ,)),
    Слово("K-OUT-10-CARD", "A long plain single-breasted coat worn closed can look like one heavy block: advise wearing it open.",
          усі(_М_ЯКО, _ДОВГЕ_ГЛАДКЕ), (ОПИС,)),
    # У холод пальто застебнуте, тож шарф чи комір називають ще до складання: у пулі шарфи є, і їхня присутність слова не знімає.
    Слово("K-OUT-10.cold-COMPOSE", "Break a long plain coat worn closed with a scarf or a visible collar.", усі(_ХОЛОД, _шар(_довге_гладке)), (СКЛАДАННЯ,)),
    Слово("K-OUT-10.cold", "This long plain coat closed can look like one heavy block: break it with a scarf or a "
          "visible collar.", усі(_ХОЛОД, _ДОВГЕ_ГЛАДКЕ), (РЕМОНТ,)),
    # Пальто лишається, міняється носіння: тож слово дістає й картка.
    Слово("K-OUT-11", "The hem under her own coat cuts the line: keep the coat, worn open or belted tightly at the waist.",
          усі(_М_ЯКО, _свій_шар_сперечається), (РЕМОНТ, ОПИС), кому=ЖІНКА),
    Слово("K-OUT-11", "The hem under his own coat cuts the line: keep the coat, worn open.",
          усі(_М_ЯКО, _свій_шар_сперечається, не(_двобортне(lambda р: True))), (РЕМОНТ, ОПИС), кому=ЧОЛОВІК),
    Слово("K-OUT-11.cold", "The hem under her own coat cuts the line: keep the coat, closed and belted tightly at the waist.",
          усі(_ХОЛОД, _свій_шар_сперечається), (РЕМОНТ,), кому=ЖІНКА),
    Слово("K-OUT-11.cold", "The hem under his own coat cuts the line: keep the coat, closed, and take a shorter layer under it.",
          усі(_ХОЛОД, _свій_шар_сперечається), (РЕМОНТ,), кому=ЧОЛОВІК),
    Слово("K-OUT-11.cold-CARD", "The hem under her own coat cuts the line: advise belting it tightly at the waist, closed.",
          усі(_ХОЛОД, _свій_шар_сперечається, будь(є("пояс"), _шар(lambda р: _є_пояс(р) is True))), (ОПИС,), кому=ЖІНКА),
    Слово("K-OUT-13", "The high collar of this outer layer already shields the neck from the wind: close it to the top, and "
          "skip the scarf or keep it thin.",
          усі(_вітер, _шар(_висока_стійка)), (РЕМОНТ, ОПИС)),
    # Вітер день знає лише з її слів: без нього кажемо м'якше. Подовження — лише за її метою і не проти грудей (K-OUT-12).
    Слово("K-OUT-13.calm", "This high collar covers the neck: a scarf is optional.",
          усі(_ХОЛОД, не(_вітер), _шар(_висока_стійка)), (ОПИС,)),
    # Друге — вихід «шия» з K-OUT-12: глибший V відкриває й подовжує її.
    Слово("K-OUT-13.longer", "For her longer line: a stand collar or deep open V lengthens the neck.",
          усі(_хоче_довшої_лінії, _шар(_подовжує_шию)), (СКЛАДАННЯ, ОПИС)),
    Слово("K-OUT-19", "Knot the trench belt rather than buckling it; worn open, tie it at the back.",
          усі(_М_ЯКО, _шар(_плащ_із_пряжкою)), (ОПИС,)),
    Слово("K-OUT-19.cold", "Knot the trench belt rather than buckling it.", усі(_ХОЛОД, _шар(_плащ_із_пряжкою)), (ОПИС,)),
    Слово("K-OUT-19.tie", "If this coat is worn open, its belt ties at the back.", усі(_М_ЯКО, _шар(_м_який_пояс)), (ОПИС,)),
    Слово("K-OUT-26", "This bulky layer has no waist: put a belt over it, unless the padding is very thick, or wear it open for "
          "a longer, narrower line.", усі(_М_ЯКО, _ТАЛІЯ), (РЕМОНТ,), кому=ЖІНКА),
    Слово("K-OUT-26-CARD", "This bulky layer has no waist: advise wearing it open for a longer, narrower line.",
          усі(_М_ЯКО, _ТАЛІЯ), (ОПИС,), кому=ЖІНКА),
    Слово("K-OUT-26.cold", "This bulky layer has no waist: put a belt over it, unless the padding is very thick.",
          усі(_ХОЛОД, _ТАЛІЯ), (РЕМОНТ,), кому=ЖІНКА),
    Слово("K-OUT-26.cold-CARD", "This bulky layer has no waist: advise her belt over it, unless the padding is very thick.",
          усі(_ХОЛОД, _ТАЛІЯ, є("пояс")), (ОПИС,), кому=ЖІНКА),
    Слово("K-OUT-29", "Optional: turn the collar up for warmth and a livelier look.",
          усі(будь(_ХОЛОД, погода("cool", "mild")), _без_шарфа,
              _шар(lambda р: певно(р, "kind", *_ВЕРХНЄ) and певно(р, "collar.type", *_ВІДКЛАДНИЙ))),
          (ОПИС,)),
    Слово("K-OUT-32", "Puffy sleeves do not fit into this slim outer layer: take a roomier one or a cape.",
          _ПИШНИЙ_ПІД_ВУЗЬКИМ, (РЕМОНТ, ВИБІР), кому=ЖІНКА),
    Слово("K-OUT-32", "Full sleeves do not fit into this slim outer layer: take a roomier one or a thinner top.",
          _ПИШНИЙ_ПІД_ВУЗЬКИМ, (РЕМОНТ, ВИБІР), кому=ЧОЛОВІК),
    Слово("K-OUT-33", "What is under this layer does not fit its sleeves or body: it can be draped over the shoulders for a "
          "short, mild transfer; a double-breasted one holds best.",
          усі(_М_ЯКО, будь(_ПИШНИЙ_ПІД_ВУЗЬКИМ, _не_вміщає), _шар(_накинути_можна)), (РЕМОНТ, ОПИС), кому=ЖІНКА),
    Слово("K-OUT-33", "What is under this layer does not fit it: a roomier layer or a thinner top, not a coat draped over his "
          "shoulders.", усі(_М_ЯКО, _не_вміщає), (РЕМОНТ,), кому=ЧОЛОВІК),
    Слово("K-OUT-35", "This double-breasted layer can be worn open only with its belt taken off; otherwise fasten it.",
          усі(_М_ЯКО, не(_вітер), _двобортне(lambda р: _є_пояс(р) is True)), (ОПИС,), кому=ЖІНКА),
    Слово("K-OUT-35.beltless", "This double-breasted layer has no belt, so it may also be worn open.",
          усі(_М_ЯКО, не(_вітер), _двобортне(lambda р: _є_пояс(р) is False)), (ОПИС,), кому=ЖІНКА),
    Слово("K-OUT-35", "This double-breasted layer is worn fastened: he undoes it only when he sits.",
          усі(_М_ЯКО, _двобортне(lambda р: True)), (ОПИС,), кому=ЧОЛОВІК),
    # K-OUT-27: «пуховик» у назві ще не означає пуху; засвідчений пух слова не потребує.
    Слово("K-OUT-27", "The shop does not say what fills this quilted layer: say so, never call it down, whatever its name.",
          _шар(lambda р: р.з_крамниці and _наповнювач()(р)), (ОПИС,)),
    Слово("K-OUT-27.hers", "What fills this quilted layer of hers is not known: do not call it down unless she did, and say "
          "nothing about its filling or a shop.", _шар(lambda р: not р.з_крамниці and _наповнювач()(р)), (ОПИС,)),
    Слово("K-OUT-27.synthetic", "This quilted layer's filling is synthetic, not down.",
          _шар(_наповнювач("synthetic")), (ОПИС,)),
    # K-OUT-08: припуск міняє пояс, а не ґудзики; у холод під нього лізе товстий светр.
    Слово("K-OUT-08", "Belt this coat looser over a thick jumper, drawn in over a thin one.", усі(_ХОЛОД, _шар(_тримає_пояс)), (РЕМОНТ, ОПИС)),
    # K-OUT-43 до розміру (K-OUT-42, `розмова`): довжину кравець лише забирає.
    Слово("K-OUT-43", "Unsure of a coat's or sleeve's length: the longer one, since it can be shortened but hardly lengthened "
          "(not a puffer, fur or shearling).", запити=(РОЗМОВА,)),
    Слово("K-MEN-02", "If this blazer looks short, its high button and short lapels are one fault, not three: a longer "
          "length size or another model, since a tailor cannot lengthen it.",
          _свій_короткий, (РЕМОНТ, ВИБІР, ОПИС)),
    Слово("K-MEN-02.casual", "On this casual cloth a stiff, sharp-shouldered build looks borrowed: prefer a softer blazer.", _шар_чи_костюм(_буденний_жакет), (РЕМОНТ, ВИБІР)),
    Слово("K-MEN-06", _посадка_сорочки, lambda д, речі: any(_сорочка_до_застібання(д, р, речі) for р in речі), (ОПИС,), з_речей=True),
    Слово("K-MEN-04", "Show a strip of shirt cuff under the blazer, jacket sleeve at the wrist bone or pushed up; "
          "collar points under the lapels unless out on purpose.",
          усі(_шар(_жакет), _на(("верх",), _сорочка_з_довгим_рукавом)), (ОПИС,)),
    Слово("K-MEN-08", "A blazer's button meets a mid or high waistband; over a low rise wear it open.",
          усі(_шар(_жакет), _на(("низ",), lambda р: певно(р, "rise", "low"))),
          (СКЛАДАННЯ, РЕМОНТ, ОПИС)),
    Слово("K-MEN-46", _про_піджак, будь(*(умова for умова, _ in _ПІДЖАК)), (СКЛАДАННЯ, РЕМОНТ), з_речей=True,
          кому=ЧОЛОВІК),
    Слово("K-MEN-26", "His blazer: the button at the waist is fastened when he stands, the lowest one never, all undone when he "
          "sits.", _застібає_піджак, (ОПИС,), кому=ЧОЛОВІК),
    # Його репліки день ще не знає, коли складається запит розмови: чи порада до речі, вирішує модель.
    Слово("K-MEN-01", "Buying his blazer: shoulders first, then collar, chest, length. A tailor alters sleeve, waist, hem a "
          "little, never shoulders, length, rise. First suit: plain navy wool, single-breasted.", запити=(РОЗМОВА,), кому=ЧОЛОВІК),
    Слово("K-MEN-28", "His blazer goes by chest, trousers by waist; S, R, L is height. A European size is half "
          "his chest in cm, a British or US one all of it in inches; if unclear, ask. Compare with his own blazer that fits.",
          запити=(РОЗМОВА,), кому=ЧОЛОВІК),
)

ПОЗНАЧКИ = (
    Позначка("K-MEN-03", "ends above his seat", _відкриває_сідниці, кому=ЧОЛОВІК),
)
