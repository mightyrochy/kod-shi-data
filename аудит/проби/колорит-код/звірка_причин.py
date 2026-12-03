"""Звірка причин невідомих полів (ж9, ж13, ж14) і точних щаблів за МАНІФЕСТОМ набору (розділ контролю за картками).
Причина моделі — код до двокрапки («makeup: …»). Запуск: python3 -I аудит/проби/колорит-код/звірка_причин.py"""
import json
from pathlib import Path

Т = Path(__file__).parent
ПОЛЯ = ["skin_depth", "skin_undertone", "hair_depth", "hair_tone", "hair_grey", "eye_family", "eye_depth", "clarity"]
# очікувані причини за маніфестом: строго — перший код; допустимі — усі коди (ж14: кілька причин водночас;
# ж14 hair_tone маніфест не називає — чорно-біле й хустка, допустимі filter чи hidden)
ОЧІКУВАНО = {
    "ж9": {"hair_tone": ["grey"]},
    "ж13": {"skin_depth": ["makeup"], "skin_undertone": ["makeup"], "hair_depth": ["dyed"], "hair_tone": ["dyed"],
            "hair_grey": ["dyed"], "eye_family": ["makeup"], "eye_depth": ["makeup"], "clarity": ["makeup"]},
    "ж14": {"skin_depth": ["light", "filter"], "skin_undertone": ["filter"], "hair_depth": ["hidden"],
            "hair_tone": ["filter", "hidden"], "hair_grey": ["hidden"], "eye_family": ["hidden"],
            "eye_depth": ["hidden"], "clarity": ["filter"]},
}
ЩАБЛІ = ["very_light", "light", "mid_light", "mid_deep", "deep", "very_deep"]


def розібрати(т):
    try:
        return json.loads(т[т.index("{"): т.rindex("}") + 1])
    except Exception:
        return {}


записи = json.loads((Т / "записи.json").read_text())["записи"]
задум = json.loads((Т / "задум.json").read_text())
print("| жінка | поле | очікувано | прохід 1 | прохід 2 | значення null в обох | збіг причин |\n|---|---|---|---|---|---|---|")
всього = [0, 0, 0]
for ж, оч in ОЧІКУВАНО.items():
    в = [розібрати(х.get("відповідь") or "") for х in записи[ж]]
    for п, коди in оч.items():
        пр = [(о.get("unknown") or {}).get(п, "—").split(":")[0].strip() for о in в]
        нул = all(о.get(п) is None for о in в)
        суворо = all(x == коди[0] for x in пр)
        допуст = all(x in коди for x in пр)
        всього[0] += суворо and нул; всього[1] += допуст and нул; всього[2] += 1
        print(f"| {ж} | {п} | {'/'.join(коди)} | {пр[0]} | {пр[1]} | {'так' if нул else 'ні'} | {'так' if суворо and нул else ('допустимо' if допуст and нул else 'ні')} |")
print(f"\nПричини: строго за першим кодом {всього[0]}/{всього[2]}, з допустимими {всього[1]}/{всього[2]}.")
print("\n| поле | відповідей із точним щаблем | усього відповідей |\n|---|---|---|")
for п in ["skin_depth", "hair_depth"]:
    т = пар = 0
    for ж, зд in задум.items():
        if ж.startswith("_") or зд.get(п) is None:
            continue
        for о in (розібрати(х.get("відповідь") or "") for х in записи[ж]):
            т += о.get(п) == зд[п]; пар += 1
    print(f"| {п} | {т}/{пар} | (±1 — таблиця вище) |")
