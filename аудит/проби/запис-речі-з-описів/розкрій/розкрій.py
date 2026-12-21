"""Проба «розкрій» (#6473): модель каже, де на кадрі річ і де її частини; код вирізає шматки збільшеними;
кожен шматок окремий виклик описує словами, не знаючи решти. Власник ознаки відомий побудовою (ім'я шматка),
частина без рамки — «не видно».

    python3 розкрій.py рамки  [ід,…]   # 1 виклик на річ -> рамки/<ід>.json
    python3 розкрій.py малюнки         # рамки на кадрах -> /tmp/rozkrii/рамки*.jpg (для ока)
    python3 розкрій.py описи  [ід,…]   # 1 виклик на шматок -> описи/<ід>.json
    python3 розкрій.py погляд [ід,…]   # контроль: одним викликом по тому самому фото -> погляд/<ід>.json
    python3 розкрій.py з_кадром [ід,…] # друга рука: шматок + весь кадр із рамкою -> з_кадром/<ід>.<частина>.json
    python3 розкрій.py зведення        # -> записи.md, лічба.json
Виклики моделі — claude -p за підпискою; готові файли пропускає. Фото лише 32 речей із ../повернення/речі.json.
"""
import base64, gzip, io, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
ФОТО = КОРІНЬ / "ohliad-zapysu" / "foto"
РЕЧІ = json.loads((ТУТ.parent / "повернення" / "речі.json").read_text(encoding="utf-8"))
ПОТОКИ = 6

ОДЯГ = {"neckline": "neckline and collar", "shoulder": "shoulder and armhole", "sleeve_end": "sleeve end (one cuff or armhole edge)",
        "front": "front closure and centre front (buttons, zip, ties, wrap line, seams)", "waist": "waist (belt, waist seam, gathering)",
        "pocket": "pocket", "hem": "bottom hem", "back": "back side", "inside": "lining or inside",
        "fabric": "small patch of the plain main fabric"}
ЧАСТИНИ = {
    "сукня": ОДЯГ, "верх": ОДЯГ, "верхній_шар": ОДЯГ,
    "низ": {"waistband": "waistband", "front": "fly or front closure and centre front", "pocket": "pocket",
            "side": "hip and side seam", "slit": "slit", "hem": "bottom hem", "back": "back side",
            "fabric": "small patch of the plain main fabric"},
    "взуття": {"toe": "toe", "heel": "heel and back of the shoe", "opening": "top line and opening",
               "sole": "sole edge seen from the side", "underside": "sole underside (the part that touches the ground)",
               "fastening": "fastening (zip, laces, strap, buckle, elastic)", "inside": "lining or inside",
               "upper": "small patch of the plain upper material"},
}

СИСТЕМА = "You look at shop photos of clothing and report what they show."
РАМКИ = """The caption names one item on this photo: {вид}. The photo is {ш}x{в} pixels. Give a bounding box [x1, y1, x2, y2] in pixels of this photo for the item and for each of its parts.

"item": everything of the {вид} that can be seen{пара}.
{частини}
"detail: <short name>": up to 4 more boxes, one for each other small thing that is on the {вид} itself and not covered above (trim, contrast edge, print motif, embroidery, hardware, button, buckle, label, stitching, cut-out, frill).

A part gets a box only when that part of the {вид} itself is really visible on this photo. Leave it out when it is covered, turned away, out of frame, lost in darkness, or the {вид} has no such part. Another garment or object is never a part of the {вид}. If the {вид} cannot be seen at all, return {{}}.

Return only raw JSON {{name: [x1, y1, x2, y2]}}."""

ЦІЛЕ = """The caption names one item on this photo: {вид}. Describe that item as a whole in 3-6 short sentences: colour and pattern, material as it looks, silhouette and fit, how long it is on the body, sleeves or heel height where it applies, anything that runs over the whole item. Describe only the {вид}: other garments, the person and the background are not part of it. Say only what this photo shows; do not guess about places that are not visible. If the {вид} cannot be seen, answer exactly NOT VISIBLE."""

ШМАТОК = """This is an enlarged cut from a shop photo. It was cut out to show one part of a {вид}: the {частина}.

Describe only that part of the {вид}, in short statements: its shape and construction, colour (say when it differs from the rest), material and surface as they look, and every small thing on it — stitching, seams, trim, edge finish, buttons, zips, buckles, metal and its tone, print, embroidery. Other things may get into the cut (another garment, skin, hair, a bag, background): they do not belong to the {вид}, do not describe them. Report only what is visible here; say nothing about what cannot be seen. If this part of the {вид} is not actually in the cut, or it is too unclear to tell anything, answer exactly NOT VISIBLE."""

ПОГЛЯД = """The caption names one item on this photo: {вид}. Describe that item in full detail: colour, pattern, material as it looks, silhouette, length, and then every part that is visible — {частини} — with every small thing on it (stitching, seams, trim, contrast edge, buttons, zips, buckles, metal and its tone, print, embroidery, label). Describe only the {вид}: other garments, the person and the background are not part of it. Say only what this photo shows; say nothing about what cannot be seen. If the {вид} cannot be seen, answer exactly NOT VISIBLE."""

З_КАДРОМ = """Two pictures. The first is a whole shop photo with a red rectangle; the second is that rectangle enlarged. The rectangle was drawn to show one part of a {вид}: the {частина}.

First picture: use it only to tell what belongs to the {вид} and what is another garment, a scarf, a bag, skin, hair, background or a watermark. Second picture: describe only that part of the {вид}, in short statements: its shape and construction, colour (say when it differs from the rest), material and surface as they look, and every small thing on it — stitching, seams, trim, edge finish, buttons, zips, buckles, metal and its tone, print, embroidery. State only what you see; do not list what is absent or what cannot be judged. If this part of the {вид} is not actually inside the rectangle, answer exactly NOT VISIBLE."""


def вид(р):
    return (р["вид"] if isinstance(р["вид"], str) else р["вид"]["не_певний"][0]).replace("_", " ")


def байти(знімок):
    буфер = io.BytesIO()
    знімок.save(буфер, "JPEG", quality=92)
    return base64.b64encode(буфер.getvalue()).decode()


def фото(ід, довга=None):
    знімок = Image.open(ФОТО / f"{ід}.jpg").convert("RGB")
    if довга:
        к = довга / max(знімок.size)
        знімок = знімок.resize((round(знімок.width * к), round(знімок.height * к)), Image.LANCZOS)
    return знімок


def модель(знімок, текст):
    знімки = знімок if isinstance(знімок, list) else [знімок]
    вміст = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": байти(з)}} for з in знімки]
    вміст.append({"type": "text", "text": текст})
    r = subprocess.run(["claude", "-p", "--model", "claude-haiku-5-5", "--effort", "high", "--tools", "",
                        "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json",
                        "--output-format", "stream-json", "--verbose", "--system-prompt", СИСТЕМА],
                       input=json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}) + "\n",
                       capture_output=True, text=True, timeout=300, cwd="/tmp", check=False,
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        if рядок.startswith("{") and '"type":"result"' in рядок:
            о = json.loads(рядок)
            if not о.get("is_error"):
                return о["result"], о.get("total_cost_usd") or 0
    raise RuntimeError(r.stdout[-300:] + r.stderr[-300:])


def записати(шлях, що):
    шлях.parent.mkdir(exist_ok=True)
    шлях.write_text(json.dumps(що, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def рамки(р):
    шлях = ТУТ / "рамки" / f'{р["id"]}.json'
    if шлях.exists():
        return
    знімок = фото(р["id"], 1000)
    ш, в = знімок.size
    частини = "\n".join(f'"{к}": {т}' for к, т in ЧАСТИНИ[р["місце"]].items())
    try:
        відповідь, ціна = модель(знімок, РАМКИ.format(вид=вид(р), ш=ш, в=в, частини=частини,
                                                     пара=" (for a pair, the one shoe that shows most)" if р["місце"] == "взуття" else ""))
        ж = json.loads(re.search(r"\{.*\}", відповідь, re.S).group(0))
    except Exception as е:  # noqa: BLE001 — збій друкуємо, річ лишається без відповіді
        print("ЗБІЙ", р["id"], repr(е)[:300], flush=True)
        return
    чисті = {}
    for к, б in ж.items():
        if isinstance(б, list) and len(б) == 4 and all(isinstance(x, (int, float)) for x in б):
            x1, y1, x2, y2 = (max(0.0, min(1.0, x / м)) for x, м in zip(б, (ш, в, ш, в)))
            if x2 > x1 and y2 > y1:
                чисті[к] = [round(x, 3) for x in (x1, y1, x2, y2)]
    записати(шлях, {"id": р["id"], "рамки": чисті, "сире": ж, "ціна": ціна})


def малюнки():
    шрифт = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
    кольори = ["red", "lime", "blue", "magenta", "orange", "cyan", "yellow", "purple", "green", "brown", "deeppink", "navy", "gold", "teal", "gray"]
    out = Path("/tmp/rozkrii")
    for н in range(0, len(РЕЧІ), 4):
        аркуш = Image.new("RGB", (4 * 800, 925), "white")
        for i, р in enumerate(РЕЧІ[н:н + 4]):
            знімок = фото(р["id"], 900)
            if знімок.width > 640:
                знімок = фото(р["id"], round(900 * 640 / знімок.width))
            пензель = ImageDraw.Draw(знімок)
            полотно = Image.new("RGB", (800, 925), "white")
            шлях = ТУТ / "рамки" / f'{р["id"]}.json'
            б = json.loads(шлях.read_text())["рамки"] if шлях.exists() else {}
            for j, (к, (x1, y1, x2, y2)) in enumerate(б.items()):
                колір = кольори[j % len(кольори)]
                пензель.rectangle([x1 * знімок.width, y1 * знімок.height, x2 * знімок.width - 1, y2 * знімок.height - 1], outline=колір, width=3)
                пензель.text((x1 * знімок.width + 3, y1 * знімок.height + 2), str(j + 1), fill=колір, font=шрифт, stroke_width=2, stroke_fill="black" if колір in ("yellow", "lime", "cyan") else "white")
                ImageDraw.Draw(полотно).text((645, 30 + j * 24), f"{j + 1} {к[:22]}", fill="black", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13))
            полотно.paste(знімок, (0, 24))
            ImageDraw.Draw(полотно).text((2, 2), f'{р["id"]} {вид(р)}', fill="black", font=шрифт)
            аркуш.paste(полотно, (i * 800, 0))
        аркуш.resize((2400, 694), Image.LANCZOS).save(out / f"ramky{н // 4}.jpg", quality=92)


def шматок(знімок, б):
    ш, в = знімок.size
    x1, y1, x2, y2 = б[0] * ш, б[1] * в, б[2] * ш, б[3] * в
    поле_x, поле_y = max((x2 - x1) * 0.12, 6), max((y2 - y1) * 0.12, 6)
    кусень = знімок.crop((max(0, int(x1 - поле_x)), max(0, int(y1 - поле_y)), min(ш, int(x2 + поле_x + 1)), min(в, int(y2 + поле_y + 1))))
    к = 768 / max(кусень.size)
    return кусень.resize((max(1, round(кусень.width * к)), max(1, round(кусень.height * к))), Image.LANCZOS)


def назва_частини(р, к):
    return ЧАСТИНИ[р["місце"]].get(к) or re.sub(r"^detail:\s*", "", к)


def описи(річ_і_частина):
    р, к, б = річ_і_частина
    шлях = ТУТ / "описи" / f'{р["id"]}.{"item" if к == "item" else re.sub(r"[^a-zA-Z0-9]+", "-", к)}.json'
    if шлях.exists():
        return
    try:
        if к == "item":
            відповідь, ціна = модель(фото(р["id"], 1000), ЦІЛЕ.format(вид=вид(р)))
        else:
            відповідь, ціна = модель(шматок(фото(р["id"]), б), ШМАТОК.format(вид=вид(р), частина=назва_частини(р, к)))
    except Exception as е:  # noqa: BLE001
        print("ЗБІЙ", р["id"], к, repr(е)[:300], flush=True)
        return
    записати(шлях, {"id": р["id"], "частина": к, "опис": відповідь.strip(), "ціна": ціна})


def погляд(р):
    """Контроль: та сама модель, те саме фото й той самий перелік частин, але одним викликом, без шматків."""
    шлях = ТУТ / "погляд" / f'{р["id"]}.json'
    if шлях.exists():
        return
    частини = ", ".join(т for к, т in ЧАСТИНИ[р["місце"]].items() if к != "fabric")
    try:
        відповідь, ціна = модель(фото(р["id"], 1000), ПОГЛЯД.format(вид=вид(р), частини=частини))
    except Exception as е:  # noqa: BLE001
        print("ЗБІЙ", р["id"], repr(е)[:300], flush=True)
        return
    записати(шлях, {"id": р["id"], "опис": відповідь.strip(), "ціна": ціна})


def з_кадром(річ_і_частина):
    """Друга рука: той самий шматок, але виклик бачить і весь кадр із рамкою — щоб знати, що чуже."""
    р, к, б = річ_і_частина
    шлях = ТУТ / "з_кадром" / f'{р["id"]}.{re.sub(r"[^a-zA-Z0-9]+", "-", к)}.json'
    if шлях.exists():
        return
    кадр = фото(р["id"], 1000)
    ImageDraw.Draw(кадр).rectangle([б[0] * кадр.width, б[1] * кадр.height, б[2] * кадр.width - 1, б[3] * кадр.height - 1], outline="red", width=4)
    try:
        відповідь, ціна = модель([кадр, шматок(фото(р["id"]), б)], З_КАДРОМ.format(вид=вид(р), частина=назва_частини(р, к)))
    except Exception as е:  # noqa: BLE001
        print("ЗБІЙ", р["id"], к, repr(е)[:300], flush=True)
        return
    записати(шлях, {"id": р["id"], "частина": к, "опис": відповідь.strip(), "ціна": ціна})


def зведення():
    """Запис речі: ціле й кожна частина своїм рядком; частина без рамки (чи зі шматком, де її не впізнали) — «не видно»."""
    with gzip.open(КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        чинні = {і.split("@")[0]: з.get("опис") for і, з in map(json.loads, потік)}
    текст, лічба = [], {"речей": len(РЕЧІ), "викликів": 0, "долари": 0.0, "рамок_частин": 0, "описаних": 0, "не_впізнано_в_шматку": 0, "не_впізнано_ціле": 0, "по_речах": {}}
    for р in РЕЧІ:
        б = json.loads((ТУТ / "рамки" / f'{р["id"]}.json').read_text(encoding="utf-8"))
        описи_ = [json.loads(ш.read_text(encoding="utf-8")) for ш in sorted((ТУТ / "описи").glob(f'{р["id"]}.*.json'))]
        by = {о["частина"]: о["опис"] for о in описи_}
        ціна = б["ціна"] + sum(о["ціна"] for о in описи_)
        нема = [к for к in ЧАСТИНИ[р["місце"]] if к not in б["рамки"]]
        порожні = [к for к, т in by.items() if т.strip().upper().startswith("NOT VISIBLE")]
        лічба["викликів"] += 1 + len(описи_)
        лічба["долари"] += ціна
        лічба["рамок_частин"] += len([к for к in б["рамки"] if к != "item"])
        лічба["описаних"] += len([к for к in by if к != "item" and к not in порожні])
        лічба["не_впізнано_в_шматку"] += len([к for к in порожні if к != "item"])
        лічба["не_впізнано_ціле"] += "item" in порожні
        лічба["по_речах"][р["id"]] = {"викликів": 1 + len(описи_), "долари": round(ціна, 4), "не_видно": нема + порожні}
        текст.append(f'## {р["id"]} — {вид(р)}\n')
        for к in (к for к in б["рамки"] if к in by and к not in порожні):
            текст.append(f'**{"ціле" if к == "item" else к}**: {" ".join(by[к].split())}\n')
        текст.append(f'**не видно**: {", ".join(нема + порожні) or "—"}\n')
        текст.append(f'**чинний опис**: {чинні.get(р["id"])}\n')
    n = len(РЕЧІ)
    лічба["на_річ"] = {"викликів": round(лічба["викликів"] / n, 1), "долари": round(лічба["долари"] / n, 4)}
    лічба["долари"] = round(лічба["долари"], 4)
    (ТУТ / "записи.md").write_text("\n".join(текст), encoding="utf-8")
    записати_тут = ТУТ / "лічба.json"
    записати_тут.write_text(json.dumps(лічба, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    крок = sys.argv[1]
    речі = РЕЧІ
    if len(sys.argv) > 2:
        речі = [р for р in РЕЧІ if р["id"] in sys.argv[2].split(",")]
    if крок == "рамки":
        with ThreadPoolExecutor(ПОТОКИ) as п:
            list(п.map(рамки, речі))
    elif крок == "малюнки":
        малюнки()
    elif крок == "погляд":
        with ThreadPoolExecutor(ПОТОКИ) as п:
            list(п.map(погляд, речі))
    elif крок == "зведення":
        зведення()
    elif крок in ("описи", "з_кадром"):
        черга = []
        for р in речі:
            б = json.loads((ТУТ / "рамки" / f'{р["id"]}.json').read_text())["рамки"]
            черга += [(р, к, в) for к, в in б.items() if крок == "описи" or к != "item"]
        with ThreadPoolExecutor(ПОТОКИ) as п:
            list(п.map(описи if крок == "описи" else з_кадром, черга))
