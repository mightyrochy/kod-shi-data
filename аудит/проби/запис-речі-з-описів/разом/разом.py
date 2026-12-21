"""Проба «разом» (#6473) на нових речах: сказане бере опис, прогалину називає код, відповідає той, хто бачить фото.

    1 облік    — модель без фото пише рядок лише на сказане в описі (`../облік/облік.py`);
    2 ракурс   — модель із фото каже, що показує кадр: на тілі чи ні, яким боком, чи видно краї (питань не знає);
    3 прогалини — код бере ознаки, які потрібні правилам (#6704, ОЗНАКИ.md), мінус сказані, мінус ті, що їх ракурс не дає;
                 лише про них питають модель із фото; «не видно» — повна відповідь.
Для порівняння: `архів` — чинний запис речі; `фото` — контроль, та сама модель питає з фото всі ознаки поспіль, без опису.

    python3 разом.py вибірка   # жереб із 300 фото репозиторію, без 32 речей попередніх проб -> речі.json
    python3 разом.py           # виклики за підпискою -> відповіді/<ід>.json; готові пропускає
"""
import gzip, json, random, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path[:0] = [str(ТУТ.parent / "облік"), str(ТУТ.parent / "повернення")]
import облік as О  # noqa: E402
import повернення as П  # noqa: E402

З = О.З
ЖЕРЕБ = {"сукня": 5, "верх": 5, "верхній_шар": 5, "низ": 5, "взуття": 5, "сумка": 2, "пояс": 2, "кольє": 2, "шарф": 1}
_СПІЛЬНІ = ["print", "shine", "surface"]
_ОДЯГ = _СПІЛЬНІ + ["fit", "silhouette", "length", "thickness", "drape"]
ПОЛЯ = {"сукня": _ОДЯГ + ["neckline", "sleeve_length", "stride_room"],
        "верх": _ОДЯГ + ["neckline", "sleeve_length", "hold_security", "shoulder_position"],
        "верхній_шар": _ОДЯГ + ["neckline", "sleeve_length", "front_closure", "shoulder_position"],
        "низ": _ОДЯГ + ["rise", "stride_room"],
        "взуття": _СПІЛЬНІ + ["toe_opening", "heel_opening", "toe_contour", "heel_height_by_eye", "shoe_height",
                              "sole_thickness", "tread", "vamp", "metal_tone"],
        "сумка": _СПІЛЬНІ + ["metal_tone", "bag_size"], "пояс": _СПІЛЬНІ + ["metal_tone", "worn_at"],
        "кольє": ["shine", "metal_tone", "drop", "jewellery_scale"], "шарф": _СПІЛЬНІ + ["thickness", "scarf_width"]}
РАКУРС = """The caption names one item: {вид}. Do not describe it. Report what the camera shows of it. Return only raw JSON:
{{"shown": "on_person" | "on_mannequin" | "without_body" | "not_visible",
 "camera": the side of the item turned to the camera: "front" | "front_angled" | "side" | "back" | "above",
 {поля}}}
Another garment is not this item; what you can guess does not count as visible."""
ОДЯГ_Р = '''"top_edge": "visible" | "covered" | "out of frame",
 "bottom_edge": "visible" | "covered" | "tucked in" | "out of frame",
 "front_line": the centre front of the item: "visible" | "covered" | "turned away" | "out of frame"'''
ВЗУТТЯ_Р = '''"toe_outline": "visible" when the camera sees the toe from above or from the front so that its outline across the foot shows, "side_only" when only its side profile shows, "unseen",
 "sole_bottom": "visible" | "edge_only" | "unseen",
 "instep": the front top of the shoe, where the upper ends on the foot: "visible" | "unseen"'''
НА_ТІЛІ = ("on_person", "on_mannequin")


def ракурс_дає(поле, р, відповідь=None):
    """Чи має питання про ознаку відповідь на такому кадрі. Умови — з означень «unknown» у таблиці ознак."""
    на_тілі = р.get("shown") in НА_ТІЛІ
    if р.get("shown") == "not_visible":
        return False
    if поле == "length":
        return на_тілі and р.get("bottom_edge") == "visible"
    if поле == "rise":
        return на_тілі and р.get("top_edge") == "visible"
    if поле in ("fit", "drop", "worn_at"):
        return р.get("shown") == "on_person"
    if поле == "neckline":
        return р.get("top_edge") == "visible" and р.get("camera") in ("front", "front_angled")
    if поле == "front_closure":
        return р.get("front_line") == "visible"
    if поле == "toe_contour":
        return р.get("toe_outline") == "visible"
    if поле == "vamp":
        return р.get("instep") == "visible"
    if поле == "tread":
        return р.get("sole_bottom") in ("visible", "edge_only")
    return True


def після(поле, р, в):
    """Підошва збоку видає лише глибокий рельєф: інша відповідь із самого краю — не відповідь."""
    return "hidden" if поле == "tread" and р.get("sole_bottom") != "visible" and "lug" not in json.dumps(в) else в


def архів():
    with gzip.open(П.КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, з = json.loads(рядок)
            yield ід.split("@")[0], з


def жереб():
    були = {р["id"] for р in json.loads((ТУТ.parent / "повернення/речі.json").read_text(encoding="utf-8"))}
    є = {}
    for ід, з in архів():
        if isinstance(з.get("місце"), str) and з["місце"] in ЖЕРЕБ and ід not in були and isinstance(з.get("опис"), str) \
                and (П.ФОТО / f"{ід}.jpg").exists():
            вид = з["код"].get("kind") or з.get("вид") or з["місце"]
            є.setdefault(з["місце"], {})[ід] = {"id": ід, "місце": з["місце"], "вид": вид, "опис": з["опис"],
                                                "архів": {п: з["код"].get(п) for п in ПОЛЯ[з["місце"]]}}
    кості = random.Random(64730)
    return [є[м][ід] for м, н in ЖЕРЕБ.items() for ід in кості.sample(sorted(є[м]), н)]


def один(р):
    шлях = ТУТ / "відповіді" / f'{р["id"]}.json'
    if шлях.exists():
        return
    вид = р["вид"] if isinstance(р["вид"], str) else (р["вид"].get("не_певний") or р["вид"].get("uncertain"))[0]
    поля = ПОЛЯ[р["місце"]]
    try:
        фото = П.кадр(р["id"], "цілий")
        with ThreadPoolExecutor(3) as п:
            о = п.submit(О.рука_облік, р)
            рк = п.submit(П.модель, фото, РАКУРС.format(вид=вид, поля=ВЗУТТЯ_Р if р["місце"] == "взуття" else ОДЯГ_Р))
            к = п.submit(П.модель, фото, П.ПИТАТИ.format(вид=вид, питання=З.кодбук_полів(поля)))
            о, (рк, ц1), (к, ц2) = о.result(), рк.result(), к.result()
        сказане = {}
        for ч in о["рядки"] + о["дописано"]:
            if ч[1] != "other" and ч[2] in поля and ч[3] != "hidden":
                сказане.setdefault(ч[2], []).append(ч)
        питати = [п for п in поля if п not in сказане and ракурс_дає(п, рк)]
        дописане, ц3 = П.модель(фото, П.ПИТАТИ.format(вид=вид, питання=З.кодбук_полів(питати))) if питати else ({}, 0)
    except Exception as е:  # noqa: BLE001 — збій друкуємо, річ лишається без відповіді
        print("ЗБІЙ", р["id"], repr(е)[:300], flush=True)
        return
    шлях.parent.mkdir(exist_ok=True)
    шлях.write_text(json.dumps({
        "id": р["id"], "сказане": сказане, "ракурс": рк, "питано": питати,
        "дописане": {п: {**в, "answer": після(п, рк, в.get("answer"))} for п, в in дописане.items() if isinstance(в, dict)},
        "фото": к, "ціна": {"облік": о["ціна"], "ракурс": ц1, "прогалини": ц3, "контроль": ц2}}, ensure_ascii=False,
        indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    т = time.time()
    if sys.argv[1:] == ["вибірка"]:
        речі = жереб()
        (ТУТ / "речі.json").write_text(json.dumps(речі, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print([(р["id"], р["місце"], р["вид"]) for р in речі])
    else:
        with ThreadPoolExecutor(8) as п:
            list(п.map(один, json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))))
        print(round(time.time() - т), "с")
