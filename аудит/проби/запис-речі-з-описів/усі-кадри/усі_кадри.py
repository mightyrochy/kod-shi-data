"""Проба «усі кадри» (#6473): ті самі способи, що в «разом», але модель і суддя бачать усі власні кадри речі, до п'яти.

Чинний запис писали з кількох кадрів, а «разом» міряло його одним — тут усі рівні. Речі — ohliad-koloru, від трьох кадрів,
з чинним записом у каталозі.
    архів — чинний запис;
    разом — сказане про саму річ в описі, прогалину дочитує модель, що бачить фото;
    фото  — контроль: усі ознаки, потрібні правилам, одразу з фото; двічі, щоб бачити сталість.

    python3 усі_кадри.py вибірка | (без нічого)
"""
import base64, gzip, io, json, os, random, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "разом"))
import разом as Р  # noqa: E402

П, О, З = Р.П, Р.О, Р.З
КОЛІР = П.КОРІНЬ / "ohliad-koloru"
КЛЮЧ = П.КОРІНЬ / "аудит/проби/річ_колір_огляд_людьми"
СКІЛЬКИ = {"сукня": 5, "верх": 5, "верхній_шар": 5, "низ": 4, "взуття": 5}
# про ці ознаки рядок обліку важить, лише коли він про саму річ, а не про її деталь
ЦІЛОЇ = {"print", "shine", "surface", "fit", "silhouette", "thickness", "drape", "length"}
ПИТАТИ = П.ПИТАТИ.replace("The caption names one item: {вид}.",
                          "The photos show one item from a shop card: {вид}.").replace("this photo itself shows",
                          "these photos themselves show").replace("out of the frame", "out of every frame")


def галереї():
    for н in (1, 2):
        ключ = json.loads((КЛЮЧ / f"ключ_sproba{н}.json").read_text(encoding="utf-8"))["речі"]
        for р in json.loads((КОЛІР / f"sets/sproba{н}.json").read_text(encoding="utf-8"))["речі"]:
            yield ключ[str(р["номер"])]["річ"].split("@")[0], р["галерея"][:5]


def жереб():
    кадри = {ід: г for ід, г in галереї() if len(г) >= 3}
    є = {}
    for ід, з in Р.архів():
        if ід in кадри and isinstance(з.get("місце"), str) and з["місце"] in СКІЛЬКИ and isinstance(з.get("опис"), str):
            є.setdefault(з["місце"], {})[ід] = {
                "id": ід, "місце": з["місце"], "вид": з["код"].get("kind") or з["місце"], "кадри": кадри[ід],
                "опис": з["опис"], "архів": {п: з["код"].get(п) for п in Р.ПОЛЯ[з["місце"]]}}
    кості = random.Random(64731)
    print({м: len(х) for м, х in є.items()})
    return [є[м][ід] for м, н in СКІЛЬКИ.items() for ід in кості.sample(sorted(є.get(м, {})), min(н, len(є.get(м, {}))))]


def фото(р):
    вихід = []
    for ф in р["кадри"]:
        знімок, буфер = П.Image.open(КОЛІР / "foto" / ф).convert("RGB"), io.BytesIO()
        знімок.save(буфер, "JPEG", quality=92)
        вихід.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                  "data": base64.b64encode(буфер.getvalue()).decode()}})
    return вихід


def модель(зображення, текст):
    r = subprocess.run(["claude", "-p", "--model", "claude-haiku-5-5", "--effort", "high", "--tools", "",
                        "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json",
                        "--output-format", "stream-json", "--verbose", "--system-prompt",
                        "You look at shop photos of clothing and report what they show."],
                       input=json.dumps({"type": "user", "message": {"role": "user", "content": [
                           *зображення, {"type": "text", "text": текст}]}}) + "\n",
                       capture_output=True, text=True, timeout=300, cwd="/tmp", check=False,
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        if рядок.startswith("{") and '"type":"result"' in рядок:
            о = json.loads(рядок)
            if not о.get("is_error"):
                return json.loads(re.search(r"\{.*\}", о["result"], re.S).group(0)), о.get("total_cost_usd") or 0
    raise RuntimeError(r.stdout[-300:] + r.stderr[-300:])


def один(р):
    шлях = ТУТ / "відповіді" / f'{р["id"]}.json'
    if шлях.exists():
        return
    вид = р["вид"] if isinstance(р["вид"], str) else (р["вид"].get("не_певний") or [р["місце"]])[0]
    поля, кадри = Р.ПОЛЯ[р["місце"]], фото(р)
    питання = ПИТАТИ.format(вид=вид, питання=З.кодбук_полів(поля))
    try:
        with ThreadPoolExecutor(3) as п:
            о, к1, к2 = п.submit(О.рука_облік, р), п.submit(модель, кадри, питання), п.submit(модель, кадри, питання)
            о, (к1, ц1), (к2, ц2) = о.result(), к1.result(), к2.result()
        сказане = {}
        for ч in о["рядки"] + о["дописано"]:
            if ч[2] in поля and ч[1] != "other" and (ч[1] == "whole" or ч[2] not in ЦІЛОЇ) and "hidden" not in json.dumps(ч[3]):
                сказане.setdefault(ч[2], []).append(ч)
        питати = [п for п in поля if п not in сказане or (
            п in ("neckline", "vamp") and not any("depth" in json.dumps(ч[3]) for ч in сказане[п]))]
        дописане, ц3 = модель(кадри, ПИТАТИ.format(вид=вид, питання=З.кодбук_полів(питати))) if питати else ({}, 0)
    except Exception as е:  # noqa: BLE001 — збій друкуємо, річ лишається без відповіді
        print("ЗБІЙ", р["id"], repr(е)[:300], flush=True)
        return
    шлях.parent.mkdir(exist_ok=True)
    шлях.write_text(json.dumps({"id": р["id"], "сказане": сказане, "питано": питати, "дописане": дописане, "фото": к1,
                                "фото-2": к2, "ціна": {"облік": о["ціна"], "прогалини": ц3, "фото": ц1, "фото-2": ц2}},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    т = time.time()
    if sys.argv[1:] == ["вибірка"]:
        речі = жереб()
        (ТУТ / "речі.json").write_text(json.dumps(речі, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print([(р["id"], р["місце"], р["вид"], len(р["кадри"])) for р in речі])
    else:
        with ThreadPoolExecutor(8) as п:
            list(п.map(один, json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))))
        print(round(time.time() - т), "с")
