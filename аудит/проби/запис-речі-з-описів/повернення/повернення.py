"""Проба «повернення» (#6473): чи відповість модель, яка бачить фото, чесним «не видно» на питання, якого опис не закрив.

Два кроки з фото, одне за одним, різними викликами:
  огляд   — модель не знає питань: про кожну зону виду речі каже, видно її на фото цілою, частково чи не видно;
  питання — видимі ознаки, які питають правила; кожна відповідь — «що видно на фото» словами, тоді код таблиці або hidden.
Дві руки: «прямо» — питають усе, без огляду; «ворота» — код відсіює питання, чиєї зони огляд не показав. Рука «ворота»
тих самих питань удруге не ставить: код бере відповіді «прямо» й закриває їх оглядом, тож різниця рук — самі ворота.

Правда — побудовою: той самий кадр дано цілим, без низу й без верху; чого в обрізку нема, того модель бачити не може.

    python3 повернення.py [ід,…]   # виклики за підпискою -> відповіді/<ід>_<кадр>.json; готові пропускає
"""
import base64, io, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
sys.path.insert(0, str(КОРІНЬ / "джерела"))
from ядро import запис as З  # noqa: E402

ФОТО = КОРІНЬ / "ohliad-zapysu" / "foto"
ОДЯГ = ["neckline and collar", "shoulders", "sleeve ends", "waist", "front, centre line", "hips and side seams",
        "bottom hem", "back", "inside", "main fabric surface"]
ЗОНИ = {"сукня": ОДЯГ, "верх": ОДЯГ, "верхній_шар": ОДЯГ,
        "низ": ["waistband", "front, centre line", "hips and side seams", "bottom hem", "back", "inside",
                "main fabric surface"],
        "взуття": ["toe", "heel counter (back of the shoe)", "heel seen from the side", "top line and opening",
                   "sole edge from the side", "sole underside (the part that touches the ground)", "inside and lining",
                   "main upper surface"]}
# поле таблиці -> зона, без якої на нього не відповісти
ЗОНА = {"length": "bottom hem", "neckline": "neckline and collar", "collar": "neckline and collar",
        "sleeve_length": "sleeve ends", "sleeve_shape": "sleeve ends", "front_closure": "front, centre line",
        "waistline": "waist", "rise": "waistband", "lining": "inside", "tread": "sole underside",
        "toe_contour": "toe", "toe_opening": "toe", "heel_opening": "heel counter", "heel_back": "heel counter",
        "heel_height_by_eye": "heel seen from the side", "heel_thickness": "heel seen from the side",
        "heel_profile": "heel seen from the side", "sole_thickness": "sole edge"}
ПИТАННЯ = {"сукня": ["length", "neckline", "sleeve_length", "front_closure", "lining", "print", "metal_tone", "thickness"],
           "низ": ["length", "rise", "front_closure", "lining", "print", "metal_tone", "thickness"],
           "взуття": ["toe_contour", "toe_opening", "heel_opening", "heel_height_by_eye", "tread", "lining", "metal_tone"]}
ПИТАННЯ["верх"] = ПИТАННЯ["верхній_шар"] = ПИТАННЯ["сукня"]
ОГЛЯД = """The caption names one item: {вид}. For each zone of that item say what this photo itself shows: "whole", "partly" or "no". "no" means out of the frame, covered by something, turned away from the camera or lost in darkness; that you can guess how it looks does not make it visible. Return only raw JSON {{zone: answer}} with exactly these zones:
{зони}"""
ПИТАТИ = """The caption names one item: {вид}. Questions about this item follow, each with its codes. For each: first say in a few words what this photo itself shows at that place, then answer. When the place is out of the frame, covered, turned away or too small to tell, the answer is "hidden"; that is a full answer, and a guess from what such items usually look like is a wrong one. "none" means the place is in view and the feature is not there. Return only raw JSON {{question: {{"seen": words, "answer": code}}}}.

{питання}"""


def кадр(ід, який):
    знімок = Image.open(ФОТО / f"{ід}.jpg").convert("RGB")
    ш, в = знімок.size
    if який == "без_низу":
        знімок = знімок.crop((0, 0, ш, int(в * 0.45)))
    if який == "без_верху":
        знімок = знімок.crop((0, int(в * 0.55), ш, в))
    буфер = io.BytesIO()
    знімок.save(буфер, "JPEG", quality=92)
    return base64.b64encode(буфер.getvalue()).decode()


def модель(зображення, текст):
    вміст = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": зображення}},
             {"type": "text", "text": текст}]
    r = subprocess.run(["claude", "-p", "--model", "claude-haiku-5-5", "--effort", "high", "--tools", "",
                        "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json",
                        "--output-format", "stream-json", "--verbose", "--system-prompt",
                        "You look at shop photos of clothing and report what they show."],
                       input=json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}) + "\n",
                       capture_output=True, text=True, timeout=300, cwd="/tmp", check=False,
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        if рядок.startswith("{") and '"type":"result"' in рядок:
            о = json.loads(рядок)
            if not о.get("is_error"):
                return json.loads(re.search(r"\{.*\}", о["result"], re.S).group(0)), о.get("total_cost_usd") or 0
    raise RuntimeError(r.stdout[-300:] + r.stderr[-300:])


def зробити(з):
    р, який = з
    шлях = ТУТ / "відповіді" / f'{р["id"]}_{який}.json'
    if шлях.exists():
        return
    вид = р["вид"] if isinstance(р["вид"], str) else р["вид"]["не_певний"][0]
    try:
        фото = кадр(р["id"], який)
        with ThreadPoolExecutor(2) as п:
            огляд = п.submit(модель, фото, ОГЛЯД.format(вид=вид, зони="\n".join("- " + з for з in ЗОНИ[р["місце"]])))
            прямо = п.submit(модель, фото, ПИТАТИ.format(вид=вид, питання=З.кодбук_полів(ПИТАННЯ[р["місце"]])))
            (о, ц1), (в, ц2) = огляд.result(), прямо.result()
    except Exception as е:  # noqa: BLE001 — збій друкуємо, кадр лишається без відповіді
        print("ЗБІЙ", р["id"], який, repr(е)[:300], flush=True)
        return
    шлях.parent.mkdir(exist_ok=True)
    шлях.write_text(json.dumps({"id": р["id"], "кадр": який, "огляд": о, "прямо": в, "ціна": ц1 + ц2},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    речі = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    if len(sys.argv) > 1:
        речі = [р for р in речі if р["id"] in sys.argv[1].split(",")]
    with ThreadPoolExecutor(8) as п:
        list(п.map(зробити, [(р, к) for к in ("цілий", "без_низу", "без_верху") for р in речі
                             if к == "цілий" or р["місце"] != "взуття"]))
