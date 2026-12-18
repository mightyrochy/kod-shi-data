"""Живе питання з наряду #6473: «знайди всі сукні з паєтками» — кодом, із запису двох свідків.

    python3 оздоба.py <файл чинних записів каталогу .jsonl.gz>

Для кожної сукні малої вибірки (`паєтки/речі.json`) поруч: вирок сліпого судді з фото, що каже чинний файл, що каже
кожен свідок і що записано за згодою двох. Паєтки в `details` записано, коли їх назвали обидва свідки; назвав один —
річ іде в перелік «перевірити», а не в певні.
"""
import gzip, json, sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent / "паєтки"


def паєтки(код):
    д = код.get("details")
    return isinstance(д, list) and any("sequins" in json.dumps(е.get("what")) for е in д if isinstance(е, dict))


if __name__ == "__main__":
    речі = [р for р in json.loads((ТУТ / "речі.json").read_text(encoding="utf-8")) if р["кадри"]]
    суд = json.loads((ТУТ / "вирок_сліпого_судді.json").read_text(encoding="utf-8"))
    чинні = {}
    with gzip.open(sys.argv[1], "rt", encoding="utf-8") as ф:
        потрібні = {р["id"] for р in речі}
        for рядок in ф:
            ід, запис = json.loads(рядок)
            if ід in потрібні:
                чинні[ід] = запис["код"]
    print("| річ | суддя | чинний файл | Haiku | Sonnet | запис двох свідків |\n|---|---|---|---|---|---|")
    for р in речі:
        ід = р["id"].split("@")[0]
        h, s = (паєтки(json.loads((ТУТ / т / f"{ід}_код.json").read_text(encoding="utf-8"))["код"])
                for т in ("haiku", "sonnet"))
        так = lambda б: "паєтки" if б else "—"  # noqa: E731
        запис = "паєтки" if h and s else "перевірити" if h or s else "—"
        print(f"| `{ід}` | {суд[ід]['sequins']} | {так(паєтки(чинні[р['id']]))} | {так(h)} | {так(s)} | {запис} |")
