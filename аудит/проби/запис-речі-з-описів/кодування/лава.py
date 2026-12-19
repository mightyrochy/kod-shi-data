"""Проба #6473: що опис речі каже прямим словом, а код цього не каже або каже навпаки.

Опис — готовий текст із чинного файла; правда тут — його власне слово («sleeveless», «sequin», «floor-length»), а не
суддя й не фото. Для кожного слова названо клітинки коду, де воно має стояти, і значення, що йому суперечать.
Лічить лише код, по всьому файлу `джерела/каталог_записи_речей_v2.jsonl.gz`; мовної моделі нема.

    python3 аудит/проби/запис-речі-з-описів/кодування/лава.py   # -> лава.json
"""
import gzip
import json
import re
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
ЗАПЕРЕЧЕННЯ = re.compile(r"\b(?:no|not|without|non|lacks?|absence of|rather than|instead of|nor|than)\b[^.;]{0,60}$",
                         re.IGNORECASE)
# Слово не про саму річ: «lace-like», «satin-style», «velvety», а також речення про підпис крамниці.
НЕ_ПРО_РІЧ = re.compile(r"^(?:[- ]?(?:like|style|inspired|look|effect|to-)|y\b)", re.IGNORECASE)
ПІДПИС = re.compile(r"caption|label(?:led|ed)? as|described as|shop", re.IGNORECASE)
ОДЯГ = ("сукня", "верх", "верхній_шар", "низ", "комплект")
НИЗЬКО = {"below_knee", "mid_calf", "low_calf", "ankle", "foot", "floor"}
ВИСОКО = {"underbust", "waist", "high_hip", "hip", "mid_thigh", "above_knee"}

# назва: (слово опису, місця речі або None, клітинки коду, що згодне, що суперечить)
# «згодне» й «суперечить» — множина кодів клітинки або вираз над її текстом.
СЛОВА = {
    "паєтки (sequin)": (r"\bsequin", None, ("details", "shine", "surface", "settings", "fabric_type"),
                        r"sequin|sparkly", None),
    "мереживо (lace)": (r"\blace\b(?![- ]?(?:up|d\b))", ОДЯГ, ("fabric_type", "surface", "details", "sheerness"),
                        r"lace(?!_up)|openwork|crochet", None),
    "оксамит (velvet)": (r"\bvelvet", None, ("fabric_type", "surface"), r"velvet|velour|pile", None),
    "атлас (satin)": (r"\bsatin\b", ОДЯГ, ("fabric_type", "shine"), r"satin|silky|glossy", {"matte"}),
    "хутро (fur, shearling)": (r"\bfur\b|shearling", None, ("surface", "material", "fabric_type", "details", "lining"),
                               r"fur|shearling|fluffy|pile", None),
    "без рукавів (sleeveless)": (r"\bsleeveless\b", ("сукня", "верх"), ("sleeve_length",), {"sleeveless", "straps"},
                                 {"shoulder", "above_elbow", "elbow", "below_elbow", "wrist", "hand"}),
    "короткий рукав (short sleeve)": (r"\bshort[- ]sleeve", ("сукня", "верх"), ("sleeve_length",),
                                      {"shoulder", "above_elbow", "elbow"},
                                      {"sleeveless", "straps", "below_elbow", "wrist", "hand"}),
    "довгий рукав (long sleeve)": (r"\blong[- ]sleeve", ("сукня", "верх", "верхній_шар"), ("sleeve_length",),
                                   {"below_elbow", "wrist", "hand"}, {"sleeveless", "straps", "shoulder", "above_elbow"}),
    "у підлогу (floor-length, to the floor)": (r"floor[- ]length|\bto the floor\b|reach(?:es|ing) the floor",
                                               ("сукня", "низ"), ("length",), {"low_calf", "ankle", "foot", "floor"},
                                               ВИСОКО | {"knee"}),
    "міні (mini)": (r"\bmini\b(?![- ]bag)", ("сукня", "низ"), ("length",), {"high_hip", "hip", "mid_thigh", "above_knee"},
                    НИЗЬКО),
    "міді (midi)": (r"\bmidi\b", ("сукня", "низ"), ("length",), {"knee", "below_knee", "mid_calf", "low_calf"},
                    {"high_hip", "hip", "mid_thigh", "foot", "floor"}),
    "V-виріз (V-neck)": (r"\bv[- ]neck", ("сукня", "верх"), ("neckline",), r'"shape": "[^"]*\bv', None),
    "каптур (hood)": (r"\bhood(?:ed)?\b", ("верх", "верхній_шар", "сукня"), ("hood",), {"yes", "detachable"}, {"none"}),
    "горох (polka dot)": (r"polka[- ]dot", None, ("print",), r"polka", None),
    "квітковий рисунок (floral print)": (r"\bfloral (?:print|pattern|motif)", None, ("print",), r"floral|botanical", None),
    "смужка (striped, stripes)": (r"\bstriped\b|\bstripes\b", ОДЯГ, ("print",), r"stripe", None),
    "кишені (pockets)": (r"\bpockets?\b", ОДЯГ, ("pockets", "details"), r'"kind"|pocket', {"none"}),
    "широкі штанини (wide-leg)": (r"\bwide[- ]leg", ("низ",), ("stride_room",), {"free"}, {"restricted", "narrow"}),
    "шпилька (stiletto)": (r"\bstiletto", ("взуття",), ("heel_shape",), {"stiletto", "kitten"},
                           {"block", "wedge", "none", "flared", "cone", "sculpted"}),
    "блочний підбор (block heel)": (r"\bblock[- ]heel", ("взуття",), ("heel_shape",), {"block"},
                                    {"stiletto", "kitten", "wedge", "none", "cone"}),
    "танкетка (wedge)": (r"\bwedge\b", ("взуття",), ("heel_shape",), {"wedge"}, {"stiletto", "kitten", "block", "none"}),
    "гострий носок (pointed toe)": (r"\bpointed[- ]toe|\bpointed toe", ("взуття",), ("toe_shape",), {"pointed"},
                                    {"round", "square", "almond", "open"}),
}


def коди(значення):
    """Усі коди клітинки: слово, діапазон «a–b», список, «не певний», «value»."""
    if isinstance(значення, str):
        return set(значення.split("–"))
    if isinstance(значення, list):
        return set().union(*(коди(частина) for частина in значення)) if значення else set()
    if isinstance(значення, dict):
        return set().union(*(коди(значення[ключ]) for ключ in ("не_певний", "value") if ключ in значення))
    return set()


def каже(опис, вираз):
    """Чи опис каже слово ствердно про саму річ: хоч один збіг без заперечення, «-like» і підпису крамниці."""
    for збіг in вираз.finditer(опис):
        речення = опис[опис.rfind(".", 0, збіг.start()) + 1:збіг.end()]
        if not (ЗАПЕРЕЧЕННЯ.search(опис[max(0, збіг.start() - 70):збіг.start()])
                or НЕ_ПРО_РІЧ.match(опис[збіг.end():збіг.end() + 10]) or ПІДПИС.search(речення)):
            return True
    return False


def вирок(код, клітинки, згодне, суперечить):
    if isinstance(згодне, set):
        свої = set().union(*(коди(код.get(клітинка)) for клітинка in клітинки))
        if свої & згодне:
            return "код згоден"
        return "код суперечить" if суперечить and свої & суперечить else "код мовчить"
    текст = " ".join(json.dumps(код.get(клітинка), ensure_ascii=False) for клітинка in клітинки)
    if re.search(згодне, текст):
        return "код згоден"
    return "код суперечить" if суперечить and set().union(*(коди(код.get(к)) for к in клітинки)) & суперечить \
        else "код мовчить"


def лічба():
    вирази = {назва: re.compile(слово, re.IGNORECASE) for назва, (слово, *_) in СЛОВА.items()}
    вихід = {назва: {"опис каже": 0, "код згоден": 0, "код мовчить": 0, "код суперечить": 0, "приклади": []}
             for назва in СЛОВА}
    речей = 0
    with gzip.open(КОРІНЬ / "джерела" / "каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, запис = json.loads(рядок)
            опис, код, місце = запис.get("опис"), запис.get("код") or {}, запис.get("місце")
            if not isinstance(опис, str):
                continue
            речей += 1
            for назва, (_, місця, клітинки, згодне, суперечить) in СЛОВА.items():
                if (місця and місце not in місця) or not каже(опис, вирази[назва]):
                    continue
                рядок_лічби = вихід[назва]
                підсумок = вирок(код, клітинки, згодне, суперечить)
                рядок_лічби["опис каже"] += 1
                рядок_лічби[підсумок] += 1
                if підсумок != "код згоден" and len(рядок_лічби["приклади"]) < 6:
                    збіг = вирази[назва].search(опис)
                    рядок_лічби["приклади"].append({
                        "річ": ід.split("@")[0], "вирок": підсумок,
                        "опис": опис[max(0, збіг.start() - 60):збіг.end() + 60],
                        "код": {клітинка: код.get(клітинка) for клітинка in клітинки}})
    return {"речей з описом": речей, "слова": вихід}


if __name__ == "__main__":
    вихід = лічба()
    (ТУТ / "лава.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("речей з описом", вихід["речей з описом"])
    for назва, рядок_лічби in вихід["слова"].items():
        print(f'{рядок_лічби["опис каже"]:6} {рядок_лічби["код згоден"]:6} {рядок_лічби["код мовчить"]:6} '
              f'{рядок_лічби["код суперечить"]:6}  {назва}')
