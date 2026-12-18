"""Розмітка опису замість перекладу: модель лише розкладає слова опису за частинами речі, не тлумачачи.

Крок 1 (на річ): модель запису (Haiku) дістає готовий опис і для кожного рядка (рукави, виріз, довжина…) виписує
з опису дослівно ті слова, що про це кажуть. Кодів вона не ставить. Код перевіряє, що кожне виписане слово в описі є.
Крок 2 (на слово, раз на всю вибірку): усі різні виписані слова одного рядка дістають відповідь таблиці — один виклик
на рядок, не на річ. Те саме слово в усіх речах означає одне.
Крок 3: код ставить речі відповідь за її словами й рахує ту саму лічбу, що `грамотно.py`.

    python3 аудит/проби/запис-речі-з-описів/грамотно/розмітка.py розмітка   # -> розмітка/<ід>.json
    python3 аудит/проби/запис-речі-з-описів/грамотно/розмітка.py слова      # -> слова.json
    python3 аудит/проби/запис-речі-з-описів/грамотно/розмітка.py лічба      # -> розмітка-лічба.json
    python3 аудит/проби/запис-речі-з-описів/грамотно/розмітка.py код        # -> коди-з-розмітки/<ід>.json
    python3 аудит/проби/запис-речі-з-описів/грамотно/розмітка.py порівняння # -> порівняння.json
"""
import collections
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТЕКА = Path(__file__).resolve().parent
sys.path.insert(0, str(ТЕКА))
import грамотно  # noqa: E402

сестри = грамотно.сестри

ВЕРХНІ = """sleeves - whether it has sleeves and where they end on the arm
sleeve_cut - how the sleeves are shaped (volume, cuffs, how they are set in)
shoulders - whether the shoulders are covered, on straps or bare
neck - the shape and depth of the neck opening
collar - the collar or hood, if any
front - whether and how it opens or fastens down the front
fit - how close to the body it sits
length - where the hem ends on the body
waist - how the waist is shaped or marked
"""
НИЖНІ = """type - what kind of bottom it is
rise - where the waistband sits
leg - how wide the legs are and how they are shaped
length - where the hem ends on the body
fit - how close to the body it sits
waist - how the waistband is made
"""
СПІЛЬНІ = """make - what the fabric is or looks like (knit, weave, named fabric or material)
shiny - how much the surface shines
sheer - whether any part is see-through
pile - surface texture (smooth, ribbed, fuzzy, velvety and so on)
heavy - how thick or heavy the fabric looks
pattern - print or pattern, or that it is plain
colour - the colours of the item
decoration - anything applied or worked into it for looks: sequins, beads, lace, embroidery, ruffles, cutouts, fringe, bows, trims
slit - slits or vents
belt - the item's own belt, sash or tie
pockets - pockets
fastening - buttons, zips and other closures and where they are
absent - what the description says the sold item does not have
other - anything else the description says about the sold item that fits no line above
"""
ЗАПИТ = """You mark up a description of one clothing item. Someone looked at the shop's photos and wrote it. The sold item is {вид}.

For each line below, copy from the description the words that tell this about the sold item. Copy exactly, letter for letter; do not rephrase, shorten inside a fragment, translate or add anything. Copy only the few words that carry the fact, not whole sentences. Separate fragments go as separate strings. If the description says nothing for a line, give an empty list.

When the description says the item does not have something, copy those words together with the word that says no, and only to the line absent.

Words about other clothes worn with the item, the person, the photo, the background or a caption are copied nowhere.

LINES
{рядки}
Return raw JSON: {{"line": ["fragment", ...], ...}} with every line above, nothing else."""
ПИТАННЯ_СЛІВ = """Below are fragments copied from descriptions of clothing items ({вид}). Each fragment speaks about one thing: {про}. For each fragment, say which answer it means.

ANSWERS
{відповіді}
If a fragment alone does not settle the answer, give "unclear". If it clearly means that either of two neighbouring answers is possible, give both as a list.

Return raw JSON: {{"fragment": answer, ...}} with every fragment below as a key, copied exactly, nothing else."""


def рядки_місця(місце):
    return (НИЖНІ if місце == "низ" else ВЕРХНІ) + СПІЛЬНІ


def модель(запит, текст):
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": текст}]}},
                      ensure_ascii=False) + "\n"
    r = subprocess.run(["claude", "-p", "--model", "haiku", "--effort", "high", "--tools", "", "--strict-mcp-config",
                        "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                        "--verbose", "--system-prompt", запит],
                       input=вхід, capture_output=True, text=True, timeout=900, cwd="/tmp",
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        try:
            о = json.loads(рядок)
        except ValueError:
            continue
        if о.get("type") == "result" and not о.get("is_error"):
            знайдене = re.search(r"\{.*\}", о["result"], re.S)
            try:
                return json.loads(знайдене.group(0)), list(о.get("modelUsage", {}))
            except (ValueError, AttributeError):
                print("НЕ JSON", о["result"][:200])
                return None, None
    print("ЗБІЙ", r.stdout[-300:], r.stderr[-200:])
    return None, None


def розмітити(завдання):
    ід, місце, опис, вихід = завдання
    if вихід.exists():
        return
    відповідь, хто = модель(ЗАПИТ.format(вид=грамотно.ВИД[місце], рядки=рядки_місця(місце)), "Description:\n" + опис)
    if відповідь is not None:
        вихід.write_text(json.dumps({"ід": ід, "місце": місце, "розмітка": відповідь, "модель": хто},
                                    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def рядками(д):
    """Розкладений опис як текст: рядок — частина речі, далі її слова з опису."""
    return "\n".join(f"{рядок}: " + "; ".join(уривки) for рядок, уривки in д["розмітка"].items()
                     if isinstance(уривки, list) and уривки)


def закодувати(завдання):
    д, вихід = завдання
    if вихід.exists():
        return
    відповідь, хто = модель(грамотно.запит(д["місце"]),
                            "Description, already sorted by part of the item (words copied from the full text):\n"
                            + рядками(д))
    if відповідь is not None:
        вихід.write_text(json.dumps({"ід": д["ід"], "місце": д["місце"], "код": відповідь, "модель": хто},
                                    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def рівне(текст):
    return re.sub(r"\s+", " ", текст.lower().replace("’", "'")).strip(" .,;:")


def розмітки():
    вихід = {}
    for файл in sorted((ТЕКА / "розмітка").glob("*.json")):
        д = json.loads(файл.read_text(encoding="utf-8"))
        вихід[д["ід"]] = д
    return вихід


def уривки(д, рядок):
    значення = д["розмітка"].get(рядок) or []
    if isinstance(значення, str):
        значення = [значення]
    return [рівне(у) for у in значення if isinstance(у, str) and рівне(у)]


def означення(місце):
    """Рядок -> (про що, означення відповідей) з таблиці `грамотно.py`."""
    вихід = {}
    for шматок in re.finditer(r"^(\w+): ([^\n]+)\n((?:  [^\n]+\n)*)", грамотно.питання_місця(місце), re.M):
        вихід[шматок.group(1)] = шматок.group(2) + "\n" + шматок.group(3)
    return вихід


ГУРТИ = {"сукня": "сукня", "верх": "верх", "верхній_шар": "верх", "низ": "низ"}
ПРО = {"sleeves": "the sleeves", "shoulders": "the shoulders", "neck": "the neck opening", "collar": "the collar",
       "front": "how it opens down the front", "fit": "how close it sits to the body", "length": "where the hem ends",
       "type": "the kind of bottom", "rise": "where the waistband sits", "leg": "the legs", "make": "the fabric",
       "shiny": "how much the surface shines", "sheer": "whether it is see-through", "pile": "the surface texture",
       "heavy": "how thick or heavy the fabric is", "pattern": "the print or pattern"}


def слова(дані):
    """Словник вибірки: (гурт місця, рядок) -> {уривок: відповідь}. Один виклик на рядок."""
    набори = collections.defaultdict(set)
    for д in дані.values():
        гурт = ГУРТИ[д["місце"]]
        for рядок in ПРО:
            ключ = (гурт if рядок in ("length", "fit", "front", "neck", "collar", "sleeves", "shoulders") else
                    ("низ" if рядок in ("type", "rise", "leg") else "усе"), рядок)
            if рядок in означення(д["місце"]):
                набори[ключ].update(уривки(д, рядок))
    місце_гурту = {"сукня": "сукня", "верх": "верх", "низ": "низ", "усе": "сукня"}
    вид_гурту = {"сукня": "dresses and jumpsuits", "верх": "tops and outer layers", "низ": "trousers, shorts and skirts",
                 "усе": "any kind"}

    def один(пара):
        (гурт, рядок), набір = пара
        if not набір:
            return (гурт, рядок), {}
        запит = ПИТАННЯ_СЛІВ.format(вид=вид_гурту[гурт], про=ПРО[рядок], відповіді=означення(місце_гурту[гурт])[рядок])
        відповідь, _ = модель(запит, "\n".join(sorted(набір)))
        return (гурт, рядок), відповідь or {}

    with ThreadPoolExecutor(8) as гурт:
        return {f"{г}|{р}": {рівне(к): з for к, з in в.items()} for (г, р), в in гурт.map(один, sorted(набори.items()))}


def ключ_слів(місце, рядок):
    if рядок in ("length", "fit", "front", "neck", "collar", "sleeves", "shoulders"):
        return f"{ГУРТИ[місце]}|{рядок}"
    return f"низ|{рядок}" if рядок in ("type", "rise", "leg") else f"усе|{рядок}"


def відповідь_речі(д, рядок, словник):
    """Множина відповідей за словами речі; None — слів нема або жодне не вирішує."""
    множина = set()
    for у in уривки(д, рядок):
        значення = словник.get(ключ_слів(д["місце"], рядок), {}).get(у)
        for з in ([значення] if isinstance(значення, str) else значення or []):
            if isinstance(з, str) and з != "unclear":
                множина.add(з)
    return множина or None


ЗАПЕРЕЧЕННЯ = re.compile(r"\b(no|without|not|n't|nor|neither|lacks?|absent|free of)\b")
МЕЖА = re.compile(r"[;:]|, (?:and|but|which|so|while|with)\b| but | and (?:the|it|a)\b")


def без_заперечення(запис, дані):
    знайдені = []
    for ід, д in дані.items():
        for речення in re.split(r"(?<=[.!?])\s+", запис[ід]["опис"]):
            текст = рівне(речення)
            for рядок in д["розмітка"]:
                if рядок == "absent":
                    continue
                for у in уривки(д, рядок):
                    if len(у) > 3 and у in текст:
                        перед = МЕЖА.split(текст[:текст.index(у)])[-1]
                        if ЗАПЕРЕЧЕННЯ.search(перед) and not ЗАПЕРЕЧЕННЯ.search(у):
                            знайдені.append([ід, рядок, у])
    return знайдені


ОЗДОБА_СЛОВА = {"sequins_or_beads": r"sequin|bead|paillette|rhinestone|crystal", "lace": r"\blace", "embroidery": r"embroider",
                "ruffles": r"ruffl|frill|flounce", "cutouts": r"cut-?out"}


def лічба(вибране, запис, дані, словник):
    вихід = {"розмічено": len(дані)}
    # 1. Чи виписане дослівне.
    усіх = дослівних = 0
    недослівні = []
    for ід, д in дані.items():
        опис = рівне(запис[ід]["опис"])
        for рядок in д["розмітка"]:
            for у in уривки(д, рядок):
                усіх += 1
                if у in опис:
                    дослівних += 1
                elif len(недослівні) < 40:
                    недослівні.append([ід, рядок, у])
    вихід["уривків"] = усіх
    вихід["із них дослівно є в описі"] = дослівних
    вихід["недослівні (до 40)"] = недослівні
    # 2. Скільки речень опису зачеплено хоч одним уривком.
    речень = зачеплених = 0
    незачеплені = []
    for ід, д in дані.items():
        усі_уривки = [у for рядок in д["розмітка"] for у in уривки(д, рядок)]
        for речення in re.split(r"(?<=[.!?])\s+", запис[ід]["опис"]):
            if len(речення) < 15:
                continue
            речень += 1
            if any(у in рівне(речення) for у in усі_уривки):
                зачеплених += 1
            else:
                незачеплені.append([ід, речення])
    вихід["речень в описах"] = речень
    вихід["речень, з яких щось виписано"] = зачеплених
    вихід["речення, з яких нічого не виписано"] = незачеплені
    # 2а. Уривки, що стоять у реченні після заперечення, а самі його не несуть (поза рядком absent).
    вихід["уривки, що втратили заперечення"] = без_заперечення(запис, дані)
    # 3. Слова: скільки різних і скільки без відповіді.
    вихід["слова"] = {ключ: {"різних уривків": len(набір),
                             "не вирішують": sum(1 for з in набір.values() if з == "unclear")}
                      for ключ, набір in словник.items()}
    # 4. Сестри.
    таблиця = {}
    for рядок in ПРО:
        лік = collections.Counter()
        різні = []
        for а, б in вибране["пари"]:
            if а not in дані or б not in дані or рядок not in означення(дані[а]["місце"]):
                continue
            яке_а, яке_б = відповідь_речі(дані[а], рядок, словник), відповідь_речі(дані[б], рядок, словник)
            if яке_а is None and яке_б is None:
                лік["обидві мовчать"] += 1
            elif яке_а is None or яке_б is None:
                лік["одна мовчить"] += 1
            elif яке_а & яке_б:
                лік["згода"] += 1
            else:
                лік["різні"] += 1
                різні.append([[а, уривки(дані[а], рядок), sorted(яке_а)], [б, уривки(дані[б], рядок), sorted(яке_б)]])
        таблиця[рядок] = {"лік": dict(лік), "різні": різні}
    вихід["сестри"] = таблиця
    разом = collections.Counter()
    for рядок, значення in таблиця.items():
        if рядок in грамотно.ЧИННИЙ or рядок == "length":
            разом.update(значення["лік"])
    вихід["разом по питаннях, де є чинний код"] = dict(разом)
    # 5. Паєтки й рукав.
    паєтки = {ід: уривки(дані[ід], "decoration") + уривки(дані[ід], "make") + уривки(дані[ід], "shiny")
              + уривки(дані[ід], "other") for ід in вибране["паєтки"] if ід in дані}
    вихід["паєтки"] = {"речей": len(паєтки),
                       "слово про паєтки виписано": sum(bool(re.search(ОЗДОБА_СЛОВА["sequins_or_beads"], " ".join(у)))
                                                        for у in паєтки.values()),
                       "без слова": {ід: у for ід, у in паєтки.items()
                                     if not re.search(ОЗДОБА_СЛОВА["sequins_or_beads"], " ".join(у))}}
    рукав = {ід: [уривки(дані[ід], "sleeves"), sorted(відповідь_речі(дані[ід], "sleeves", словник) or [])]
             for ід in вибране["рукав"] if ід in дані}
    вихід["рукав"] = {"речей": len(рукав), "short": sum(з[1] == ["short"] for з in рукав.values()), "відповіді": рукав}
    return вихід


def порівняння(вибране):
    """Відповіді таблиці двома шляхами: прямо з опису (`коди/`) і з розкладеного опису (`коди-з-розмітки/`)."""
    def коди(тека):
        вихід = {}
        for файл in (ТЕКА / тека).glob("*.json"):
            д = json.loads(файл.read_text(encoding="utf-8"))
            вихід[д["ід"]] = д["код"]
        return вихід

    def стан(а, б):
        а, б = грамотно.відповідь(а), грамотно.відповідь(б)
        if а is None and б is None:
            return "обидві мовчать"
        if а is None or б is None:
            return "одна мовчить"
        return "згода" if а & б else "різні"

    прямо, з_рядків = коди("коди"), коди("коди-з-розмітки")
    порівнювані = set(грамотно.ЧИННИЙ) | {"length"}
    вихід = {}
    for назва, набір in (("прямо з опису", прямо), ("з розкладеного опису", з_рядків)):
        лік = collections.Counter()
        for а, б in вибране["пари"]:
            for питання in ПРО:
                if питання in порівнювані and питання in набір[а] and питання in набір[б]:
                    лік[стан(набір[а][питання], набір[б][питання])] += 1
        вихід["сестри, " + назва] = dict(лік)
    лік = collections.Counter()
    оздоба = collections.Counter()
    for ід in прямо:
        for питання in ПРО:
            if питання in прямо[ід] and питання in з_рядків.get(ід, {}):
                лік[стан(прямо[ід][питання], з_рядків[ід][питання])] += 1
        for назва in грамотно.ОЗДОБА:
            оздоба[f'{"є" if прямо[ід].get(назва) == "yes" else "нема"} / '
                   f'{"є" if з_рядків.get(ід, {}).get(назва) == "yes" else "нема"}'] += 1
    вихід["та сама річ двома шляхами"] = dict(лік)
    вихід["оздоба: прямо / з розкладеного"] = dict(оздоба)
    вихід["паєтки з розкладеного"] = sum(з_рядків[ід].get("sequins_or_beads") == "yes" for ід in вибране["паєтки"])
    вихід["короткий рукав з розкладеного"] = sum(з_рядків[ід].get("sleeves") == "short" for ід in вибране["рукав"])
    return вихід


def головна(дія):
    _, запис = сестри.каталог()
    вибране = json.loads((ТЕКА / "вибірка.json").read_text(encoding="utf-8"))
    if дія == "розмітка":
        (ТЕКА / "розмітка").mkdir(exist_ok=True)
        завдання = [(ід, запис[ід]["місце"], запис[ід]["опис"], ТЕКА / "розмітка" / f"{ід}.json")
                    for ід in грамотно.усі_речі(вибране) if запис[ід]["місце"] in грамотно.ВИД and запис[ід].get("опис")]
        with ThreadPoolExecutor(8) as гурт:
            list(гурт.map(розмітити, завдання))
        print(len(list((ТЕКА / "розмітка").glob("*.json"))), "із", len(завдання))
    elif дія == "код":
        (ТЕКА / "коди-з-розмітки").mkdir(exist_ok=True)
        завдання = [(д, ТЕКА / "коди-з-розмітки" / f"{ід}.json") for ід, д in розмітки().items()]
        with ThreadPoolExecutor(8) as гурт:
            list(гурт.map(закодувати, завдання))
        print(len(list((ТЕКА / "коди-з-розмітки").glob("*.json"))), "із", len(завдання))
    elif дія == "слова":
        словник = слова(розмітки())
        (ТЕКА / "слова.json").write_text(json.dumps(словник, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                                         encoding="utf-8")
        print({ключ: len(набір) for ключ, набір in словник.items()})
    elif дія == "лічба":
        словник = json.loads((ТЕКА / "слова.json").read_text(encoding="utf-8"))
        вихід = лічба(вибране, запис, розмітки(), словник)
        (ТЕКА / "розмітка-лічба.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n",
                                                  encoding="utf-8")
        короткий = {к: з for к, з in вихід.items() if к not in ("речення, з яких нічого не виписано", "сестри",
                                                                 "недослівні (до 40)",
                                                                 "уривки, що втратили заперечення")}
        print("втратили заперечення:", len(вихід["уривки, що втратили заперечення"]))
        print(json.dumps(короткий, ensure_ascii=False, indent=1))
        for рядок, значення in вихід["сестри"].items():
            print(рядок, значення["лік"])
    elif дія == "порівняння":
        вихід = порівняння(вибране)
        (ТЕКА / "порівняння.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(вихід, ensure_ascii=False, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    головна(sys.argv[1] if len(sys.argv) > 1 else "")
