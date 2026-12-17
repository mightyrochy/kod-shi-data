"""Читання речень `stride_room` і `hold_security` → код у записах архіву. Код ставиться, де два читання згодні;
інакше «невідомо». Саме речення лишається в `слова.code.<поле>` — слово не губиться. Друге читання (з уточненим
запитом) заміняє перше для речень, де перше розійшлось.

З кореня: python3 аудит/проби/запис-речі-з-описів/крок-і-фіксація/записати.py джерела/каталог_записи_речей_v2.jsonl.gz
<читання_1.json> <читання_2.json> [<читання_3.json>]

Частини комплекту (`код.parts`) перекодовуються так само; речення частини лишається в `слова.parts.<номер>.code.<поле>`.
Речення частин, яких не було в перших двох читаннях, прочитано окремо двічі тим самим запитом (`читання_3.json`)."""
import gzip
import json
import sys
from collections import Counter

ПОЛЯ = {"stride_room": ("free", "restricted"), "hold_security": ("secure", "may_slip")}


def _читати(шлях):
    with (gzip.open(шлях, "rt", encoding="utf-8") if шлях.endswith(".gz") else open(шлях, encoding="utf-8")) as ф:
        return json.load(ф)


def _перекодувати(к, шлях, запис, код, лік, де):
    """Поля одного об'єкта коду (річ чи частина): речення → код, речення — у `запис.слова` за `шлях`."""
    слова = запис.get("слова", {})
    for ключ in шлях:
        слова = слова.get(ключ, {}) if isinstance(слова, dict) else {}
    for поле, коди in ПОЛЯ.items():
        речення = к.get(поле) if isinstance(к.get(поле), str) and к.get(поле) not in ("невідомо", "none", *коди) \
            else слова.get(поле) if isinstance(слова.get(поле), str) else None
        if речення is None:
            continue
        а, б = (код[поле].get(речення) or [None, None])[:2]
        значення = а if а == б and а in (*коди, "none") else "невідомо"
        к[поле] = значення
        місце = запис.setdefault("слова", {})
        for ключ in шлях:
            місце = місце.setdefault(ключ, {})
        місце[поле] = речення
        лік[f"{де}{поле}: {значення}"] += 1


def main(архів, перше, друге, третє=None):
    код = _читати(перше)
    for файл in (друге, третє):
        for поле, в in (_читати(файл) if файл else {}).items():
            код[поле].update(в)
    рядки, лік = [], Counter()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, запис = json.loads(рядок)
            к = запис.get("код") or {}
            _перекодувати(к, ("code",), запис, код, лік, "")
            for н, ч in enumerate(к.get("parts") if isinstance(к.get("parts"), list) else []):
                if isinstance(ч, dict):
                    _перекодувати(ч, ("parts", str(н), "code"), запис, код, лік, "parts.")
            рядки.append(json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps(dict(sorted(лік.items())), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
