"""Хто правий у розбіжностях: вирок оком (`оком.json`) проти відповіді з фото, з опису й чинного запису.

    python3 хто_правий.py
"""
import collections, json
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
читай = lambda н: json.loads((ТУТ / н).read_text(encoding="utf-8"))  # noqa: E731
око, л, т, рядки = читай("оком.json"), collections.Counter(), collections.defaultdict(collections.Counter), []
for р in читай("розбіжності.json"):
    if None in (р["фото"], р["чинний"]):
        continue
    п = око[р["id"]][р["питання"]]
    чий = "спірно" if п == "спірно" else "фото" if п == р["фото"] else "чинний"
    л[чий] += 1
    т[р["питання"]][чий] += 1
    рядки.append((чий, р["id"], р["питання"], "фото:" + р["фото"], "фото2:" + str(р["фото2"]), "опис:" + str(р["опис"]), "чинний:" + р["чинний"], р["де"]))
for р in sorted(рядки, key=str):
    print(*р, sep=" | ")
print(dict(л))
print({к: dict(в) for к, в in т.items()})
(ТУТ / "хто_правий.json").write_text(json.dumps({"разом": л, "за питанням": т}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
