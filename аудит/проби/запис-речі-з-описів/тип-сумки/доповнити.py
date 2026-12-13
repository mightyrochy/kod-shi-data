"""Тип сумки (`bag_type`) у записи сумок каталогу.

Слово власника 13.12: форми сумок (baguette, bucket, saddle, hobo) — «важлива властивість сумок»; прочитати описи
сумок удруге — «Хай читає». Кожну сумку (назва картки крамниці й опис запису, `пачки/`) прочитала мала модель за
підпискою (Haiku) двічі, окремими викликами: `відповіді/` і `відповіді-перевірка/`, запит — `запит.txt`. Тип береться
лише там, де обидва читання згодні. Скрипт моделі не кличе.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/тип-сумки/доповнити.py джерела/каталог_записи_речей_v2.jsonl.gz
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent


def типи():
    ід = json.loads((ТУТ / "ід.json").read_text(encoding="utf-8"))
    а, б = {}, {}
    for тека, куди in (("відповіді", а), ("відповіді-перевірка", б)):
        for файл in sorted((ТУТ / тека).glob("*.json")):
            куди.update(json.loads(файл.read_text(encoding="utf-8")))
    вихід = {}
    for н, ід_ in enumerate(ід):
        x, y = а.get(str(н)), б.get(str(н))
        if json.dumps(x, sort_keys=True) != json.dumps(y, sort_keys=True) or x in (None, "unknown"):
            continue
        if isinstance(x, dict) and isinstance(x.get("uncertain"), list) and len(x["uncertain"]) == 2:
            вихід[ід_] = {"не_певний": x["uncertain"]}
        elif isinstance(x, str):
            вихід[ід_] = x
    return вихід


def main(архів):
    за_ід = типи()
    рядки, лік = [], Counter()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, запис = json.loads(рядок)
            if ід in за_ід and isinstance(запис.get("код"), dict) and "bag_type" not in запис["код"]:
                запис["код"]["bag_type"] = за_ід[ід]
                лік[json.dumps(за_ід[ід], ensure_ascii=False)] += 1
            рядки.append(json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps({"сумок_з_типом": sum(лік.values()), "за_типом": dict(лік.most_common())}, ensure_ascii=False,
                     indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
