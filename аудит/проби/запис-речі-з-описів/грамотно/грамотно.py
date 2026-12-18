"""Грамотна таблиця на малій вибірці: чи дістає та сама річ в іншому кольорі той самий код.

Таблиця тут — проба принципу, а не таблиця продукту: одне питання — один факт, відповіді виключають одна одну,
щабель відповіді грубий (такий, який описи тієї самої речі з різних фото називають однаково), «є» про оздобу
стверджують лише зі слів опису, а з мовчання «нема» не виводять. Кодує модель запису (Haiku) з готового опису,
без фото, кожну річ окремим викликом `claude -p` за підпискою. Вироків нема: усе рахує код.

    python3 аудит/проби/запис-речі-з-описів/грамотно/грамотно.py вибірка   # -> вибірка.json
    python3 аудит/проби/запис-речі-з-описів/грамотно/грамотно.py код       # -> коди/<ід>.json (готові пропускає)
    python3 аудит/проби/запис-речі-з-описів/грамотно/грамотно.py лічба     # -> лічба.json, ЛІЧБА.md
"""
import collections
import itertools
import json
import os
import random
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТЕКА = Path(__file__).resolve().parent
СЕСТРИ = ТЕКА.parent / "сестри"
sys.path.insert(0, str(СЕСТРИ))
import питання as давні  # noqa: E402
import сестри  # noqa: E402

ВИД = {"сукня": "a dress or jumpsuit", "верх": "a top", "верхній_шар": "an outer layer (jacket, coat, cardigan, vest)",
       "низ": "a bottom (trousers, shorts or a skirt)"}
ВЕРХНЯ_ЧАСТИНА = """sleeves: none | short | long
  none - no sleeves at all (straps, tank, vest, strapless); short - a sleeve ending at the elbow or above (cap, T-shirt, puff, elbow-length); long - ending below the elbow (three-quarter, wrist, over the hand).
shoulders: covered | straps | bare
  covered - fabric covers both shoulders; straps - held up by narrow straps, shoulders mostly bare; bare - strapless, bandeau, off-the-shoulder, one-shoulder, halter.
neck: closed | open
  closed - sits at the base of the neck or higher (crew, turtleneck, mock neck, collar buttoned to the top); open - shows the collarbones or more (V, scoop, square, sweetheart, boat, wrap, open collar or lapels, strapless).
collar: none | flat | high | hood
  flat - shirt collar, lapels, polo, Peter Pan, shawl; high - turtleneck, mock neck, funnel, stand-up.
front: closed | fastened | open
  closed - does not open down the whole front (pull-on; half plackets and back zips count as closed); fastened - opens down the whole front and has buttons, a zip, snaps, hooks or a wrap tie; open - opens down the whole front and has no fastening.
fit: close | loose
  judged at the torso: close - follows the body or is fitted; loose - hangs away from the body (relaxed, boxy, oversized).
"""
ДОВЖИНА_СУКНІ = """length: short | mid | long
  short - hem above the knee (mini); mid - from the knee to mid-calf (knee-length, midi); long - below mid-calf (maxi, ankle, floor).
"""
ДОВЖИНА_ВЕРХУ = """length: cropped | regular | long
  cropped - ends at the natural waist or higher; regular - ends between the waist and the bottom of the hips; long - ends below the hips.
"""
НИЗ = """type: trousers | shorts | skirt
rise: high | mid | low
  where the waistband sits: high - at the natural waist or above; mid - between waist and hips; low - on the hips.
leg: narrow | straight | wide | no_legs
  narrow - follows the leg (skinny, slim, leggings); straight - moderate even width (straight, tapered, bootcut); wide - clearly wide at least from the knee down (wide-leg, palazzo, flared, culottes, baggy); no_legs - a skirt.
length: short | mid | long
  short - ends above the knee; mid - from the knee to mid-calf (cropped trousers, capri, culottes, midi skirt); long - below mid-calf (full-length trousers, maxi skirt).
fit: close | loose
  judged at the hips and thighs: close - follows the body; loose - hangs away from it.
"""
ТКАНИНА = """make: knit | woven | other
  knit - jersey, rib, sweater knit, crochet, fleece, sweatshirt fabric; woven - denim, poplin, satin, chiffon, tweed, suiting, twill, linen; other - leather, faux leather, lace, mesh, tulle, fur, all-over sequins.
shiny: yes | no
  yes - clearly reflective: high-shine satin, patent, metallic, lame, vinyl, all-over sequins; no - matte or only a soft sheen.
sheer: yes | no
  yes - a main part is see-through (sheer sleeves, mesh, tulle, unlined lace, chiffon overlay).
pile: yes | no
  yes - a raised fuzzy surface: velvet, velour, suede, corduroy, fur, faux fur, fleece, teddy, boucle, brushed or mohair knit.
heavy: yes | no
  yes - thick, padded, quilted, chunky-knit or coat-weight; no - anything lighter.
pattern: none | floral | stripes | checks | dots | animal | text_or_graphic | other
  none - a solid colour (texture, ribbing and lace structure are not a pattern).
"""
ОЗДОБА = ["sequins_or_beads", "lace", "embroidery", "ruffles", "cutouts", "slit", "belt", "pockets"]
ЗАПИТ = """You code one clothing item for a styling app. You get a description written by someone who looked at the shop's photos; you do not see the photos. The item is {вид}.

Read the description as a garment expert and answer the questions below about the sold item only. Ignore other clothes worn with it, the person, the background and any caption. Use what the text says and what plainly follows from it for an expert.

Give exactly one of the listed answers. If the text really supports two of them, give both as a list. If the text does not settle the question, answer "not_stated".

QUESTIONS
{питання}
FEATURES - answer "yes" only if the description says the sold item has it, otherwise "not_mentioned":
{оздоба}
  belt - the item's own belt, sash or waist tie.

Return raw JSON: {{"question": answer, ...}} with every question and feature above, nothing else."""


def питання_місця(місце):
    if місце == "низ":
        return НИЗ + ТКАНИНА
    return ВЕРХНЯ_ЧАСТИНА + (ДОВЖИНА_СУКНІ if місце == "сукня" else ДОВЖИНА_ВЕРХУ) + ТКАНИНА


def запит(місце):
    return ЗАПИТ.format(вид=ВИД[місце], питання=питання_місця(місце), оздоба=" | ".join(ОЗДОБА))


def вибірка(родини, запис, зерно=6473):
    жереб = random.Random(зерно)
    вихід = {"пари": [], "паєтки": [], "рукав": []}
    for місце, скільки in (("сукня", 20), ("верх", 12), ("верхній_шар", 8), ("низ", 8)):
        свої = [родина for родина in родини if запис[родина[0]]["місце"] == місце]
        for родина in жереб.sample(свої, скільки):
            вихід["пари"].append(sorted(жереб.sample(родина, 2)))
    паєтки = json.loads((СЕСТРИ / "паєтки.json").read_text(encoding="utf-8"))
    загублені = [р["ід"] for р in паєтки if р["крамниця"] and р["опис"] and not р["код"]]
    названі = [р["ід"] for р in паєтки if р["крамниця"] and р["опис"] and р["код"]]
    вихід["паєтки"] = sorted(загублені) + sorted(жереб.sample(названі, 8))
    словник = json.loads((СЕСТРИ / "словник.json").read_text(encoding="utf-8"))
    вихід["рукав"] = sorted(жереб.sample(словник["опис каже короткий рукав, код — без рукавів"], 15))
    return вихід


def усі_речі(вибране):
    return sorted({ід for пара in вибране["пари"] for ід in пара} | set(вибране["паєтки"]) | set(вибране["рукав"]))


def виклик(завдання):
    ід, місце, опис, вихід = завдання
    if вихід.exists():
        return
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [
        {"type": "text", "text": "Description:\n" + опис}]}}, ensure_ascii=False) + "\n"
    r = subprocess.run(["claude", "-p", "--model", "haiku", "--effort", "high", "--tools", "", "--strict-mcp-config",
                        "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                        "--verbose", "--system-prompt", запит(місце)],
                       input=вхід, capture_output=True, text=True, timeout=600, cwd="/tmp",
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        try:
            о = json.loads(рядок)
        except ValueError:
            continue
        if о.get("type") == "result" and not о.get("is_error"):
            знайдене = re.search(r"\{.*\}", о["result"], re.S)
            try:
                код = json.loads(знайдене.group(0))
            except (ValueError, AttributeError):
                print("НЕ JSON", ід, о["result"][:200])
                return
            вихід.write_text(json.dumps({"ід": ід, "місце": місце, "код": код, "модель": list(о.get("modelUsage", {}))},
                                        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return
    print("ЗБІЙ", ід, r.stdout[-300:], r.stderr[-200:])


def відповідь(значення):
    """Відповідь як множина; None — питання не закрите."""
    if isinstance(значення, str):
        значення = [значення]
    if not isinstance(значення, list):
        return None
    множина = {з for з in значення if isinstance(з, str) and з not in ("not_stated", "not_mentioned", "n/a")}
    return множина or None


# Чинний код, зведений до тих самих відповідей, де це можна зробити чесно.
ЧИННИЙ = {
    "sleeves": (("sleeve_length",), {"none": ["straps", "sleeveless"], "short": ["shoulder", "above_elbow", "elbow"],
                                     "long": ["below_elbow", "wrist", "hand"]}),
    "neck": (("neckline", "depth"), {"closed": ["neck"], "open": ["collarbone", "bust", "underbust", "waist"]}),
    "front": (("front_closure",), {"closed": ["closed", "none"], "fastened": ["single_breasted", "double_breasted", "wrap"],
                                   "open": ["open"]}),
    "fit": (("fit",), {"close": ["tight", "regular"], "loose": ["relaxed", "oversized"]}),
    "rise": (("rise",), {"high": ["high"], "mid": ["mid"], "low": ["low"]}),
    "make": (("construction",), {"knit": ["knit", "jersey"], "woven": ["woven"],
                                 "other": ["lace", "mesh", "braided", "nonwoven"]}),
    "shiny": (("shine",), {"no": ["matte", "silky"], "yes": ["glossy", "mirror", "sparkly"]}),
    "sheer": (("sheerness",), {"no": ["opaque"], "yes": ["semi_sheer", "sheer"]}),
    "pile": (("surface",), {"yes": ["short_pile", "fluffy", "looped"],
                            "no": ["smooth", "textured", "ribbed", "quilted", "grained", "distressed", "embossed"]}),
    "heavy": (("thickness",), {"no": ["thin", "medium"], "yes": ["thick"]}),
}
ДОВЖИНА = {"short": ["underbust", "waist", "high_hip", "hip", "mid_thigh", "above_knee"],
           "mid": ["knee", "below_knee", "mid_calf"], "long": ["low_calf", "ankle", "foot", "floor"]}
ДОВЖИНА_ВЕРХУ_ЧИННА = {"cropped": ["underbust", "waist"], "regular": ["high_hip", "hip"],
                       "long": ["mid_thigh", "above_knee", "knee", "below_knee", "mid_calf", "low_calf", "ankle"]}


def чинний(назва, д):
    if назва == "length":
        зони = ДОВЖИНА if д["місце"] in ("сукня", "низ") else ДОВЖИНА_ВЕРХУ_ЧИННА
        шлях = ("length",)
    elif назва in ЧИННИЙ:
        шлях, зони = ЧИННИЙ[назва]
    else:
        return None
    коди = давні.сирі(д["код"].get(шлях[0]), шлях[1] if len(шлях) > 1 else None)
    if not коди:
        return None
    зона = {код: відп for відп, перелік in зони.items() for код in перелік}
    множина = {зона.get(код) for код in коди}
    return None if None in множина else множина


def лічба(вибране, запис):
    коди = {}
    for файл in (ТЕКА / "коди").glob("*.json"):
        д = json.loads(файл.read_text(encoding="utf-8"))
        коди[д["ід"]] = д["код"]
    назви = collections.OrderedDict()
    for пара in вибране["пари"]:
        for ід in пара:
            for назва in коди.get(ід, {}):
                назви[назва] = True
    таблиця = {}
    for назва in назви:
        рядок = {"грамотна": collections.Counter(), "чинний код": collections.Counter()}
        for а, б in вибране["пари"]:
            if а not in коди or б not in коди or назва not in коди[а] or назва not in коди[б]:
                continue
            for спосіб, яке_а, яке_б in (
                    ("грамотна", відповідь(коди[а][назва]), відповідь(коди[б][назва])),
                    ("чинний код", чинний(назва, запис[а]), чинний(назва, запис[б]))):
                if яке_а is None and яке_б is None:
                    рядок[спосіб]["обидві мовчать"] += 1
                elif яке_а is None or яке_б is None:
                    рядок[спосіб]["одна мовчить"] += 1
                else:
                    рядок[спосіб]["згода" if яке_а & яке_б else "різні"] += 1
        таблиця[назва] = {спосіб: dict(лік) for спосіб, лік in рядок.items()}
    разом = {спосіб: collections.Counter() for спосіб in ("грамотна", "чинний код")}
    for назва, рядок in таблиця.items():
        if назва in ЧИННИЙ or назва == "length":
            for спосіб in разом:
                разом[спосіб].update(рядок[спосіб])
    паєтки = {ід: коди[ід].get("sequins_or_beads") for ід in вибране["паєтки"] if ід in коди}
    рукав = {ід: коди[ід].get("sleeves") for ід in вибране["рукав"] if ід in коди}
    return {"закодовано": len(коди), "пар": len(вибране["пари"]), "питання": таблиця,
            "разом по питаннях, де є чинний код": {спосіб: dict(лік) for спосіб, лік in разом.items()},
            "паєтки: опис і крамниця кажуть, що є": {"речей": len(паєтки),
                                                     "грамотна каже yes": sum(з == "yes" for з in паєтки.values()),
                                                     "відповіді": паєтки},
            "рукав: опис каже короткий, чинний код — без рукавів": {
                "речей": len(рукав), "грамотна каже short": sum(з == "short" for з in рукав.values()),
                "відповіді": рукав}}


def сторінка(вихід):
    рядки = ["# Грамотна таблиця на вибірці: лічба", "", "Вивід `грамотно.py лічба`; руками не правити.", "",
             f'Закодовано речей: {вихід["закодовано"]}; пар «та сама річ в іншому кольорі»: {вихід["пар"]}.', "",
             "| Питання | Грамотна: згода / різні / одна мовчить | Чинний код: згода / різні / одна мовчить |",
             "|---|---:|---:|"]
    for назва, рядок in вихід["питання"].items():
        клітинки = []
        for спосіб in ("грамотна", "чинний код"):
            лік = рядок[спосіб]
            клітинки.append(f'{лік.get("згода", 0)} / {лік.get("різні", 0)} / {лік.get("одна мовчить", 0)}'
                            if лік else "—")
        рядки.append(f"| {назва} | {клітинки[0]} | {клітинки[1]} |")
    разом = вихід["разом по питаннях, де є чинний код"]
    рядки += ["", "Разом по питаннях, які можна порівняти з чинним кодом: "
              + "; ".join(f'{спосіб} — згода {лік.get("згода", 0)}, різні {лік.get("різні", 0)}, '
                          f'одна мовчить {лік.get("одна мовчить", 0)}' for спосіб, лік in разом.items()) + ".", ""]
    паєтки = вихід["паєтки: опис і крамниця кажуть, що є"]
    рукав = вихід["рукав: опис каже короткий, чинний код — без рукавів"]
    рядки += [f'Сукні, де і крамниця, і опис кажуть про паєтки: {паєтки["речей"]}; грамотна таблиця каже «є» в '
              f'{паєтки["грамотна каже yes"]}.',
              f'Речі, де опис каже «короткий рукав», а чинний код — «без рукавів»: {рукав["речей"]}; грамотна '
              f'таблиця каже «короткий» у {рукав["грамотна каже short"]}.', ""]
    return "\n".join(рядки)


def головна(дія):
    _, запис = сестри.каталог()
    файл = ТЕКА / "вибірка.json"
    if дія == "вибірка":
        родини = json.loads((СЕСТРИ / "родини.json").read_text(encoding="utf-8"))
        вибране = вибірка(родини, запис)
        файл.write_text(json.dumps(вибране, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(len(усі_речі(вибране)), "речей")
        return
    вибране = json.loads(файл.read_text(encoding="utf-8"))
    if дія == "код":
        (ТЕКА / "коди").mkdir(exist_ok=True)
        завдання = [(ід, запис[ід]["місце"], запис[ід]["опис"], ТЕКА / "коди" / f"{ід}.json")
                    for ід in усі_речі(вибране) if запис[ід]["місце"] in ВИД and запис[ід].get("опис")]
        with ThreadPoolExecutor(8) as гурт:
            list(гурт.map(виклик, завдання))
        print(len(list((ТЕКА / "коди").glob("*.json"))), "із", len(завдання))
    elif дія == "лічба":
        вихід = лічба(вибране, запис)
        (ТЕКА / "лічба.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (ТЕКА / "ЛІЧБА.md").write_text(сторінка(вихід), encoding="utf-8")
        print(сторінка(вихід))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    головна(sys.argv[1] if len(sys.argv) > 1 else "")
