"""Наявне зіставлення параметрів виробника. Вхід без кодів і без опису з фото."""
from pathlib import Path
import gzip
import json
import sys

import параметри_взуття
import параметри_одягу
from параметри import індекс
from дані_словника import ТУТ, значення
from добути import тексти


def крамниці(речі):
    картки = індекс(Path("каталог_записи_v1.jsonl.gz"), {})
    for і, (м, _) in sorted(речі.items()):
        if not м or і not in картки:
            continue
        for модуль in (параметри_одягу, параметри_взуття):
            вхід = {"місце": м, "код": {}}
            for поле, (в, адреси) in модуль.значення_картки(картки[і], вхід).items():
                for шлях, код in значення(м, {поле: в}):
                    yield [і, шлях, код, адреси]
                if в == "none":
                    yield [і, поле, в, адреси]


if __name__ == "__main__":
    речі, _ = тексти(sys.argv[1])
    with gzip.GzipFile(ТУТ / "заяви.jsonl.gz", "wb", mtime=0) as ф:
        for рядок in крамниці(речі):
            ф.write((json.dumps(рядок, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
