"""Та сама модель речі в різних кольорах: чи однаково її записано. Лише код, без жодної мовної моделі.

Запуск із кореня репозиторію:
    python3 аудит/проби/запис-речі-з-описів/сестри/сестри.py родини     # знайти родини -> родини.json
    python3 аудит/проби/запис-речі-з-описів/сестри/сестри.py лічба      # поля: згода, пропуск, суперечність -> лічба.json
    python3 аудит/проби/запис-речі-з-описів/сестри/сестри.py паєтки     # живе питання -> паєтки.json
    python3 аудит/проби/запис-речі-з-описів/сестри/сестри.py аркуш      # фото поруч із записами -> АРКУШ.md
"""
import collections
import gzip
import itertools
import json
import random
import re
import sys
from pathlib import Path

ТЕКА = Path(__file__).resolve().parent
КОРІНЬ = ТЕКА.parents[3]
ПОЛЯ = ["kind", "length", "sleeve_length", "neckline", "front_closure", "fit", "heel_shape", "toe_shape",
        "shoe_height", "heel_back", "construction", "fabric_type", "thickness", "warmth", "material", "surface",
        "shine"]
ПОРЯДОК = {
    "length": ["underbust", "waist", "high_hip", "hip", "mid_thigh", "above_knee", "knee", "below_knee", "mid_calf",
               "low_calf", "ankle", "foot", "floor"],
    "sleeve_length": ["straps", "sleeveless", "shoulder", "above_elbow", "elbow", "below_elbow", "wrist", "hand"],
}
# Ілюстрація, а не нова таблиця: які значення звести докупи, щоб сестри сходились частіше.
ЗВЕДЕННЯ = {
    "front_closure": [("closed", "none")],
    "sleeve_length": [("straps", "sleeveless"), ("shoulder", "above_elbow", "elbow"), ("below_elbow", "wrist", "hand")],
    "construction": [("jersey", "knit")],
    "fit": [("tight", "regular"), ("relaxed", "oversized")],
    "shine": [("matte", "silky")],
    "thickness": [("thin", "medium")],
    "heel_shape": [("stiletto", "kitten", "sculpted"), ("block", "flared")],
    "length": [("underbust", "waist", "high_hip", "hip"), ("mid_thigh", "above_knee"), ("knee", "below_knee", "mid_calf"),
               ("low_calf", "ankle", "foot", "floor")],
}
КРАМНИЦЯ_ПАЄТКИ = re.compile(r"(?i)па[єйе]т[ко]|пайетк|леліт|блискітк|sequin")
ОПИС_ПАЄТКИ = re.compile(r"(?i)sequin|paillette|spangle")


def каталог():
    крамниця, запис = {}, {}
    with gzip.open(КОРІНЬ / "каталог_записи_v1.jsonl.gz", "rt", encoding="utf-8") as ф:
        for рядок in ф:
            д = json.loads(рядок)
            if "ід" in д:
                крамниця[д["ід"]] = д
    with gzip.open(КОРІНЬ / "джерела" / "каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, д = json.loads(рядок)
            запис[ід.split("@")[0]] = д
    return крамниця, запис


def параметр(картка, назва):
    for ключ, значення, *_ in картка.get("параметри", []):
        if ключ == назва:
            return значення
    return None


def знайти_родини(крамниця, запис):
    """Родина — речі однієї крамниці з однаковою ціною, назвою й текстом картки, якщо прибрати слова кольору."""
    кольори = set()
    for ід in запис:
        for ключ in ("Колір", "~Колір"):
            значення = параметр(крамниця.get(ід, {}), ключ)
            for слово in re.findall(r"[а-яіїєґa-z]{4,}", str(значення or "").lower()):
                кольори.add(слово[:5])
    кольори -= {"міні", "міді", "макс", "довг", "корот", "сукн", "жіно"}

    def без_кольору(текст):
        return " ".join(с for с in re.findall(r"[а-яіїєґa-z0-9]+", (текст or "").lower()) if с[:5] not in кольори)

    групи = collections.defaultdict(list)
    for ід, д in запис.items():
        картка = крамниця.get(ід)
        if not картка or not isinstance(д["місце"], str):
            continue
        текст = без_кольору(картка.get("опис"))
        if len(текст) < 120:
            continue
        назва = без_кольору(re.split(r" - купити| – купити", картка["назва"])[0])
        групи[(параметр(картка, "магазин"), д["місце"], картка.get("ціна"), назва, текст)].append(ід)
    return sorted(sorted(г) for г in групи.values() if len(г) >= 2)


def множина(поле, значення):
    """Клітинка як множина значень; None — запис мовчить."""
    if значення in (None, "невідомо"):
        return None
    if isinstance(значення, dict):
        if "не_певний" in значення:
            разом = set()
            for одне in значення["не_певний"]:
                разом |= множина(поле, одне) or set()
            return разом or None
        return {json.dumps(значення, ensure_ascii=False, sort_keys=True)}
    if isinstance(значення, str):
        if "–" in значення:
            від, до = значення.split("–", 1)
            шкала = ПОРЯДОК.get(поле, [])
            if від in шкала and до in шкала:
                return set(шкала[шкала.index(від):шкала.index(до) + 1])
            return {від, до}
        return {значення}
    return {json.dumps(значення, ensure_ascii=False, sort_keys=True)}


def звести(поле, значення):
    класи = {одне: "+".join(група) for група in ЗВЕДЕННЯ.get(поле, []) for одне in група}
    return {класи.get(одне, одне) for одне in значення}


def місця_поля(поле):
    """Місця речі, для яких таблиця міток ставить це питання."""
    мітки = json.loads((КОРІНЬ / "джерела" / "ядро" / "дані" / "мітки_речі.json").read_text(encoding="utf-8"))
    for група in мітки.values():
        if isinstance(група, dict) and isinstance(група.get(поле), dict) and "де" in група[поле]:
            return set(група[поле]["де"])
    return None


def пари_поля(родини, запис, поле):
    місця = місця_поля(поле)
    for родина in родини:
        if місця is not None and запис[родина[0]]["місце"] not in місця:
            continue
        for а, б in itertools.combinations(родина, 2):
            яке_а, яке_б = (множина(поле, запис[ід]["код"].get(поле)) for ід in (а, б))
            if яке_а is None and яке_б is None:
                continue
            yield а, б, яке_а, яке_б


def лічба(родини, крамниця, запис):
    вихід = {"родин": len(родини), "речей": sum(map(len, родини)),
             "крамниць": len({параметр(крамниця[р[0]], "магазин") for р in родини}), "поля": {}}
    із_суперечністю = set()
    for поле in ПОЛЯ:
        лік, плутанина, зведено = collections.Counter(), collections.Counter(), collections.Counter()
        for а, б, яке_а, яке_б in пари_поля(родини, запис, поле):
            if яке_а is None or яке_б is None:
                лік["пропуск"] += 1
            elif яке_а & яке_б:
                лік["згода"] += 1
            else:
                лік["суперечність"] += 1
                із_суперечністю |= {а, б}
                if len(яке_а) == len(яке_б) == 1:
                    плутанина[" ↔ ".join(sorted([min(яке_а), min(яке_б)]))] += 1
            if яке_а and яке_б:
                зведено["згода" if звести(поле, яке_а) & звести(поле, яке_б) else "суперечність"] += 1
        вихід["поля"][поле] = {**лік, "найчастіше": плутанина.most_common(6), "після_зведення": dict(зведено)}
    вихід["речей_із_суперечністю"] = len(із_суперечністю)
    return вихід


def паєтки(крамниця, запис):
    рядки = []
    for ід, д in запис.items():
        if д["місце"] != "сукня":
            continue
        картка = крамниця.get(ід, {})
        слова = " ".join([картка.get("назва") or "", картка.get("опис") or ""]
                         + [f"{к} {з}" for к, з, *_ in картка.get("параметри", []) if к.startswith("~")])
        каже = {"крамниця": bool(КРАМНИЦЯ_ПАЄТКИ.search(слова)), "опис": bool(ОПИС_ПАЄТКИ.search(д.get("опис") or "")),
                "код": "sequin" in json.dumps(д["код"].get("details"), ensure_ascii=False).lower()}
        if any(каже.values()):
            рядки.append({"ід": ід, **каже, "назва": re.split(r" - купити| – купити", картка.get("назва", ""))[0]})
    return рядки


def фото(картка, ширина=150):
    кадри = картка.get("кадри") or []
    return f'<img src="{кадри[0]}" width="{ширина}">' if кадри else "нема фото"


def аркуш(родини, крамниця, запис, скільки=12, зерно=6473):
    """Жереб: родини, де хоч одне поле правил записано по-різному; беруться перші дві сестри з різницею."""
    кандидати = []
    місця = {поле: місця_поля(поле) for поле in ПОЛЯ}
    for родина in родини:
        for а, б in itertools.combinations(родина, 2):
            різне = []
            for поле in ПОЛЯ:
                if місця[поле] is not None and запис[а]["місце"] not in місця[поле]:
                    continue
                яке_а, яке_б = (множина(поле, запис[ід]["код"].get(поле)) for ід in (а, б))
                if яке_а and яке_б and not яке_а & яке_б:
                    різне.append((поле, запис[а]["код"][поле], запис[б]["код"][поле]))
            if різне:
                кандидати.append((а, б, різне))
                break
    random.Random(зерно).shuffle(кандидати)
    рядки = ["# Та сама модель у двох кольорах — і два різні записи", "",
             f"Жереб (зерно {зерно}) серед {len(кандидати)} родин, де записи сестер прямо суперечать одне одному хоч в",
             "одному полі, яке читають правила. Фото — перший кадр картки, просто з сайту крамниці.", "",
             "| Перша | Друга | Що записано по-різному (перша → друга) |", "|---|---|---|"]
    for а, б, різне in кандидати[:скільки]:
        назва = re.split(r" - купити| – купити", крамниця[а]["назва"])[0]
        текст = "<br>".join(f"`{п}`: {json.dumps(x, ensure_ascii=False)} → {json.dumps(y, ensure_ascii=False)}"
                            for п, x, y in різне)
        рядки.append(f"| {фото(крамниця[а])}<br>{а} | {фото(крамниця[б])}<br>{б} | **{назва}**<br>{текст} |")
    усі = паєтки(крамниця, запис)
    розділи = [("Крамниця каже «паєтки», а код запису мовчить", lambda р: р["крамниця"] and not р["код"]),
               ("Крамниця каже «паєтки», і код теж", lambda р: р["крамниця"] and р["код"]),
               ("Крамниця про паєтки мовчить, каже лише опис чи код", lambda р: not р["крамниця"])]
    рядки += ["", "# Сукні з паєтками: хто про них каже", ""]
    for заголовок, умова in розділи:
        обрані = [р for р in усі if умова(р)]
        рядки += [f"## {заголовок} — {len(обрані)}", ""]
        for початок in range(0, len(обрані), 6):
            шмат = обрані[початок:початок + 6]
            рядки.append("| " + " | ".join(фото(крамниця[р["ід"]], 120) for р in шмат) + " |")
            if початок == 0:
                рядки.append("|" + "---|" * len(шмат))
            рядки.append("| " + " | ".join(f'{р["ід"]}<br>{р["назва"][:40]}' for р in шмат) + " |")
        рядки.append("")
    return "\n".join(рядки) + "\n"


def головна(дія):
    крамниця, запис = каталог()
    файл_родин = ТЕКА / "родини.json"
    if дія == "родини":
        родини = знайти_родини(крамниця, запис)
        файл_родин.write_text(json.dumps(родини, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(len(родини), "родин,", sum(map(len, родини)), "речей")
        return
    родини = json.loads(файл_родин.read_text(encoding="utf-8"))
    if дія == "лічба":
        вихід = лічба(родини, крамниця, запис)
        (ТЕКА / "лічба.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f'родин {вихід["родин"]}, речей {вихід["речей"]}, крамниць {вихід["крамниць"]}, '
              f'речей із суперечністю {вихід["речей_із_суперечністю"]}')
        for поле, д in вихід["поля"].items():
            разом = д.get("згода", 0) + д.get("пропуск", 0) + д.get("суперечність", 0)
            після = д["після_зведення"]
            print(f'{поле:15} пар {разом:6} згода {д.get("згода", 0):6} пропуск {д.get("пропуск", 0):5} '
                  f'суперечність {д.get("суперечність", 0):5} | після зведення суперечність '
                  f'{після.get("суперечність", 0):5} | {д["найчастіше"][:3]}')
    elif дія == "паєтки":
        рядки = паєтки(крамниця, запис)
        (ТЕКА / "паєтки.json").write_text(json.dumps(рядки, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        лік = collections.Counter((р["крамниця"], р["опис"], р["код"]) for р in рядки)
        print(len(рядки), "суконь; (крамниця, опис, код):", dict(лік))
    elif дія == "аркуш":
        (ТЕКА / "АРКУШ.md").write_text(аркуш(родини, крамниця, запис), encoding="utf-8")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    головна(sys.argv[1] if len(sys.argv) > 1 else "")
