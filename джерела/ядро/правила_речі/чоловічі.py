"""Чоловічі правила корпусу (тема 12) про одну річ проти його дня, мети й стилю. Усі м'які: корпус радить (`default`), тож
«не» лише ставить річ нижче в черзі (`М_ЯКІ`), і тільки там, де запис каже ваду певно. Річ, яку він сам назвав, ознаку,
якої просив, і названий ним стиль, де вада — мова стилю, правило пропускає.

- K-MEN-03 — піджак закриває сідниці: край, що певно на кістках стегон, — нижче. Куртки й навмисно вкорочені, до талії,
  моделі не чіпає.
- K-MEN-13 — чорний костюм удень: на роботу, співбесіду й денне весілля темно-синій і сірий вище. Вечір, прощання, вечірній
  код і власний костюм його приймають. Окремий чорний піджак — лише від костюма чи смокінга: за видом, а де запис виду не
  розрізняє — за костюмною тканиною.
- K-MEN-30 — живіт, від якого він просить відвести погляд: вузькі до низу штани й велика клітинка чи інший великий рисунок
  усім верхом. Край куртки й посадку судять K-FIT-03-M і K-FIT-04, облиплу тканину й окремий мотив — K-MAT-06 і R-PRN-07.
- K-MEN-42 — джинси цілі й не вузькі; потертість — вада, лише коли вона головне, що видно: звичайне
  вибілювання запис теж зве «distressed».
- K-MEN-43 — штани-карго — до буденного: не на роботу, вечерю чи подію.
- K-MEN-44 — шорти без карго-кишень; не на роботу, у театр, у храм, на прощання й на урочисту подію.
- K-MEN-47 — джогери не на роботу, вечерю чи подію; де запис вагається між ними й звичайними штанами, вирішує зібраний низ
  чи спортивна тканина; спортивний костюм — лише для спорту, дому й на його прохання.
- K-MEN-53 — гладка підошва ковзає на мокрому. Сніг і мороз судить K-WEA-06.

Складник названого дрес-коду (K-MEN-10) — вісь K-KOH-05 (`дрес_код`)."""
from ..драбина import вечір
from ..поняття import НЕВІДОМО
from ..стать import ЧОЛОВІК
from .відкритість import ВІДКРИТІ_КОДИ, ДІЛОВІ_МІСЦЯ, ДІЛОВІ_НАГОДИ
from .дрес_код import ЗІБРАНИЙ_НИЗ, СПОРТИВНА_ТКАНИНА
from .основа import НЕ, запис, носії, певна_вада
from .реєстри import названі_стилі

_УРОЧИСТЕ = {"theatre", "church", "mourning", "formal_event", "wedding_guest", "celebration",
             "opera_premiere", "church_service", "funeral", "wedding"}
_ВЕЧЕРЯ = {"date", "restaurant_upscale", "fine_dining", "festive_dinner"}
_РОБОТА = {*ДІЛОВІ_НАГОДИ, *ДІЛОВІ_МІСЦЯ}
НЕ_ДЛЯ_ШОРТІВ = _УРОЧИСТЕ | _РОБОТА
_ПРОЩАННЯ = {"mourning", "funeral"}
_ВЕСІЛЛЯ = {"wedding_guest", "wedding"}
_СПОРТ_І_ДІМ = {"sport", "home"}
_МОКРО = ("rain", "downpour")
_ЖИВІТ = "belly"
_ПІДЖАК = {"outer layer", "set"}   # костюм без окремих записів частин каже колір сам
_ДЖИНСИ, _ВУЗЬКІ = {"kind": ["jeans"]}, {"fit.hips": ["fitted"], "toward hem": ["tapers"]}


def факти_дня(ситуація, _профіль, _прогін=None):
    """Події й місця дня, чи є вечір, письмовий код і зони, від яких він відводить погляд."""
    if ситуація is None:
        return {"де": frozenset(), "вечір": None, "код": None, "зони": ()}
    from ..мета_дня import мета_дня

    сказала = ситуація.сказала
    етапи = getattr(сказала.get("етапи"), "значення", сказала.get("етапи"))
    етапи = етапи if isinstance(етапи, (list, tuple)) else ()
    частини = {е.частина_дня for е in етапи}
    відомі = {getattr(сказала.get("подія"), "значення", None), *(в for е in етапи for в in (е.подія, е.місце))}
    код = getattr(сказала.get("письмовий_код"), "значення", None)
    return {"де": frozenset(в for в in відомі if isinstance(в, str) and в != НЕВІДОМО),
            "вечір": True if any(map(вечір, частини)) else None if not частини or НЕВІДОМО in частини else False,
            "код": None if код == НЕВІДОМО else код, "зони": мета_дня(ситуація).зони}


def _дня(д):
    return д.частини.get("чоловічі") or {"де": frozenset(), "вечір": None, "код": None, "зони": ()}


def _вада(річ, д, місця, умови, стилі=()):
    """Чи вада певна й названий стиль її не робить своєю."""
    return not названі_стилі(д).intersection(стилі) and певна_вада(річ, д, місця, умови)


def _короткий_піджак(річ, д):
    """K-MEN-03."""
    короткий = {"kind": ["blazer", "tailored jacket", "suit jacket", "dinner jacket"], "hem": ["hip bones"]}
    return (НЕ, "blazer_leaves_seat_uncovered") if _вада(річ, д, ("outer layer",), (короткий,), ("dramatic",)) else None


def чорний_костюм(річ):
    """K-MEN-13: чорний костюм чи піджак від нього — та сама ознака для осі й для слова ремонту (`слова_правил/нагода`)."""
    костюм = запис(річ)["kind"].є("trouser suit") or any(
        з["kind"].є("suit jacket", "dinner jacket") or з["kind"].є("blazer") and з["kind"].є("suit jacket") is None and any(
            м["what"].є("wool suiting", "smooth suiting") and м["where"].є("outside") for м in з.матеріали)
        for з in носії(річ))
    return bool(костюм) and any(к["amount"].є("main") and к["family"].є("black")
                                for з in носії(річ) if _ПІДЖАК.intersection(з.місця) for к in з.кольори)


def _чорний_удень(річ, д):
    """K-MEN-13."""
    день = _дня(д)
    весілля_вдень = день["вечір"] is False and день["де"] & _ВЕСІЛЛЯ
    if (річ.чия is not None or день["вечір"] or день["де"] & _ПРОЩАННЯ or день["код"] in ВІДКРИТІ_КОДИ
            or not (весілля_вдень or день["де"] & _РОБОТА)):
        return None
    чорний = {"colours.family": ["black"], "colours.amount": ["main"]}
    if чорний_костюм(річ) and _вада(річ, д, tuple(_ПІДЖАК), (чорний,), ("minimalism", "rock", "dramatic")):
        return НЕ, "black_suit_by_day"
    return None


def _на_животі(річ, д):
    """K-MEN-30."""
    if _ЖИВІТ not in _дня(д)["зони"]:
        return None
    if _вада(річ, д, ("bottom",), (_ВУЗЬКІ,)):
        return НЕ, "narrow_leg_under_belly"
    if _вада(річ, д, ("top",), ({"pattern.size": ["large"], "pattern.where": ["all over"]},)):
        return НЕ, "large_print_over_belly"
    return None


def _джинси(річ, д):
    """K-MEN-42."""
    if _вада(річ, д, ("bottom",), ({**_ДЖИНСИ, "details.what": ["ripped"]},), ("rock", "streetwear")):
        return НЕ, "ripped_jeans"
    if _вада(річ, д, ("bottom",), ({**_ДЖИНСИ, "details.what": ["distressed"], "details.seen": ["main"]},), ("rock", "streetwear", "workwear")):
        return НЕ, "worn_out_jeans"
    return (НЕ, "skinny_jeans") if _вада(річ, д, ("bottom",), ({**_ДЖИНСИ, **_ВУЗЬКІ},), ("rock",)) else None


def _карго(річ, д):
    """K-MEN-43."""
    карго = {"kind": ["trousers", "jeans", "chinos", "joggers"], "details.what": ["cargo pocket"]}
    if (_дня(д)["де"] & (_УРОЧИСТЕ | _РОБОТА | _ВЕЧЕРЯ)
            and _вада(річ, д, ("bottom",), (карго,), ("streetwear", "workwear"))):
        return НЕ, "cargo_trousers_out_of_place"
    return None


def _шорти(річ, д):
    """K-MEN-44."""
    if _дня(д)["де"] & НЕ_ДЛЯ_ШОРТІВ and _вада(річ, д, ("bottom",), ({"kind": ["shorts", "bike shorts", "swim shorts", "swim bottoms"]},)):
        return НЕ, "shorts_out_of_place"
    карго = {"kind": ["shorts"], "details.what": ["cargo pocket"]}
    if _вада(річ, д, ("bottom",), (карго,), ("streetwear", "workwear", "outdoor")):
        return НЕ, "cargo_pockets_on_shorts"
    return None


def _джогери(річ, д):
    """K-MEN-47."""
    де = _дня(д)["де"]
    ошатно = де & (_УРОЧИСТЕ | _РОБОТА | _ВЕЧЕРЯ)
    джогери = ({"kind": ["joggers"]}, *((ЗІБРАНИЙ_НИЗ, СПОРТИВНА_ТКАНИНА) if запис(річ)["kind"].є("joggers") is not False else ()))
    if ошатно and _вада(річ, д, ("bottom",), джогери, ("streetwear",)):
        return НЕ, "joggers_out_of_place"
    if де & _СПОРТ_І_ДІМ or not запис(річ)["kind"].є("tracksuit"):
        return None
    if названі_стилі(д).intersection(("streetwear", "sporty")) or д.звірка.названа(річ):
        return None
    return НЕ, "tracksuit_not_asked_for"


def _гладка_підошва(річ, д):
    """K-MEN-53."""
    if д.опади not in _МОКРО:
        return None
    return (НЕ, "smooth_sole_in_rain") if _вада(річ, д, ("shoes",), ({"shoe.sole": ["smooth"]},)) else None


ПРАВИЛА = (("K-MEN-03", _короткий_піджак), ("K-MEN-13", _чорний_удень), ("K-MEN-30", _на_животі), ("K-MEN-42", _джинси),
           ("K-MEN-43", _карго), ("K-MEN-44", _шорти), ("K-MEN-47", _джогери), ("K-MEN-53", _гладка_підошва))
М_ЯКІ = tuple(код for код, _ in ПРАВИЛА)
КОМУ = {правило: ЧОЛОВІК for _, правило in ПРАВИЛА}
ЧИТАЄ_ЧАСТИНИ = tuple(КОМУ)
