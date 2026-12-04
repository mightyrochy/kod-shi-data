"""Придатність речі для добору і складу за її записом."""
from .місце_речі import СЛОТИ
from .поняття import Факт, НЕВІДОМО, НЕ_ПЕВНИЙ
from .запис import ШКАЛИ, межі_шкали

_ЩАБЛІ_ТЕПЛА = {код: і for і, код in enumerate(ШКАЛИ["тепло"])}
ПОРІГ_ТЕПЛА = {"deep_frost": _ЩАБЛІ_ТЕПЛА["warm"], "frost": _ЩАБЛІ_ТЕПЛА["warm"],
               "cold": _ЩАБЛІ_ТЕПЛА["medium"]}
МОРОЗ = ("deep_frost", "frost")
ОПАДИ = ("rain", "downpour", "sleet", "snow")


def значення(річ, поле):
    """Відоме значення з коду або «невідомо»."""
    факт = річ.код.get(поле, Факт())
    return НЕВІДОМО if факт.значення == НЕ_ПЕВНИЙ else факт.значення


def короткий_ворс_шкіри(річ):
    """Поверхню замші й нубуку запис називає коротким ворсом шкіри."""
    return (значення(річ, "surface") == "short_pile"
            and значення(річ, "material") in ("leather", "faux_leather", "shearling"))


def тепло_запису(річ):
    """(від, до) — щаблі тепла з запису речі, або None — запис тепла не каже."""
    return межі_шкали("тепло", значення(річ, "warmth"))


def тепло_закриває(межі, смуга):
    """Чи закриває діапазон тепла запису (`тепло_запису`) смугу дня."""
    поріг = ПОРІГ_ТЕПЛА[смуга]
    від, до = межі
    return до >= поріг and від >= поріг - 1


def причина(річ, смуга):
    """Відоме тепло й конструкція потрібні, щоб верхній шар закрив вид у мороз."""
    if смуга not in ПОРІГ_ТЕПЛА or річ.слот != "верхній_шар":
        return None
    вид = значення(річ, "kind")
    тепло = тепло_запису(річ)
    if вид == НЕВІДОМО or тепло is None:
        return "outerwear_warmth_unknown"
    if смуга in МОРОЗ and (вид not in ("coat", "outer_jacket")
                            or значення(річ, "front_closure") in (НЕВІДОМО, "open")):
        return "outerwear_not_closed"
    return None if тепло_закриває(тепло, смуга) else "outerwear_not_warm"


def межа_погоди(річ, смуга, опади):
    """Відсіює відому невідповідність погоді, лишаючи речі з невідомими ознаками."""
    if річ.слот not in ("верхній_шар", "взуття"):
        return None
    if річ.слот == "верхній_шар":
        тепло = тепло_запису(річ)
        if смуга in ПОРІГ_ТЕПЛА and тепло is not None and not тепло_закриває(тепло, смуга):
            return "outerwear_not_warm"
        if опади in ОПАДИ and значення(річ, "front_closure") == "open":
            return "outerwear_open_in_precipitation"
    else:
        пʼята = значення(річ, "heel_back")
        верх = значення(річ, "vamp")
        відкрите = пʼята in ("open", "strap") or isinstance(верх, dict) and верх.get("depth") in ("deep", "strappy")
        if (смуга in МОРОЗ or опади in ОПАДИ) and відкрите:
            return "footwear_open_in_weather"
        if опади in ("snow", "sleet") and значення(річ, "shoe_height") == "foot":
            return "footwear_low_in_snow"
    if опади in ОПАДИ and короткий_ворс_шкіри(річ):
        return "short_pile_leather_in_precipitation"
    return None


def придатна(річ, смуга):
    """Чи закриває річ свій обов'язковий вид у смузі дня."""
    return причина(річ, смуга) is None


def незакриті(речі, обовʼязкові, смуга):
    """Обов'язкові види (коди дроту), яких склад не закриває придатною річчю."""
    return tuple(вид for вид in обовʼязкові
                 if not any(СЛОТИ.get(р.слот) == вид and придатна(р, смуга) for р in речі))
