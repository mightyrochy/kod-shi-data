"""Рисунок тканини (тема 1, §6.3). Наявність мотиву й помітність — різні факти.

Речі з новим записом читаються пунктами `рисунок`: кожен пункт — одне спостереження тими самими назвами ознак, що й
давній запис. Два слова однієї ознаки — два кандидати (`кандидати_ознаки`): правило каже «так» чи «ні» лише тоді, коли
рішення те саме для обох. «меланж» — фактура нитки, а не рисунок.
"""
from dataclasses import dataclass, replace
from math import hypot

from . import питання_речі as таблиця
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, Річ, Факт

# Місця рисунка на переді речі (`print.where`): нижче грудей і на грудях.
СПЕРЕДУ = ("front", "bust")

# Слова нового запису → назви ознак рисунка.
_МОТИВ_СЛІВ = {
    "stripe": "stripes", "check": "check", "dots": "polka_dot", "floral": "floral", "foliage": "botanical",
    "animal skin": "animal_skin", "animals and figures": "figurative", "geometric": "geometric",
    "paisley": "ornament", "abstract": "abstract", "picture": "figurative", "lettering": "lettering",
    "folk ornament": "ukrainian_ethno", "camouflage": "camouflage",
}
_НЕ_РИСУНОК = frozenset(("melange",))
_ОЗНАКИ = {
    "scale": ("size", {"barely visible": "micro", "small": "small", "medium": "medium", "large": "large"}),
    "contrast": ("contrast", {"quiet": "tonal", "medium": "moderate", "sharp": "high"}),
    "geometry": ("lines", {"round": "curves", "straight": "angles"}),
    "placement": ("where", {"all over": "all_over", "one spot": "placed", "edge": "border"}),
    "density": ("density", {"dense": "dense", "sparse": "open"}),
    "direction": ("direction", {"lengthwise": "vertical", "crosswise": "horizontal", "diagonal": "diagonal"}),
    "where": ("spot", {
        "upper chest": "bust", "bust": "bust", "under bust": "front", "waist": "front", "hip bones": "front",
        "neck": "neckline", "collarbones": "neckline", "back": "back", "arm": "sleeves",
        "widest hips": "hem", "mid-thigh": "hem", "above knee": "hem", "knee": "hem",
        "below knee": "hem", "widest calf": "hem", "below calf": "hem", "ankle": "hem",
        "foot": "hem", "floor": "hem",
    }),
}


def _значення(кандидати):
    """Одна назва чи «не певний» між кількома."""
    return next(iter(кандидати)) if len(кандидати) == 1 else НЕ_ПЕВНИЙ


def _спостереження_пункту(пункт):
    """Пункт `рисунок` → спостереження; None — це не рисунок (меланж)."""
    що = пункт["what"]
    названі = set(що.слова) if що.знаємо else set()
    if названі and названі <= _НЕ_РИСУНОК:
        return None
    названі -= _НЕ_РИСУНОК
    кандидати, запис = {}, {}
    for поле, (частина, слова) in _ОЗНАКИ.items():
        відповідь = пункт[частина]
        сказане = відповідь.слова if відповідь.знаємо else ()
        в = frozenset(слова[с] for с in сказане if с in слова)
        if сказане and len(в) and all(с in слова for с in сказане):
            кандидати[поле], запис[поле] = в, _значення(в)
    if "tonal" in названі:
        # R-PRN-02: тон у тон — тихий рисунок, хоч би якої форми.
        кандидати["contrast"] = frozenset(("tonal",))
        запис["contrast"] = "tonal"
        названі.discard("tonal")
    мотиви = frozenset(_МОТИВ_СЛІВ[с] for с in названі if с in _МОТИВ_СЛІВ)
    if len(мотиви) == len(названі) == 1:
        запис["motif"] = next(iter(мотиви))
    elif названі:
        запис["motif"] = НЕ_ПЕВНИЙ
    elif not що.знаємо:
        запис["motif"] = НЕВІДОМО
    # «круглі, прямі» — обидві форми разом, а не вагання.
    if len(кандидати.get("geometry", ())) > 1:
        кандидати["geometry"], запис["geometry"] = frozenset(("mixed",)), "mixed"
    запис["кандидати"] = кандидати
    return запис


def _невідомий_список(запис):
    """Списку рисунків у записі нема: чи модель пропустила питання (тоді не знаємо), а не сказала, що нема."""
    опис = таблиця.ПИТАННЯ["pattern"]
    if запис.місця and not set(опис.get("місця", запис.місця)) & set(запис.місця):
        return False
    return запис.редакція > опис.get("звичне_до_редакції", 0)


def _спостереження_запису(річ):
    """() — рисунка нема; None — не знаємо."""
    from .правила_речі.основа import носії

    вихід = []
    for запис in носії(річ):
        пункти = запис.списки.get("pattern")
        if пункти is None and _невідомий_список(запис):
            return None
        вихід.extend(п for пункт in пункти or () if (п := _спостереження_пункту(пункт)) is not None)
    return tuple(вихід)


def кандидати_ознаки(запис, поле):
    """Можливі назви ознаки спостереження; порожньо — не знаємо."""
    if "кандидати" in запис:
        return запис["кандидати"].get(поле, frozenset())
    значення = запис.get(поле)
    return frozenset((значення,)) if isinstance(значення, str) and значення not in (НЕВІДОМО, НЕ_ПЕВНИЙ) else frozenset()


def контрасти(річ, запис):
    """Можливі рівні внутрішнього контрасту («tonal», «moderate», «high»); порожньо — не знаємо."""
    if "кандидати" in запис:
        return кандидати_ознаки(запис, "contrast")
    мітка = контраст(річ, запис)
    return frozenset((мітка,)) if мітка in ("tonal", "moderate", "high") else frozenset()


def мотив(код, запас):
    """Складений print має першість і коли він заперечує рисунок. Зберігаємо джерело спостереження."""
    факт = код.get("print")
    if факт is None:
        return запас
    дані = факт.значення
    if дані in (НЕВІДОМО, НЕ_ПЕВНИЙ):
        return факт
    if дані == "none" or дані in (("none",), ["none"]):
        return replace(факт, значення="solid")
    if not isinstance(дані, (list, tuple)) or not дані:
        return Факт()
    # Кілька мотивів чи спостереження без назви мотиву засвідчують рисунок. Усі складові лишаються в print.
    назви = {п["motif"] for п in дані if isinstance(п, dict) and isinstance(п.get("motif"), str)
             and п["motif"] not in (НЕВІДОМО, НЕ_ПЕВНИЙ, "none")}
    from .назва_з_запису import назва_мотиву
    назва = назва_мотиву(next(iter(назви))) if len(назви) == 1 and len(дані) == 1 else "принт"
    return replace(факт, значення=назва)


def приглушений_звіриний(річ, запис):
    """R-PRN-06: «Animal print in muted colouring behaves as a print-neutral». Приглушене — жодна названа барва носія не
    насичена (слово блоку ISCC: vivid, strong, deep…), хіба що вона нейтраль за назвою (шоколад), і бодай одна — тепла:
    бура, оливкова, крем; теплій барві треба мати тон (K-COL-06). Без теплої приглушений і той, чиї барви не різкі
    (`контраст`), і сірий без білого: бежево-сірий лео з чорним. Чорно-біла зебра, хоч би біле було кремовим, лишається
    гучною. Барви, якої запис не називає, за приглушену не беремо."""
    if запис.get("motif") != "animal_skin":
        return False
    from .барви_складу import відтінки
    from .відтінки import ВІДТІНКИ
    from .кольори_схеми import гама_коду, нейтраль_коду, тони_блоку

    коди = відтінки(річ)
    if not all(к in ВІДТІНКИ for к in коди):
        return False
    ролі = [(нейтраль_коду(к), гама_коду(к), ВІДТІНКИ[к]["родина"], bool(тони_блоку(к))) for к in коди]
    сірий = {родина for _, _, родина, _ in ролі} == {"achromatic"} and any(
        "gray" in к for к in коди) and not any("white" in к for к in коди)
    різкість = контрасти(річ, запис)
    без_різкого = сірий or bool(різкість) and різкість <= {"tonal", "moderate"}
    return all(н.роль == "так" or гама != "насичені" for н, гама, *_ in ролі) and any(
        н.родина == "тепла" and має_тон or родина in ("brown", "olive") or родина == "yellow" and гама == "приглушені"
        or без_різкого for н, гама, родина, має_тон in ролі)


def виразний(річ):
    """Дрібний повтор або тон у тон може служити тлом (R-PRN-02). Немає виміру злиття на відстані.
    Рисунок високого контрасту (`контраст`) видно здалеку. Не виводимо його з назви мотиву.
    Приглушений звіриний рисунок сміливим не є (R-PRN-06)."""
    from .річ import носії

    for ч in носії(річ):
        if any(контрасти(ч, п) == {"high"} and (м := кандидати_ознаки(п, "scale")) and "micro" not in м
               and not приглушений_звіриний(ч, п)
               for п in спостереження(ч) or ()):
            return True
    return False


def спостереження(річ):
    """Один достовірний запис. () — однотонна, None — невідомо, варіанти не співіснують."""
    if річ.запис is not None:
        return _спостереження_запису(річ)
    факт = (річ.код or {}).get("print")
    if факт is None:
        return () if річ.поля["візерунок"].значення in ("solid", "однотон", "однотонний") else None
    дані = факт.значення
    if дані in ("none", ("none",), ["none"]):
        return ()
    if isinstance(дані, (list, tuple)) and дані and all(isinstance(п, dict) for п in дані):
        return tuple(дані)
    return None


@dataclass(frozen=True)
class Рисунок:
    ід: str             # адреса речі образу
    річ: Річ           # носій рисунка, зокрема окрема частина
    запис: dict | None
    видно: str
    роль: str | None   # задум стилістки для видимого рисунка
    єдиний: bool       # тільки цей рисунок на носії

    @property
    def тло(self):
        """R-PRN-02, R-PRN-06. Однієї ознаки запису для ролі в образі замало."""
        запис = self.запис or {}
        return self.роль == "background" and (може_бути_тлом(self.річ, запис) or приглушений_звіриний(self.річ, запис))


# Частки барв запис називає десятими; менше — деталь, а не барва рисунка. Це точність входу: у корпусі числа нема.
КРОК_ЧАСТКИ = 0.1
_ПОХИБКА = 1e-9


def контраст(річ, запис):
    """R-PRN-08. Внутрішній контраст рисунка: «tonal», «moderate», «high» чи те, що каже запис.

    «Internal print contrast is computable: the L* spread between the swatch's dominant colours, expressed in value
    steps — ≤1 quiet · 2–3 standard · >3 loud». Домінантні — дві барви з найбільшими частками (рівна другій — теж).
    Тихим рисунок є, коли на крок сходяться всі його барви: дрібна різка крапка на рівному полі тихою його не лишає.
    Неназвана решта теж може бути панівною чи різкою: тоді кажемо лише те, чого вона не змінить. Барва, якої менше за
    крок запису часток (`КРОК_ЧАСТКИ`), панівною не є.
    «Chroma spread assessed separately»: порога для неї корпус не дає, тож коли світлота близька, а насиченість барв
    розходиться так само далеко (червоне з чорним), відповідає мітка з фото. Вона ж — там, де барв не досить: окремий
    мотив, комплект, одна названа барва, невідомі частки."""
    from .барви_складу import відтінки
    from .відтінки import ВІДТІНКИ
    from .правила_речі.основа import код
    from .світлота import КРОК_СВІТЛОТИ

    мітка = запис.get("contrast")
    if "кандидати" in запис:
        return мітка
    if річ.слот == "комплект" or запис.get("placement") != "all_over" or len(спостереження(річ) or ()) != 1:
        return мітка
    склад, коди = код(річ, "colour"), відтінки(річ)
    if not склад or len(коди) < 2 or len(склад) != len(коди) or not all(к in ВІДТІНКИ for к in коди):
        return мітка
    частки = [б.get("share") for б in склад]
    if not all(type(ч) in (int, float) and ч > 0 for ч in частки):
        return мітка
    світлоти, насиченості = zip(*((l, hypot(a, b)) for l, a, b in (ВІДТІНКИ[к]["lab"] for к in коди)), strict=True)
    друга, решта = sorted(частки)[-2], 1 - sum(частки)
    if друга < КРОК_ЧАСТКИ or решта > друга - _ПОХИБКА:
        return мітка
    панівні = [с for с, ч in zip(світлоти, частки, strict=True) if ч >= друга]
    кроків, усього, хроми = (round((max(р) - min(р)) / КРОК_СВІТЛОТИ) for р in (панівні, світлоти, насиченості))
    if кроків > 3:
        return "high"
    if хроми > 3:
        return мітка
    if кроків > 1:
        return "moderate"
    return "tonal" if усього <= 1 and решта < _ПОХИБКА else мітка


def може_бути_тлом(річ, запис):
    return "tonal" in контрасти(річ, запис) or "micro" in кандидати_ознаки(запис, "scale")


def на_виду(носії, видимість_кольору, вдягнено):
    """R-PRN-07. Видимість суцільного повтору, окремого мотиву й ділянки під шаром."""
    from .запис import діє

    спостережені = []
    можливих = {}
    for носій in носії:
        ід, річ = носій.ід, носій.річ
        if носій.видно == "ні" or not діє("print", річ.слот):
            continue
        записи = спостереження(річ)
        спостережені.append((носій, записи))
        # Невідомий запис теж може містити рисунок на цій самій адресі.
        можливих[ід] = можливих.get(ід, 0) + (1 if записи is None else len(записи))

    for носій, записи in спостережені:
        ід, річ = носій.ід, носій.річ
        як = вдягнено.get(ід, {})
        показано = як.get("print_visible")
        if записи is None:
            yield Рисунок(ід, річ, None, "невідомо", None, False)
            continue
        for запис in записи:
            # Поле носіння стосується всієї речі. Підтвердження одного з кількох
            # рисунків не дозволяє вибрати, який саме видно.
            єдиний = len(записи) == 1
            окремий = можливих[ід] == 1
            if окремий and показано == "no":
                continue
            видно = "невідомо"
            if окремий and показано == "yes":
                видно = "так"
            elif запис.get("placement") == "all_over":
                видно = видимість_кольору[ід] if ід == річ.ід else носій.елемент
            elif запис.get("where") in СПЕРЕДУ:
                видно = носій.видно
            роль = як.get("print_role") if окремий and видно == "так" else None
            yield Рисунок(ід, річ, запис, видно, роль, єдиний)
