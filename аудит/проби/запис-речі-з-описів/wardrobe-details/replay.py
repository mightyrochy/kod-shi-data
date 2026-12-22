"""Replay the same visible motif as an owner statement, without inferring identity from photos."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve().parents[4] / "джерела"
sys.path.insert(0, str(SOURCE))

from ядро import знання as knowledge, ситуація as situation, запис as records
from ядро.item_record import encode
from ядро.поняття import НазванаРіч as Named, Ситуація as Scenario


def joined(photo, named):
    state = situation.речі_з_фото(Scenario(1, {}), [photo], None)
    original, = knowledge.закріплені_речі(state)
    said = dict(state.сказала)
    said["названі_речі"] = (named,)
    combined = situation.скласти(2, said, None)
    item, = knowledge.закріплені_речі(combined)
    return original, item


def run():
    counts = Counter()
    with gzip.open(SOURCE / "каталог_записи_речей_v2.jsonl.gz") as source:
        for key, row in map(json.loads, source):
            counts["scanned"] += 1
            kind, pattern = (row["код"].get(k) for k in ("kind", "print"))
            slot = row["місце"]
            if not (isinstance(kind, str) and isinstance(slot, str)
                    and set(records.місця_виду(kind)) == {slot} and isinstance(pattern, list)):
                continue
            # Send the photo reader just the relevant observations, never the shop assertions.
            if "print" in (row.get("крамниця") or ()):
                continue
            code = {"kind": kind, "print": pattern}
            saved = encode({"місце": slot, "код": code, "повний_запис": True, "опис": row["опис"]})
            photo = {"ід": key, "фото": key, "слот": slot, "закріплена": True, "мітки_речі": saved}
            motif = next((p["motif"] for p in pattern if isinstance(p, dict)
                          and p.get("motif") in records.ПОЛЯ["print"]["значення"]["частини"]["motif"]["коди"]), None)
            if not motif:
                continue
            words = Named(f"my {kind} with {motif}", запис={"kind": (kind,), "print": (motif,)}, її_річ=True)
            before, after = joined(photo, words)
            original = before.код.get("print")
            if not original or not isinstance(original.значення, tuple):
                continue
            assert before.ід == after.ід
            details = original.значення
            if not any(isinstance(p, dict) and p.get("motif") == motif for p in details):
                continue
            if len(details) == 1 and not any(v != records.НЕВІДОМО for k, v in details[0].items() if k != "motif"):
                continue
            counts["richer"] += 1
            assert knowledge.опис_закріпленої(after)["record"] == words.запис
            counts["kept"] += after.код["print"].значення == details
            counts["source_kept"] += after.код["print"].джерело == original.джерело
            counts["description_kept"] += knowledge.опис_закріпленої(after).get("description") == row["опис"]
            if key == "ж-14921@wearme.ua":
                print(key, after.код.get("print"))
    print(counts)


if __name__ == "__main__":
    run()
