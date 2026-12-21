"""Код рахує ознаки з «орієнтирів» і міряє їх проти правди ламача та проти прямої відповіді моделі -> лічба.json."""
import collections, itertools, json, sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
Л = ТУТ.parent / "повернення" / "ламання"
sys.path.insert(0, str(Л))
from правда import ПРАВДА  # noqa: E402
from суд import вирок, відповідь, коди  # noqa: E402

НИЗОМ = ["waist", "hip bones", "fullest part of the hips", "crotch", "a palm above the knee", "kneecap",
         "widest part of the calf", "ankle bone", "top of the foot"]
# край між місцем i (закрите) і наступним (відкрите)
ДОВЖИНА = [{"waist"}, {"high_hip"}, {"hip"}, {"mid_thigh"}, {"above_knee"}, {"knee", "below_knee"},
           {"mid_calf", "low_calf"}, {"ankle"}, {"foot", "floor"}]
ВИРІЗ = ["base of the neck", "collarbones", "upper chest", "between the breasts", "under the bust", "waist"]
ГЛИБИНА = [{"neck"}, {"collarbone"}, {"collarbone", "bust"}, {"bust"}, {"underbust"}, {"waist"}]
НА_ТІЛІ = ("on_person", "on_mannequin")


def довжина(к):
    if к.get("shown") not in НА_ТІЛІ or к.get("bottom_edge") != "visible":
        return set()
    ряд = [к["down"].get(м) for м in НИЗОМ]
    закриті = [i for i, х in enumerate(ряд) if х == "item"]
    далі = [i for i, х in enumerate(ряд) if х == "past"]
    if not закриті or (далі and min(далі) < max(закриті)):
        return set()
    верх, низ = max(закриті), min(далі) if далі else len(ряд)
    if низ - верх > 2:
        return set()
    return set().union(*ДОВЖИНА[верх:низ])


def глибина(к):
    if к.get("shown") not in НА_ТІЛІ or к.get("camera") not in ("front", "front_angled") or к.get("top_edge") != "visible":
        return set()
    ряд = [к["opening"].get(м) for м in ВИРІЗ]
    відкриті = [i for i, х in enumerate(ряд) if х == "open"]
    закриті = [i for i, х in enumerate(ряд) if х == "item"]
    if not закриті:
        return set()
    дно = min(закриті)
    if any(i > дно for i in відкриті):
        return set()
    return ГЛИБИНА[дно] if not відкриті or max(відкриті) == дно - 1 else set()


def порахувати(поле, к, прямо):
    """Ознака за орієнтирами; де міряти нема чого — пряма відповідь моделі, пропущена крізь ракурс."""
    if поле == "length":
        return довжина(к)
    if поле == "depth":
        return глибина(к)
    є = коди(поле, відповідь(прямо, поле)[0])
    if поле == "toe_contour" and к.get("toe_outline") != "visible":
        return set()
    if поле == "tread" and к.get("sole_bottom") != "visible" and "lug" not in є:
        return set()
    if поле == "rise" and (к.get("shown") not in НА_ТІЛІ or к.get("top_edge") != "visible"):
        return set()
    if поле == "front_closure" and (к.get("camera") in ("back", "side") or к.get("top_edge") == "covered by another garment"):
        return set()
    return є


ПОЛЯ = ("length", "depth", "rise", "front_closure", "toe_contour", "tread")
if __name__ == "__main__":
    т, рядки = collections.defaultdict(lambda: collections.defaultdict(collections.Counter)), []
    for ід, поля in ПРАВДА.items():
        прямо = json.loads((ТУТ.parent / "повернення" / "відповіді" / f"{ід}_цілий.json").read_text(encoding="utf-8"))["прямо"]
        к = json.loads((ТУТ / "відповіді" / f"{ід}.json").read_text(encoding="utf-8"))["кадр"]
        for поле in ПОЛЯ:
            if поле not in поля:
                continue
            було, є = коди(поле, відповідь(прямо, поле)[0]), порахувати(поле, к, прямо)
            а, б = вирок(поле, поля[поле], було), вирок(поле, поля[поле], є)
            т[поле]["прямо"][а] += 1
            т[поле]["орієнтири"][б] += 1
            if а != "правильно" or б != "правильно":
                рядки.append([ід, поле, "правда " + поля[поле], "прямо " + "–".join(sorted(було)) + " " + а,
                              "орієнтири " + "–".join(sorted(є)) + " " + б])
    речі = collections.defaultdict(dict)
    for ш in (ТУТ / "відповіді").glob("*.json"):
        if ш.name[0].isdigit():
            н, і = map(int, ш.stem.split("-"))
            речі[н][і] = (json.loads(ш.read_text(encoding="utf-8"))["кадр"],
                          json.loads((Л / "відповіді" / f"б_{н}-{і}.json").read_text(encoding="utf-8"))["відповідь"])
    кадри = collections.defaultdict(collections.Counter)
    for н, р in sorted(речі.items()):
        for поле in ПОЛЯ:
            if ("neckline" if поле == "depth" else поле) not in next(iter(р.values()))[1]:
                continue
            for рука in ("прямо", "орієнтири"):
                зн = {і: (коди(поле, відповідь(в, поле)[0]) if рука == "прямо" else порахувати(поле, к, в)) for і, (к, в) in
                      sorted(р.items())}
                видні = [з for з in зн.values() if з]
                вид = "мовчать" if not видні else "суперечать" if any(not а & б for а, б in itertools.combinations(видні, 2)) \
                    else "згодні"
                кадри[f"{поле}: {рука}"][вид] += 1
                if вид == "суперечать":
                    рядки.append([f"річ {н}", поле, рука, {і: "–".join(sorted(з)) or "?" for і, з in зн.items()}])
    о = {"цілі": т, "кадри": кадри, "рядки": рядки}
    (ТУТ / "лічба.json").write_text(json.dumps(о, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for п, р in т.items():
        print(п, {к: dict(в) for к, в in р.items()})
    for п, р in кадри.items():
        print(п, dict(р))
    for р in рядки:
        print(*р, sep=" ; ")
