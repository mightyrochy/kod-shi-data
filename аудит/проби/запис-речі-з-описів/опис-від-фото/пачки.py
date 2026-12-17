"""Пачки першого кроку запису (#6058; паспорт `Річ-запис-речі`, п.1, 6, 10): модель із зором дістає кадри речі, назву
крамниці й колір проданого варіанта, про кожен кадр каже, чи на ньому продана річ, і з кадрів проданої речі пише її
повний опис, ошатність і тепло. Полів таблиці в запиті нема, тексту крамниці — теж. Моделі скрипт не кличе.

З `джерела/`: python3 ../аудит/проби/запис-речі-з-описів/опис-від-фото/пачки.py <фід.xml> <тека> <від> <до> [<розмір>]
Пачка — 5 речей: у пачці з 10 опис стискався до ~250 знаків. Речі каталогу беруться в порядку ід (`записи_речей`), з <від> до <до>, без речей «інше» й комплектів. Кадри (до трьох)
качаються паралельно в <тека>/кадри/. Пишуться <тека>/пачка_<N>.json і <тека>/запит_<N>.txt з повними шляхами;
відповідь моделі — <тека>/опис_<N>.json."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.getcwd())
from ядро.записи_речей import записи  # noqa: E402
from фід_каталог import база_прогону  # noqa: E402

ТУТ = Path(__file__).resolve().parent
_МІТКИ = json.loads((Path(os.getcwd()) / "ядро" / "дані" / "мітки_речі.json").read_text(encoding="utf-8"))["поля"]


def _шкала(поле):
    """Коди шкали з межею — ті самі означення, що в таблиці коду."""
    сп = _МІТКИ[поле]["значення"]
    return "; ".join(f"{к} ({сп['межі'][к]})" for к in сп["коди"])


def запит(пачка, вихід):
    return ((ТУТ / "запит.txt").read_text(encoding="utf-8").replace("<пачка>", пачка).replace("<вихід>", вихід)
            .replace("<ошатність>", _шкала("dressiness")).replace("<тепло>", _шкала("warmth")))


def _кадр(завдання):
    шлях, адреса = завдання
    return шлях.exists() or subprocess.run(["curl", "-fsSL", "--max-time", "25", "-o", str(шлях), адреса],
                                           capture_output=True).returncode == 0


def main(фід, тека, від, до, розмір=5):
    тека = Path(тека).resolve()
    (тека / "кадри").mkdir(parents=True, exist_ok=True)
    рядки = {р["id"]: р for р in база_прогону(фід, ліміт_фото=0, кеш="кеш.json")["каталог"]}
    речі = []
    for ід in sorted(записи())[int(від):int(до)]:
        місце = записи()[ід].get("місце")
        if ід in рядки and isinstance(місце, str) and місце not in ("інше", "комплект"):
            кадри = [(тека / "кадри" / f"{ід.split('@')[0]}_{н}.jpg", адреса)
                     for н, адреса in enumerate((рядки[ід].get("фото") or [])[:3])]
            речі.append((ід, місце, кадри))
    with ThreadPoolExecutor(max_workers=16) as пул:
        є = dict(zip((ш for _, _, к in речі for ш, _ in к), пул.map(_кадр, (з for _, _, к in речі for з in к))))
    готові = [{"id": ід, "photos": [str(ш) for ш, _ in кадри if є[ш]],
               "target": рядки[ід].get("назва_показу") or рядки[ід].get("назва"),
               "shop_variant_colour": рядки[ід].get("колір_назва_сира")} for ід, _, кадри in речі]
    готові = [р for р in готові if р["photos"]]
    н = 0
    for початок in range(0, len(готові), int(розмір)):
        пачка = тека / f"пачка_{н}.json"
        пачка.write_text(json.dumps({"items": готові[початок:початок + int(розмір)]}, ensure_ascii=False, indent=0),
                         encoding="utf-8")
        (тека / f"запит_{н}.txt").write_text(запит(str(пачка), str(тека / f"опис_{н}.json")), encoding="utf-8")
        н += 1
    print(н, "пачок,", len(готові), "речей")


if __name__ == "__main__":
    main(*sys.argv[1:])
