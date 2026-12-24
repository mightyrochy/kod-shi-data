"""Речі тестів за новою таблицею: 338 записів проб #6704, річ із рядків запису й каталог таких речей для пулу."""
import json
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from читання_запису import прочитати

from ядро import записи_таблиці, питання_речі
from ядро.місце_речі import _СЛОТ_МІСЦЯ, за_записом
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import Річ
from ядро.річ_таблиці import Крамниця

ПРОБА = Path(__file__).parent / "фікстури"
РЕДАКЦІЇ = {"записи_300.json": 1, "записи_40.json": 2}
# Записано з фото чужої речі.
НЕДІЙСНІ = frozenset(("ж-00023@sezone.ua", "ж-01674@onebyone.ua"))
with (Path(питання_речі.__file__).with_name("дані") / "слова_запису.json").open(encoding="utf-8") as _файл:
    _СЛОВНИК = json.load(_файл)
_КЛЮЧІ = {**_СЛОВНИК["питання"], **_СЛОВНИК["частини"]}
_МІСЦЕ_СЛОТА = {слот: місце for місце, слот in reversed(_СЛОТ_МІСЦЯ.items())}


def місце_слота(слот):
    """Слово запису «місце» для місця ядра; слово запису лишається собою."""
    return _МІСЦЕ_СЛОТА.get(слот, слот)


def питання_поля(поле):
    """Назва аргументу тесту → ключ питання запису."""
    return _КЛЮЧІ.get(назва := поле.replace("_", " "), назва)


def деталь(що, де="front", помітно="at once"):
    """Рядок деталі запису."""
    return f"d {що} at {де}, {помітно}: {що}\n"


def річ_запису(рядки, ід="р", *, редакція=РЕДАКЦІЯ, дані_крамниці=Крамниця(), **поля):
    """`Річ` із рядків запису; `слот` — з місця запису, інші поля `Річ` — `поля`."""
    запис = прочитати(рядки, редакція, дані_крамниці)
    return Річ(**{"ід": ід, "слот": за_записом(запис), "запис": запис, **поля})


def зі_записами(пул, рядки):
    """Пул, чиї речі дістали записи: `рядки(річ)` — текст запису речі."""
    return replace(пул, записи={н: replace(р, запис=прочитати(рядки(р), РЕДАКЦІЯ)) for н, р in пул.записи.items()})


@lru_cache(maxsize=1)
def речі_проб():
    """{ід каталогу: `Річ`} — записи проб без недійсних."""
    return {з["ід"]: річ_запису(з["запис"], з["ід"], редакція=редакція, назва=з["назва"],
                                крамниця=з["ід"].rpartition("@")[2])
            for файл, редакція in РЕДАКЦІЇ.items()
            for з in json.loads((ПРОБА / файл).read_text("utf-8")).values() if з["ід"] not in НЕДІЙСНІ}


def день_прохання(день, **запис):
    """День, у який вона просить саме цю річ: `запис` — відповіді, які її слово називає; порожньо — річ названа вся.
    Звірка її слова з річчю — справа звірки розмови (#5651), тут вона вже сталась."""
    бажання = ({"source": "wishes" if запис else "named_items",
                "her_wish": {питання_поля(п): в for п, в in запис.items()}},)
    return replace(день, бажання=бажання,
                   звірка=SimpleNamespace(бажання=бажання, названа=lambda _річ: (0,), збіги=lambda _річ: (0,)))


# Звичайна річ кожного виду — з його кодом, за яким пул ще збирає вимоги дня.
ЗВИЧАЙНІ = {
    "dress": "place dress | kind dress | hem knee | sleeve wrist | warms moderately",
    "blouse": "place top | kind blouse | hem стегно | sleeve wrist | warms moderately",
    "shirt": "place top | kind shirt | hem стегно | sleeve wrist | warms slightly",
    "trousers": "place bottom | kind trousers | hem ankle | warms moderately",
    "jeans": "place bottom | kind jeans | hem ankle | warms moderately",
    "coat": "place outer layer | kind coat | hem knee | sleeve wrist | warms well | closure front single-breasted",
    "jacket": "place outer layer | kind blazer | hem стегно | sleeve wrist | warms moderately | closure front single-breasted",
    "cardigan": "place outer layer | kind cardigan | hem стегно | sleeve wrist | warms moderately | closure front single-breasted\n"
                "c base, main, black, black, very dark, ?, neutral: чорний",
    "boots": "place shoes | kind tall boots | shoe top ends at below knee; sole deep tread | warms moderately",
    "shoes": "place shoes | kind pumps | shoe top ends at foot; heel back closed | warms not at all",
    "sneakers": "place shoes | kind sneakers | shoe top ends at foot; heel back closed | warms slightly",
    "sandals": "place shoes | kind flat sandals | shoe top ends at foot; toes open; heel back open | warms not at all",
    "bag": "place bag | kind bag",
    "beanie": "place headwear | kind knit hat | warms well",
    "studs": "place earrings | kind studs",
}


def звичайна(вид):
    """Поле `запис` звичайної речі виду `вид` (`ЗВИЧАЙНІ`)."""
    return збережений(ЗВИЧАЙНІ[вид])


def збережений(рядки, дані_крамниці=Крамниця()):
    """Поле `запис` рядка каталогу з рядків запису й даних крамниці (читає `річ.читати`)."""
    return прочитати(рядки, РЕДАКЦІЯ, дані_крамниці).в_json()


def вкладений(рядок, рядки):
    """Рядок каталогу, що дістав запис так, як його кладе збирач: місце каже запис."""
    return записи_таблиці.вкласти(рядок, збережений(рядки), рядок)


def рядок_запису(ід, рядки, **поля):
    """Рядок каталогу, чия річ має лише новий запис."""
    місце = за_записом(прочитати(рядки, РЕДАКЦІЯ))
    return {"id": ід, "слот": місце, "назва": ід, "ціна": 1200, "мітки_речі": {"місце": місце, "код": {}},
            "запис": збережений(рядки), **поля}


def речі_каталогу(рядки):
    """Рядки каталогу тих речей, що мають запис проби, — з новим записом, як їх віддає збирач. Решта каталогу нового
    запису ще не має, тож правила про неї мовчать."""
    проба = речі_проб()
    return [записи_таблиці.вкласти(р, проба[р["id"]].запис.в_json(), р) for р in рядки if р["id"] in проба]


def з_записами_проб(рядки):
    """Ті самі рядки; кожен дістає запис речі проби зі свого місця, по колу: у пробі речей менше, ніж у сцені."""
    за_місцем = {}
    for річ in речі_проб().values():
        за_місцем.setdefault(річ.слот, []).append(річ.запис.в_json())
    лік, вихід = Counter(), []
    for р in рядки:
        записи = за_місцем[р["слот"]]
        вихід.append({**р, "запис": записи[лік[р["слот"]] % len(записи)]})
        лік[р["слот"]] += 1
    return вихід
