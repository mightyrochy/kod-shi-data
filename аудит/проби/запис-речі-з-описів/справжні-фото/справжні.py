"""Справжні любительські фото речей — ліжко, підлога, вішак (#6473) -> відповіді/, лічба.json.

Кадри — `samokosik/clothes` на Hugging Face, номер рядка train; за класами й кадрами це дзеркало Clothing Dataset Олексія
Григорєва (CC0). У репозиторій кадрів не кладемо, лише номери. Правду (правда.json) пише незалежний суддя з фото.
    прямо     — питання з фото, як у `../усі-кадри/`;
    опис      — опис із фото запитом `сам` (`../опис-після/`);
    обернений — ті самі питання з фото, маючи цей опис перед очима (`../обернений/`).

    python3 справжні.py [лічба]
"""
import base64, collections, json, sys
from concurrent.futures import ThreadPoolExecutor
from importlib import util
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
for т in ("усі-кадри", "опис-після"):
    sys.path.insert(0, str(ТУТ.parent / т))
import опис_після as Оп  # noqa: E402

У = Оп.У
ФОТО = Path("/tmp/чужі-фото/samokosik")


def модуль(шлях, імʼя):
    с = util.spec_from_file_location(імʼя, ТУТ.parent / шлях)
    м = util.module_from_spec(с)
    с.loader.exec_module(м)
    return м


def тричі(зображення, текст):
    for _ in range(3):
        try:
            return У.модель(зображення, текст)
        except (json.JSONDecodeError, RuntimeError) as е:
            print("ЗБІЙ", repr(е)[:90], flush=True)
    return {}, 0


def один(х):
    номер, (місце, вид) = х
    шлях = ТУТ / "відповіді" / f"{номер}.json"
    if шлях.exists():
        return
    кадр = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                         "data": base64.b64encode((ФОТО / f"{номер}.jpg").read_bytes()).decode()}}]
    питання = У.ПИТАТИ.format(вид=вид, питання=У.З.кодбук_полів(У.Р.ПОЛЯ[місце]))
    прямо, ц1 = тричі(кадр, питання)
    опис, ц2 = тричі(кадр, Оп.ОПИС.format(вид=вид, відомо="", ще=""))
    обернений, ц3 = тричі(кадр, питання + ОБЕРНЕНИЙ.format(опис=опис.get("description", "")))
    шлях.parent.mkdir(exist_ok=True)
    шлях.write_text(json.dumps({"прямо": прямо, "опис": опис.get("description"), "обернений": обернений, "ціна": [ц1, ц2, ц3]},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def лічба():
    Л = модуль("усі-кадри/лічба.py", "лічба_кадри")
    правда = json.loads((ТУТ / "правда.json").read_text(encoding="utf-8"))
    т, поля, рядки = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), []
    for номер, питання in правда.items():
        д = json.loads((ТУТ / "відповіді" / f"{номер}.json").read_text(encoding="utf-8"))
        for поле, п in питання.items():
            for спосіб in ("прямо", "обернений"):
                к = Л.коди(поле, д[спосіб].get("neckline" if поле == "neckline_depth" else поле))
                в = Л.суд(поле, [str(ч) for ч in п["чесні"]], к)
                т[спосіб][в] += 1
                поля[f"{поле}: {спосіб}"][в] += 1
                if в in ("грубе", "вигадка", "втрата"):
                    рядки.append([номер, поле, "|".join(map(str, п["чесні"])), спосіб, "–".join(sorted(к)) or "?", в, п.get("нотатка", "")])
    (ТУТ / "лічба.json").write_text(json.dumps({"способи": т, "поля": поля, "рядки": рядки}, ensure_ascii=False, indent=1) + "\n",
                                    encoding="utf-8")
    for х in (т, поля):
        for к, в in х.items():
            print(к, sum(в.values()), dict(в))
    print(*рядки, sep="\n")


if __name__ == "__main__":
    РЕЧІ = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    if sys.argv[1:] != ["лічба"]:
        ОБЕРНЕНИЙ = модуль("обернений/обернений.py", "обернений").ОПИС
        with ThreadPoolExecutor(12) as п:
            list(п.map(один, РЕЧІ.items()))
        print(len(list((ТУТ / "відповіді").iterdir())), "із", len(РЕЧІ))
    else:
        лічба()
