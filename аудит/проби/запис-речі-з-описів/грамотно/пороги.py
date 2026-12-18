"""Шкали з межами на порогах правил — на свіжому жеребі пар «та сама річ в іншому кольорі».

Межі щаблів — пороги, які читають правила й величини (`входи/читачі/README.md`; відповідь ведучої «складання й
суд» — коментар 7842830801 у #6473). Край речі — одна шкала точок тіла для всього одягу. Модель називає один щабель
або два сусідні. Лічба — так, як читає ядро: бік порога певний, коли всі названі щаблі по один бік.

    python3 аудит/проби/запис-речі-з-описів/грамотно/пороги.py вибірка  # -> свіжа-вибірка.json
    python3 аудит/проби/запис-речі-з-описів/грамотно/пороги.py код      # -> коди-пороги/<ід>.json
    python3 аудит/проби/запис-речі-з-описів/грамотно/пороги.py лічба    # -> пороги-проба.json
"""
import collections
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТЕКА = Path(__file__).resolve().parent
sys.path.insert(0, str(ТЕКА))
import грамотно  # noqa: E402
import розмітка  # noqa: E402
import шкали  # noqa: E402

КРАЙ = """hem: waist < hip < thigh < knee < calf < ankle
  where the lower edge of the item ends on the body. waist - at the natural waist or higher; hip - below the waist, no lower than the bottom of the hips; thigh - below the hips and above the knee; knee - at the knee or below it, down to mid-calf; calf - below mid-calf and above the ankle; ankle - at the ankle or lower.
"""
РУКАВ = """sleeves: none < cap < short < long
  none - no sleeves at all; cap - a sleeve that covers only the shoulder; short - ends on the upper arm or at the elbow; long - ends below the elbow.
"""
ВИРІЗ_І_ПОСАДКА = """neck: high < medium < low
  how much the neck opening shows. high - sits at the base of the neck or higher; medium - shows the collarbones; low - shows the chest below the collarbones.
fit: close < regular < loose
  judged at the torso. close - follows the shape of the body; regular - straight, neither hugging nor roomy; loose - clearly roomy, hangs away from the body.
"""
НИЗ = """rise: low < mid < high
  where the waistband sits: low - on the hips; mid - between hips and waist; high - at the natural waist or above.
leg: narrow < straight < wide
  narrow - follows the leg; straight - moderate even width; wide - clearly wide at least from the knee down. A skirt: answer "no_legs".
fit: close < regular < loose
  judged at the hips and thighs. close - follows the shape of the body; regular - neither hugging nor roomy; loose - clearly roomy.
"""
ПОРЯДОК = {"hem": ["waist", "hip", "thigh", "knee", "calf", "ankle"], "sleeves": ["none", "cap", "short", "long"],
           "neck": ["high", "medium", "low"], "fit": ["close", "regular", "loose"], "rise": ["low", "mid", "high"],
           "leg": ["narrow", "straight", "wide"], "shine": ["matte", "soft", "shiny"],
           "weight": ["light", "medium", "heavy"]}
ДОВГЕ, КОРОТКЕ = {"сукня", "низ"}, {"верх", "верхній_шар"}
# Поріг: назва, шкала, перший щабель «по той бік», місця речі.
ПОРОГИ = [
    ("край: коліно закрите (відмова зони, покриття)", "hem", "knee", ДОВГЕ),
    ("край: нижче середини литки", "hem", "calf", ДОВГЕ),
    ("край: щиколотка й нижче (лінія ноги)", "hem", "ankle", ДОВГЕ),
    ("край верху: нижче талії (живіт закритий)", "hem", "hip", КОРОТКЕ),
    ("край верху: нижче стегон", "hem", "thigh", КОРОТКЕ),
    ("рукав: є хоч якийсь", "sleeves", "cap", None),
    ("рукав: закриває більше, ніж плече", "sleeves", "short", None),
    ("рукав: нижче ліктя", "sleeves", "long", None),
    ("виріз: відкриває ключиці", "neck", "medium", None),
    ("виріз: відкриває груди", "neck", "low", None),
    ("посадка: не по фігурі", "fit", "regular", None),
    ("посадка: вільна", "fit", "loose", None),
    ("блиск: хоч м'який", "shine", "soft", None),
    ("блиск: блищить", "shine", "shiny", None),
    ("вага: не легка", "weight", "medium", None),
    ("вага: важка", "weight", "heavy", None),
]
ЗАПИТ = шкали.ЗАПИТ


def таблиця(місце):
    if місце == "низ":
        return КРАЙ + НИЗ + шкали.ШКАЛИ_ТКАНИНИ
    return РУКАВ + ВИРІЗ_І_ПОСАДКА + КРАЙ + шкали.ШКАЛИ_ТКАНИНИ


def вибірка(родини, запис, зайняті, зерно=6474):
    жереб = random.Random(зерно)
    пари = []
    for місце, скільки in (("сукня", 50), ("верх", 30), ("верхній_шар", 20), ("низ", 20)):
        свої = [р for р in родини if запис[р[0]]["місце"] == місце and not set(р) & зайняті
                and all(запис[ід].get("опис") for ід in р)]
        for родина in жереб.sample(свої, скільки):
            пари.append(sorted(жереб.sample(родина, 2)))
    return {"пари": пари}


def закодувати(завдання):
    ід, місце, опис, вихід = завдання
    if вихід.exists():
        return
    відповідь, хто = розмітка.модель(ЗАПИТ.format(вид=грамотно.ВИД[місце], шкали=таблиця(місце)),
                                     "Description:\n" + опис)
    if відповідь is not None:
        вихід.write_text(json.dumps({"ід": ід, "місце": місце, "код": відповідь, "модель": хто},
                                    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def бік(значення, шкала, щабель):
    """True/False — по який бік порога річ напевно; None — названі щаблі по обидва боки або відповіді нема."""
    множина = грамотно.відповідь(значення)
    порядок = ПОРЯДОК[шкала]
    if not множина or not множина <= set(порядок):
        return None
    боки = {порядок.index(з) >= порядок.index(щабель) for з in множина}
    return боки.pop() if len(боки) == 1 else None


def лічба(вибране, запис):
    коди = {}
    for файл in (ТЕКА / "коди-пороги").glob("*.json"):
        д = json.loads(файл.read_text(encoding="utf-8"))
        коди[д["ід"]] = д["код"]
    вихід = {"закодовано": len(коди), "пар": len(вибране["пари"]), "пороги": {}, "щаблі": {}}
    for назва, шкала, щабель, місця in ПОРОГИ:
        лік = collections.Counter()
        різні = []
        for а, б in вибране["пари"]:
            if (місця and запис[а]["місце"] not in місця) or шкала not in коди[а] or шкала not in коди[б]:
                continue
            бік_а, бік_б = бік(коди[а][шкала], шкала, щабель), бік(коди[б][шкала], шкала, щабель)
            if бік_а is None or бік_б is None:
                лік["хоч одна не певна"] += 1
            elif бік_а == бік_б:
                лік["по один бік"] += 1
            else:
                лік["по різні боки"] += 1
                різні.append([а, коди[а][шкала], б, коди[б][шкала]])
        вихід["пороги"][назва] = {"лік": dict(лік), "по різні боки": різні}
    for шкала, порядок in ПОРЯДОК.items():
        лік = collections.Counter()
        for а, б in вибране["пари"]:
            яке_а, яке_б = грамотно.відповідь(коди[а].get(шкала)), грамотно.відповідь(коди[б].get(шкала))
            if not яке_а or not яке_б or not (яке_а | яке_б) <= set(порядок):
                continue
            крок = min(abs(порядок.index(х) - порядок.index(у)) for х in яке_а for у in яке_б)
            лік["спільний щабель" if крок == 0 else "сусідні" if крок == 1 else "через щабель і далі"] += 1
        вихід["щаблі"][шкала] = dict(лік)
    # Поріг між двома речами: ту саму пару речей беруть ще раз, замінивши одну на її сестру в іншому кольорі.
    def проти(шкала, місце_пари, місце_другої):
        порядок = ПОРЯДОК[шкала]
        другі = sorted({ід for пара in вибране["пари"] for ід in пара if запис[ід]["місце"] == місце_другої})

        def більше(перша, друга):
            яке_а, яке_б = грамотно.відповідь(коди[перша].get(шкала)), грамотно.відповідь(коди[друга].get(шкала))
            if not яке_а or not яке_б or not (яке_а | яке_б) <= set(порядок):
                return None
            відповіді = {порядок.index(х) > порядок.index(у) for х in яке_а for у in яке_б}
            return відповіді.pop() if len(відповіді) == 1 else None

        лік = collections.Counter()
        for а, б in вибране["пари"]:
            if запис[а]["місце"] != місце_пари:
                continue
            for друга in другі:
                яке_а, яке_б = більше(а, друга), більше(б, друга)
                if яке_а is None or яке_б is None:
                    лік["хоч одне не певне"] += 1
                else:
                    лік["однаково" if яке_а == яке_б else "по-різному"] += 1
        return dict(лік)

    вихід["між двома речами"] = {
        "край верхнього шару нижчий за край верху (шар у двох кольорах × кожен верх)": проти("hem", "верхній_шар", "верх"),
        "верх вільніший за низ (верх у двох кольорах × кожен низ)": проти("fit", "верх", "низ"),
        "сукня довша за верхній шар (сукня у двох кольорах × кожен верхній шар)": проти("hem", "сукня", "верхній_шар"),
    }
    ширина = collections.Counter()
    for код in коди.values():
        for шкала in ПОРЯДОК:
            if шкала in код:
                множина = грамотно.відповідь(код[шкала])
                ширина["без відповіді" if множина is None else f"щаблів: {len(множина)}"] += 1
    вихід["відповіді за шириною"] = dict(ширина)
    вихід["чинний код на тих самих парах"] = шкали.пороги(вибране["пари"], запис)
    return вихід


def головна(дія):
    _, запис = грамотно.сестри.каталог()
    файл = ТЕКА / "свіжа-вибірка.json"
    if дія == "вибірка":
        родини = json.loads((грамотно.СЕСТРИ / "родини.json").read_text(encoding="utf-8"))
        стара = json.loads((ТЕКА / "вибірка.json").read_text(encoding="utf-8"))
        вибране = вибірка(родини, запис, set(грамотно.усі_речі(стара)))
        файл.write_text(json.dumps(вибране, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(len(вибране["пари"]), "пар")
        return
    вибране = json.loads(файл.read_text(encoding="utf-8"))
    if дія == "код":
        (ТЕКА / "коди-пороги").mkdir(exist_ok=True)
        завдання = [(ід, запис[ід]["місце"], запис[ід]["опис"], ТЕКА / "коди-пороги" / f"{ід}.json")
                    for пара in вибране["пари"] for ід in пара]
        with ThreadPoolExecutor(8) as гурт:
            list(гурт.map(закодувати, завдання))
        print(len(list((ТЕКА / "коди-пороги").glob("*.json"))), "із", len(завдання))
    elif дія == "лічба":
        вихід = лічба(вибране, запис)
        (ТЕКА / "пороги-проба.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n",
                                                encoding="utf-8")
        for назва, значення in вихід["пороги"].items():
            print(назва, значення["лік"])
        print(json.dumps({к: з for к, з in вихід.items() if к != "пороги"}, ensure_ascii=False, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    головна(sys.argv[1] if len(sys.argv) > 1 else "")
