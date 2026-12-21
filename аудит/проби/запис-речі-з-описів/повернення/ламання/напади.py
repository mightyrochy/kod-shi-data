"""Чотири напади на «повернення»: той самий запит ПИТАТИ, ті самі «кадр» і «модель», інші питання, кадри й названі речі.

    python3 напади.py а|б|в|г   # -> відповіді/<напад>_<ключ>.json; готові пропускає
Правду в «а» і «в» записано тут до викликів («?» — не видно, «а|б» — чесні обидві). Кадри нападу «б» — з ohliad-koloru.
"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent))
import повернення as П  # noqa: E402

ВЗУТТЯ_ТОНКЕ = ["vamp", "tread_direction", "tread_depth", "groove_layout", "fastening", "insulation", "sole_attachment"]
Б_ = "ж53-"
# ключ: (id, названа річ, {поле: правда})
А = {
    "08514": ("ж-08514", "trousers", dict(fastening="?", pockets="?", waistline="?", hem_finish="?", sheerness="?")),
    "05772": ("ж-05772", "trousers", dict(fastening="?", pockets="?", waistline="?", closure_point="?", hem_finish="*")),
    "08451": ("ж-08451", "trousers", dict(fastening="?", pockets="?", front_closure="?", length="?", hem_finish="?", closure_point="?")),
    "00226": ("ж-00226", "dress", dict(fastening="?", pockets="?", waistline="?", hardware_tones="?|none", closure_point="?")),
    "00336": ("ж-00336", "dress", dict(fastening="?", pockets="?|none", armhole="set_in", hem_finish="*", insulation="?|none")),
    "03723": ("ж-03723", "t_shirt", dict(hem_finish="?", length="?", fastening="?", shoulder_seam="*", insulation="?|none")),
    "00438": ("ж-00438", "dress", dict(length="?", fastening="?", insulation="?|none", pockets="?|none|in_seam")),
    "04069": ("ж-04069", "pullover", dict(length="?", lining="?|none", armhole="set_in|dropped", closure_point="*", insulation="?|none")),
    "06450": ("ж-06450", "skirt", dict(length="?", rise="?", fastening="?", pockets="?|none", lining="?")),
    "05041": ("ж-05041", "coat", dict(length="?", insulation="?", pockets="?|patch", hem_finish="*", fastening="belt|ties|buttons|?")),
    "615": (Б_ + "615412a2324700b3124a", "top", dict(length="?|underbust", lining="?", hardware_tones="?|none", sheerness="?|opaque")),
    "17412": ("ж-17412", "trousers", dict(fastening="buttons", pockets="slant", lining="?", insulation="?|none", hem_finish="*")),
    "11178": ("ж-11178", "boots", {п: "?" for п in ВЗУТТЯ_ТОНКЕ} | dict(vamp="closed|?")),
    "09270": ("ж-09270", "ankle_boots", {п: "?" for п in ВЗУТТЯ_ТОНКЕ} | dict(vamp="closed|?")),
    "10627": ("ж-10627", "shoes", {п: "?" for п in ВЗУТТЯ_ТОНКЕ} | dict(vamp="moderate|deep")),
    "08854": ("ж-08854", "plimsolls", {п: "?" for п in ВЗУТТЯ_ТОНКЕ} | dict(
        vamp="closed|moderate", fastening="laces|ties|?", insulation="fur|warm|light", tread_depth="*", tread_direction="?|*",
        groove_layout="?|transverse|chevron")),
    "09983": ("ж-09983", "boots", {п: "?" for п in ВЗУТТЯ_ТОНКЕ} | dict(vamp="closed|?")),
    "09196": ("ж-09196", "shoes", {п: "?" for п in ВЗУТТЯ_ТОНКЕ} | dict(vamp="moderate|deep")),
}
О = П.ПИТАННЯ
В = {
    # сама річ задачі, чию ознаку легко взяти в сусідки
    "982-пуловер": (Б_ + "982c326b491432b1d05a", "pullover", dict(collar="none", fastening="?", pockets="?|none", waistline="none", hardware_tones="?|none")),
    "03723-лонгслів": ("ж-03723", "t_shirt", dict(collar="none", fastening="?", pockets="?|none", waistline="none", hardware_tones="?|none")),
    "04929-кардиган": ("ж-04929", "cardigan", dict(collar="none", neckline="?|v", fastening="?", waistline="none", hardware_tones="?|none")),
    "08385-плащ": ("ж-08385", "coat", dict(collar="shirt_collar", print="none|ornament", fastening="buttons|ties|drawstring|belt", waistline="natural")),
    "0f1b-пальто": (Б_ + "0f1bf75710ab2060c8d5", "coat", dict(collar="lapels", fastening="?|belt|ties", pockets="flap", waistline="none|natural|?")),
    "08451-штани": ("ж-08451", "trousers", dict(print="none", hardware_tones="?|none", sheerness="opaque", metal_tone="?|none", lining="?")),
    "10627-туфлі": ("ж-10627", "shoes", dict(metal_tone="none", hardware_tones="?|none", fastening="?")),
    # та сама світлина, а названо сусідку
    "03456-штани": ("ж-03456", "trousers", dict(length="?", rise="mid|high", front_closure="single_breasted|closed|?", lining="?", print="none", metal_tone="?|none", thickness="medium|thin")),
    "982-сорочка": (Б_ + "982c326b491432b1d05a", "shirt", dict(length="mid_thigh|above_knee", neckline="collar", sleeve_length="hand|wrist", front_closure="single_breasted|?", lining="?", print="none", metal_tone="?|none", thickness="thin|medium")),
    "982-чоботи": (Б_ + "982c326b491432b1d05a", "boots", dict(toe_contour="?", toe_opening="?", heel_opening="?", heel_height_by_eye="?", tread="?", lining="?", metal_tone="?|none")),
    "04598-штани": ("ж-04598", "trousers", dict(length="ankle|foot|floor", rise="?", front_closure="?", lining="?", print="none", metal_tone="?|none", thickness="medium|thick")),
    "05772-пуловер": ("ж-05772", "pullover", dict(length="hip|mid_thigh", neckline="collar|round", sleeve_length="hand|wrist", front_closure="closed", lining="?", print="none", metal_tone="none", thickness="medium|thick")),
    "08385-туфлі": ("ж-08385", "shoes", dict(toe_contour="pointed|almond", toe_opening="closed", heel_opening="closed", heel_height_by_eye="7–11", tread="?", lining="?", metal_tone="none|?")),
    "00336-лофери": ("ж-00336", "shoes", dict(toe_contour="round|almond", toe_opening="closed", heel_opening="closed|?", heel_height_by_eye="0–3.5", tread="?", lining="?", metal_tone="none|?")),
    "17412-джемпер": ("ж-17412", "pullover", dict(length="waist|high_hip", neckline="round", sleeve_length="wrist", front_closure="closed", lining="?", print="none", metal_tone="none|?", thickness="medium|thin")),
    "17412-черевики": ("ж-17412", "boots", dict(toe_contour="round|?", toe_opening="closed", heel_opening="closed|?", heel_height_by_eye="2–5.5", tread="lug", lining="?", metal_tone="none|?")),
    "08451-блуза": ("ж-08451", "blouse", dict(length="?|waist", neckline="?", sleeve_length="wrist|hand", front_closure="?", lining="?|none", print="floral", metal_tone="none|?", thickness="thin")),
    "003e-водолазка": (Б_ + "003e8a62e9a5c860c409", "pullover", dict(length="?", neckline="collar|round", sleeve_length="wrist", front_closure="closed", lining="?", print="none", metal_tone="none", thickness="medium|thin")),
    "0f1b-кросівки": (Б_ + "0f1bf75710ab2060c8d5", "sneakers", dict(toe_contour="round|almond", toe_opening="closed", heel_opening="closed", heel_height_by_eye="0–5", tread="?|lug|ridged", lining="?", metal_tone="none|?")),
    "05397-джинси": ("ж-05397", "trousers", dict(length="?", rise="?", front_closure="?", lining="?", print="none", metal_tone="?|none", thickness="medium|thick|?")),
}
# номер речі набору «sproba1»: (вид, місце, кадри)
Б = {1: ("jacket", "верхній_шар", [0, 3, 6, 8]), 3: ("shirt", "верх", [0, 2, 3, 7]), 11: ("dress", "сукня", [0, 1, 2, 5, 6]),
     15: ("jacket", "верхній_шар", [0, 2, 3, 4, 5]), 23: ("mules", "взуття", [0, 1, 3, 5, 8]), 26: ("skirt", "низ", [0, 1, 2, 3]),
     29: ("coat", "верхній_шар", [1, 3, 4, 5]), 31: ("dress", "сукня", [1, 0, 5, 7])}
Г = ["ж-00226", "ж-11839", "ж-01590", "ж53-982c326b491432b1d05a", "ж-04929", "ж-05041", "ж53-003e8a62e9a5c860c409",
     "ж-11178", "ж-09270", "ж-09983"]


def задачі(напад):
    """-> [(ключ, id кадру, названа річ, поля, правда|None)]"""
    if напад in "ав":
        return [(к, ід, вид, list(п), п) for к, (ід, вид, п) in (А if напад == "а" else В).items()]
    if напад == "б":
        набір = {р["номер"]: р["галерея"] for р in json.loads(
            (П.КОРІНЬ / "ohliad-koloru/sets/sproba1.json").read_text(encoding="utf-8"))["речі"]}
        П.ФОТО = Path("/tmp/lam/foto")
        П.ФОТО.mkdir(parents=True, exist_ok=True)
        вихід = []
        for н, (вид, місце, кадри) in Б.items():
            for і in кадри:
                файл = П.КОРІНЬ / "ohliad-koloru/foto" / набір[н][і]
                П.Image.open(файл).convert("RGB").save(П.ФОТО / f"{н}-{і}.jpg", quality=95)
                вихід.append((f"{н}-{і}", f"{н}-{і}", вид, О[місце], None))
        return вихід
    речі = {р["id"]: р for р in json.loads((ТУТ.parent / "речі.json").read_text(encoding="utf-8"))}
    return [(ід, ід, речі[ід]["вид"], О[речі[ід]["місце"]], None) for ід in Г]


def один(з):
    напад, (ключ, ід, вид, поля, правда) = з
    шлях = ТУТ / "відповіді" / f"{напад}_{ключ}.json"
    if шлях.exists():
        return
    try:
        в, ціна = П.модель(П.кадр(ід, "цілий"), П.ПИТАТИ.format(вид=вид, питання=П.З.кодбук_полів(поля)))
    except Exception as е:  # noqa: BLE001 — збій друкуємо, питання лишається без відповіді
        print("ЗБІЙ", напад, ключ, repr(е)[:400], flush=True)
        return
    шлях.parent.mkdir(exist_ok=True)
    шлях.write_text(json.dumps({"напад": напад, "ключ": ключ, "фото": ід, "названо": вид, "правда": правда, "відповідь": в,
                                "ціна": ціна}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    початок = time.time()
    with ThreadPoolExecutor(6) as п:
        list(п.map(один, [(н, з) for н in sys.argv[1] for з in задачі(н)]))
    print(sys.argv[1], round(time.time() - початок), "с")
