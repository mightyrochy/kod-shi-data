"""Run saved independent vision and extraction answers through the wardrobe bridge."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "джерела"))

from міст_річ import річ_з_фото as bridge
from ядро import знання as knowledge, річ as items
from ядро.item_record import BODY_REFERENCES


def replay(row):
    vision = json.loads(bridge({"опис_фото": "відповідь", "фото": [{"ід": "f1"}],
                                "відповідь_моделі": json.dumps(row["vision"])}))
    photo, = vision["речі_з_фото"]
    evidence = photo["body_evidence"]
    request = {"опис_фото": "факти", "місце_речі": photo["слот"], "photo_kind": photo["вид"],
               "опис_речі": photo["опис"], "відповідь_моделі": json.dumps(row["facts"])}
    previous = json.loads(bridge(request))["мітки_речі"]
    current = json.loads(bridge(dict(request, body_evidence=evidence)))["мітки_речі"]
    photo["мітки_речі"] = current
    item = items.з_фото(photo)
    caption = knowledge.опис_закріпленої(item)
    assert caption["description"] == row["vision"]["items"][0]["description"].strip()
    assert current["raw"]["body_evidence"] == evidence
    def visible(garment):
        return {k: garment.код[k].значення for k in BODY_REFERENCES if k in garment.код}

    before = items.з_фото(dict(photo, мітки_речі=previous))
    print(row["name"], evidence, visible(before), "->", visible(item), caption.get("unverified_in_photos", []))


if __name__ == "__main__":
    for line in (HERE / "replies.jsonl").read_text().splitlines():
        replay(json.loads(line))
