"""K-MUA-01 (тема 2, «Makeup must not repeat the colour of a large garment»).

Стилістка може зберегти навмисний збіг. Річ лишається в пулі. Велика поверхня — за спільним місцем речі.
Корпус виключає тотожність кольору, а сусідній відтінок лишає. Екран, помада на губах і фото речі до порога помітності не
збігаються ніколи, тож «той самий» — той, що людина назве тим самим. Колір речі, міряний з фото, — ближчий до губ за один
крок кольору (`крок_ΔE00`). Без виміру вистачає слова (т6 §3.8), коли звичайна
точка такого слова близька до губ: `_той_самий`. Помада застосунку має ще й власну назву: теракотова збігається з
теракотовим.
Видимі великі частини; непевна видимість чи невідомий колір — «не знаю». Візерунок на всю річ із помітним іншим кольором
губ не повторює: річ читають візерунком, а не однією барвою.
"""
from functools import lru_cache

from реєстр_константи import C

from ..вимір_кольору import de00, hx
from .. import видимі_частини

КОД = "large_item_repeats_makeup_colour"
ПРАВИЛА = {КОД: "K-MUA-01"}
З_РЕМОНТОМ = frozenset(ПРАВИЛА)
АДРЕСНІ = З_РЕМОНТОМ
СЛОВА = {КОД: {"причина": "одяг повторює обраний колір губ",
              "дія": "якщо ти не задумала такий збіг, можна спробувати сусідній відтінок губ"}}


# Назви барв, якими запис зве речі, а словник слів її кольору (`слово_кольору.блоки_коду`) їх не має чи бере ширше
# (camel аж до какао); блоки — за словником назв ISCC-NBS. Без них scarlet чи caramel були б безіменним червоним і бурим.
_ЩЕ_НАЗВИ = {
    "wine": ("deep_red", "very_deep_red", "dark_red", "deep_purplish_red", "very_deep_purplish_red", "dark_purplish_red"),
    "true_red": ("vivid_red", "strong_red"),
    "crimson": ("vivid_red", "strong_red", "deep_red"),
    "scarlet": ("vivid_red", "strong_red", "vivid_reddish_orange", "strong_reddish_orange"),
    "poppy": ("vivid_red", "strong_red", "vivid_reddish_orange", "strong_reddish_orange"),
    "tomato": ("vivid_red", "strong_red", "vivid_reddish_orange", "strong_reddish_orange"),
    "tangerine": ("vivid_orange", "strong_orange", "vivid_reddish_orange"),
    "apricot": ("moderate_orange", "light_orange", "strong_orange"),
    "rust": ("deep_reddish_orange", "dark_reddish_orange", "strong_reddish_brown", "brownish_orange"),
    "camel": ("light_brown", "light_yellowish_brown", "strong_yellowish_brown"),
    "caramel": ("light_brown", "strong_yellowish_brown", "strong_brown", "brownish_orange"),
    "cognac": ("strong_brown", "brownish_orange", "strong_reddish_brown", "light_brown"),
    "tan": ("light_brown", "light_yellowish_brown", "moderate_yellowish_brown"),
    "tobacco": ("moderate_brown", "strong_brown", "moderate_yellowish_brown", "strong_yellowish_brown"),
}


@lru_cache(maxsize=None)
def _словник():
    """Код слова, вужчого за родину («cherry», а не «red»), → блоки, які ним звуть."""
    from словник_кольору import СЛОВО

    from ..клітинка_кольору import РОДИНИ
    from ..слово_кольору import блоки_коду

    return {**{код: frozenset(блоки_коду(код)) for код in СЛОВО if код not in РОДИНИ},
            **{код: frozenset(блоки) for код, блоки in _ЩЕ_НАЗВИ.items()}}


def _назви_губ(блок):
    """Коди слів, якими запис зве барву цього блоку."""
    return frozenset(код for код, блоки in _словник().items() if блок in блоки)


@lru_cache(maxsize=None)
def _власна_назва(губи):
    """Код слова, яким звуть саму помаду застосунку, коли її точка справді такого кольору: теракота."""
    from помада import СХОДИНКИ
    from словник_кольору import СЛОВО

    from ..відтінки import ВІДТІНКИ

    слово = next((слово for _, _, hex_, слово in СХОДИНКИ if tuple(hx(hex_)) == губи), None)
    return frozenset(код for код, блоки in _словник().items() if СЛОВО.get(код) == слово is not None
                     and any(de00(губи, ВІДТІНКИ[б]["lab"]) < C["крок_ΔE00"] for б in блоки))


@lru_cache(maxsize=None)
def _сусідні(блок):
    """Блоки того самого тону, чиї ділянки межують із цією: середина між центрами не належить третьому."""
    from ..відтінки import ВІДТІНКИ, ділянки_точки
    from ..кольори_схеми import тон_коду

    тут = ВІДТІНКИ[блок]["lab"]
    return frozenset(код for код, в in ВІДТІНКИ.items() if код != блок and тон_коду(код) == тон_коду(блок)
                     and {блок, код}.issuperset(ділянки_точки(tuple((а + б) / 2 for а, б in zip(тут, в["lab"])))))


def _той_самий(барва, губи, блок):
    """Чи основна барва речі — колір губ. Клітинка слів запису широка: одна на вишневе й томатне, на какао й кемел. Тож без
    виміру вужче слово, яким цих губ не звуть, — інший колір, а клітинка чи сусідній блок із тим самим словом — той самий,
    коли й звичайна точка барви близько: за вужчою назвою — півтора кроку кольору, бо точка слова сама хибить; без неї
    (pale pink, bright orange) клітинка ширша, тож лише один крок."""
    from читання_запису import названі

    from ..барви_складу import типова_точка

    губи = tuple(губи)
    if барва.lab is not None:
        return de00(губи, барва.lab) < C["крок_ΔE00"]
    вузькі = названі(барва.рядок.назва or "", _словник()) if барва.рядок else frozenset()
    спільні = вузькі & (_назви_губ(блок) | _власна_назва(губи))
    if вузькі and not спільні:
        return False
    if блок not in барва.коди and not (спільні and not _сусідні(блок).isdisjoint(барва.коди)):
        return False
    return de00(губи, типова_точка(барва)) < (1.5 if спільні else 1) * C["крок_ΔE00"]


def _строката(річ, основні):
    """Чи вкриває річ візерунок, у якому, крім основної барви, помітна й інша."""
    from ..барви_складу import барви_запису
    from ..назва_речі import тон_у_тон

    запис = річ.запис
    інші = [б for б in барви_запису(річ) if б not in основні and "pattern" in б.де and "small" not in б.скільки]
    return bool(запис and інші) and any(р["where"].є("all over") and not тон_у_тон(запис, р) for р in запис.рисунки)


def _збіг(частина, губи, блок):
    """Чи основна барва частини — колір губ: True / False; None — кольору не знаємо чи основні барви різні."""
    from ..барви_складу import барви_запису, основні_барви, типова_точка

    барви = основні_барви(барви_запису(частина.річ))
    if not барви or any(типова_точка(б) is None for б in барви):
        return None
    if _строката(частина.річ, барви):
        return False
    збіги = {_той_самий(б, губи, блок) for б in барви}
    return збіги.pop() if len(збіги) == 1 else None


def мовчить(код, річ):
    """Заміна без певного кольору не прибирає причину."""
    from ..барви_складу import точка_речі

    return any(not ч.коди and точка_речі(ч.річ) is None
               for п in видимі_частини.прочитати((річ,)) for ч in п.частини
               if ч.велика is not False)


def _губи(д):
    """(точка, блок відтінку) губ, які вона назвала на цей день; None — не назвала чи вони нюдові: такі губи близькі до
    шкіри й кольору речі не повторюють."""
    from внутрішня_мова import ТАБЛИЦЯ

    from ..готові_палітри import блок_кольору
    from ..її_барви import макіяж_дня

    ситуація = getattr(д, "ситуація", None)
    if "макіяж" not in (getattr(ситуація, "сказала", None) or {}):
        return None
    макіяж = макіяж_дня(ситуація) or {}
    колір = None if макіяж.get("рівень") == ТАБЛИЦЯ["makeup_level"]["nude"] else макіяж.get("губи")
    return (hx(колір), блок_кольору(колір)) if колір else None


def є_річ_кольору_губ(д, речі):
    """Чи є серед речей велика (сама чи частиною), що певно повторює названий колір губ."""
    губи = _губи(д)
    return губи is not None and any(
        ч.велика and _збіг(ч, *губи) for покупка in видимі_частини.прочитати(речі) for ч in покупка.частини)


def причини(речі, д, поза_каталогом=0, вдягнено=None):
    """Певні збіги кольору великих речей з її помадою і брак відомостей для примірки."""
    названо = _губи(д)
    if названо is None:
        return (), frozenset()
    губи, блок = названо
    великі = [(ч, _збіг(ч, губи, блок)) for п in видимі_частини.прочитати(речі, вдягнено) for ч in п.видимі
              if ч.велика is not False]
    певні = frozenset(ч.ід for ч, збіг in великі if збіг and ч.певна and ч.велика)
    невідомо = bool(поза_каталогом) or any(
        збіг is None or збіг and not (ч.певна and ч.велика) for ч, збіг in великі)
    збіги = [р.ід for р in речі if р.ід in певні]
    заяви = ((КОД, {"zone": "lips"}, збіги, len(збіги)),) if збіги else ()
    return заяви, frozenset((КОД,)) if невідомо else frozenset()
