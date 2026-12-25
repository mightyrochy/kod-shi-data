"""Як річ виглядає — модельці примірки: слова запису речі (`річ_таблиці.ЗаписРечі`) англійською, як їх сказала модель.

Лише видне на людині: крій, край, комір, підбор, матеріал, рисунок, деталі з першого погляду. Рівня, тепла, стилю й
пори тут нема — їх не намалюєш. Де край речі кінчається, стоїть окремо: саме довжину малювання губить найчастіше.
Кольори теж окремо: де є фото речі, колір дає лише воно, а слова потрібні речі без фото (`приміряння.опис_речі`).
"""
from .назва_речі import тон_у_тон
from .правила_речі.основа import запис as запис_речі
from .річ_таблиці import ІНШЕ, СКАЗАНО

# Відповіді одним рядком: назва в промпті → ключ відповіді запису. Звичного запис не каже — тож не каже його й рядок.
_ВИДНЕ = (("sleeves", "sleeve"), ("sleeve volume", "sleeve volume"), ("neckline", "neckline.shape"),
          ("neckline down to", "neckline.lowest"), ("back", "back"), ("rise", "rise"), ("waistline", "waistline"),
          ("top fit", "fit.top"), ("waist fit", "fit.waist"), ("hips fit", "fit.hips"), ("toward the hem", "toward hem"),
          ("shoulder", "shoulder"), ("collar", "collar.type"), ("front", "closure.front"),
          ("closes with", "closure.with"), ("belt", "own belt.is"), ("see-through", "see-through"),
          ("surface", "surface"), ("shine", "shine.amount"), ("metal", "metal"),
          ("shaft or upper ends at", "shoe.top ends at"), ("heel", "shoe.heel"), ("heel height, cm", "shoe.heel height"),
          ("toe", "shoe.toe shape"), ("toes", "shoe.toes"), ("straps", "shoe.straps"), ("sole", "shoe.sole thickness"),
          ("size", "bag.size"), ("carried", "bag.carried"), ("shape", "bag.shape"),
          ("scale", "jewellery.scale"), ("hangs to", "jewellery.hangs to"), ("brim", "accessory.brim"),
          ("width", "accessory.width"), ("size", "accessory.size"), ("length", "accessory.length"),
          ("frame", "accessory.frame"))
# Відповіді, після яких малювати нема чого.
_НЕ_ВИДНО = (("none",), ("no",), ("smooth",))
# Кольори, яких на ній не видно.
_СПІД = ("sole", "reverse")


def _слова(відповідь):
    """Сказане моделлю; дві сусідні сходинки — обидві; звичне й «?» — None."""
    if відповідь.стан != СКАЗАНО or відповідь.слова in _НЕ_ВИДНО:
        return None
    return " / ".join((*(с for с in відповідь.слова if с != ІНШЕ), *відповідь.своє)) or None


def _вид(запис):
    return _слова(запис["kind"]) or _слова(запис["place"]) or "item"


def _матеріали(запис):
    return " and ".join(dict.fromkeys(filter(None, (
        _слова(м["what"]) for м in запис.матеріали if м["where"].є("outside")))))


def _рисунки(запис, тон):
    """Рисунки, які видно за кілька кроків, або (`тон`) тон у тон: їх модель має намалювати фактурою, а не принтом."""
    return "; ".join(" ".join(filter(None, (р.назва or _слова(р["what"]), (де := _слова(р["where"])) and f"({де})")))
                     for р in запис.рисунки
                     if (р.назва or _слова(р["what"])) and тон_у_тон(запис, р) is тон)


def _вигляд(запис):
    відповіді = [f"{назва} {с}" for назва, ключ in _ВИДНЕ if (с := _слова(запис[ключ]))]
    деталі = "; ".join(д.назва for д in запис.деталі if д["seen"].є("main", "at once") and д.назва)
    return ". ".join(filter(None, (
        ", ".join(відповіді),
        *(слово and f"{назва}: {слово}" for назва, слово in (
            ("material", _матеріали(запис)), ("pattern", _рисунки(запис, False)),
            ("tone-on-tone texture, not a print", _рисунки(запис, True)), ("details", деталі))))))


def _кольори(запис):
    return "; ".join(f"{к.назва} ({', '.join(filter(None, map(_слова, (к['where'], к['amount'], к['lightness']))))})"
                     for к in запис.кольори if к.назва and not к["where"].є(*_СПІД))


def _по_речах(запис, факт):
    """Факт речі, а для комплекту — кожної його речі під її видом."""
    if not запис.речі:
        return факт(запис)
    return " | ".join(f"{_вид(р)}: {ф}" for р in запис.речі if (ф := факт(р)))


def вигляд(річ):
    """{kind, looks, ends_at, colors} — лише сказане; річ без запису — None."""
    запис = запис_речі(річ)
    if not _слова(запис["place"]):
        return None
    факти = {"kind": _вид(запис), "looks": _по_речах(запис, _вигляд),
             "ends_at": _по_речах(запис, lambda р: _слова(р["hem"])), "colors": _по_речах(запис, _кольори)}
    return {к: в for к, в in факти.items() if в}
