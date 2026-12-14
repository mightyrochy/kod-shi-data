"""Прибирає з описів архіву речення лише про зйомку, які назвала мала модель серед кандидатів (`прибрані.json.gz`:
[ід, номер речення від 0, речення]; речення прибирається, лише коли текст на тому місці збігається). Речення не переписуються: опис втрачає цілі речення, решта лишається слово в слово. Первісні описи
змінених записів — у `первісні_описи.jsonl.gz` ([ід, опис]); повернути: записати їх назад у поле «опис».

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/опис-без-зйомки/почистити.py <архів>"""
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
from речення import без, речення  # noqa: E402


def main(архів):
    прибрати = defaultdict(set)
    with gzip.open(ТУТ / "прибрані.json.gz", "rt", encoding="utf-8") as ф:
        for і, номер, текст in json.load(ф):
            прибрати[і].add((номер, текст))
    рядки, первісні = [], []
    було = стало = 0
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            і, запис = json.loads(рядок)
            опис = запис.get("опис")
            if isinstance(опис, str) and і in прибрати:
                реч = речення(опис)
                номери = {н for н, т in прибрати[і] if н < len(реч) and реч[н] == т}
                новий = без(опис, номери)
                if новий != опис:
                    первісні.append(json.dumps([і, опис], ensure_ascii=False))
                    було += len(опис)
                    стало += len(новий)
                    запис["опис"] = новий
            рядки.append(json.dumps([і, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    with open(ТУТ / "первісні_описи.jsonl.gz", "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(первісні) + "\n").encode("utf-8"))
    print(json.dumps({"записів": len(первісні), "знаків_було": було, "знаків_стало": стало}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
