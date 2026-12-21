"""Проба «впізнання» (#6473): чи знайде пропуски опису читач, який має відрізнити річ від найближчих сусідів каталогу.

Руки, усі на тих самих 32 речах і готових описах каталогу:
  вибір    — проста будова: модель бачить фото й 8 описів (свій і 7 сусідів) і вибирає. Опис цілий, далі — лише перше
             речення кожного: чи впізнають річ, з опису якої майже все викинуто;
  сусіди   — читач без фото: опис речі проти 6 сусідів; що сусід каже, а опис речі лишає відкритим -> питання без
             значення -> модель із фото дописує речення або «не видно». Друге коло — із шістьма наступними сусідами;
  двійники — те саме без сусідів: читач сам уявляє різні речі, які підходять під кожне слово опису;
  поруч    — те саме одним викликом: модель бачить фото, опис і шістьох сусідів і дописує те, що сусіди про себе
             кажуть, а опис речі — ні;
  допиши   — для порівняння, без впізнання й сусідів: модель із фото й описом дописує, чого бракує.
  дім, пастки — грубий замінник фото з телефона; «сусід», який є другим читанням тієї самої речі.

    python3 впізнання.py сусідство                 # найближчі сусіди за словами опису -> речі.json
    python3 впізнання.py вибір|сусіди|двійники|поруч|допиши|пастки|дім [ід,…]   # -> відповіді/<рука>/<ід>.json
"""
import base64, collections, gzip, io, json, math, os, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageEnhance

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
ФОТО = КОРІНЬ / "ohliad-zapysu" / "foto"
КАТАЛОГ = КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz"

ЧИТАЧ = "You compare written descriptions of clothing. You never see photos."
ОКО = "You look at shop photos of clothing and report what they show."

ВИБРАТИ = """The photo shows one {вид} (other things in the frame do not count). Exactly one of these descriptions was written about it, the others are about similar items. Which one?

{описи}

Return only raw JSON {{"pick": number, "second": number of the next best, "why": the few words of the picked description that decided}}"""

ВІДКРИТЕ = """Return only raw JSON {{{ще}"open": [{{"place": the part of the item, "property": what about it is not settled, named neutrally, without any value or guess{звідки}}}]}}. At most 10 entries, those that change the look of the item most come first; [] when nothing is left open."""

СУСІДИ = """A person will stand in front of seven real items of clothing, all {вид}: item A and six others. They hold only the description of A and must point at A. Below are the description of A and the descriptions of the six others, each written by someone who saw that item.

=== A ===
{опис}

{сусіди}

First, for each of the six: which words of A's description rule it out? If none do, "none".
Then: what does a description of one of the six state about how that item looks, on which the description of A is silent or too vague, so that the person could not use it to tell A apart? Leave out what A's description settles in any words, and what no eye could see (composition, size, brand, price, occasion).

""" + ВІДКРИТЕ.format(ще='"ruled_out": {"1": words of A or "none", …}, ', звідки=', "from": number of the item, "words": its words').replace("{", "{{").replace("}", "}}")

ДВІЙНИКИ = """Below is a description of one real item of clothing ({вид}).

=== A ===
{опис}

Imagine several items that each fit every word of this description and still look plainly different when they hang side by side. On what do they differ? Name each part and property that the description leaves open. Leave out what the description settles in any words, and what no eye could see (composition, size, brand, price, occasion).

""" + ВІДКРИТЕ.format(ще="", звідки="").replace("{", "{{").replace("}", "}}")

ПОРУЧ = """The photo shows an item of clothing: {вид}. Its description so far:

=== A ===
{опис}

Six other items of the same kind, each described by someone who saw that item; you do not see them:

{сусіди}

A person who holds only the description of A must be able to tell A from those six. Find the points which a description of one of the six settles about how its item looks and the description of A does not. At each such point look at A in the photo and add one plain sentence saying how it is on A, also when A simply has no such thing. The six tell you where to look, never what is there. Skip a point that is out of the frame, covered, turned away, in darkness or too small to tell. Up to 10 sentences, those that change the look of the item most first. Return only raw JSON {{"1": {{"seen": what the photo itself shows there, "line": sentence}}, …}}, {{}} when nothing is missing."""

ДОПИСАТИ = """The photo shows an item of clothing: {вид}. Its description so far:

{опис}

The description leaves these points open:
{точки}

For each point look at that place on this item in the photo. "seen": in a few words, what the photo itself shows there. "line": one plain sentence that adds the answer to the description. When the place is out of the frame, covered, turned away, in darkness or too small to tell, the line is "not visible"; that is a full answer, and a guess from what such items usually look like is a wrong one. Return only raw JSON {{number: {{"seen": words, "line": sentence}}}}."""

ДОПИШИ = """The photo shows an item of clothing: {вид}. Its description so far:

{опис}

What does the photo show about this item that the description does not say? Add up to 10 plain sentences, one property each, those that change the look of the item most first. Write only what the photo itself shows, no guesses from what such items usually look like. Return only raw JSON {{"1": {{"seen": words, "line": sentence}}, …}}, {{}} when nothing is missing."""

ОПИСАТИ = """Describe the {вид} in this photo in detail in English. A stylist will choose from your words without seeing the image. Write only about the item: not the background, model, pose, lighting or other items worn with it. Say when something about the item is uncertain or hidden. Return only raw JSON {{"description": text}}."""


def модель(текст, зображення=None):
    вміст = [{"type": "text", "text": текст}]
    if зображення:
        вміст.insert(0, {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": зображення}})
    r = subprocess.run(["claude", "-p", "--model", "claude-haiku-5-5", "--effort", "high", "--tools", "",
                        "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json",
                        "--output-format", "stream-json", "--verbose", "--system-prompt", ОКО if зображення else ЧИТАЧ],
                       input=json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}) + "\n",
                       capture_output=True, text=True, timeout=300, cwd="/tmp", check=False,
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        if рядок.startswith("{") and '"type":"result"' in рядок:
            о = json.loads(рядок)
            if not о.get("is_error"):
                return json.loads(re.search(r"\{.*\}", о["result"], re.S).group(0)), о.get("total_cost_usd") or 0
    raise RuntimeError(r.stdout[-400:] + r.stderr[-300:])


def фото(ід, дім=False, чорна=False):
    знімок = Image.open(ФОТО / f"{ід}.jpg").convert("RGB")
    if дім:   # грубий замінник телефона: темно, криво, дрібно, стиснуто
        знімок = ImageEnhance.Brightness(знімок.rotate(5, expand=True)).enhance(0.55).resize(
            (int(знімок.width * 0.7), int(знімок.height * 0.7)))
    if чорна:
        знімок = ImageEnhance.Brightness(знімок.convert("L").convert("RGB")).enhance(0.13)
    буфер = io.BytesIO()
    знімок.save(буфер, "JPEG", quality=40 if дім else 92)
    return base64.b64encode(буфер.getvalue()).decode()


# ------------------------------------------------------------------ сусіди: найближчі за словами опису, з інших крамниць
def слова(текст):
    return re.findall(r"[a-z]{3,}", текст.lower())


class Каталог:
    def __init__(я):
        я.р, част = [], collections.Counter()
        for рядок in gzip.open(КАТАЛОГ, "rt", encoding="utf-8"):
            ід, з = json.loads(рядок)
            if isinstance(з.get("опис"), str) and isinstance(з.get("місце"), str):
                вид = з["код"].get("kind")
                я.р.append((ід, з["місце"], вид if isinstance(вид, str) else "", з["опис"], collections.Counter(слова(з["опис"]))))
                част.update(set(я.р[-1][4]))
        я.вага = {с: math.log(len(я.р) / к) for с, к in част.items()}

    def вектор(я, к):
        в = {с: (1 + math.log(n)) * я.вага.get(с, 0) for с, n in к.items()}
        д = math.sqrt(sum(х * х for х in в.values())) or 1
        return {с: х / д for с, х in в.items()}

    def сусіди(я, опис, місце, вид, крамниця, скільки):
        мій = я.вектор(collections.Counter(слова(опис)))
        оцінки = []
        for ід, м, в, о, к in я.р:
            if м == місце and в == вид and not ід.endswith("@" + крамниця) and о != опис:
                т = я.вектор(к)
                оцінки.append((sum(х * т.get(с, 0) for с, х in мій.items()), ід, о))
        оцінки.sort(reverse=True)
        вихід, бачені = [], set()
        for б, ід, о in оцінки:
            if о[:80] not in бачені:
                бачені.add(о[:80]); вихід.append({"id": ід, "близькість": round(б, 3), "опис": о})
        return вихід[:скільки]


def сусідство():
    к = Каталог()
    за_ід = {ід.split("@")[0]: (ід, м, в, о) for ід, м, в, о, _ in к.р}
    вихід = []
    for р in json.loads((ТУТ.parent / "повернення" / "речі.json").read_text(encoding="utf-8")):
        ід, м, в, о = за_ід[р["id"]]
        вид = в or (р["вид"] if isinstance(р["вид"], str) else р["вид"]["не_певний"][0])
        вихід.append({"id": р["id"], "місце": м, "вид": вид.replace("_", " "), "опис": о,
                      "сусіди": к.сусіди(о, м, в, ід.split("@")[1], 12)})
    (ТУТ / "речі.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ руки
def перше_речення(т):
    т = re.sub(r"^.*?caption[^.]*\.\s*", "", т, count=1) if "caption" in т.split(".")[0] else т
    return re.split(r"(?<=[a-z)])\.\s", т, maxsplit=1)[0] + "."


def вибір(р):
    вих, ціна = {}, 0
    for назва, стисло in (("цілий", lambda т: т), ("речення", перше_речення)):
        ряд = [("свій", р["опис"])] + [(с["id"], с["опис"]) for с in р["сусіди"][:7]]
        random.Random(р["id"]).shuffle(ряд)
        описи = "\n\n".join(f"[{н}] {стисло(о)}" for н, (_, о) in enumerate(ряд, 1))
        в, ц = модель(ВИБРАТИ.format(вид=р["вид"], описи=описи), фото(р["id"]))
        ціна += ц
        вих[назва] = {"вибрано": ряд[int(в["pick"]) - 1][0] if в.get("pick") else None, "друге": в.get("second"), "чому": в.get("why"),
                      "свій": стисло(р["опис"]) if назва == "речення" else None}
    return {**вих, "ціна": ціна, "виклики": 2}


def дописати(р, опис, відкрите, знімок):
    точки = "\n".join(f"{н}. {т['place']}: {т['property']}" for н, т in enumerate(відкрите, 1))
    в, ц = модель(ДОПИСАТИ.format(вид=р["вид"], опис=опис, точки=точки), знімок)
    for н, т in enumerate(відкрите, 1):
        т.update({к: (в.get(str(н)) or {}).get(к) for к in ("seen", "line")})
    return ц


НЕ_ВИДНО = re.compile(r"not visible|cannot be|can't be|can not be|hard to (tell|confirm)|not (be )?determin|too small|unclear", re.I)


def додати(опис, відкрите):
    рядки = [т["line"] for т in відкрите if т.get("line") and not НЕ_ВИДНО.search(т["line"])]
    return опис + ("\n\n" + " ".join(рядки) if рядки else "")


def коло(р, запитати, кіл, знімок=None):
    знімок = знімок or фото(р["id"])
    опис, кола, ціна, викликів = р["опис"], [], 0, 0
    for н in range(кіл):
        в, ц = модель(запитати(опис, н))
        ціна, викликів = ціна + ц, викликів + 1
        відкрите = [т for т in в.get("open", []) if isinstance(т, dict)]
        кола.append({"виключено": в.get("ruled_out"), "відкрите": відкрите})
        if not відкрите:
            break
        ціна, викликів = ціна + дописати(р, опис, відкрите, знімок), викликів + 1
        опис = додати(опис, відкрите)
    return {"кола": кола, "опис_після": опис, "ціна": ціна, "виклики": викликів}


def _ряд(сусіди):
    return "\n\n".join(f"=== {н} ===\n{с['опис']}" for н, с in enumerate(сусіди, 1))


def сусіди(р):
    return коло(р, lambda о, н: СУСІДИ.format(вид=р["вид"], опис=о, сусіди=_ряд(р["сусіди"][6 * н:6 * н + 6])), 2)


def двійники(р):
    return коло(р, lambda о, н: ДВІЙНИКИ.format(вид=р["вид"], опис=о), 1)


def поруч(р):
    в, ц = модель(ПОРУЧ.format(вид=р["вид"], опис=р["опис"], сусіди=_ряд(р["сусіди"][:6])), фото(р["id"]))
    return {"кола": [{"відкрите": [т for т in в.values() if isinstance(т, dict)]}], "ціна": ц, "виклики": 1}


def допиши(р):
    в, ц = модель(ДОПИШИ.format(вид=р["вид"], опис=р["опис"]), фото(р["id"]))
    return {"кола": [{"відкрите": [т for т in в.values() if isinstance(т, dict)]}], "ціна": ц, "виклики": 1}


def дім(р):
    знімок = фото(р["id"], дім=True)
    в, ц = модель(ОПИСАТИ.format(вид=р["вид"]), знімок)
    свій = dict(р, опис=в["description"])
    вих = коло(свій, lambda о, н: СУСІДИ.format(вид=р["вид"], опис=о, сусіди=_ряд(р["сусіди"][:6])), 1, знімок)
    return {**вих, "опис": в["description"], "ціна": вих["ціна"] + ц, "виклики": вих["виклики"] + 1}


def пастки(р):
    """«Сусід» — друге читання тієї самої речі: відрізнити її неможливо, і читач мусить це сказати."""
    в, ц = модель(ОПИСАТИ.format(вид=р["вид"]), фото(р["id"]))
    ряд = р["сусіди"][:5] + [{"опис": в["description"]}]
    к, ц2 = модель(СУСІДИ.format(вид=р["вид"], опис=р["опис"], сусіди=_ряд(ряд)))
    return {"друге_читання": в["description"], "виключено": к.get("ruled_out"),
            "відкрите": [т for т in к.get("open", [])], "ціна": ц + ц2, "виклики": 2}


def один(рука, р):
    шлях = ТУТ / "відповіді" / рука / f'{р["id"]}.json'
    if шлях.exists():
        return
    try:
        в = globals()[рука](р)
    except Exception as е:  # noqa: BLE001 — збій друкуємо, річ лишається без відповіді
        print("ЗБІЙ", рука, р["id"], repr(е)[:500], flush=True)
        return
    шлях.parent.mkdir(parents=True, exist_ok=True)
    шлях.write_text(json.dumps({"id": р["id"], **в}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "сусідство":
        сусідство()
        raise SystemExit
    речі = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    if len(sys.argv) > 2:
        речі = [р for р in речі if р["id"] in sys.argv[2].split(",")]
    with ThreadPoolExecutor(6) as п:
        list(п.map(lambda з: один(*з), [(рука, р) for рука in sys.argv[1].split(",") for р in речі]))
