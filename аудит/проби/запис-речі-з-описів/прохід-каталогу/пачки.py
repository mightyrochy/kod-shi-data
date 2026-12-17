"""Пачки проходу каталогу методом від фото (#6058, рішення менеджера 7791788436): речі одного місця по 8–10 з кадрами,
переліки полів, які для цього місця читають правила, і запит малій моделі із зором. Моделі скрипт не кличе.

З `джерела/`: python3 ../аудит/проби/запис-речі-з-описів/прохід-каталогу/пачки.py <фід.xml> <тека> <від> <до> [<розмір>]
Речі каталогу беруться в порядку ід (`записи_речей`), з <від> до <до>, без речей «інше» й комплектів. Кадри
завантажуються в <тека>/кадри/. Пишуться <тека>/пачка_<N>.json і <тека>/запит_<N>.txt; відповідь моделі —
<тека>/читання_<N>.json."""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
from ядро import запис, відтінки  # noqa: E402
from ядро.записи_речей import записи  # noqa: E402
from фід_каталог import база_прогону  # noqa: E402

ТУТ = Path(__file__).resolve().parent
_ОЦІНКИ = {"dressiness", "warmth", "water_resistance", "water_protection", "shop_season", "shop_occasion", "purpose",
           "breathability", "care", "shop_measurements", "fiber", "metal", "fineness", "plating", "uniform_status",
           "denier", "colour"}
_ПІДПОЛЯ = {"print": ["motif", "scale", "contrast", "placement"], "details": ["what", "where"],
            "neckline": ["shape", "depth"], "fastening": ["means", "where"]}


def перелік(поле, місце):
    """Коди поля з короткою межею (довга межа — лише код)."""
    сп = запис.ПОЛЯ[поле]["значення"]
    if поле == "kind":
        сп = сп["за_місцем"].get(місце, {})
    if "коди" in сп:
        межі = сп.get("межі") or {}
        return [к if not межі.get(к) or len(межі[к]) > 45 else f"{к} ({межі[к]})" for к in сп["коди"]]
    if "частини" in сп:
        return {ч: list(сп["частини"][ч].get("коди") or ()) for ч in _ПІДПОЛЯ.get(поле, list(сп["частини"]))
                if isinstance(сп["частини"].get(ч), dict)}
    return None


def переліки(місце):
    return {п: сп for п in запис.поля_правил(місце) if п not in _ОЦІНКИ and (сп := перелік(п, місце))}


def запит(пачка, вихід):
    реєстр = "; ".join(f"{р}: " + ", ".join(к) for р, к in відтінки.групи().items())
    return (ТУТ / "запит.txt").read_text(encoding="utf-8").replace("<пачка>", пачка).replace(
        "<вихід>", вихід).replace("<реєстр>", реєстр)


def main(фід, тека, від, до, розмір=10):
    тека = Path(тека)
    (тека / "кадри").mkdir(parents=True, exist_ok=True)
    рядки = {р["id"]: р for р in база_прогону(фід, ліміт_фото=0, кеш="кеш.json")["каталог"]}
    за_місцем = {}
    for ід in sorted(записи())[int(від):int(до)]:
        місце = записи()[ід].get("місце")
        if ід not in рядки or not isinstance(місце, str) or місце in ("інше", "комплект"):
            continue
        кадри = []
        for н, адреса in enumerate((рядки[ід].get("фото") or [])[:3]):
            шлях = тека / "кадри" / f"{ід.split('@')[0]}_{н}.jpg"
            if шлях.exists() or subprocess.run(["curl", "-fsSL", "--max-time", "25", "-o", str(шлях), адреса],
                                               capture_output=True).returncode == 0:
                кадри.append(str(шлях))
        if кадри:
            за_місцем.setdefault(місце, []).append({"id": ід, "photos": кадри,
                                                     "target": рядки[ід].get("назва_показу") or рядки[ід].get("назва"),
                                                     "shop_variant_colour": рядки[ід].get("колір_назва_сира")})
    н = 0
    for місце, речі in за_місцем.items():
        for початок in range(0, len(речі), int(розмір)):
            пачка = тека / f"пачка_{н}.json"
            пачка.write_text(json.dumps({"place": місце, "fields": переліки(місце),
                                         "items": речі[початок:початок + int(розмір)]}, ensure_ascii=False, indent=0),
                             encoding="utf-8")
            (тека / f"запит_{н}.txt").write_text(запит(str(пачка), str(тека / f"читання_{н}.json")), encoding="utf-8")
            н += 1
    print(н, "пачок,", sum(len(р) for р in за_місцем.values()), "речей")


if __name__ == "__main__":
    main(*sys.argv[1:])
