"""Шкали з проміжком: відповідь — щабель упорядкованої шкали або два сусідні, коли слова опису лежать на межі.

Та сама вибірка й той самий виклик, що в `грамотно.py`; інша лише таблиця: шкали мають три щаблі, і запит прямо
дозволяє назвати два сусідні. Лічба: скільки пар «та сама річ в іншому кольорі» дістали відповіді, що не
перетинаються, і скільки відповідей — один щабель, а скільки — два.

    python3 аудит/проби/запис-речі-з-описів/грамотно/шкали.py код     # -> коди-шкали/<ід>.json
    python3 аудит/проби/запис-речі-з-описів/грамотно/шкали.py лічба   # -> шкали.json
    python3 аудит/проби/запис-речі-з-описів/грамотно/шкали.py чинний  # -> чинний-щаблі.json (увесь каталог, лише код)
"""
import collections
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТЕКА = Path(__file__).resolve().parent
sys.path.insert(0, str(ТЕКА))
import грамотно  # noqa: E402
import розмітка  # noqa: E402

ШКАЛИ_ВЕРХУ = """sleeves: none < short < long
  none - no sleeves at all; short - a sleeve ending at the elbow or above; long - ending below the elbow.
neck: high < medium < low
  how much the neck opening shows. high - sits at the base of the neck or higher; medium - shows the collarbones; low - shows the chest below the collarbones.
fit: close < regular < loose
  judged at the torso. close - follows the shape of the body; regular - straight, neither hugging nor roomy; loose - clearly roomy, hangs away from the body.
"""
ДОВЖИНА = {"сукня": """length: short < mid < long
  short - hem above the knee; mid - from the knee to mid-calf; long - below mid-calf.
""", "верх": """length: cropped < regular < long
  cropped - ends at the natural waist or higher; regular - ends between the waist and the bottom of the hips; long - ends below the hips.
"""}
ШКАЛИ_НИЗУ = """rise: low < mid < high
  where the waistband sits: low - on the hips; mid - between hips and waist; high - at the natural waist or above.
leg: narrow < straight < wide
  narrow - follows the leg; straight - moderate even width; wide - clearly wide at least from the knee down. A skirt: answer "no_legs".
length: short < mid < long
  short - ends above the knee; mid - from the knee to mid-calf; long - below mid-calf.
fit: close < regular < loose
  judged at the hips and thighs. close - follows the shape of the body; regular - neither hugging nor roomy; loose - clearly roomy.
"""
ШКАЛИ_ТКАНИНИ = """shine: matte < soft < shiny
  matte - no shine; soft - a soft sheen or lustre; shiny - clearly reflective, glossy, metallic or sparkling.
weight: light < medium < heavy
  light - thin, airy; medium - ordinary; heavy - thick, padded, quilted, chunky or coat-weight.
"""
НАЗВИ = ["sleeves", "neck", "fit", "length", "rise", "leg", "shine", "weight"]
ПОРЯДОК = [["none", "short", "long"], ["high", "medium", "low"], ["close", "regular", "loose"], ["short", "mid", "long"],
           ["cropped", "regular", "long"], ["low", "mid", "high"], ["narrow", "straight", "wide"],
           ["matte", "soft", "shiny"], ["light", "medium", "heavy"]]


def відстань(яке_а, яке_б):
    """Найменша відстань у щаблях між двома відповідями однієї шкали; None — щаблі не з одного порядку."""
    for порядок in ПОРЯДОК:
        if яке_а | яке_б <= set(порядок):
            return min(abs(порядок.index(а) - порядок.index(б)) for а in яке_а for б in яке_б)
    return None
ЗАПИТ = """You code one clothing item for a styling app. You get a description written by someone who looked at the shop's photos; you do not see the photos. The item is {вид}.

Read the description as a garment expert and place the sold item on each scale below. Ignore other clothes worn with it, the person, the background and any caption. Use what the text says and what plainly follows from it for an expert.

Each scale is ordered. Give the one step the text supports. When the text puts the item at or near the border between two neighbouring steps, or different words in it point to two neighbouring steps, give both as a list. Never claim more than the text supports. If the text does not place the item on a scale at all, answer "not_stated".

SCALES
{шкали}
Return raw JSON: {{"scale": answer, ...}} with every scale above, nothing else."""


def шкали(місце):
    if місце == "низ":
        return ШКАЛИ_НИЗУ + ШКАЛИ_ТКАНИНИ
    return ШКАЛИ_ВЕРХУ + ДОВЖИНА["сукня" if місце == "сукня" else "верх"] + ШКАЛИ_ТКАНИНИ


def закодувати(завдання):
    ід, місце, опис, вихід = завдання
    if вихід.exists():
        return
    відповідь, хто = розмітка.модель(ЗАПИТ.format(вид=грамотно.ВИД[місце], шкали=шкали(місце)), "Description:\n" + опис)
    if відповідь is not None:
        вихід.write_text(json.dumps({"ід": ід, "місце": місце, "код": відповідь, "модель": хто},
                                    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def лічба(вибране):
    коди = {}
    for файл in (ТЕКА / "коди-шкали").glob("*.json"):
        д = json.loads(файл.read_text(encoding="utf-8"))
        коди[д["ід"]] = д["код"]
    вихід = {"закодовано": len(коди), "шкали": {}}
    разом = collections.Counter()
    ширина = collections.Counter()
    for назва in НАЗВИ:
        лік = collections.Counter()
        різні = []
        for а, б in вибране["пари"]:
            if назва not in коди[а] or назва not in коди[б]:
                continue
            яке_а, яке_б = грамотно.відповідь(коди[а][назва]), грамотно.відповідь(коди[б][назва])
            if яке_а is None and яке_б is None:
                лік["обидві мовчать"] += 1
            elif яке_а is None or яке_б is None:
                лік["одна мовчить"] += 1
            elif яке_а & яке_б:
                лік["перетинаються"] += 1
            else:
                лік["суперечать"] += 1
                лік["із них через щабель"] += відстань(яке_а, яке_б) != 1
                різні.append([а, sorted(яке_а), б, sorted(яке_б)])
        вихід["шкали"][назва] = {"лік": dict(лік), "суперечать": різні}
        разом.update(лік)
    for код in коди.values():
        for назва in НАЗВИ:
            множина = грамотно.відповідь(код.get(назва))
            if назва in код:
                ширина["без відповіді" if множина is None else f"щаблів: {len(множина)}"] += 1
    вихід["разом по парах"] = dict(разом)
    вихід["відповіді за шириною"] = dict(ширина)
    return вихід


ЧИННІ_ШКАЛИ = {
    "length": грамотно.сестри.ПОРЯДОК["length"],
    "sleeve_length": грамотно.сестри.ПОРЯДОК["sleeve_length"],
    "fit": ["tight", "regular", "relaxed", "oversized"],
    "thickness": ["thin", "medium", "thick"],
    "shine": ["matte", "silky", "glossy", "mirror"],
}


def чинний(родини, запис):
    """Чинний код каталогу: на скільки щаблів розходяться відповіді тієї самої речі в іншому кольорі."""
    вихід = {}
    for поле, порядок in ЧИННІ_ШКАЛИ.items():
        лік = collections.Counter()
        for _, _, яке_а, яке_б in грамотно.сестри.пари_поля(родини, запис, поле):
            if not яке_а or not яке_б or not (яке_а | яке_б) <= set(порядок):
                continue
            крок = min(abs(порядок.index(а) - порядок.index(б)) for а in яке_а for б in яке_б)
            лік["той самий щабель" if крок == 0 else "сусідній" if крок == 1 else "через щабель і далі"] += 1
        вихід[поле] = {"щаблів у шкалі": len(порядок), **лік}
    return вихід


def головна(дія):
    _, запис = грамотно.сестри.каталог()
    вибране = json.loads((ТЕКА / "вибірка.json").read_text(encoding="utf-8"))
    if дія == "код":
        (ТЕКА / "коди-шкали").mkdir(exist_ok=True)
        завдання = [(ід, запис[ід]["місце"], запис[ід]["опис"], ТЕКА / "коди-шкали" / f"{ід}.json")
                    for ід in грамотно.усі_речі(вибране) if запис[ід]["місце"] in грамотно.ВИД and запис[ід].get("опис")]
        with ThreadPoolExecutor(8) as гурт:
            list(гурт.map(закодувати, завдання))
        print(len(list((ТЕКА / "коди-шкали").glob("*.json"))), "із", len(завдання))
    elif дія == "лічба":
        вихід = лічба(вибране)
        (ТЕКА / "шкали.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({к: з for к, з in вихід.items() if к != "шкали"}, ensure_ascii=False))
        for назва, значення in вихід["шкали"].items():
            print(назва, значення["лік"], значення["суперечать"])
    elif дія == "чинний":
        родини = json.loads((грамотно.СЕСТРИ / "родини.json").read_text(encoding="utf-8"))
        вихід = чинний(родини, запис)
        (ТЕКА / "чинний-щаблі.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(вихід, ensure_ascii=False))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    головна(sys.argv[1] if len(sys.argv) > 1 else "")
