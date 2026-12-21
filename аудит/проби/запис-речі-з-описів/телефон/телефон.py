"""Чи тримаються відповіді на одному кадрі та на кадрі, зіпсованому «як з телефона» (#6473) -> відповіді/, лічба.json.

Речі, питання й правда — з `../усі-кадри/`; правду суддя писав за всіма кадрами, тож «мовчить» тут — чесна відповідь.
Зіпсований кадр: той самий перший, похилений на 7°, темний, у жовтому світлі лампи, розмитий рухом, із шумом і стиском.
Це замінник: справжніх фото з телефона в репозиторії нема.
"""
import collections, io, json, random, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КАДРИ = ТУТ.parent / "усі-кадри"
sys.path.insert(0, str(КАДРИ))
import усі_кадри as У  # noqa: E402
from PIL import Image, ImageEnhance, ImageFilter  # noqa: E402
import base64  # noqa: E402


def кадр(р, зіпсувати):
    з = Image.open(У.КОЛІР / "foto" / р["кадри"][0]).convert("RGB")
    if зіпсувати:
        ш, в = з.size
        з = з.rotate(7, Image.BICUBIC, expand=True, fillcolor=(96, 84, 70)).filter(ImageFilter.GaussianBlur(max(ш, в) / 700))
        ч, зе, с = ImageEnhance.Brightness(з).enhance(.62).split()
        з = Image.merge("RGB", (ч.point(lambda х: min(255, int(х * 1.12))), зе, с.point(lambda х: int(х * .72))))
        шум = Image.effect_noise(з.size, 26).convert("RGB")
        з = Image.blend(з, шум, .1)
    б = io.BytesIO()
    з.save(б, "JPEG", quality=45 if зіпсувати else 92)
    return [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(б.getvalue()).decode()}}]


def один(р):
    шлях = ТУТ / "відповіді" / f'{р["id"]}.json'
    if шлях.exists():
        return
    вид = р["вид"] if isinstance(р["вид"], str) else (р["вид"].get("не_певний") or [р["місце"]])[0]
    запит = У.ПИТАТИ.format(вид=вид, питання=У.З.кодбук_полів(У.Р.ПОЛЯ[р["місце"]]))
    о = {}
    for н, псувати in (("один кадр", False), ("телефон", True)):
        for _ in range(3):
            try:
                о[н] = У.модель(кадр(р, псувати), запит)[0]
                break
            except (json.JSONDecodeError, RuntimeError) as е:
                print("ЗБІЙ", р["id"], н, repr(е)[:120], flush=True)
    шлях.parent.mkdir(exist_ok=True)
    шлях.write_text(json.dumps(о, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def лічба():
    from importlib import util
    с = util.spec_from_file_location("лічба_кадри", КАДРИ / "лічба.py")
    Л = util.module_from_spec(с)
    с.loader.exec_module(Л)
    правда = json.loads((КАДРИ / "правда.json").read_text(encoding="utf-8"))
    т, рядки = collections.defaultdict(collections.Counter), []
    for р in РЕЧІ:
        д = json.loads((ТУТ / "відповіді" / f'{р["id"]}.json').read_text(encoding="utf-8"))
        д["усі кадри"] = json.loads((КАДРИ / "відповіді" / f'{р["id"]}.json').read_text(encoding="utf-8"))["фото"]
        д["архів"] = {п: {"answer": в} for п, в in р["архів"].items()}
        for поле, п in правда[р["id"]].items():
            є = {}
            for н in ("архів", "усі кадри", "один кадр", "телефон"):
                в = д.get(н, {}).get("neckline" if поле == "neckline_depth" else поле)
                к = Л.коди(поле, в["answer"] if н == "архів" and в else в)
                є[н] = ["–".join(sorted(к)) or "?", Л.суд(поле, [str(х) for х in п["чесні"]], к)]
                т[н][є[н][1]] += 1
            рядки.append([р["id"], поле, "|".join(map(str, п["чесні"])), є])
    (ТУТ / "лічба.json").write_text(json.dumps({"способи": т, "рядки": рядки}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for к, в in т.items():
        print(к, dict(в))
    for р in рядки:
        if р[3]["телефон"][1] in ("грубе", "вигадка"):
            print(*р[:3], р[3])


if __name__ == "__main__":
    РЕЧІ = json.loads((КАДРИ / "речі.json").read_text(encoding="utf-8"))
    random.seed(1)
    т0 = time.time()
    if sys.argv[1:] == ["зразок"]:
        for р in РЕЧІ[::7]:
            (Path("/tmp/w") / f'тел_{р["id"]}.jpg').write_bytes(base64.b64decode(кадр(р, True)[0]["source"]["data"]))
        sys.exit()
    with ThreadPoolExecutor(12) as п:
        list(п.map(один, РЕЧІ))
    print(round(time.time() - т0), "с")
    лічба()
