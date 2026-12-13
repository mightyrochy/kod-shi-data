"""Глибина відкритої спини (`exposure.back_depth`, шкала «тіло») у записи каталогу з тексту запису `exposure.open_back`.

Текст читала мала модель (Haiku за підпискою): лише сам текст запису, без фото й опису. Запит — `запит.txt`, вхід —
`тексти.json` (номер → текст), відповіді — `відповіді/*.json` (номер → код, {"uncertain": [a, b]} чи "unknown").
Скрипт моделі не кличе: він вкладає записані відповіді в архів. Текст `open_back` лишається, як був.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/спина/доповнити.py джерела/каталог_записи_речей_v2.jsonl.gz
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОДИ = ("neck", "collarbone", "bust", "underbust", "waist", "high_hip")


def глибини():
    тексти = json.loads((ТУТ / "тексти.json").read_text(encoding="utf-8"))
    відповіді = {}
    for файл in sorted((ТУТ / "відповіді").glob("*.json")):
        відповіді.update(json.loads(файл.read_text(encoding="utf-8")))
    вихід = {}
    for номер, текст in enumerate(тексти):
        в = відповіді[str(номер)]
        if isinstance(в, str) and в in КОДИ:
            вихід[текст] = в
        elif isinstance(в, dict) and isinstance(в.get("uncertain"), list) and len(в["uncertain"]) == 2 \
                and all(к in КОДИ for к in в["uncertain"]):
            вихід[текст] = {"не_певний": sorted(в["uncertain"], key=КОДИ.index)}
    return вихід


def main(архів):
    за_текстом = глибини()
    рядки, лік = [], Counter()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, запис = json.loads(рядок)
            відкрито = ((запис.get("код") or {}).get("exposure") or {})
            текст = відкрито.get("open_back") if isinstance(відкрито, dict) else None
            if isinstance(текст, str) and текст in за_текстом and "back_depth" not in відкрито:
                відкрито["back_depth"] = за_текстом[текст]
                лік[json.dumps(за_текстом[текст], ensure_ascii=False)] += 1
            рядки.append(json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps({"записів_з_глибиною": sum(лік.values()), "за_кодом": dict(лік.most_common())},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
