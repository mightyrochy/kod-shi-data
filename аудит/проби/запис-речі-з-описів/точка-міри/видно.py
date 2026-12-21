"""Глибина вирізу через те, що видно, а не через щабель на тілі (#6473): модель називає прикмети, щабель ставить код.

15 речей каталогу (`../усі-кадри/`) і 13 любительських фото (`../справжні-фото/`), кожна двічі -> видно.json.
Правило переводу написано до запуску й за відповідями не правлено.
"""
import base64, collections, json, sys
from concurrent.futures import ThreadPoolExecutor
from importlib import util
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "справжні-фото"))
import справжні as С  # noqa: E402

У = С.У
ЗАПИТ = """The photos show one item: {вид}. Look only at the opening of this item at the neck and front, as it is worn or laid out in the photos. Ignore what is worn under it: say what its own edges leave uncovered. Return only raw JSON:
{{"lowest_point": in a few words, where the lowest point of the opening is and what is there (a V point, an arc, the first closed button, lapels meeting, a zip pull),
 "throat_hollow": "covered" | "uncovered" | "hidden"  (the hollow between the collarbones),
 "upper_chest": "covered" | "uncovered" | "hidden"  (the hand's breadth below the collarbones),
 "between_breasts": "covered" | "uncovered" | "hidden"  (the level of the fullest line of the bust, centre front),
 "below_bust": "covered" | "uncovered" | "hidden"  (centre front below the bust)}}
"hidden" is for a place that the photos do not show; on an item that nobody wears, judge by where the place would be."""


def щабель(в):
    відкрито = [м for м in ("throat_hollow", "upper_chest", "between_breasts", "below_bust") if в.get(м) == "uncovered"]
    if not відкрито:
        return {"neck"} if в.get("throat_hollow") == "covered" else set()
    return {{"throat_hollow": "collarbone", "upper_chest": "bust", "between_breasts": "underbust", "below_bust": "waist"}[відкрито[-1]]}


if __name__ == "__main__":
    Л = С.модуль("усі-кадри/лічба.py", "лічба_кадри")
    речі = []
    п1 = json.loads((ТУТ.parent / "усі-кадри/правда.json").read_text(encoding="utf-8"))
    for р in json.loads((ТУТ.parent / "усі-кадри/речі.json").read_text(encoding="utf-8")):
        if "neckline_depth" in п1[р["id"]]:
            вид = р["вид"] if isinstance(р["вид"], str) else (р["вид"].get("не_певний") or [р["місце"]])[0]
            речі.append(("каталог", р["id"], вид, У.фото(р), п1[р["id"]]["neckline_depth"]["чесні"]))
    п2 = json.loads((ТУТ.parent / "справжні-фото/правда.json").read_text(encoding="utf-8"))
    for н, (_, вид) in json.loads((ТУТ.parent / "справжні-фото/речі.json").read_text(encoding="utf-8")).items():
        if "neckline_depth" in п2[н]:
            к = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                              "data": base64.b64encode((С.ФОТО / f"{н}.jpg").read_bytes()).decode()}}]
            речі.append(("любительські", н, вид, к, п2[н]["neckline_depth"]["чесні"]))
    with ThreadPoolExecutor(12) as п:
        вихід = list(п.map(lambda х: (*х[:2], х[4], С.тричі(х[3], ЗАПИТ.format(вид=х[2]))[0]), [р for р in речі for _ in (1, 2)]))
    (ТУТ / "видно.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    т = collections.defaultdict(collections.Counter)
    for набір, ід, чесні, в in вихід:
        к = щабель(в)
        вирок = Л.суд("neckline_depth", чесні, к)
        т[набір][вирок] += 1
        print(ід, "|".join(чесні), "–".join(к) or "?", вирок, "|", str(в.get("lowest_point"))[:100])
    for к, в in т.items():
        print(к, sum(в.values()), dict(в))
