"""Додатково тільки ще не оброблені речі з відкладених зіставлень із крамницями."""
import gzip
import json
import sys
from pathlib import Path

from аналіз import читати
from добути import контроль, крамниця
from застосувати import еталони, збіг

ТУТ = Path(__file__).resolve().parent


def доповнити(тека, архів):
    крамниці = контроль([і for і, р in читати(архів)])
    опрацьовано = {і for і, х, в in читати(ТУТ / "проба.jsonl.gz")}
    заяви = еталони()
    іди = {і for і, записи in читати(ТУТ.parent / "словник/кандидати.jsonl.gz")
           if крамниця(і) in крамниці and any(збіг(заяви.get(і, {}), п, к) != "немає" for п, к, а in записи)}
    потрібно = іди - опрацьовано
    print("Карток, з них додаткових", len(іди), len(потрібно))
    with gzip.GzipFile(ТУТ / "картки.jsonl.gz", "wb", mtime=0) as ф:
        for н in range(3):
            for і, х, в in читати(тека / f"{н}.jsonl.gz"):
                if і in потрібно:
                    ф.write((json.dumps([і, х, в], ensure_ascii=False, separators=(",", ":")) + "\n").encode())
                    потрібно.remove(і)
    assert not потрібно


if __name__ == "__main__":
    доповнити(Path(sys.argv[1]), sys.argv[2])
