"""Рисунок тканини (тема 1, §6.3). Наявність мотиву й помітність — різні факти.

Річ читається пунктами `рисунок` її запису: кожен пункт — одне спостереження. Два слова однієї ознаки — два кандидати (`кандидати_ознаки`): правило каже «так» чи «ні» лише тоді, коли
рішення те саме для обох. «меланж» — фактура нитки, а не рисунок.
"""
from dataclasses import dataclass

from . import питання_речі as таблиця
from .місце_речі import ПРИКРАСИ
from .поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, Річ, за_річчю

# Місця рисунка на переді речі (`print.where`): нижче грудей і на грудях.
СПЕРЕДУ = ("front", "bust")

# Слова запису → назви ознак рисунка.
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
МОТИВИ = frozenset(_МОТИВ_СЛІВ.values())
МАСШТАБИ = tuple(_ОЗНАКИ["scale"][1].values())   # від найдрібнішого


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


@за_річчю
def спостереження(річ):
    """Рисунки речі; () — рисунка нема, None — не знаємо."""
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
    return запис["кандидати"].get(поле, frozenset())


def контрасти(запис):
    """R-PRN-08: можливі рівні внутрішнього контрасту рисунка («tonal», «moderate», «high»), як їх бачить око на фото;
    порожньо — не знаємо."""
    return кандидати_ознаки(запис, "contrast")


def приглушений_звіриний(річ, запис):
    """R-PRN-06: «Animal print in muted colouring behaves as a print-neutral». Приглушене — жодна названа барва носія не
    насичена (слово блоку ISCC: vivid, strong, deep…), хіба що вона нейтраль за назвою (шоколад), і бодай одна — тепла:
    бура, оливкова, крем; теплій барві треба мати тон (K-COL-06). Без теплої приглушений і той, чиї барви не різкі
    (`контрасти`), і сірий без білого: бежево-сірий лео з чорним. Чорно-біла зебра, хоч би біле було кремовим, лишається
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
    різкість = контрасти(запис)
    без_різкого = сірий or bool(різкість) and різкість <= {"tonal", "moderate"}
    return all(н.роль == "так" or гама != "насичені" for н, гама, *_ in ролі) and any(
        н.родина == "тепла" and має_тон or родина in ("brown", "olive") or родина == "yellow" and гама == "приглушені"
        or без_різкого for н, гама, родина, має_тон in ролі)


def виразний(річ):
    """Дрібний повтор або тон у тон може служити тлом (R-PRN-02). Немає виміру злиття на відстані.
    Рисунок високого контрасту (`контрасти`) видно здалеку. Не виводимо його з назви мотиву.
    Приглушений звіриний рисунок сміливим не є (R-PRN-06)."""
    from .річ import носії

    for ч in носії(річ):
        if any(контрасти(п) == {"high"} and (м := кандидати_ознаки(п, "scale")) and "micro" not in м
               and not приглушений_звіриний(ч, п)
               for п in спостереження(ч) or ()):
            return True
    return False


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
        return self.роль == "background" and (self.може_тлом or приглушений_звіриний(self.річ, запис))

    @property
    def може_тлом(self):
        """R-PRN-02: ледь видний чи тон у тон — або сама тканина: ялинка й твід, смуги шкурок хутра."""
        запис = self.запис or {}
        return ("tonal" in контрасти(запис) or "micro" in кандидати_ознаки(запис, "scale")
                or _рисунок_тканини(self.річ, запис))


# Вовна, у якій дрібний густий повтор — переплетення, і хутро, де смуги — шви шкурок.
_ТКАНА_ВОВНА = ("wool suiting", "wool coating", "tweed", "boucle", "flannel")
_ХУТРО = ("fur", "shearling")


def _рисунок_тканини(річ, запис):
    """Чи рисунок — сама будова матеріалу, а не малюнок на ньому: нерізкий, по всій речі, густий."""
    from .правила_речі.основа import носії

    різкість, розмір = контрасти(запис), кандидати_ознаки(запис, "scale")
    if not різкість or "high" in різкість or {*кандидати_ознаки(запис, "density")} != {"dense"}:
        return False
    матеріали = {слово for носій in носії(річ) for м in носій.списки.get("material") or ()
                 if м["where"].є("inside", "trim") is not True for слово in м["what"].слова}
    if запис.get("motif") == "stripes" and not матеріали.isdisjoint(_ХУТРО):
        return True
    return (запис.get("motif") in ("geometric", "check") and bool(розмір) and розмір <= {"micro", "small", "medium"}
            and "small" in розмір and not матеріали.isdisjoint(_ТКАНА_ВОВНА))


def на_виду(носії, видимість_кольору, вдягнено):
    """R-PRN-07. Видимість суцільного повтору, окремого мотиву й ділянки під шаром."""
    спостережені = []
    можливих = {}
    for носій in носії:
        ід, річ = носій.ід, носій.річ
        if носій.видно == "ні" or річ.слот in ПРИКРАСИ:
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
