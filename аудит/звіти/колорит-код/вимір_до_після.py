"""Мірило (б) наряду Річ-ознаки-обличчя-колорит-кодом: дві жінки різної глибини на записаному профілі, без моделі.

Запуск: python3 -I аудит/звіти/колорит-код/вимір_до_після.py [--репозиторій /шлях/до/копії]
ДО (main): вхід несе hex плиток — код тримає його як оцінку моделі без довіри, осі утримано, контраст не рахується;
ПІСЛЯ (гілка): той самий вхід несе ще й `колорит` (коди моделі зору) — осі, контраст і рекомендовані основи різні.
Той самий скрипт на обох ревізіях: на main поле `колорит` ніхто не читає."""
import argparse
import json
import os
import sys
from pathlib import Path

ап = argparse.ArgumentParser(description=__doc__)
ап.add_argument("--репозиторій", type=Path, default=Path(__file__).resolve().parents[3])
арг = ап.parse_args()
os.chdir(арг.репозиторій / "джерела")
sys.path.insert(0, ".")
import bridge  # noqa: E402

ЖІНКИ = {
    "А (світла, холодна)": (
        dict(skin_depth="very_light", skin_undertone="cool", hair_depth="very_light", hair_tone="ash", hair_grey="none",
             eye_family="blue", eye_depth="light", clarity="soft"),
        dict(шкіра="#e7bdb6", волосся="#d9d4cc", очі="#9093bd")),
    "Б (глибока, тепла)": (
        dict(skin_depth="mid_deep", skin_undertone="warm", hair_depth="very_deep", hair_tone="neutral", hair_grey="none",
             eye_family="brown", eye_depth="deep", clarity="clear"),
        dict(шкіра="#a27c5b", волосся="#221f1c", очі="#472911")),
}
with open("стенд_вх.json", encoding="utf-8") as файл:
    основа = json.load(файл)
for назва, (коди, з) in ЖІНКИ.items():
    вх = dict(основа, шкіра=[з["шкіра"]], волосся=[з["волосся"]], очі=з["очі"], колір_очей=коди["eye_family"],
              колорит=dict(поля=коди, невідомо={}, слово=[]), драп_сирий={}, вибір_кольору={"насиченість": "середні"})
    вх.pop("кільце", None)
    п = json.loads(bridge.виклик("палітри", json.dumps(вх, ensure_ascii=False)))
    о = п["основи"]
    print(назва)
    print("  осі людини:", p_ if (p_ := п.get("осі_коди")) else None)
    print("  контраст:", {к: п["контраст"].get(к) for к in ("рівень", "щілина", "доступно", "джерело")})
    print("  рекомендовані (перші 5):", [x["ключ"] for x in о["рекомендовані"][:5]])
    print("  вісь контрасту K:", sorted({x["осі"]["K"] for x in о["рекомендовані"] + о["інші"]}))
