"""Чи хибить глибина вирізу через означення без точки міри (#6473): те саме питання двома означеннями, двічі -> відповіді.json."""
import collections, json, sys
from concurrent.futures import ThreadPoolExecutor
from importlib import util
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КАДРИ = ТУТ.parent / "усі-кадри"
sys.path.insert(0, str(КАДРИ))
import усі_кадри as У  # noqa: E402

с = util.spec_from_file_location("лічба_кадри", КАДРИ / "лічба.py")
Л = util.module_from_spec(с)
с.loader.exec_module(Л)
ТОЧКА = ("Shape and depth of the neckline. Depth is where the lowest point of the opening lies on the body, as worn in the photos: "
         "the point of a V, the bottom of an arc, the first closed button or the place where lapels or fronts meet. A collar "
         "standing on the neck does not make an opening shallow, and a garment worn under it does not close it.")

if __name__ == "__main__":
    правда = json.loads((КАДРИ / "правда.json").read_text(encoding="utf-8"))
    речі = [р for р in json.loads((КАДРИ / "речі.json").read_text(encoding="utf-8")) if "neckline_depth" in правда[р["id"]]]
    було = У.З.кодбук_полів(["neckline", "length"])
    старе = У.З.ПОЛЯ["neckline"]["означення"]
    assert старе in було
    книги = {"як є": було, "з точкою": було.replace(старе, ТОЧКА)}

    def один(х):
        р, к, н = х
        вид = р["вид"] if isinstance(р["вид"], str) else (р["вид"].get("не_певний") or [р["місце"]])[0]
        for _ in range(3):
            try:
                return р["id"], к, н, У.модель(У.фото(р), У.ПИТАТИ.format(вид=вид, питання=книги[к]))[0]
            except (json.JSONDecodeError, RuntimeError) as е:
                print("ЗБІЙ", р["id"], repr(е)[:80])
        return р["id"], к, н, {}

    with ThreadPoolExecutor(12) as п:
        вихід = list(п.map(один, [(р, к, н) for р in речі for к in книги for н in (1, 2)]))
    (ТУТ / "відповіді.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    т, за = collections.defaultdict(collections.Counter), collections.defaultdict(dict)
    for ід, к, н, в in вихід:
        for поле, корінь in (("neckline_depth", "neckline"), ("neckline", "neckline"), ("length", "length")):
            if поле in правда[ід]:
                коди = Л.коди(поле, в.get(корінь))
                т[f"{поле}: {к}"][Л.суд(поле, [str(ч) for ч in правда[ід][поле]["чесні"]], коди)] += 1
                if поле == "neckline_depth":
                    за[ід][f"{к} {н}"] = "–".join(sorted(коди)) or "?"
    for к, в in sorted(т.items()):
        print(к, dict(в))
    for ід, в in за.items():
        print(ід, "|".join(правда[ід]["neckline_depth"]["чесні"]), в)
