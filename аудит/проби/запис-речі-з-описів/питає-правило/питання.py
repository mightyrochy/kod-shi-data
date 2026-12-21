"""Проба «питає правило» (#6473): умови правил корпусу про одну річ, поставлені до речі їхніми ж словами.

Рядок — одна умова: код, місця речі, питання моделі, правила, що її читають, і як ту саму умову читає код із чинного
запису (`чинне`: «так» / «ні» / None — запис мовчить). Читачі — самі функції правил ядра, де вони є: інакше порівнювали б
нове питання не з правилом, а з переказом правила.
"""
import gzip, json, sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
sys.path.insert(0, str(КОРІНЬ / "джерела"))
from ядро import запис as З, придатність as П, під_день  # noqa: E402
from ядро.правила_речі import основа as О  # noqa: E402
from ядро.річ import читати  # noqa: E402
from ядро.форма_виробу import з_виробу  # noqa: E402

ОДЯГ = ("сукня", "верх", "верхній_шар", "низ")
ТОРС = ("сукня", "верх", "верхній_шар")
УСІ = (*ОДЯГ, "взуття")


def коди(поле, так, частина=None):
    """Усі кандидати поля серед кодів — «так», жодного — «ні», частина чи мовчання — None."""
    def читач(річ):
        в = О.кандидати(річ, поле, частина)
        є = [к in так for к in в if isinstance(к, str)]
        return None if not є else "так" if all(є) else None if any(є) else "ні"
    return читач


def край(поле, від, до, частина=None):
    """Чи лежить край на шкалі тіла (руки) між двома щаблями включно."""
    назва = (З.ПОЛЯ[поле]["значення"]["частини"][частина] if частина else З.ПОЛЯ[поле]["значення"])["шкала"]
    а, б = З.ШКАЛИ[назва].index(від), З.ШКАЛИ[назва].index(до)

    def читач(річ):
        в = О.кандидати(річ, поле, частина)
        м = З.межі_шкали(назва, в) if в else None
        if м is None:
            return None
        return "так" if а <= м[0] and м[1] <= б else "ні" if м[1] < а or м[0] > б else None
    return читач


def або(*читачі):
    def читач(річ):
        в = [ч(річ) for ч in читачі]
        return "так" if "так" in в else None if None in в else "ні"
    return читач


def тепло(так):
    def читач(річ):
        м = П.тепло_запису(річ)
        return None if м is None else "так" if так(м) else "ні"
    return читач


def рисунок(умова):
    def читач(річ):
        факт = (річ.код or {}).get("print")
        if факт is None or факт.значення in ("невідомо", "не_певний"):
            return None
        в = факт.значення
        if в in ("none", ("none",)):
            return "ні"
        return "так" if any(умова(п) for п in в if isinstance(п, dict)) else "ні"
    return читач


def деталь(що):
    def читач(річ):
        в = О.кандидати(річ, "details")
        if not в:
            return None
        return "так" if що & set(О.кандидати(річ, "details", "what")) else "ні"
    return читач


def форма(яка):
    def читач(річ):
        ф = з_виробу(річ)
        return None if ф is None else "так" if ф.поведінка == яка else "ні"
    return читач


def замша(річ):
    if О.замша_чи_нубук(річ):
        return "так"
    м, п = О.кандидати(річ, "material"), О.кандидати(річ, "surface")
    return "ні" if м and not set(м) & {"leather", "suede", "nubuck"} or п and О.ВОРС not in п else None


def сіль(річ):
    if О.певно(річ, "material", ("leather", "patent_leather", "suede", "nubuck", "shearling")) \
            or П.основне_волокно(річ) in (*П.ВОВНА, "silk"):
        return "так"
    return "ні" if П.основне_волокно(річ) or О.код(річ, "material") == "faux_leather" else None


def утеплене(річ):
    в = П.ступені_утеплення(річ)
    return None if not в else "так" if в == ("warm",) else "ні" if "warm" not in в else None


def плащ(річ):
    return "так" if П.лише_захист(річ) else None if not О.кандидати(річ, "fabric_type") else "ні"


def ошатність(так):
    def читач(річ):
        в = О.кандидати(річ, "dressiness")
        м = З.межі_шкали("ошатність", в) if в else None
        return None if м is None else "так" if так(м) else "ні"
    return читач


def вузька(призначення):
    def читач(річ):
        в = set(О.кандидати(річ, "purpose"))
        return None if not в else "так" if в <= призначення else "ні"
    return читач


Щ = З.ШКАЛИ["ошатність"].index
# (код, місця, питання, правила, чинне)
ПИТАННЯ = (
    # погода
    ("лише_для_спеки", ОДЯГ, "Is the item so light or so open that it suits only warm summer weather and gives no real warmth of its own?",
     ("K-WEA-04 тепло", "K-WEA-03"), тепло(lambda м: м == (0, 0))),
    ("лише_для_холоду", ОДЯГ, "Is the item so thick or padded that a woman would be too hot in it on a mild day of about 18 °C?",
     ("K-WEA-04 тепло", "K-WEA-01"), тепло(lambda м: м == (2, 2))),
    ("гріє_в_мороз", ("верхній_шар",), "Would the item keep a woman warm as her outermost layer in frost, at about -5 °C?",
     ("K-WEA-04 верхній шар", "K-WEA-02", "K-OUT-01"), тепло(lambda м: П.тепло_закриває(м, "frost"))),
    ("гріє_в_холод", ("верхній_шар",), "Would the item be enough as her outermost layer on a cold day, at about +5 °C?",
     ("K-WEA-04 верхній шар", "K-WEA-02"), тепло(lambda м: П.тепло_закриває(м, "cold"))),
    ("надвірний", ("верхній_шар",), "Is it street outerwear (a coat, outdoor jacket, parka, trench), as opposed to an indoor layer such as a blazer, cardigan or vest?",
     ("K-WEA-04 вид", "K-OUT-16"), коди("kind", ("coat", "outer_jacket"))),
    ("нема_чим_закрити", ("верхній_шар",), "Is the front made without anything to close it: no buttons, zip, snaps, hooks, ties or belt? A front that is merely worn undone does not count.",
     ("K-WEA-04 закритість", "K-WEA-07"), коди("front_closure", ("open",))),
    ("плащова_оболонка", ("верхній_шар",), "Is it a trench or raincoat: a thin weatherproof cloth shell with no warm layer?",
     ("K-OUT-20", "K-WEA-04 плащ"), плащ),
    ("навмисно_завеликий", ("верхній_шар",), "Is it cut deliberately oversized: clearly bigger than the body, with a dropped shoulder and spare width?",
     ("K-OUT-38",), коди("fit", ("oversized",))),
    ("псує_сіль", ("верхній_шар",), "Is its outer face made of natural leather, suede, shearling, wool or silk?",
     ("K-OUT-44",), сіль),
    ("два_ряди_ґудзиків", ("верхній_шар",), "Do the front edges overlap with two rows of buttons?",
     ("K-OUT-35",), коди("front_closure", ("double_breasted",))),
    ("капюшон_знімають", ("верхній_шар",), "Is there a hood that can be taken off by a zip, snaps or buttons?", ("K-OUT-40",),
     коди("hood", ("detachable",))),
    ("замша", УСІ, "Is the outer material real suede or nubuck, leather with a short soft nap?",
     ("K-WEA-01-M", "K-WEA-05", "K-WEA-08", "K-OUT-45"), замша),
    ("голі_пальці", ("взуття",), "Does the shoe itself leave the toes bare?", ("K-WEA-04 взуття", "K-HOS-02"),
     коди("toe_shape", ("open",))),
    ("гола_пʼята", ("взуття",), "Does the shoe itself leave the back of the heel bare, or cross it only with a strap?",
     ("K-WEA-04 взуття",), або(коди("heel_opening", ("open",)), коди("heel_back", ("open", "strap")))),
    ("чобіт", ("взуття",), "Is it a boot or ankle boot, covering the ankle bone?", ("K-WEA-04 взуття", "K-WEA-07"),
     коди("kind", ("boots", "ankle_boots"))),
    ("тепле_всередині", ("взуття",), "Is the shoe lined with a warm winter layer such as fur, shearling or thick fleece?",
     ("K-WEA-04 взуття", "K-WEA-01"), утеплене),
    ("гладка_підошва", ("взуття",), "Is the underside of the sole smooth, with no tread?", ("K-WEA-06",),
     коди("tread", ("smooth",))),
    # відкритість і край
    ("ноги_вище_середини_стегна", ("сукня", "низ"), "Does the hem end at mid-thigh or higher?", ("K-KOH-10 ноги",),
     край("length", "underbust", "mid_thigh")),
    ("коліна_відкриті", ("сукня", "низ"), "Does the hem end at the knee or above it, leaving the lower legs bare?",
     ("відмова: ноги", "K-SHO-01"), край("length", "underbust", "knee")),
    ("край_на_стегнах", ОДЯГ, "Does the bottom edge end right at the fullest line of the hips and seat?",
     ("K-FIT-03 стегна", "K-FIT-04"), край("length", "hip", "hip")),
    ("край_на_литці", ("сукня", "низ", "верхній_шар"), "Does the bottom edge end at the widest part of the calf?",
     ("K-FIT-03 ноги",), край("length", "mid_calf", "mid_calf")),
    ("нижче_коліна", ("верхній_шар",), "Does the hem fall below the knee?", ("K-OUT-02",),
     край("length", "below_knee", "floor")),
    ("декольте", ("сукня", "верх"), "Does the neckline open down to the fullest line of the bust or lower?",
     ("K-KOH-10 декольте", "відмова: виріз"), край("neckline", "bust", "waist", "depth")),
    ("плече_голе", ("сукня", "верх"), "Does the item leave at least one shoulder joint bare?",
     ("K-KOH-10 плечі", "відмова: плечі"), або(коди("neckline", ("off_shoulder", "one_shoulder", "halter"), "shape"),
                                               край("sleeve_length", "straps", "sleeveless"))),
    ("руки_голі", ("сукня", "верх"), "Does the item leave the arm bare from mid upper arm down?", ("відмова: руки",),
     край("sleeve_length", "straps", "shoulder")),
    ("спина_гола", ("сукня", "верх"), "Is the back cut open as far down as the shoulder blades or lower?",
     ("K-KOH-10 спина", "відмова: спина"), край("exposure", "bust", "high_hip", "back_depth")),
    ("живіт_голий", ("верх",), "Is the item cropped so short that the belly stays bare?", ("відмова: живіт", "K-PC-08"),
     край("length", "underbust", "underbust")),
    ("квадрат_на_грудях", ТОРС, "Is there a square neckline whose straight lower edge lies on the fullest line of the bust?",
     ("K-FIT-03 груди",), lambda р: (lambda ф, г: "ні" if ф == "ні" or г == "ні" else "так" if (ф, г) == ("так", "так") else None)(
         коди("neckline", ("square",), "shape")(р), край("neckline", "bust", "bust", "depth")(р))),
    ("халява_на_литці", ("взуття",), "Does the shaft of the boot end at the widest part of the calf?", ("K-SHO-05",),
     край("shoe_height", "mid_calf", "mid_calf")),
    ("просвічує", ОДЯГ, "Can the body, the underwear or the clothes beneath be seen through the main fabric?", ("K-PC-08",),
     коди("sheerness", ("sheer", "semi_sheer"))),
    # блиск і поверхня
    ("іскриться_чи_дзеркалить", УСІ, "Does the whole item sparkle or mirror (sequins, lurex, rhinestones all over, metallic or patent finish), and not just a small detail?",
     ("K-KOH-06", "K-MAT-04"), коди("shine", ("mirror", "sparkly"))),
    ("мʼякий_полиск", УСІ, "Does the main material have a soft silky sheen of its own, like satin?", ("K-MAT-04 тло", "K-MAT-04 число"),
     коди("shine", ("silky",))),
    ("видимий_рельєф", УСІ, "Does the main material have a relief you can see: ribs, pile, loops, quilting, grain, crinkles?",
     ("R-TEX-02", "K-COL-03", "K-SHO-02"), lambda р: (lambda в: None if в is None else "ні" if в == "так" else "так")(
         коди("surface", ("smooth",))(р))),
    ("стікає_складками", ОДЯГ, "Does the item fall in soft flowing folds under its own weight?", ("K-MAT-02 плин",), форма("flow")),
    ("тримає_форму", ОДЯГ, "Does the item stand away from the body and hold crisp lines by itself?", ("K-MAT-02 форма",), форма("hold_shape")),
    # рисунок, фокус, інтерес
    ("є_рисунок", УСІ, "Is there a pattern made with colour on the material (stripes, checks, flowers, lettering, animal print)? Seams, texture and plain colour panels do not count.",
     ("K-PAL-10", "K-CRA-01", "K-COL-10", "R-PRN-03"), рисунок(lambda п: True)),
    ("рисунок_видно_здалеку", УСІ, "Is there a colour pattern that stays clearly readable from across a room?",
     ("K-COL-10", "R-PRN-02 тло"), рисунок(lambda п: п.get("contrast") == "high" and п.get("scale") in ("small", "medium", "large"))),
    ("рисунок_більший_за_долоню", УСІ, "Is there a colour pattern in which a single motif is wider than a palm?",
     ("відмова: великий принт", "K-CRA-02"), рисунок(lambda п: п.get("scale") == "large")),
    ("один_великий_мотив", УСІ, "Is there one large, sharply contrasting image or motif placed on the front?", ("K-CRA-02", "K-COMP-05"),
     рисунок(lambda п: п.get("placement") == "placed" and п.get("contrast") == "high" and п.get("scale") == "large" and п.get("where") == "front")),
    ("оздоба_що_тримає_око", ОДЯГ, "Does the item have a cutout, ruffles, beads, lace or embroidery?", ("K-CRA-01", "K-SIL-09"),
     деталь({"cutout", "ruffles", "beads", "lace", "embroidery"})),
    ("стрілки", ("низ",), "Is there a pressed crease running down the front of each leg?", ("K-SIL-04",), деталь({"creases"})),
    ("висока_посадка", ("низ",), "Does the waistband sit at the natural waist or above it?", ("K-PC-08",), коди("rise", ("high",))),
    # метал
    ("є_метал", УСІ, "Is any metal visible on the item (buttons, zip, buckle, chain, rivets)?", ("K-CRA-07", "K-PAL-11", "K-COL-06-M"),
     lambda р: (lambda в: None if в is None else "ні" if в == "так" else "так")(коди("metal_tone", ("none",))(р))),
    ("метал_жовтий", УСІ, "Is any visible metal on the item a warm yellow tone (gold, brass)?", ("K-CRA-07", "K-PAL-11"), коди("metal_tone", ("yellow",))),
    ("метал_білий", УСІ, "Is any visible metal on the item a cool silvery tone?", ("K-CRA-07", "K-PAL-11"), коди("metal_tone", ("white",))),
    # нагода
    ("забуденний_для_свята", УСІ, "Would the item look too casual at a formal evening celebration?", ("K-KOH-07 низ смуги", "K-KOH-02"),
     ошатність(lambda м: м[1] < Щ("smart"))),
    ("заошатний_для_буднів", УСІ, "Would the item look overdressed on an ordinary weekday errand?", ("K-KOH-07 верх смуги", "K-KOH-02"),
     ошатність(lambda м: м[0] > Щ("neat"))),
    ("для_сну", ("сукня", "верх", "низ"), "Is the item made for sleeping in?", ("K-PUR-02",), вузька({"sleep"})),
    ("лише_спорт_пляж_дім", УСІ, "Is the item made only for sport, the beach or lounging at home, and out of place anywhere else?", ("K-PUR-01",),
     вузька({"sport", "resort", "home", "sleep"})),
)
ЗА_КОДОМ = {п[0]: п for п in ПИТАННЯ}

# Умови, яких на «так / ні» про одну річ не розкласти: правило порівнює величину речі з іншою річчю, з нею самою чи з
# числом дня, відомим лише тоді, — або знає лише крамниця.
ВЕЛИЧИНИ = {
    "колір: відтінки й частки": ("K-COL-01", "K-COL-02", "K-COL-03", "K-COL-06", "K-PAL-03", "K-PAL-04", "K-PAL-09", "K-PAL-10", "K-PAL-16", "K-PAL-17", "R-COL-16", "R-COL-17"),
    "ошатність «від–до» проти смуги дня": ("K-KOH-07", "K-KOH-02", "K-SHO-03", "K-MAT-01"),
    "тепло числом (вид, товщина, рукав, довжина, підкладка)": ("K-WEA-01", "K-WEA-02", "K-WEA-03"),
    "де край на тілі — проти краю іншої речі": ("K-WEA-07", "K-SHO-01", "K-OUT-03", "K-OUT-04", "K-FIT-04", "K-EDG-01"),
    "глибина вирізу проти довжини кольє": ("K-JEW-01",),
    "де кінчається рукав — проти рукавички": ("K-GLV-02",),
    "висота підбора, см — проти її межі й ходи": ("K-SHO-16", "відмова: підбор до N см"),
    "рисунок: мотив, розмір, барви — проти другого рисунка": ("R-PRN-03", "K-COL-10", "R-PRN-05"),
    "вид рельєфу — проти рельєфу іншої речі": ("R-TEX-02", "K-ACC-10"),
    "жанр речі — спільний для всіх речей": ("K-CRA-09",),
    "об’єм за зонами": ("K-SIL-01", "K-SIL-03", "K-CRA-06"),
    "вид речі": ("K-CRA-01", "K-ACC-13"),
    "її прохання й відмови: 16 полів таблиці кодами": ("her_wish",),
}
ЛИШЕ_КРАМНИЦЯ = {"захист від води": ("K-WEA-05", "K-WEA-08", "K-WEA-01-M", "K-OUT-24"), "склад волокон": ("K-OUT-44", "K-MAT-03"),
                 "ціна за носіння": ("K-PRC-01",), "чи можна поміняти підошву": ("K-PRC-02",), "сезон крамниці": ("K-WEA-04",)}


def для(місце):
    return [п for п in ПИТАННЯ if місце in п[1]]


def записи(іди):
    """{ід: (запис, Річ)} — чинний запис речі й вона ж, прочитана ядром."""
    іди, вихід = set(іди), {}
    with gzip.open(КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ключ, з = json.loads(рядок)
            ід = ключ.split("@")[0]
            if ід in іди:
                вихід[ід] = з, читати({"id": ід, "слот": з["місце"], "мітки_речі": з, "фото": (ід + ".jpg",)})
    return вихід


if __name__ == "__main__":
    умов = sum(len(п[3]) for п in ПИТАННЯ)
    print("умов правил:", умов, "різних питань:", len(ПИТАННЯ))
    for м in УСІ:
        print(м, len(для(м)))
    речі = json.loads((ТУТ.parent / "повернення/речі.json").read_text(encoding="utf-8"))
    з = записи(р["id"] for р in речі)
    import collections
    for к, місця, _, _, ч in ПИТАННЯ:
        print(к, dict(collections.Counter(str(ч(з[р["id"]][1])) for р in речі if р["місце"] in місця)))
