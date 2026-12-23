"""Таблиця відповідей проби: кадр × запит «до» й «після», проходи через « ‖ »."""
import json
import re
import sys
from pathlib import Path

ПОЛЯ = ("skin_depth", "skin_undertone", "hair_depth", "hair_tone", "hair_grey", "eye_family", "eye_depth", "clarity")


def коротко(текст):
    м = re.search(r"\{.*\}", текст, re.S)
    if not м:
        return "не JSON: " + текст[:60]
    д = json.loads(м[0])
    return " · ".join(str(д.get(п) or "—") for п in ПОЛЯ) if д.get("photo") == "usable" else f"**{д.get('photo')}**"


рядки = [json.loads(р) for р in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
print("версія:", sorted({в for р in рядки for в in р["версія"]}))
print("| кадр | до | після |\n|---|---|---|")
for кадр in dict.fromkeys(р["кадр"] for р in рядки):
    print(f"| {кадр} |", " | ".join(" ‖ ".join(dict.fromkeys(коротко(р["текст"]) for р in рядки
                                               if р["кадр"] == кадр and р["умова"] == у)) for у in ("до", "після")), "|")
