"""Читання речень `stride_room` і `hold_security` → код у записах архіву. Код ставиться, де два читання згодні;
інакше «невідомо». Саме речення лишається в `слова.code.<поле>` — слово не губиться. Друге читання (з уточненим
запитом) заміняє перше для речень, де перше розійшлось.

З кореня: python3 аудит/проби/запис-речі-з-описів/крок-і-фіксація/записати.py джерела/каталог_записи_речей_v2.jsonl.gz
<читання_1.json> <читання_2.json>"""
import gzip
import json
import sys
from collections import Counter

ПОЛЯ = {"stride_room": ("free", "restricted"), "hold_security": ("secure", "may_slip")}


def main(архів, перше, друге):
    код = json.load(open(перше, encoding="utf-8"))
    for поле, в in json.load(open(друге, encoding="utf-8")).items():
        код[поле].update(в)
    рядки, лік = [], Counter()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, запис = json.loads(рядок)
            к = запис.get("код") or {}
            for поле, коди in ПОЛЯ.items():
                слова = запис.get("слова", {}).get("code", {})
                речення = к.get(поле) if isinstance(к.get(поле), str) and к.get(поле) not in ("невідомо", "none", *коди) \
                    else слова.get(поле) if isinstance(слова.get(поле), str) else None
                if речення is None:
                    continue
                а, б = (код[поле].get(речення) or [None, None])[:2]
                значення = а if а == б and а in (*коди, "none") else "невідомо"
                к[поле] = значення
                запис.setdefault("слова", {}).setdefault("code", {})[поле] = речення
                лік[f"{поле}: {значення}"] += 1
            рядки.append(json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps(dict(sorted(лік.items())), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
