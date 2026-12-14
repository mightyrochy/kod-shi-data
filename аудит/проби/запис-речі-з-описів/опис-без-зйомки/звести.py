"""Зводить відповіді малої моделі (`о_<N>.json` — номери кандидатів, які прибрати) у `прибрані.json.gz`: [ід, номер
речення, речення].

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/опис-без-зйомки/звести.py <тека пачок>"""
import gzip
import json
import sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent


def main(тека):
    тека = Path(тека)
    канд = json.loads((тека / "кандидати.json").read_text(encoding="utf-8"))
    пачок = (len(канд) + 599) // 600
    номери = set()
    for п in range(пачок):
        відповідь = json.loads((тека / f"о_{п}.json").read_text(encoding="utf-8"))
        номери |= {int(н) for н in відповідь if п * 600 <= int(н) < (п + 1) * 600}
    прибрані = [канд[н] for н in sorted(номери)]
    with open(ТУТ / "прибрані.json.gz", "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(json.dumps(прибрані, ensure_ascii=False).encode("utf-8"))
    print(len(прибрані), "з", len(канд))


if __name__ == "__main__":
    main(sys.argv[1])
