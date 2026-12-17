"""Пачки проходу каталогу методом від фото (#6058, рішення менеджера 7791788436): речі одного місця по 8–10 з кадрами,
переліки полів, які для цього місця читають правила (`ядро.запис_з_фото.переліки`), і запит малій моделі із зором.
Моделі скрипт не кличе.

З `джерела/`: python3 ../аудит/проби/запис-речі-з-описів/прохід-каталогу/пачки.py <фід.xml> <тека> <від> <до> [<розмір>]
Речі каталогу беруться в порядку ід (`записи_речей`), з <від> до <до>, без речей «інше» й комплектів. Кадри
завантажуються в <тека>/кадри/. Пишуться <тека>/пачка_<N>.json і <тека>/запит_<N>.txt; відповідь моделі —
<тека>/читання_<N>.json. Кадри качаються паралельно, шляхи в пачках і запитах — повні."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.getcwd())
from ядро import відтінки  # noqa: E402
from ядро.запис_з_фото import переліки  # noqa: E402
from ядро.записи_речей import записи  # noqa: E402
from фід_каталог import база_прогону  # noqa: E402

ТУТ = Path(__file__).resolve().parent


def запит(пачка, вихід):
    реєстр = "; ".join(f"{р}: " + ", ".join(к) for р, к in відтінки.групи().items())
    return (ТУТ / "запит.txt").read_text(encoding="utf-8").replace("<пачка>", пачка).replace(
        "<вихід>", вихід).replace("<реєстр>", реєстр)


def _кадр(завдання):
    шлях, адреса = завдання
    return шлях.exists() or subprocess.run(["curl", "-fsSL", "--max-time", "25", "-o", str(шлях), адреса],
                                           capture_output=True).returncode == 0


def main(фід, тека, від, до, розмір=10):
    тека = Path(тека).resolve()  # шляхи в пачках і запитах — повні: субагент читає їх з будь-якої теки
    (тека / "кадри").mkdir(parents=True, exist_ok=True)
    рядки = {р["id"]: р for р in база_прогону(фід, ліміт_фото=0, кеш="кеш.json")["каталог"]}
    речі = []
    for ід in sorted(записи())[int(від):int(до)]:
        місце = записи()[ід].get("місце")
        if ід in рядки and isinstance(місце, str) and місце not in ("інше", "комплект"):
            кадри = [(тека / "кадри" / f"{ід.split('@')[0]}_{н}.jpg", адреса)
                     for н, адреса in enumerate((рядки[ід].get("фото") or [])[:3])]
            речі.append((ід, місце, кадри))
    # Кадри — паралельно: послідовно ~4 000 кадрів ішли годину й рвали фонове завдання сесії (#6365).
    with ThreadPoolExecutor(max_workers=16) as пул:
        є = dict(zip((ш for _, _, к in речі for ш, _ in к), пул.map(_кадр, (з for _, _, к in речі for з in к))))
    за_місцем = {}
    for ід, місце, кадри in речі:
        кадри = [str(ш) for ш, _ in кадри if є[ш]]
        if кадри:
            за_місцем.setdefault(місце, []).append({"id": ід, "photos": кадри,
                                                     "target": рядки[ід].get("назва_показу") or рядки[ід].get("назва"),
                                                     "shop_variant_colour": рядки[ід].get("колір_назва_сира")})
    н = 0
    for місце, пачки in за_місцем.items():
        for початок in range(0, len(пачки), int(розмір)):
            пачка = тека / f"пачка_{н}.json"
            пачка.write_text(json.dumps({"place": місце, "fields": переліки(місце),
                                         "items": пачки[початок:початок + int(розмір)]}, ensure_ascii=False, indent=0),
                             encoding="utf-8")
            (тека / f"запит_{н}.txt").write_text(запит(str(пачка), str(тека / f"читання_{н}.json")), encoding="utf-8")
            н += 1
    print(н, "пачок,", sum(len(р) for р in за_місцем.values()), "речей")


if __name__ == "__main__":
    main(*sys.argv[1:])
