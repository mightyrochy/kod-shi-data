"""Контраст мотиву принту з тлом (`print[].contrast`), дочитаний з повного опису запису.

Карта правил без входу (`правила-без-входу/`): K-PAL-10 і `palette.print_dominant_hers` мовчали за «внутрішнім
контрастом принту» на 1 293 речах. У 1 206 записах із принтом жоден мотив не мав контрасту (`ід.json`). Мала модель за
підпискою (Haiku) прочитала опис кожного з них: запит — `запит.txt`, відповіді — `відповіді.json`. Опис, що називає
кольори мотиву й тла, дає контраст. Де перше читання дало контраст хоч одному мотиву, опис прочитано вдруге, окремо:
`відповіді-перевірка.json`.

Контраст мотиву ставиться лише там, де обидва читання назвали той самий код, а запис контрасту не мав. Скрипт моделі не
кличе.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/контраст-принту/доповнити.py джерела/каталог_записи_речей_v2.jsonl.gz
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
НЕМА = (None, "невідомо", "unknown", "")
КОДИ = ("tonal", "moderate", "high")


def main(архів):
    ід = json.loads((ТУТ / "ід.json").read_text(encoding="utf-8"))
    а = json.loads((ТУТ / "відповіді.json").read_text(encoding="utf-8"))
    б = json.loads((ТУТ / "відповіді-перевірка.json").read_text(encoding="utf-8"))
    згода = {}
    for н, перше in а.items():
        друге = б.get(н)
        if isinstance(перше, list) and isinstance(друге, list) and len(перше) == len(друге):
            згода[ід[int(н)]] = [x if x == y and x in КОДИ else None for x, y in zip(перше, друге)]
    рядки, лік = [], Counter()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            і, запис = json.loads(рядок)
            принт = (запис.get("код") or {}).get("print")
            if і in згода and isinstance(принт, list) and len(принт) == len(згода[і]):
                змінено = False
                for мотив, контраст in zip(принт, згода[і]):
                    if isinstance(мотив, dict) and контраст and мотив.get("contrast") in НЕМА:
                        мотив["contrast"] = контраст
                        лік[контраст] += 1
                        змінено = True
                лік["речей"] += змінено
            рядки.append(json.dumps([і, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps(dict(лік), ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
