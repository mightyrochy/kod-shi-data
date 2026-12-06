"""Фактури й принти з коду речі та видимості у складі (тема 1, §6.3–6.5)."""
from dataclasses import dataclass, replace
from itertools import combinations

from .відтінки import ВІДТІНКИ
from .запис import діє
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ

ТЕМА = "матеріали, фактури, принти"

# Ті самі знахідки йдуть у ремонт і у спільне мірило.
_ЗМІНА_СКЛАДУ = "pattern_pair_needs_anchor"

# Назви класів беруться зі словника запису. Порядок і застосування — R-TEX-02.
БЛИСКУЧІ = frozenset(("glossy", "mirror", "sparkly"))
_БЛИСК_ЯК_ФОКУС = frozenset(("mirror", "sparkly"))
_ФАКТУРНІ_ТКАНИНИ = frozenset(("tweed", "boucle", "corduroy"))  # R-TEX-01, виражена фактура
_ПІД_ВЕРХНІМ = frozenset(("верх", "низ", "сукня", "комплект"))
_МОДИФІКАТОРИ_ТИХИХ = ("very_pale_", "pale_", "light_grayish_", "grayish_", "dark_grayish_", "blackish_")
# NBS SP 440: ахромати й названі модифікатори нижчих гілок хроми в таблицях кольороназв.
_ТИХІ_ВІДТІНКИ = frozenset(код for код, опис in ВІДТІНКИ.items()
                           if опис["родина"] == "achromatic"
                           or any(код[:len(м)] == м for м in _МОДИФІКАТОРИ_ТИХИХ))
# Попередні варіанти K-MAT-04-L, K-MAT-04-A і R-PRN-09 сюди входять для вимкнення старих дублів.
ПРАВИЛА = frozenset(("K-COL-10", "K-MAT-01", "K-MAT-04", "K-MAT-04-L", "K-MAT-04-A", "K-MAT-05",
                    "K-MAT-06", "R-PRN-01", "R-PRN-02", "R-PRN-03", "R-PRN-04", "R-PRN-05", "R-PRN-06",
                    "R-PRN-07", "R-PRN-08", "R-PRN-09", "R-PRN-09a", "R-PRN-09b", "R-TEX-01", "R-TEX-02"))

# R-PRN-03, РІШЕННЯ-26: за межами класів запис точно розрізняє ці масштаби.
_РОЗВЕДЕНІ_КЛАСИ = (frozenset(("micro", "medium")), frozenset(("micro", "large")),
                     frozenset(("small", "large")))


@dataclass(frozen=True)
class Поверхня:
    номер: str
    місце: str
    блиск: str | None
    рельєф: str | None
    тканина: str | None
    відтінки: tuple
    принти: tuple | None


def _код(код, поле):
    значення = код.get(поле)
    return значення if isinstance(значення, str) and значення not in ("unknown", НЕВІДОМО, НЕ_ПЕВНИЙ, "не_стосується", "none") else None


def _поверхня(номер, місце, код):
    принт = код.get("print")
    if принт == "none" or not діє("print", місце):
        принти = ()
    elif isinstance(принт, (list, tuple)) and all(isinstance(п, dict) for п in принт):
        принти = tuple(п for п in принт if _код(п, "motif")) or None
    else:
        принти = None
    барви = код.get("colour")
    відтінки = (tuple(в["shade"] for в in барви if isinstance(в, dict) and _код(в, "shade") in ВІДТІНКИ)
                if isinstance(барви, (list, tuple)) else ())
    return Поверхня(номер, місце, _код(код, "shine"), _код(код, "surface"),
                    _код(код, "fabric_type"), відтінки, принти)


def поверхні(склад, речі, носіння=()):
    """Одна поверхня на видиму річ чи частину комплекту; видимість під шаром бере зі складу."""
    спосіб = {р["item"]: р for р in носіння}
    # Лише зовнішній шар, який не позначено розстебнутим, робить видимість нижчої речі невизначеною.
    перекриття = any(р.слот == "верхній_шар" and спосіб.get(а["н"], {}).get("unbuttoned") != "yes"
                     for а, р in zip(склад, речі))
    for а, річ in zip(склад, речі):
        н = а["н"]
        видно = спосіб.get(н, {}).get("visible_under_coat")
        if видно == "no" or перекриття and річ.слот in _ПІД_ВЕРХНІМ and видно != "yes":
            continue
        код = {п: ф.значення for п, ф in річ.код.items()}
        разом = _поверхня(н, річ.слот, код)
        частини = код.get("parts")
        if річ.слот != "комплект" or not isinstance(частини, (list, tuple)) or not частини:
            yield разом
            continue
        поверхні_частин = tuple(_поверхня(н, ч["slot"], ч) for ч in частини if isinstance(ч, dict) and "slot" in ч)
        yield from поверхні_частин
        # Старий запис може знати ознаку комплекту цілком без адреси частини.
        блиск = (разом.блиск if разом.блиск in БЛИСКУЧІ
                 and not any(ч.блиск in БЛИСКУЧІ for ч in поверхні_частин) else None)
        принти = разом.принти if all(ч.принти is None for ч in поверхні_частин) else None
        if блиск or принти:
            yield replace(разом, блиск=блиск, принти=принти, рельєф=None, тканина=None)


def _родини(відтінки):
    # Білий і чорний — різні колірні нитки, хоча обидва належать до ахроматів.
    return {в if ВІДТІНКИ[в]["родина"] == "achromatic" else ВІДТІНКИ[в]["родина"] for в in відтінки}


def _фон(поверхня, принт):
    """Фактурний повтор або тихий анімалістичний фон за ознаками запису."""
    if принт.get("placement") != "all_over":
        return None
    контраст = _код(принт, "contrast")
    if контраст == "tonal" or принт.get("scale") == "micro" and контраст != "high":
        return "R-PRN-02"
    # NBS SP 440, таблиці кольороназв: палева/сірувата/чорнувата гілка та ахромати.
    # Тональний повтор уже має окреме правило. Тут усі записані барви анімалістики тихої гілки,
    # а виразний контраст і локальний рисунок залишаються видимим акцентом.
    if (принт["motif"] == "animal_skin" and контраст == "moderate" and поверхня.відтінки
            and set(поверхня.відтінки) <= _ТИХІ_ВІДТІНКИ):
        return "R-PRN-06"
    return None


def _заява(правило, код, поверхні, факти, *, опора=False, ремонт=None):
    номери = tuple(dict.fromkeys(п.номер for п in поверхні))
    дані = {"факти": факти, "назва": None, "сила": None, "вага": None, "ремонт": ремонт, "регістр": "репліка"}
    if опора:
        дані.update(опора=True, ролі=[{"item": н, "role": "echo"} for н in номери])
    return правило, код, номери, дані


def _відома_пара(лівий, правий, сміливо, нейтральна_опора):
    а, п = лівий
    б, q = правий
    місця = (а, б)
    масштаб_а, масштаб_б = _код(п, "scale"), _код(q, "scale")
    те_саме = масштаб_а == масштаб_б and масштаб_а in ("small", "medium", "large")
    розведено = isinstance(масштаб_а, str) and isinstance(масштаб_б, str) and (
        frozenset((масштаб_а, масштаб_б)) in _РОЗВЕДЕНІ_КЛАСИ)
    факти = {"first_scale": масштаб_а, "second_scale": масштаб_б}
    if п["motif"] == q["motif"]:
        if те_саме:
            # Масштабів у сантиметрах код не знає. Однаковий клас — знак перевірити пару, зокрема фактуру.
            yield _заява("R-PRN-03", "pattern_pair_same_scale_class", місця, факти)
        elif розведено and а.рельєф and б.рельєф and а.рельєф != б.рельєф:
            yield _заява("R-PRN-03", "pattern_pair_scale_and_texture", місця, факти, опора=True)
        return
    if {п["motif"], q["motif"]} == {"stripes", "check"}:  # Обидва класи за словником складаються з прямих ліній.
        yield _заява("R-PRN-04", "pattern_pair_straight_lines", місця, {}, опора=True)
    if а.відтінки and б.відтінки and not (_родини(а.відтінки) & _родини(б.відтінки)):
        if те_саме and not (сміливо and нейтральна_опора):
            yield _заява("R-PRN-05", _ЗМІНА_СКЛАДУ, місця, факти,
                         ремонт="Choose a plain item in place of one print or pick prints with a shared colour or different scales.")
        elif not сміливо:
            yield _заява("K-COL-10", "pattern_pair_no_recorded_colour_link", місця, {})


def намір_дня(ситуація):
    наміри = ситуація.сказала["намір"]
    return наміри[-1].значення if наміри != НЕВІДОМО and наміри else None


def заяви(склад, речі, носіння=(), *, намір=None):
    """Обчислює факти й зауваження теми на фактичних учасниках; спільний суд додає адресата."""
    видимі = tuple(поверхні(склад, речі, носіння))
    блиск = tuple(п for п in видимі if п.блиск in БЛИСКУЧІ)
    if блиск:
        yield _заява("K-MAT-04", "visible_shine_surfaces", блиск, {"count": len(блиск)})
    # K-MAT-04 (§6.5): у записаної однотонної групи різний рельєф дає опору.
    однотонні = [п for п in видимі if п.місце in _ПІД_ВЕРХНІМ or п.місце == "верхній_шар"]
    if однотонні and all(п.рельєф and п.відтінки and п.принти == () for п in однотонні):
        родини = _родини(в for п in однотонні for в in п.відтінки)
        рельєфи = sorted({п.рельєф for п in однотонні})
        if len(родини) == 1 and len(рельєфи) > 1:
            yield _заява("K-MAT-04", "monochrome_texture_contrast", однотонні, {"surfaces": рельєфи}, опора=True)
    значущі = []
    for поверхня in видимі:
        if поверхня.блиск in _БЛИСК_ЯК_ФОКУС:
            yield _заява("R-TEX-02", "visible_shine_focus", (поверхня,), {"shine": поверхня.блиск})
        if поверхня.тканина in _ФАКТУРНІ_ТКАНИНИ:
            yield _заява("R-TEX-01", "visible_pronounced_texture", (поверхня,), {"fabric_type": поверхня.тканина})
        for принт in поверхня.принти or ():
            if принт["motif"] == "camouflage":
                yield _заява("R-PRN-09b", "visible_civilian_camouflage", (поверхня,), {})
            if (фон := _фон(поверхня, принт)) is not None:
                yield _заява(фон, "visible_pattern_background", (поверхня,), {"motif": принт["motif"]})
                continue
            розміщення = принт.get("placement")
            if розміщення in ("placed", "border"):
                код = "visible_placed_pattern_focus" if розміщення == "placed" else "visible_border_pattern_edge"
                yield _заява("R-PRN-07", код, (поверхня,), {"motif": принт["motif"]})
            значущі.append((поверхня, принт))
    нейтраль = any(п.принти == () and діє("print", п.місце) and п.відтінки
                   and all(ВІДТІНКИ[в]["родина"] == "achromatic" for в in п.відтінки) for п in видимі)
    for лівий, правий in combinations(значущі, 2):
        if лівий[0] is not правий[0]:
            yield from _відома_пара(лівий, правий, намір == "fashion_forward", нейтраль)



def вади(склад):
    """Адаптує ремонтовані знахідки до спільного мірила (Суд-наново, #5560)."""
    from .вади import Вада

    адреси = tuple({"н": р.ід} for р in склад.речі)
    for правило, код, речі, _ in заяви(адреси, склад.речі, getattr(склад, "носіння", ()),
                                      намір=намір_дня(склад.ситуація)):
        if код == _ЗМІНА_СКЛАДУ:
            yield Вада(правило, речі,
                       "Різні видимі принти одного класу масштабу без спільної записаної колірної родини.",
                       "soft")
