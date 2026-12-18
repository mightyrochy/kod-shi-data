"""Решта питань, які читають правила: де слова опису дають відповідь, а де ні. Лише код, без мовної моделі.

Запуск із кореня репозиторію (після `сестри.py родини`):
    python3 аудит/проби/запис-речі-з-описів/сестри/питання.py    # -> питання.json, ПИТАННЯ.md, довжина.json

Кожне питання — грубе, із закритими відповідями. «Зони» зводять чинний код до тих самих відповідей; «словник» —
вирази, які код шукає в тексті опису. Вирази писано з мови, а не з речей: описів для цього не читано.
«спершу» — заперечення й чужі звороти, які вирізають із тексту до пошуку; «мовчання» — відповідь, коли опис про це
не каже нічого (годиться лише там, де повний опис про наявне сказав би).
"""
import collections
import itertools
import json
import re
import sys
from pathlib import Path

ТЕКА = Path(__file__).resolve().parent
sys.path.insert(0, str(ТЕКА))
import сестри  # noqa: E402

ОДЯГ = {"сукня", "верх", "верхній_шар"}
ІНШЕ = "*"
ПИТАННЯ = [
    {"назва": "плечі відкриті", "поле": ("neckline", "shape"), "місця": {"сукня", "верх"},
     "зони": {"так": ["off_shoulder", "one_shoulder", "halter", "strapless"], "ні": [ІНШЕ]},
     "словник": {"так": r"off[- ]the[- ]shoulder|off[- ]shoulder|one[- ]shoulder|halter|strapless|bandeau|bardot"},
     "мовчання": "ні"},
    {"назва": "виріз: під шию чи відкритий", "поле": ("neckline", "depth"), "місця": ОДЯГ,
     "зони": {"під шию": ["neck"], "відкритий": ["collarbone", "bust", "underbust", "waist"]},
     "словник": {
         "під шию": r"crew ?neck|turtleneck|mock[- ]neck|high[- ]neck|funnel[- ]neck|stand[- ]up collar|stand collar"
                    r"|jewel neck|polo neck|roll[- ]neck|high,? [a-z -]{0,20}neckline|buttoned to the neck|hooded|hoodie",
         "відкритий": r"v[- ]neck|v[- ]shaped neck|scoop|square neck|sweetheart|plunging|plunge|boat ?neck|bateau"
                      r"|off[- ]the[- ]shoulder|deep neckline|low[- ]cut|wrap neckline|surplice|strapless|u[- ]neck"
                      r"|cowl|halter|lapels?|open neckline|wide neckline"}},
    {"назва": "виріз: форма", "поле": ("neckline", "shape"), "місця": ОДЯГ,
     "зони": {"v": ["v"], "круглий": ["round", "u"], "квадратний": ["square", "straight"], "комір": ["collar"],
              "човник": ["boat"], "серце": ["sweetheart"]},
     "словник": {
         "v": r"v[- ]neck|v[- ]shaped neck|plunging|surplice|wrap neckline",
         "круглий": r"crew ?neck|round neck|rounded neck|scoop|jewel neck|u[- ]neck",
         "квадратний": r"square neck|straight neckline|straight[- ]across",
         "комір": r"collar|lapels?|turtleneck|mock[- ]neck|polo neck|roll[- ]neck|funnel[- ]neck",
         "човник": r"boat ?neck|bateau",
         "серце": r"sweetheart"}},
    {"назва": "поли верхнього шару", "поле": ("front_closure",), "місця": {"верхній_шар"},
     "зони": {"двобортні": ["double_breasted"], "застібаються": ["single_breasted", "wrap"], "без застібки": ["open"]},
     "спершу": r"worn open|left open|styled open|shown open|worn unbuttoned|left unbuttoned|worn unzipped|unzipped",
     "словник": {
         "двобортні": r"double[- ]breasted",
         "застібаються": r"single[- ]breasted|button[- ]front|button closure|buttons? (?:down|up|along) the front"
                         r"|front buttons?|zip(?:per)?[- ]front|zip(?:per)? closure|front zip(?:per)?|full[- ]length zip"
                         r"|two[- ]way zip|snap closure|snap buttons?|press studs?|toggle|button placket"
                         r"|fastens? with|fastened with|closes with|belted wrap|wrap coat|wrap closure",
         "без застібки": r"open[- ]front|no closure|no visible closure|no fastening|no visible fastening"
                         r"|without (?:a |any )?(?:closure|fastening|buttons)|edge[- ]to[- ]edge|no buttons"}},
    {"назва": "посадка: по фігурі чи вільна", "поле": ("fit",), "місця": ОДЯГ | {"низ"},
     "зони": {"по фігурі": ["tight", "regular"], "вільна": ["relaxed", "oversized"]},
     "словник": {
         "по фігурі": r"form[- ]fitting|bodycon|close[- ]fitting|slim[- ]fit|slim[- ]fitting|figure[- ]hugging"
                      r"|body[- ]skimming|snug|skinny|tight|fitted (?:silhouette|fit|cut|shape)|slim (?:silhouette|cut)",
         "вільна": r"oversized|loose|relaxed|boxy|roomy|baggy|slouchy|wide[- ]leg|voluminous"}},
    {"назва": "оверсайз", "поле": ("fit",), "місця": ОДЯГ,
     "зони": {"так": ["oversized"], "ні": ["tight", "regular", "relaxed"]},
     "словник": {"так": r"oversized|over[- ]sized"}, "мовчання": "ні"},
    {"назва": "носок взуття відкритий", "поле": ("toe_shape",), "місця": {"взуття"},
     "зони": {"так": ["open"], "ні": ["round", "pointed", "square", "almond"]},
     "словник": {
         "так": r"open[- ]toe|peep[- ]toe|toes? (?:are |is )?(?:exposed|visible|open)|sandals?|flip[- ]flops?|slides?\b",
         "ні": r"closed[- ]toe|pointed[- ]toe|round(?:ed)?[- ]toe|almond[- ]toe|square[- ]toe|toe cap|toe box|boots?\b"
               r"|sneakers?|loafers?|pumps?|ballet flats?|oxfords?|trainers?|pointed toe|almond toe"}},
    {"назва": "п'ята взуття відкрита", "поле": ("heel_back",), "місця": {"взуття"},
     "зони": {"так": ["open", "strap"], "ні": ["closed"]},
     "словник": {
         "так": r"slingback|backless|mules?\b|open[- ]back|open heel|slides?\b|flip[- ]flops?|heel strap|back strap",
         "ні": r"closed[- ]back|closed heel|heel counter|boots?\b|sneakers?|loafers?|pumps?|ballet flats?|oxfords?"
               r"|trainers?"}},
    {"назва": "підбор: тонкий, товстий, танкетка, нема", "поле": ("heel_shape",), "місця": {"взуття"},
     "зони": {"тонкий": ["stiletto", "kitten", "sculpted", "cone"], "товстий": ["block", "flared"],
              "танкетка": ["wedge"], "нема": ["none"]},
     "словник": {
         "тонкий": r"stiletto|kitten|slim heel|thin heel|slender heel|needle heel|sculpted heel|cone heel",
         "товстий": r"block heel|chunky heel|thick heel|flared heel|stacked heel|cuban heel|wide heel",
         "танкетка": r"wedge",
         "нема": r"\bflat\b(?! lay)|no heel|without a heel|heelless|flat sole"}},
    {"назва": "халява: до кісточки чи вища", "поле": ("shoe_height",), "місця": {"взуття"},
     "зони": {"низьке": ["foot"], "до кісточки": ["ankle"],
              "вища": ["low_calf", "mid_calf", "below_knee", "knee", "above_knee", "mid_thigh"]},
     "словник": {
         "низьке": r"low[- ]top|low[- ]cut|loafers?|pumps?|sandals?|ballet flats?|mules?\b|slingback|slides?\b"
                   r"|flip[- ]flops?|oxfords?|moccasins?|clogs?",
         "до кісточки": r"ankle boots?|ankle[- ]high|ankle[- ]height|chelsea|high[- ]top|booties?|at the ankle"
                        r"|covers? the ankle|above the ankle",
         "вища": r"knee[- ]high|over[- ]the[- ]knee|thigh[- ]high|mid[- ]calf|calf[- ]high|calf[- ]length|tall boots?"
                 r"|tall shaft|below the knee|to the knee|riding boots?"}},
    {"назва": "підошва гладка чи рельєфна", "поле": ("tread",), "місця": {"взуття"},
     "зони": {"гладка": ["smooth"], "рельєфна": ["lug", "ridged"]},
     "словник": {
         "гладка": r"smooth sole|smooth outsole|leather sole|flat,? smooth|thin sole|smooth,? (?:flat|thin) sole",
         "рельєфна": r"lug|treaded|tread\b|ridged|track sole|grippy|chunky sole|cleated|serrated|commando|tractor"}},
    {"назва": "блищить", "поле": ("shine",), "місця": ОДЯГ | {"низ", "взуття", "сумка"},
     "зони": {"ні": ["matte", "silky"], "так": ["glossy", "mirror", "sparkly"]},
     "спершу": r"no (?:visible )?(?:shine|sheen|sparkle|gloss)|without (?:any )?(?:shine|sheen|sparkle)|non[- ]shiny"
               r"|not shiny|no [a-z, ]{0,30}(?:sequins|glitter|embellishment)",
     "словник": {
         "так": r"glossy|patent|high[- ]shine|high[- ]gloss|metallic|sequins?|sequined|glitter|shimmer|sparkl|lurex"
                r"|mirror|shiny|lacquer|wet[- ]look|foil|rhinestones?|crystals?",
         "ні": r"matte|\bmatt\b|non[- ]reflective|dull finish|flat finish"}},
    {"назва": "принт є", "поле": ("print",), "місця": ОДЯГ | {"низ"},
     "зони": {"ні": ["none"], "так": [ІНШЕ]},
     "спершу": r"no (?:visible )?(?:print|pattern|graphics?|logos?)[a-z, ]{0,40}|without (?:any |a )?(?:print|pattern)"
               r"[a-z, ]{0,30}|(?:print|pattern)[- ]free|unpatterned|unprinted",
     "словник": {
         "так": r"\bprint(?:ed|s)?\b|pattern(?:ed)?\b|floral|flowers?|strip(?:e|es|ed)\b|pinstrip|check(?:ed|ered)?\b"
                r"|plaid|tartan|gingham|polka|dots?\b|dotted|leopard|zebra|snake|animal|graphic|lettering|slogan"
                r"|houndstooth|paisley|abstract|geometric|motifs?|tie[- ]dye|camouflage|camo\b",
         "ні": r"solid[- ]colou?r|solid\b|plain\b|single[- ]colou?r|monochrome|uniform colou?r"}},
    {"назва": "плетене чи ткане", "поле": ("construction",), "місця": ОДЯГ | {"низ"},
     "зони": {"плетене": ["knit", "jersey"], "ткане": ["woven"]},
     "словник": {
         "плетене": r"knit(?:ted|wear)?\b|jersey|sweater|crochet|sweatshirt|fleece|terry|ribbed|cable|stockinette"
                    r"|purl|tricot|jumper|cardigan|hoodie|t-shirt|\btee\b",
         "ткане": r"woven|denim|twill|poplin|chiffon|satin|tweed|suiting|crepe|organza|taffeta|canvas|gabardine"
                  r"|corduroy|linen|shirting|voile|brocade|jacquard|bouclé|boucle"}},
    {"назва": "товста", "поле": ("thickness",), "місця": ОДЯГ | {"низ"},
     "зони": {"ні": ["thin", "medium"], "так": ["thick"]},
     "словник": {
         "так": r"thick|chunky|heavy(?:weight|[- ]weight)?\b|padded|quilted|puffer|bulky|dense|substantial|plush",
         "ні": r"thin\b|lightweight|light[- ]weight|sheer|airy|delicate|fine[- ]gauge|medium[- ]weight|mid[- ]weight"
               r"|light,? [a-z -]{0,20}fabric"}},
    {"назва": "ворс чи пух на поверхні", "поле": ("surface",), "місця": ОДЯГ | {"низ", "взуття", "сумка"},
     "зони": {"так": ["short_pile", "fluffy", "looped"],
              "ні": ["smooth", "textured", "ribbed", "quilted", "grained", "distressed", "embossed"]},
     "словник": {"так": r"suede|velvet|velour|nubuck|faux fur|\bfur\b|fluffy|fuzzy|shearling|teddy|plush|fleece"
                        r"|brushed|mohair|napped|\bpile\b|sherpa|bouclé|boucle|terry"},
     "мовчання": "ні"},
    {"назва": "капюшон є", "поле": ("hood",), "місця": {"верх", "верхній_шар"},
     "зони": {"так": ["yes", "detachable"], "ні": ["none"]},
     "спершу": r"no hood|without (?:a )?hood|hoodless|not hooded",
     "словник": {"так": r"hood(?:ed|ie|s)?\b"}, "мовчання": "ні"},
    {"назва": "пояс є", "поле": ("extras", "what"), "місця": ОДЯГ, "будь": "так",
     "зони": {"так": ["belt"], "ні": [ІНШЕ, "none"]},
     "спершу": r"no belt|without (?:a )?belt|unbelted|belt loops?",
     "словник": {"так": r"belt(?:ed|s)?\b|sash|waist tie|tie belt|self[- ]tie"}, "мовчання": "ні"},
    {"назва": "просвічує", "поле": ("sheerness",), "місця": ОДЯГ | {"низ"},
     "зони": {"так": ["semi_sheer", "sheer"], "ні": ["opaque"]},
     "спершу": r"not (?:sheer|see[- ]through|transparent)|no sheerness|non[- ]sheer|fully lined|opaque",
     "словник": {"так": r"sheer|see[- ]through|translucent|transparent|mesh|tulle|organza|chiffon|fishnet|netting"},
     "мовчання": "ні"},
    {"назва": "посадка штанів і спідниць на талії", "поле": ("rise",), "місця": {"низ"},
     "зони": {"висока": ["high"], "середня": ["mid"], "низька": ["low"]},
     "словник": {
         "висока": r"high[- ]waist(?:ed)?|high[- ]rise|high rise|sits? (?:high )?at the (?:natural )?waist"
                   r"|at the natural waist|paperbag",
         "середня": r"mid[- ]rise|mid[- ]waist|medium rise|regular rise",
         "низька": r"low[- ]rise|low[- ]waist(?:ed)?|low[- ]slung|sits? (?:low )?on the hips"}},
    {"назва": "верх укорочений", "поле": ("length",), "місця": {"верх"},
     "зони": {"так": ["underbust", "waist"], "ні": ["high_hip", "hip", "mid_thigh", "above_knee", "knee"]},
     "словник": {
         "так": r"cropped|crop top|\bcrop\b|waist[- ]length|ends? at the waist|above the waist|midriff|bralette",
         "ні": r"hip[- ]length|at the hips?|covers? the hips?|longline|tunic|below the hips?|mid[- ]thigh"
               r"|to the hips?|past the hips?|over the hips?|hip[- ]grazing"}},
    {"назва": "довжина верхнього шару", "поле": ("length",), "місця": {"верхній_шар"},
     "зони": {"коротке": ["underbust", "waist", "high_hip", "hip"], "середнє": ["mid_thigh", "above_knee", "knee"],
              "довге": ["below_knee", "mid_calf", "low_calf", "ankle", "foot", "floor"]},
     "словник": {
         "коротке": r"cropped|waist[- ]length|hip[- ]length|at the hips?|ends? at the waist|to the hips?"
                    r"|below the hips?|at the waist|bomber",
         "середнє": r"mid[- ]thigh|thigh[- ]length|above the knee|knee[- ]length|at the knee|to the knee|upper thigh",
         "довге": r"below the knee|mid[- ]calf|\bmidi\b|\bmaxi\b|ankle[- ]length|full[- ]length|floor[- ]length"
                  r"|to the ankles?|calf[- ]length|long coat|longline"}},
    {"назва": "вирізи-отвори на речі", "поле": ("details", "what"), "місця": ОДЯГ, "будь": "так",
     "зони": {"так": ["cutout"], "ні": [ІНШЕ, "none"]},
     "спершу": r"no cut[- ]?outs?|without cut[- ]?outs?",
     "словник": {"так": r"cut[- ]?outs?|keyhole|open back|backless"}, "мовчання": "ні"},
    {"назва": "рюші, волани", "поле": ("details", "what"), "місця": ОДЯГ | {"низ"}, "будь": "так",
     "зони": {"так": ["ruffles"], "ні": [ІНШЕ, "none"]},
     "спершу": r"no ruffles?|without ruffles?",
     "словник": {"так": r"ruffles?|ruffled|frills?|frilled|flounces?|flounced"}, "мовчання": "ні"},
    {"назва": "мереживо", "поле": ("details", "what"), "місця": ОДЯГ | {"низ"}, "будь": "так",
     "зони": {"так": ["lace"], "ні": [ІНШЕ, "none"]},
     "спершу": r"lace[- ]up|laces\b|laced|no lace|without lace",
     "словник": {"так": r"\blace\b|guipure"}, "мовчання": "ні"},
    {"назва": "вишивка", "поле": ("details", "what"), "місця": ОДЯГ | {"низ"}, "будь": "так",
     "зони": {"так": ["embroidery"], "ні": [ІНШЕ, "none"]},
     "спершу": r"no embroidery|without embroidery",
     "словник": {"так": r"embroider"}, "мовчання": "ні"},
    {"назва": "тон металу прикраси", "поле": ("metal_tone",),
     "місця": {"кольє", "сережки", "браслет", "каблучка", "брошка"},
     "зони": {"жовтий": ["yellow"], "білий": ["white"], "рожевий": ["rose", "copper"]},
     "словник": {
         "рожевий": r"rose[- ]gold|copper|pink gold",
         "жовтий": r"(?<!rose[- ])(?<!white[- ])(?<!pink )gold|brass|yellow metal",
         "білий": r"silver|steel|platinum|white[- ]gold|rhodium|chrome"}},
]


def сирі(значення, ключ):
    """Значення клітинки як множина кодів; None — клітинка невідома."""
    if значення is None or значення == "невідомо":
        return None
    if isinstance(значення, dict) and "не_певний" in значення:
        значення = значення["не_певний"]
    elif isinstance(значення, dict) and "value" in значення:
        значення = значення["value"]
    elif isinstance(значення, dict):
        return сирі(значення.get(ключ), None) if ключ else None
    if isinstance(значення, str):
        return set(значення.split("–"))
    вихід = set()
    for частина in значення if isinstance(значення, list) else []:
        частка = сирі(частина, ключ)
        if частка is None:
            return None
        вихід |= частка
    return вихід or None


def з_коду(питання, д):
    поле, *ключ = питання["поле"]
    коди = сирі(д["код"].get(поле), ключ[0] if ключ else None)
    if not коди:
        return None
    зона = {код: назва for назва, перелік in питання["зони"].items() for код in перелік}
    зони = {зона.get(код, зона.get(ІНШЕ)) for код in коди}
    if "будь" in питання and питання["будь"] in зони:
        return питання["будь"]
    return сестри.одна(зони) if None not in зони else None


# Речення про те, з чим річ знято: воно каже про чужі речі. Одне правило для всіх питань.
ЧУЖЕ = re.compile(r"\b(?:paired|styled|teamed|layered|accessorized|worn|shown|matched) (?:with|over|under)\b"
                  r"|\bunderneath\b|\bbeneath\b")


def свій_текст(опис):
    return " ".join(речення for речення in re.split(r"(?<=[.!?])\s+", опис.lower()) if not ЧУЖЕ.search(речення))


def зі_слів(питання, д):
    опис = свій_текст(д.get("опис") or "")
    if not опис:
        return None
    if "спершу" in питання:
        опис = re.sub(питання["спершу"], " ", опис)
    зони = {назва for назва, вираз in питання["словник"].items() if re.search(вираз, опис)}
    if not зони:
        return питання.get("мовчання")
    return сестри.одна(зони)


# Терміни довжини, якими говорять описи, і що кожен означає на шкалі тіла (проміжок щаблів). Значення терміна
# задано один раз тут, а не вгадано для кожної речі.
ТЕРМІНИ_ДОВЖИНИ = [
    ("micro", r"\bmicro\b", "hip", "mid_thigh"), ("mini", r"\bmini\b", "mid_thigh", "above_knee"),
    ("midi", r"\bmidi\b", "below_knee", "low_calf"), ("maxi", r"\bmaxi\b", "low_calf", "floor"),
    ("mid-thigh", r"mid[- ]thigh|upper[- ]thigh", "mid_thigh", "mid_thigh"),
    ("above knee", r"above the knees?", "mid_thigh", "above_knee"),
    ("knee", r"knee[- ]length|at the knees?|to the knees?|hits? the knees?|around the knees?", "knee", "knee"),
    ("below knee", r"below the knees?|past the knees?", "below_knee", "mid_calf"),
    ("mid-calf", r"mid[- ]calf|tea[- ]length", "mid_calf", "mid_calf"),
    ("low calf", r"low(?:er)?[- ]calf", "low_calf", "low_calf"),
    ("ankle", r"ankle[- ]length|to the ankles?|at the ankles?|ankle[- ]grazing|above the ankles?"
              r"|reach(?:es|ing) the ankles?", "low_calf", "ankle"),
    ("floor", r"floor[- ]length|to the floor|sweeps? the floor|reach(?:es|ing) the floor|full[- ]length"
              r"|floor[- ]sweeping|pools? ", "ankle", "floor"),
]


def розклад_довжини(родини, запис):
    """Пари сестер (сукні й спідниці), де чинний код довжини різний: що при цьому кажуть самі описи."""
    шкала = {щабель: місце for місце, щабель in enumerate(сестри.ПОРЯДОК["length"])}

    def терміни(д):
        опис = (д.get("опис") or "").lower()
        return frozenset(назва for назва, вираз, _, _ in ТЕРМІНИ_ДОВЖИНИ if re.search(вираз, опис))

    def проміжок(назви):
        """Перетин усіх названих термінів; порожній — опис називає несумісні довжини."""
        спільне = None
        for назва, _, від, до in ТЕРМІНИ_ДОВЖИНИ:
            if назва in назви:
                свій = set(range(шкала[від], шкала[до] + 1))
                спільне = свій if спільне is None else спільне & свій
        return спільне

    def код(д):
        значення = д["код"].get("length")
        if not isinstance(значення, str) or not all(щабель in шкала for щабель in значення.split("–")):
            return None
        місця = [шкала[щабель] for щабель in значення.split("–")]
        return set(range(min(місця), max(місця) + 1))

    def своя(д):
        return д["місце"] == "сукня" or (д["місце"] == "низ" and "skirt" in str(д["код"].get("kind")))

    лік = collections.Counter()
    речі = [д for д in запис.values() if isinstance(д["місце"], str) and своя(д)]
    лік["речей"] = len(речі)
    лік["опис називає довжину"] = sum(bool(терміни(д)) for д in речі)
    лік["опис називає несумісні довжини"] = sum(bool(терміни(д)) and not проміжок(терміни(д)) for д in речі)
    for родина in родини:
        if not (isinstance(запис[родина[0]]["місце"], str) and своя(запис[родина[0]])):
            continue
        for а, б in itertools.combinations(родина, 2):
            код_а, код_б = код(запис[а]), код(запис[б])
            if not код_а or not код_б:
                continue
            if код_а & код_б:
                лік["пари: код сходиться"] += 1
                continue
            лік["пари: код різний"] += 1
            слова_а, слова_б = терміни(запис[а]), терміни(запис[б])
            межі_а, межі_б = проміжок(слова_а), проміжок(слова_б)
            if not слова_а or not слова_б:
                лік["код різний: один опис довжини не називає"] += 1
            elif слова_а == слова_б:
                лік["код різний: описи кажуть тими самими термінами"] += 1
            elif межі_а and межі_б and межі_а & межі_б:
                лік["код різний: терміни описів різні, але сумісні"] += 1
            else:
                лік["код різний: описи називають несумісні довжини"] += 1
    return dict(лік)


def відсоток(частина, ціле):
    return round(100 * частина / ціле, 1) if ціле else None


def лічити(питання, родини, запис):
    речі = [ід for ід, д in запис.items() if isinstance(д["місце"], str) and д["місце"] in питання["місця"]]
    свої = set(речі)
    рядок = {"речей": len(речі)}
    for спосіб, відповідь in (("чинний код", з_коду), ("словник", зі_слів)):
        відповіді = {ід: відповідь(питання, запис[ід]) for ід in речі}
        лік = collections.Counter()
        for родина in родини:
            if родина[0] not in свої:
                continue
            for а, б in itertools.combinations(родина, 2):
                яке_а, яке_б = відповіді.get(а), відповіді.get(б)
                if яке_а is None and яке_б is None:
                    continue
                лік["одна мовчить" if яке_а is None or яке_б is None else "згода" if яке_а == яке_б else "різні"] += 1
        є = sum(значення is not None for значення in відповіді.values())
        рядок[спосіб] = {
            "відповідь є": є, "відповідь є, %": відсоток(є, len(речі)),
            "за відповідями": dict(collections.Counter(з for з in відповіді.values() if з).most_common()),
            "пари сестер": dict(лік), "сестри різні, %": відсоток(лік["різні"], лік["різні"] + лік["згода"]),
        }
    пари = [(з_коду(питання, запис[ід]), зі_слів(питання, запис[ід])) for ід in речі]
    пари = [пара for пара in пари if пара[0] and пара[1]]
    рядок["обидва відповіли"] = len(пари)
    рядок["кажуть різне"] = sum(а != б for а, б in пари)
    рядок["кажуть різне, %"] = відсоток(рядок["кажуть різне"], len(пари))
    рядок["як саме різне (код → словник)"] = dict(
        collections.Counter(f"{а} → {б}" for а, б in пари if а != б).most_common(4))
    return рядок


def висновок(рядок):
    """Хто каже про ту саму річ в іншому кольорі однаковіше. Межа груба — один відсотковий пункт; це не вирок."""
    слова, код = рядок["словник"], рядок["чинний код"]
    різні, різні_коду = слова["сестри різні, %"], код["сестри різні, %"]
    if різні is None or різні_коду is None:
        return "нема чим міряти"
    if слова["відповідь є, %"] < 40:
        return "слова мовчать"
    return "словник" if різні <= різні_коду - 1 else "чинний код" if різні >= різні_коду + 1 else "однаково"


def головна():
    _, запис = сестри.каталог()
    родини = json.loads((ТЕКА / "родини.json").read_text(encoding="utf-8"))
    вихід = {}
    рядки = ["| Питання | Речей | Відповідь є: код / словник | Сестри різні: код / словник | Код і словник різно |"
             " Хто однаковіший |", "|---|---:|---:|---:|---:|---|"]
    for питання in ПИТАННЯ:
        рядок = лічити(питання, родини, запис)
        рядок["висновок"] = висновок(рядок)
        вихід[питання["назва"]] = рядок
        код, слова = рядок["чинний код"], рядок["словник"]
        рядки.append(
            f'| {питання["назва"]} | {рядок["речей"]} | {код["відповідь є, %"]} % / {слова["відповідь є, %"]} % '
            f'| {код["сестри різні, %"]} % / {слова["сестри різні, %"]} % | {рядок["кажуть різне, %"]} % '
            f'| {рядок["висновок"]} |')
    довжина = розклад_довжини(родини, запис)
    (ТЕКА / "довжина.json").write_text(json.dumps(довжина, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(довжина)
    (ТЕКА / "питання.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    лік = collections.Counter(рядок["висновок"] for рядок in вихід.values())
    шапка = ["# Решта питань правил: словник слів опису проти чинного коду", "",
             "Вивід `питання.py`; руками не правити. «Сестри різні» — частка пар тієї самої речі в іншому кольорі, де",
             "обидві відповіли й відповіді різні. «Хто однаковіший» — у кого ця частка менша хоч на один пункт.",
             "Словники — перший прохід, писаний з мови, без читання описів. Разом: "
             + ", ".join(f"{назва} — {скільки}" for назва, скільки in лік.most_common()) + ".", ""]
    (ТЕКА / "ПИТАННЯ.md").write_text("\n".join(шапка + рядки) + "\n", encoding="utf-8")
    print(dict(лік))


if __name__ == "__main__":
    головна()
