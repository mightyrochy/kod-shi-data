"""Річ за новою таблицею в рядку кандидата: стилістка читає запис моделі дослівно, а поруч — точні слова крамниці.

Відповідей запису код не переказує й не перекладає: опис, тепло, рівень і стиль у рядку ті самі, що їх читають правила;
рядок пулу пише їх коротше (`стислий_запис`). Звичного він не повторює: один раз на запит його називає `легенда`, а
питання без відповіді стоїть із «?», тож кожну відповідь із рядка читають такою, як у записі.
"""
from functools import cache

from стислий_запис import Звичне, без_звичного, для_вибору as для_вибору_рядки, стиснути

from . import питання_речі as таблиця
from .річ_таблиці import лицьові_тканини

_ПІДКЛАДКА = {"full": "fully lined", "partial": "partly lined", "none": "unlined"}
_ВОДА = {"waterproof": "waterproof", "water_repellent": "water_repellent", "not_protected": "not protected from water"}
_ШКАЛИ = ("dressiness", "warms")
# Відповіді, які в каталозі дають більшості речей; решту звичного називає `питання_речі.json`. Оцінок («character
# ordinary»), шкал і ознак силуету («waistline none») тут нема: їх рядок каже завжди (#6473).
_ЧАСТЕ = {"photos show": "this item", "back": "closed", "skin shown": "none", "adds width": "nowhere",
          "metal": "none", "pattern": "none", "season": "any"}
_КУДИ_ОКО = {"presence eye goes to": "whole item"}


def опис(запис):
    """Рядки моделі й під ними — її відповідь на повторне питання; без запису — порожньо."""
    return "" if запис is None else "\n".join(filter(None, (запис.рядки, запис.доповнення)))


@cache
def _звичне_таблиці():
    """{питання (з частиною): його опис} — питання, пропуск яких таблиця сама називає звичним. Питання з частинами
    модель пише назвою питання й частини, тож тут вони названі так само."""
    return {п if о is ч else f"{п} {ч['частина']}": ч for п, о in таблиця.ПИТАННЯ.items()
            for ч in о.get("частини", (о,)) if "звичне" in ч and "звичне_до_редакції" not in ч}


@cache
def _зайве():
    """Чого рядок не повторює. Звичне за умовою (рукав, місце) лишається."""
    опис_на_фото = {"місця": None, "звичне_до_редакції": 1}
    питання = {п: таблиця.ПИТАННЯ.get(п, опис_на_фото) for п in _ЧАСТЕ}
    матеріал, блиск = (_звичне_таблиці()[п] for п in ("material where", "shine sparkles"))
    куди, = _КУДИ_ОКО
    return Звичне(
        відповіді={**{f"{п} {в}": () for п, в in _ЧАСТЕ.items()},
                   **{f"{п} {ч['звичне']}": ч.get("завжди", {}).get("місця", ()) for п, ч in _звичне_таблиці().items()
                      if not {"звичне_коли", "звичне_місця"} & set(ч)}},
        частини=(*(f"eye goes to {в}" for в in _КУДИ_ОКО.values()),
                 *(f"{ч['частина']} {ч['звичне']}" for ч in (матеріал, блиск))),
        питання={п: (о["місця"], о.get("звичне_до_редакції", 0)) for п, о in питання.items()}, куди=куди,
        цілого=tuple(f"{п} " for п in таблиця.ЦІЛОГО))


def коротко(запис):
    """`опис` без звичних відповідей, які називає `легенда`."""
    return "" if запис is None else без_звичного(запис.рядки, запис.доповнення, запис.редакція, _зайве())


def для_вибору(запис, зблизька=False):
    """`коротко` лише про те, чим річ різниться від сусідніх у пошуку (`стислий_запис.для_вибору`). `зблизька` — і деталі,
    видні лише зблизька."""
    return для_вибору_рядки(коротко(запис), зблизька)


def опис_у_пулі(запис, вид):
    """`коротко` для рядка пулу речі виду `вид` — стисло (`стислий_запис`); читання — `легенда`."""
    return стиснути(коротко(запис), вид)


def _місця_питань(назви):
    """Кого питають не про все: «collar type — dress, jumpsuit, top, outer layer; …». Питання названі так, як у переліку
    звичного; місця — з таблиці. Про решту речей пропуск не каже нічого."""
    усі = tuple(dict.fromkeys(м for о in таблиця.ПИТАННЯ.values() for м in о["місця"]))
    місця = {н: set(о["місця"]) for п, о in таблиця.ПИТАННЯ.items()
             for н in (п, *(f"{п} {ч['частина']}" for ч in о.get("частини", ())))}
    гурти = {}
    for назва in назви:
        if назва in місця and місця[назва] != set(усі):
            гурти.setdefault(tuple(м for м in усі if м in місця[назва]), []).append(назва)
    return "; ".join(
        f"{', '.join(н)} — {', '.join(м) if len(м) <= len(усі) // 2 else 'all but ' + ', '.join(х for х in усі if х not in м)}"
        for м, н in гурти.items())


@cache
def легенда():
    """Як читати запис: порядок шкал і відповіді, яких рядок не повторює, бо вони звичні."""
    шкали = "; ".join(f"{ш}: {' < '.join(с for с in п['слова'] if с not in п.get('поза_порядком', ()))}"
                      for ш in _ШКАЛИ for п in (таблиця.ПИТАННЯ[ш],))
    звичні = {**{п: ч["звичне"] for п, ч in _звичне_таблиці().items()}, **_ЧАСТЕ, **_КУДИ_ОКО}
    звичне = "; ".join(f"{назва} — {в}" for назва, в in звичні.items())
    return ("what is seen in the item's photos, written shortly: its lines are separated by ¦. Lines d are its "
            "details as what@where,noticeability:name — @ means at, noticeability 1 is main, 2 at once, 3 up close. "
            "Lines c are its colours (where, how much, plain name, family, lightness, purity, undertone: exact name); "
            "= as the family means the same word as the plain name. The other lines are answers as question answer, "
            "separated by |. The item's place is column kind, so it is not repeated: a line starting with | had it "
            "first (outerwear is an outer layer). A record with real line breaks instead of ¦ is written in full. "
            "a / b lies between a and b, ? is not known. After a line + comes the next piece of a set. Scales — "
            f"{шкали}. Left out because it is usual, for each piece of a set separately — {звичне}. Some of these are "
            f"asked only about some items: {_місця_питань(звичні)}. About any other item their absence says nothing: open "
            "shoes have no skin shown or back answer. For fibre content use shop. warms, rain and snow and wind are estimates from the photos, not the shop's words: to her, call "
            "them your estimate («за моєю оцінкою»)")


def _число(значення):
    return f"{round(значення, 2):g}" if isinstance(значення, (int, float)) else str(значення)


def волокно(в):
    """Волокно з часткою, якщо крамниця її пише: «55% wool»."""
    return в.волокно if в.частка is None else f"{_число(в.частка)}% {в.волокно}"


def _волокна(склад):
    """Волокна за частинами речі: верх без підпису, решта — з назвою частини; друга тканина верху — окремо."""
    інші = {id(в) for тканина in лицьові_тканини(склад)[1:] for в in тканина}
    частини = {}
    for в in склад:
        частини.setdefault("other fabric" if id(в) in інші else в.частина, []).append(волокно(в))
    верх = частини.pop("shell", None)
    return ([", ".join(верх)] if верх else []) + [f"{частина}: {', '.join(вв)}" for частина, вв in частини.items()]


def _підбор(крамниця):
    if крамниця.підбор_см is not None:
        return "no heel" if крамниця.підбор_см == 0 else f"heel {_число(крамниця.підбор_см)} cm"
    return None if крамниця.підбор_до_см is None else f"heel up to {_число(крамниця.підбор_до_см)} cm"


_РОЗМІРНІСТЬ = {"small": "runs small", "large": "runs large", "true": "true to size"}


def посадка(крамниця):
    """Для якої стопи пара й чи річ маломірить — зі слів крамниці; не каже — порожньо."""
    крок = f" by {крамниця.крок_розміру:g}" if крамниця.крок_розміру else ""
    return [*([f"for a {' or '.join(крамниця.повнота)} foot"] if крамниця.повнота else ()),
            *([_РОЗМІРНІСТЬ[крамниця.розмірність] + крок] if крамниця.розмірність else ())]


def _наповнювач(к):
    return None if к.наповнювач is None else "no insulation" if к.наповнювач == "none" else f"filling {к.наповнювач}"


def _лише_названо(к):
    return f"only called {', '.join(к.названо)}, composition not stated" if к.названо else None


def склад(запис):
    """З чого річ, як пише крамниця: волокна з частками за частинами, підкладка, утеплювач; у комплекті — кожної речі."""
    return tuple(dict.fromkeys(
        с for к in (р.крамниця for р in запис.речі or (запис,))
        for с in (*_волокна(к.склад), _лише_названо(к), _ПІДКЛАДКА.get(к.підкладка), _наповнювач(к)) if с))


def слова_крамниці(крамниця):
    """Склад, погода, підбор, повнота, розмірність і щільність зі слів крамниці; чого вона не каже, того тут нема. Мірки додає запит."""
    к = крамниця
    return [с for с in (к.матеріал, к.габарити, "no pockets" if к.кишені is False else None, *_волокна(к.склад), _лише_названо(к), _ПІДКЛАДКА.get(к.підкладка), *(f"{м} sole" for м in к.підошва),
                        "season " + ", ".join(к.сезон) if к.сезон else None, _наповнювач(к), _ВОДА.get(к.водостійкість),
                        _підбор(к), *посадка(к), None if к.ден is None else f"{_число(к.ден)} den") if с]
