"""Напад «б»: чи суперечать відповіді різних кадрів тієї самої речі -> кадри.json. «Не видно» на одному з кадрів — не суперечність."""
import collections, itertools, json
from pathlib import Path

from суд import коди

ТУТ = Path(__file__).resolve().parent
речі = collections.defaultdict(dict)
for ш in (ТУТ / "відповіді").glob("б_*.json"):
    д = json.loads(ш.read_text(encoding="utf-8"))
    н, і = map(int, д["ключ"].split("-"))
    речі[н][і] = д["відповідь"]
т, які = collections.defaultdict(collections.Counter), []
for н, кадри in sorted(речі.items()):
    for п in next(iter(кадри.values())):
        for пп in ([п, "depth"] if п == "neckline" else [п]):
            зн = {і: коди(пп, в.get(п)) for і, в in sorted(кадри.items())}
            видні = {і: з for і, з in зн.items() if з}
            if len(видні) < 2:
                т[пп]["менше двох відповідей"] += 1
                continue
            різні = any(not а & б for а, б in itertools.combinations(видні.values(), 2))
            if пп == "heel_height_by_eye":  # числа: різними вважаємо проміжки, що розходяться більш як на 1.5 см
                м = [sorted(map(float, з)) for з in видні.values()]
                різні = any(max(а[0], б[0]) - min(а[-1], б[-1]) > 1.5 for а, б in itertools.combinations(м, 2))
            т[пп]["суперечать" if різні else "згодні"] += 1
            if різні:
                які.append([н, пп, {і: sorted(з) or "не видно" for і, з in зн.items()}])
print(json.dumps(т, ensure_ascii=False)); print(dict(sum(т.values(), collections.Counter())))
for р in які:
    print(р)
(ТУТ / "кадри.json").write_text(json.dumps({"поля": т, "суперечності": які}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
