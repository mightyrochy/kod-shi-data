"""Відповідь таблиці на мовчання опису — у чинному файлі записів (#6626).

Один код і для нового запису (`запис.з_опису`), і для файла: `запис.застосувати_мовчання`. Цей скрипт лише читає файл, кличе
його на кожному записі й пише файл назад тим самим форматом. Моделі не кличе, фото не читає. Повторний запуск нічого не
міняє (правило — нерухома точка).

З кореня репозиторію:
    python3 -I аудит/проби/запис-речі-з-описів/мовчання-таблиці/переписати.py [файл.jsonl.gz]
"""
import collections
import gzip
import json
import sys
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(КОРІНЬ / "джерела"))

from ядро import запис  # noqa: E402

ФАЙЛ = КОРІНЬ / "джерела" / "каталог_записи_речей_v2.jsonl.gz"


def переписати(шлях):
    рядки, за_полем = [], collections.Counter()
    with gzip.open(шлях, "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, річ = json.loads(рядок)
            if isinstance(річ, dict) and isinstance(річ.get("код"), dict):
                запис.застосувати_мовчання(річ)
                за_полем.update(п if isinstance(п, str) else п[1] for п in річ.get("з_мовчання", ()))
            рядки.append(json.dumps([ід, річ], ensure_ascii=False, separators=(",", ":")))
    with open(шлях, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as файл:
        файл.write(("\n".join(рядки) + "\n").encode("utf-8"))
    return за_полем


if __name__ == "__main__":
    за_полем = переписати(Path(sys.argv[1]) if len(sys.argv) > 1 else ФАЙЛ)
    print(json.dumps({"клітинок з таблиці": sum(за_полем.values()), "за полями": dict(за_полем.most_common())},
                     ensure_ascii=False, indent=1))
