"""Проба «облік» (#6473): кожне твердження опису лягає в запис зі своїм власником, а код бачить, що лишилось незаписаним.

Дві руки на тих самих готових описах, без фото, одна модель і одне зусилля:
  чинна — запит продукту `ядро.запис.підказка_кодування`: модель відповідає на кожне питання таблиці;
  облік — модель іде за описом: на кожне сказане — рядок «слова опису буква в букву, частина речі, поле, значення».
          Слів, яких нема в жодному рядку, код не тлумачить: повертає їх моделі один раз — записати чи назвати порожніми.

    python3 облік.py вибірка            # жереб -> вибірка.json
    python3 облік.py чинна|облік вдруге # друге читання 24 речей -> відповіді/<рука>-2/
    python3 облік.py чинна|облік [ід,…] # виклики моделі за підпискою -> відповіді/<рука>/<ід>.json; готові пропускає
"""
import gzip, json, os, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
sys.path[:0] = [str(КОРІНЬ / "джерела"), str(ТУТ), str(ТУТ.parent / "кодування")]
from ядро import запис as З  # noqa: E402
import контроль, лава  # noqa: E402

МОДЕЛЬ, ЗУСИЛЛЯ = "claude-haiku-5-5", "high"
ЖЕРЕБ = {"сукня": 12, "верх": 12, "верхній_шар": 8, "низ": 8, "взуття": 8}

ЗАПИТ = """You file a garment description into a record for a styling app. You get the description, written by someone who looked at the photos; you do not see the photos. Below is a codebook of fields.

Go through the description from the first word to the last and file everything it says about the item. One line per single fact:
["exact words", "owner", "field", value]
- exact words: copied from the description letter for letter, as short as carries the fact;
- owner: "whole" when the fact is about the item itself or its main body; otherwise the part it is about, in the description's words ("collar", "sole", "left sleeve", "trousers"); "other" when it is about anything that is not the item being described (another garment, the model, the background, the photo);
- field: the codebook field that asks about this, or "-" when none does;
- value: the codebook value whose definition fits, in the form the codebook asks for, "none" when the description says the feature is absent, "hidden" when it says it cannot be seen; for "-" repeat the fact in a few words. If two values fit, {"uncertain": [first, second]}.
One phrase may give several lines. File only what is said or what the words necessarily mean; about anything the description does not mention, write nothing.

Return only a JSON array of these lines."""

ЗАЛИШОК = """These words of the description are not in any line yet: {}

For each that states something about the item, return the missing lines in the same form. Words that state nothing need no line. Return only a JSON array, [] if nothing is missing."""

СЛУЖБОВІ = set("""a an the and or but of in on at to from with without by for as is are was be it its this that these those there
which who has have had no not into over under up down out than then so very also both each one two three while where when
item""".split())


def жереб():
    речі = {}
    with gzip.open(КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, з = json.loads(рядок)
            if isinstance(з.get("місце"), str) and з["місце"] in ЖЕРЕБ and isinstance(з.get("опис"), str):
                речі.setdefault(з["місце"], []).append({"id": ід.split("@")[0], "місце": з["місце"], "опис": з["опис"]})
    кості = random.Random(6473)
    return [р for місце, скільки in ЖЕРЕБ.items() for р in кості.sample(речі[місце], скільки)]


def усі():
    речі = json.loads((ТУТ / "вибірка.json").read_text(encoding="utf-8"))
    return речі + [{"id": ід, "місце": м, "опис": о, "правда": п} for ід, м, о, п in контроль.тексти()]


def модель(система, репліки):
    """Один виклик; `репліки` — розмова однією реплікою користувача (попередні відповіді вкладено в неї)."""
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": репліки}]}},
                      ensure_ascii=False) + "\n"
    r = subprocess.run(["claude", "-p", "--model", МОДЕЛЬ, "--effort", ЗУСИЛЛЯ, "--tools", "", "--strict-mcp-config",
                        "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                        "--verbose", "--system-prompt", система], input=вхід, capture_output=True, text=True, timeout=900,
                       cwd="/tmp", env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        try:
            о = json.loads(рядок)
        except ValueError:
            continue
        if о.get("type") == "result" and not о.get("is_error"):
            return о["result"], о.get("total_cost_usd") or 0, list(о.get("modelUsage", {}))
    raise RuntimeError(r.stdout[-300:] + r.stderr[-300:])


def рядки(текст):
    м = re.search(r"\[.*\]", текст, re.S)
    try:
        return [р for р in json.loads(м.group(0)) if isinstance(р, list) and len(р) == 4]
    except (AttributeError, ValueError):
        return None


def непокрите(опис, записано):
    """Змістові слова опису, яких не торкається жодна цитата, — уривками, як вони стоять. Код слів не тлумачить."""
    взято = [False] * len(опис)
    for р in записано:
        for м in re.finditer(re.escape(str(р[0])), опис, re.I):
            взято[м.start():м.end()] = [True] * (м.end() - м.start())
    уривки, поточний = [], []
    for м in re.finditer(r"[A-Za-z][\w'-]*|[.;,]", опис):
        if м.group() in ".;,":
            if поточний:
                уривки.append(" ".join(поточний))
            поточний = []
        elif not взято[м.start()] and м.group().lower() not in СЛУЖБОВІ:
            поточний.append(м.group())
    return уривки + ([" ".join(поточний)] if поточний else [])


def рука_облік(р):
    система = ЗАПИТ + "\n\n=== CODEBOOK ===\n" + З.кодбук(None if р["місце"] == "комплект" else р["місце"])
    текст, ціна, хто = модель(система, "Description:\n" + р["опис"])
    перше = рядки(текст)
    if перше is None:
        return {"сире": текст, "ціна": ціна, "модель": хто}
    лишилось = непокрите(р["опис"], перше)
    друге, текст2 = [], None
    if лишилось:
        текст2, ц2, _ = модель(система, "Description:\n" + р["опис"] + "\n\nLines filed so far:\n" +
                               json.dumps(перше, ensure_ascii=False) + "\n\n" +
                               ЗАЛИШОК.format(json.dumps(лишилось, ensure_ascii=False)))
        друге, ціна = рядки(текст2) or [], ціна + ц2
    return {"рядки": перше, "непокрите": лишилось, "дописано": друге, "ціна": ціна, "модель": хто}


def рука_чинна(р):
    місце = р["місце"]
    текст, ціна, хто = модель("You code garment descriptions.", З.підказка_кодування(р["опис"], місце))
    частини = None
    if місце == "комплект":
        набір = З.з_опису(р["опис"], текст, місце)["код"].get("parts")
        набір = набір if isinstance(набір, list) else []
        частини = []
        for н, ч in enumerate(набір, 1):
            т, ц, _ = модель("You code garment descriptions.",
                             З.підказка_кодування(р["опис"], ч.get("slot"), частина=(ч.get("kind"), н, len(набір))))
            частини.append({"kind": ч.get("kind"), "код": З.з_опису(р["опис"], т, ч.get("slot"), частина=True)["код"]})
            ціна += ц
    з = З.з_опису(р["опис"], текст, місце)
    return {"сире": текст, "код": з["код"], "причини": з.get("причини"), "підстави": (з.get("слова") or {}).get("basis"),
            "частини": частини, "ціна": ціна, "модель": хто}


def зробити(рука, р, раз=""):
    шлях = ТУТ / "відповіді" / (рука + раз) / f'{р["id"]}.json'
    if шлях.exists():
        return
    try:
        в = {"чинна": рука_чинна, "облік": рука_облік}[рука](р)
    except Exception as е:  # noqa: BLE001 — збій виклику друкуємо, річ лишається без відповіді
        print("ЗБІЙ", рука, р["id"], repr(е)[:400], flush=True)
        return
    шлях.parent.mkdir(parents=True, exist_ok=True)
    шлях.write_text(json.dumps({"id": р["id"], **в}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "вибірка":
        (ТУТ / "вибірка.json").write_text(json.dumps(жереб(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    else:
        раз = "-2" if sys.argv[2:] == ["вдруге"] else ""  # друге читання кожної другої справжньої речі
        речі = [р for р in усі() if "правда" not in р][::2] if раз else [
            р for р in усі() if len(sys.argv) < 3 or р["id"] in sys.argv[2].split(",")]
        with ThreadPoolExecutor(int(os.environ.get("НИТОК", 12))) as п:
            list(п.map(lambda р: зробити(sys.argv[1], р, раз), речі))
