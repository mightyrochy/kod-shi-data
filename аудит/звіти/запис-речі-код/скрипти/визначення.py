# -*- coding: utf-8 -*-
"""Визначення коду речі для ядра (`джерела/ядро/дані/мітки_речі.json`) з проєкту `проєкт_коду.yaml`.

Ядро читає лише цей JSON (модуль `ядро/запис.py`): поля, де вони діють, кратність, джерела, закриті коди з англійською
межею для підказки, шкали, частини складених полів, правило рядка. Українські назви й межі для людини лишаються в
проєкті й картках (`КАРТКИ.md`); у ядро йде те, що читає код і модель (п.12: підказка функціональної моделі англійська).
Виняток — назви видів (`kind`): їх модель картки читає як назву речі для неї (`Е2-текст-жінці`, «Чинне зараз», п.20).

Запуск з кореня: python3 -I аудит/звіти/запис-речі-код/скрипти/визначення.py [--перевірити]
  --перевірити — код виходу 1, коли файл ядра не збігається з проєктом (так CI бачить ручну правку JSON).
"""
import json
import re
import sys
from pathlib import Path

import yaml

Т = Path(__file__).resolve().parents[1]
КОРІНЬ = Т.parents[2]
ФАЙЛ = КОРІНЬ / "джерела/ядро/дані/мітки_речі.json"

with open(Т / "проєкт_коду.yaml", encoding="utf-8") as _ф:
    П = yaml.safe_load(_ф)
МІСЦЯ = П["місця"]
ГРУПИ = dict(П["групи"], усі=МІСЦЯ)

# Стани запису для підказки; українські назви станів — константи ядра (`поняття.py`), модель пише англійські.
СТАНИ_EN = {
    "unknown": "the photos do not show it and the shop's words do not say it",
    "uncertain": "the photo does not clearly show the feature: it sits on the border of 2–3 neighbouring values; "
                 "write {\"uncertain\": [a, b]} with the candidates, not one value",
    "none": "the feature is visible or stated and absent (no print, no fastening, no lining) — a value, not unknown",
}

# Місця ядра англійською для підказки: коди місць — українські коди ядра, модель бачить їх із поясненням.
МІСЦЯ_EN = {"верх": "top garment (t-shirt, top, blouse, shirt, pullover, bodysuit)",
            "низ": "bottom garment (trousers, skirt, shorts)", "сукня": "dress or jumpsuit",
            "комплект": "set of two or more garments sold together", "верхній_шар": "outer layer (jacket, coat, "
            "cardigan, vest)", "взуття": "footwear", "сумка": "bag", "головний_убір": "headwear",
            "шарф": "scarf or shawl", "пояс": "belt", "сережки": "earrings", "кольє": "necklace",
            "браслет": "bracelet", "каблучка": "ring", "брошка": "brooch", "волосся": "hair accessory",
            "інше": "other accessory"}

# Вільний опис — повний, англійською (наряд `Каталог-прохід-Haiku` #5206, слово власника 03.12 08:12): пише той самий
# прохід, що й коди; стилістка бачить його замість колонок, про річ більше нічого не знає. Основа —
# `аудит/проби/опис-речі-повний-0312/дані/речення_2.txt`; додано: що сказала крамниця про підкладку, утеплення, дощ і
# сезон — з позначкою, що це її слова.
ОПИС_EN = ("Describe this item in English, in plain prose, for a stylist who chooses among hundreds of items and will "
           "know about this one only what you write here: she sees no photo and no shop page. Say what the item is; "
           "its colours, and any print or motif with its scale and where it sits; the material and the composition "
           "the shop states, texture, weight and sheen; silhouette, fit and length; neckline or collar, sleeves, "
           "waist or rise; fastening, pockets, trims and decoration and where they sit; for shoes the heel, sole "
           "and toe shape; for a bag its size, shape and how it is carried; for jewellery what it is made of, its "
           "size and finish; lining, insulation, rain protection and the season when the shop names them, saying "
           "that these are the shop's words. Describe only this item, not what it is worn or shown with, and do not "
           "mention other garments in the photo even to say that they are not part of the item. Write only what the "
           "photos show or the shop says; where they disagree, say what each one shows. Write only physical facts and "
           "the shop's statements about material, composition, construction, size, season, lining and insulation: "
           "everything else the shop says (how dressy, smart or casual it is, when or where to wear it) is "
           "recorded separately, so skip it without a word, and do not remark on what the shop does not say. Do "
           "not mention field names, codes or how you filled them; no advice on how to wear it, no guesses about what is "
           "not shown. Four to seven sentences.")

# Стислий рядок: порядок полів, частини складених полів у рядку, звичні значення частин (у рядок не йдуть) і шаблони.
# Порядок: що це → як сидить на тілі → з чого й як виглядає поверхня → оздоба → взуття, сумка, прикраса → тепло й нагода.
РЯДОК = {
    "порядок": ["nickname", "kind", "parts", "length", "shoe_height", "drop", "worn_at", "silhouette", "fit",
                "rise", "waistline", "front_closure", "neckline", "collar", "hood", "sleeve_length", "sleeve_shape",
                "armhole", "material", "fabric_type", "construction", "fiber", "surface", "shine", "sheerness",
                "thickness", "structure", "print", "trim", "details", "metal", "plating", "metal_tone", "settings",
                "jewellery_motif", "jewellery_scale", "heel_cm", "heel_shape", "sole_thickness", "tread", "toe_shape",
                "heel_back", "shoe_straps", "vamp", "bag_shape", "bag_size", "carry", "brim", "scarf_width",
                "belt_width", "insulation", "water_resistance", "extras", "dressiness", "warmth", "stretch"],
    "частини": {"print": ["motif", "scale", "direction", "contrast"], "trim": ["what", "scale", "motif"],
                "neckline": ["shape"], "insulation": ["degree", "filling"], "settings": ["what"],
                "details": ["what"], "extras": ["what"], "fiber": ["fiber"], "vamp": ["depth", "shape"]},
    "звичні": {"print": ["medium", "moderate", "all_over"], "trim": ["medium"], "neckline": ["collar"]},
    "шаблони": {"length": "to {}", "shoe_height": "to {}", "drop": "to {}", "worn_at": "at {}",
                "sleeve_length": "{} sleeve", "sleeve_shape": "{} sleeve", "heel_cm": "heel {} cm",
                "heel_shape": "{} heel", "sole_thickness": "{} sole", "tread": "{} tread", "toe_shape": "{} toe",
                "heel_back": "{} back", "neckline": "{} neckline", "collar": "{} collar", "hood": "hood",
                "insulation": "{} insulation", "brim": "{} brim", "metal_tone": "{} metal",
                "jewellery_scale": "{} size", "rise": "{} rise", "waistline": "{} waist", "vamp": "{} vamp",
                "extras": "+ {}", "dressiness": "dressiness {}", "warmth": "warmth {}"},
    "без_шаблону": ["sleeveless", "straps"],
}

# Шкали, на яких поле — діапазон «від–до» (поправка власника 28.11): ошатність і тепло.
ШКАЛИ_ВІД_ДО = ("ошатність", "тепло")


def назва(рядок):
    return str(рядок).partition(" | ")[0].strip()


def де(поле):
    д = П["поля"][поле]["де"]
    вихід = []
    for x in ([д] if isinstance(д, str) else д):
        вихід += [м for м in ГРУПИ.get(x, [x]) if м not in вихід]
    return вихід


def шкала(опис):
    """Коди шкали (з піддіапазоном і додатковими) і їхні англійські межі."""
    ім = опис["шкала"]
    коди = list(П["шкали"][ім])
    if "діапазон" in опис and ім not in ШКАЛИ_ВІД_ДО:
        а, б = sorted(коди.index(к) for к in опис["діапазон"])
        коди = коди[а:б + 1]
    межі = {к: П["шкали_en"][ім][к] for к in коди}
    коди += list(опис.get("додаткові") or {})
    межі.update(опис.get("додаткові_en") or {})
    return {"шкала": ім, "коди": коди, "межі": межі, **({"від_до": True} if ім in ШКАЛИ_ВІД_ДО else {})}


def значення(опис, поле):
    """Специфікація значень поля чи частини: коди з межами, шкала, число, текст, реєстр, виведено, частини."""
    if поле == "parts":
        return {"речі": True}
    if "склад" in опис:
        return {"частини": {ч: значення(д, поле) for ч, д in опис["склад"].items()}}
    if "значення_за_місцем" in опис:
        # назви — українські слова видів для неї: їх читає модель картки як назву речі (`запис.назва_речі`)
        return {"за_місцем": {м: {"коди": list(з), "межі": dict(опис["межі_en"][м]),
                                  "назви": {к: назва(т) for к, т in з.items()}}
                              for м, з in опис["значення_за_місцем"].items()}}
    if "виведено" in опис:
        return {"виведено": list(опис["виведено"]) if isinstance(опис["виведено"], dict) else МІСЦЯ}
    if "значення" in опис:
        return {"коди": list(опис["значення"]), "межі": dict(опис["межі_en"])}
    if "список" in опис:
        ім = опис["список"]
        return {"коди": list(П["списки"][ім]), "межі": dict(П["списки_en"][ім])}
    if "шкала" in опис:
        return шкала(опис)
    if "число" in опис:
        return {"число": опис["число"]}
    if "текст" in опис:
        return {"текст": True}
    if "реєстр" in опис:
        return {"реєстр": "відтінки"}
    raise ValueError("нема значень: %s" % поле)


def імена(поле):
    """{українська назва: код} поля й частин — щоб правило рядка прозою стало кодами."""
    о = П["поля"][поле]
    вихід = {}

    def додати(сп):
        if "коди" in сп:
            вихід.update({к: к for к in сп["коди"]})
        for к, в in (сп.get("межі") or {}).items():
            вихід[к] = к
        for ч in (сп.get("частини") or {}).values():
            додати(ч)
        for з in (сп.get("за_місцем") or {}).values():
            додати(з)
    додати(значення(о, поле))
    for ключ in ("значення", "додаткові", "виведено"):
        for к, в in (о.get(ключ) or {}).items() if isinstance(о.get(ключ), dict) else ():
            вихід[назва(в)] = к
    if "шкала" in о:
        for к, в in П["шкали"][о["шкала"]].items():
            вихід[назва(в)] = к
    for ч in (о.get("склад") or {}).values():
        for к, в in (ч.get("значення") or {}).items():
            вихід[назва(в)] = к
        if "список" in ч:
            for к, в in П["списки"][ч["список"]].items():
                вихід[назва(в)] = к
    вихід.update({к.replace(" ", "_"): в for к, в in list(вихід.items())})
    return вихід


def у_рядку(поле):
    """Правило прозою «у_рядку» → {так, місця?, крім?, лише?} у кодах."""
    правило = str(П["поля"][поле].get("у_рядку", "ні"))
    if правило.startswith("ні"):
        return {"так": False}
    вихід = {"так": True}
    ім = імена(поле)
    м = re.search(r"лише місця ([^—]+)", правило)
    if м:
        місця = []
        for x in м.group(1).split(","):
            місця += [мм for мм in ГРУПИ.get(x.strip(), [x.strip()]) if мм not in місця]
        вихід["місця"] = місця
    м = re.search(r"якщо не ([^,;\s]+)(?: чи ([^,;\s(]+))?", правило)
    if м:
        вихід["крім"] = [ім[x] for x in м.groups() if x]
    м = re.search(r"якщо (?!не |є)([^,;\s]+)(?: чи ([^,;\s—]+))?", правило)
    if м:
        вихід["лише"] = [ім[x] for x in м.groups() if x]
    return вихід


def поле(ім):
    о = П["поля"][ім]
    en = о.get("en") or {}
    вихід = {"де": де(ім), "кратність": о["кратність"], "джерела": list(о["джерело"]),
             "означення": en.get("означення", ""), "значення": значення(о, ім), "у_рядку": у_рядку(ім)}
    for ключ in ("невідомо", "не_певний"):
        if en.get(ключ):
            вихід[ключ] = en[ключ]
    return вихід


def слова():
    """{код: слова рядка} — коди з підкресленням словами (ядро рядків не розбирає, п.12)."""
    коди = set()

    def зібрати(сп):
        коди.update(сп.get("коди") or ())
        for ч in (сп.get("частини") or {}).values():
            зібрати(ч)
        for з in (сп.get("за_місцем") or {}).values():
            зібрати(з)
    for ім in П["поля"]:
        зібрати(значення(П["поля"][ім], ім))
    for ш in П["шкали"].values():
        коди.update(ш)
    return {к: к.replace("_", " ") for к in sorted(коди) if "_" in к}


def визначення():
    return {
        "про": "Визначення коду речі (корінь Річ-запис-речі, наряд Запис-речі-код-виконання). Згенеровано з "
               "аудит/звіти/запис-речі-код/проєкт_коду.yaml скриптом скрипти/визначення.py — руками не правити. "
               "Читає ядро/запис.py: поле діє в місцях «де»; модель пише поля з джерелом фото чи крамниця, код — "
               "поля з джерелом «код»; значення — лише коди поля, число в одиницях чи стан; межі — англійські, "
               "для підказки; українські назви й межі — КАРТКИ.md проєкту.",
        "місця": МІСЦЯ,
        "місця_en": МІСЦЯ_EN,
        "групи": П["групи"],
        "шкали": {ім: list(ш) for ім, ш in П["шкали"].items()},
        "опис_en": ОПИС_EN,
        "стани_en": СТАНИ_EN,
        "фото_і_крамниця_en": П["фото_і_крамниця"]["en"],
        "поля": {ім: поле(ім) for ім in П["поля"]},
        "рядок": dict(РЯДОК, слова=слова()),
    }


def текст():
    return json.dumps(визначення(), ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    новий = текст()
    if "--перевірити" in sys.argv:
        if ФАЙЛ.read_text(encoding="utf-8") != новий:
            print("мітки_речі.json не збігається з проєктом: python3 -I %s" % Path(__file__).relative_to(КОРІНЬ))
            sys.exit(1)
        print("мітки_речі.json збігається з проєктом")
    else:
        ФАЙЛ.write_text(новий, encoding="utf-8")
        print("записано %s: полів %d, %d байт" % (ФАЙЛ.relative_to(КОРІНЬ), len(П["поля"]), len(новий.encode())))
