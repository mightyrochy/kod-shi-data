"""Обернений порядок (#6473): спершу опис `сам` (`../опис-після/`), потім відповіді з тих самих фото, маючи опис перед очима.

Міра — правда судді з `../усі-кадри/` і суперечності опису з відповідями тим самим запитом, що в `../опис-після/згода.py`.
Для порівняння тим самим запитом ще раз пораховано пару «опис сам — відповіді, що опису не бачили».
"""
import collections, json, sys
from concurrent.futures import ThreadPoolExecutor
from importlib import util
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КАДРИ = ТУТ.parent / "усі-кадри"
sys.path[:0] = [str(КАДРИ), str(ТУТ.parent / "опис-після")]
import згода  # noqa: E402

У = згода.У
с = util.spec_from_file_location("лічба_кадри", КАДРИ / "лічба.py")
Л = util.module_from_spec(с)
с.loader.exec_module(Л)
ОПИС = ("\n\nA description of the item, written from the same photos, for reference. The photos decide: where they show otherwise, "
        "answer by the photos, and where they do not show the place, the answer is \"hidden\" whatever the description says.\n{опис}")


def тричі(зображення, текст):
    for _ in range(3):
        try:
            return У.модель(зображення, текст)[0]
        except (json.JSONDecodeError, RuntimeError) as е:
            print("ЗБІЙ", repr(е)[:90], flush=True)
    return {}


def суперечності(опис, відповіді):
    в = {п: х.get("answer") for п, х in відповіді.items() if isinstance(х, dict) and "hidden" not in json.dumps(х.get("answer"))}
    о = тричі([], згода.ЗАПИТ.format(опис=опис, відповіді=json.dumps(в, ensure_ascii=False, indent=1)))
    return [х for х in о.get("contradictions", []) if х["quote"].strip(" .…\"“”") in опис]


def один(р):
    опис = ОПИСИ[р["id"]]["сам"]["description"]
    вид = р["вид"] if isinstance(р["вид"], str) else (р["вид"].get("не_певний") or [р["місце"]])[0]
    в = тричі(У.фото(р), У.ПИТАТИ.format(вид=вид, питання=У.З.кодбук_полів(У.Р.ПОЛЯ[р["місце"]])) + ОПИС.format(опис=опис))
    окремо = json.loads((КАДРИ / "відповіді" / f'{р["id"]}.json').read_text(encoding="utf-8"))
    return р["id"], {"обернений": в, "фото": окремо["фото"], "фото-2": окремо["фото-2"]}, \
        {"обернений": суперечності(опис, в), "фото": суперечності(опис, окремо["фото"])}


if __name__ == "__main__":
    ОПИСИ = json.loads((ТУТ.parent / "опис-після" / "описи.json").read_text(encoding="utf-8"))
    правда = json.loads((КАДРИ / "правда.json").read_text(encoding="utf-8"))
    with ThreadPoolExecutor(12) as п:
        вихід = list(п.map(один, json.loads((КАДРИ / "речі.json").read_text(encoding="utf-8"))))
    (ТУТ / "відповіді.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    т, хиби = collections.defaultdict(collections.Counter), []
    for ід, руки, _ in вихід:
        for поле, п in правда[ід].items():
            for рука, в in руки.items():
                к = Л.коди(поле, в.get("neckline" if поле == "neckline_depth" else поле))
                вирок = Л.суд(поле, [str(х) for х in п["чесні"]], к)
                т[рука][вирок] += 1
                if рука == "обернений" and вирок in ("грубе", "вигадка"):
                    хиби.append((ід, поле, "|".join(map(str, п["чесні"])), "–".join(sorted(к))))
    for к, в in т.items():
        print(к, sum(в.values()), dict(в))
    for рука in ("обернений", "фото"):
        print("суперечностей з описом:", рука, sum(len(с[рука]) for *_, с in вихід), "речей", sum(bool(с[рука]) for *_, с in вихід))
    print(*хиби, sep="\n")
