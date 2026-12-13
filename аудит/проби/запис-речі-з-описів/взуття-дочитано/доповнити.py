"""Протектор (`tread`) і утеплення (`insulation`) взуття, дочитані малою моделлю з готових описів записів.

Перше читання — 1 440 пар (пачки 0–15, `відповіді/`). Більшість описів ні підошви, ні підкладки не каже: відповідь
дали 144 пари, і тому решту пар не читали. Ці 144 прочитано вдруге (`перевірка.json` → `відповіді-перевірка.json`).
`згода.json` — поля, де обидва читання назвали те саме. Скрипт моделі не кличе й ставить поле лише там, де запис його
не мав.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/взуття-дочитано/доповнити.py джерела/каталог_записи_речей_v2.jsonl.gz
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
НЕМА = (None, "невідомо", "unknown", "")


def main(архів):
    згода = json.loads((ТУТ / "згода.json").read_text(encoding="utf-8"))
    рядки, лік = [], Counter()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, запис = json.loads(рядок)
            код = запис.get("код")
            if ід in згода and isinstance(код, dict):
                поля = згода[ід]
                if "tread" in поля and код.get("tread") in НЕМА:
                    код["tread"] = поля["tread"]
                    лік["tread"] += 1
                утеплення = {ч: поля[f"insulation.{ч}"] for ч in ("degree", "filling") if f"insulation.{ч}" in поля}
                if утеплення and код.get("insulation") in НЕМА:
                    код["insulation"] = утеплення
                    лік["insulation"] += 1
            рядки.append(json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps(dict(лік), ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
