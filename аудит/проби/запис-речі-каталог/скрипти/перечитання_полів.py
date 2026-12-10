#!/usr/bin/env python3
"""Перечитання полів запису каталогу Haiku (наряд #5787, крок #5657): `dressiness` (з `dressiness_basis`) — для кожної речі
файла записів і кожної частини комплекту; `kind` — для двох груп (А: вид поза переліком; Б: опис називає брошку чи прикрасу
для волосся, а місце інше). Один виклик `claude -p` (підписка, мосту й кредитів нема) на одиницю: річ, частину, вид.

Вхід моделі — той самий, що в кроці 6: кадри (до п'яти) й повний текст крамниці (`пул.картка`); звужена лише відповідь —
названі поля (`ядро.запис.прочитати_поля`; картки полів ті самі, що в повному записі). Стан — `<стан>/журнал.jsonl`, його
частини — в гілці `--гілка-стану` (як `прохід_каталог.py`); повторний запуск читає речі без готового рядка чи зі зміненим входом.

  перечитання_полів.py --стан /tmp/пер --файл каталог_записи_речей_v1.json.gz [--вибірка | --ід-файл ід.txt]
      [--паралельно 10] [--ліміт N] [--гілка-стану claude/… --відновити] [--частина 1000]"""
import argparse
import datetime
import glob
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ТУТ)
import прохід_каталог as ПК  # noqa: E402  (пул, перелік ліміту, фото, гілка стану; змінює cwd на корінь)
from ядро import запис as З  # noqa: E402
from ядро.поняття import НЕВІДОМО  # noqa: E402

П = ПК.П
МОДЕЛЬ = ПК.МОДЕЛЬ
БІН = "/opt/node22/bin/claude"
ПОЛЯ_ОШАТНОСТІ = ("dressiness", "dressiness_basis")
ПОЛЯ_ВИДУ = ("kind",)
СПРОБ = 3
_ЗАМОК_СИСТЕМНИХ = threading.Lock()
_ТЕКА = {"шлях": None}

# Група Б: перше речення опису називає саму річ брошкою чи прикрасою для волосся («A hair bow in satin…»), а не згадує їх
# при іншій речі («a jacket with a brooch»). Іменник — підмет: перед ним нема «with», «featuring», «in the», «on a», «of a».
_ПРИКРАСА = re.compile(
    r"^\s*(?:An?|The)?\s*((?:(?!\bwith\b|\bfeaturing\b|\bin the\b|\bon a\b|\bof a\b)[\w\-,'’/ ]){0,80}?)"
    r"\b(brooch|brooches|scrunchie|barrette|hair ?(?:clip|tie|pin|comb|bow|accessory|accessories|band|claw|ribbon|"
    r"elastic|slide|ornament)s?|hairpins?|hairbands?|claw clip|bow clip|hair jewel\w*)\b", re.I)
_ДЛЯ_ВОЛОССЯ_Й_БРОШОК = ("волосся", "брошка")


def група_виду(запис):
    """«А», «Б» чи None: чи перечитувати вид речі. А — вид поза переліком (слово моделі, що не код і не синонім, не слово-місце) чи
    «невідомо» в речі без місця; Б — опис називає брошку чи прикрасу для волосся, а місце запису інше."""
    код = запис.get("код") or {}
    вид, місце = код.get("kind"), запис.get("місце")
    if isinstance(вид, str) and З.зведений_вид(вид) is None and вид not in З.ПОЛЯ["kind"]["значення"]["загальні"] \
            and вид != НЕВІДОМО:
        return "А"
    if вид in (None, НЕВІДОМО) and місце == НЕВІДОМО:
        return "А"
    опис = запис.get("опис") if isinstance(запис.get("опис"), str) else ""
    перше = re.split(r"(?<=[a-z\)])\.\s", опис, maxsplit=1)[0]
    if місце not in _ДЛЯ_ВОЛОССЯ_Й_БРОШОК and _ПРИКРАСА.match(перше):
        return "Б"
    return None


# ---------------------------------------------------------------- виклик моделі
def _файл_системного(текст):
    """Системний текст — у файлі за відбитком (запит ділять різні поля й потоки; один спільний файл перетирався б)."""
    with _ЗАМОК_СИСТЕМНИХ:
        if not _ТЕКА["шлях"]:
            _ТЕКА["шлях"] = tempfile.mkdtemp(prefix="перечитання-")
        шлях = os.path.join(_ТЕКА["шлях"], hashlib.sha1(текст.encode()).hexdigest()[:12] + ".txt")
        if not os.path.exists(шлях):
            with open(шлях, "w", encoding="utf-8") as ф:
                ф.write(текст)
    return шлях


def виклик(системний, текст, фото, облік):
    """Один виклик Haiku командою `claude -p` (як `ПК.виклик_claude`, але з окремим файлом системного тексту на запит)."""
    шлях = _файл_системного(системний)
    команда = [БІН, "-p", "--model", МОДЕЛЬ, "--effort", "low", "--tools", "", "--strict-mcp-config",
               "--no-session-persistence", "--setting-sources", "", "--input-format", "stream-json",
               "--output-format", "stream-json", "--verbose", "--system-prompt-file", шлях]
    середовище = dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", MAX_THINKING_TOKENS="0")
    вміст = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                          "data": __import__("base64").b64encode(ф).decode()}} for ф in фото]
    вміст.append({"type": "text", "text": текст})
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}, ensure_ascii=False) + "\n"
    причина = None
    for спроба in range(ПК.ЛІМІТ_МОСТУ):
        пауза = min(60, 2 ** (спроба + 1))
        try:
            п = subprocess.run(команда, input=вхід, capture_output=True, text=True, timeout=600, env=середовище,
                               cwd=_ТЕКА["шлях"])
        except subprocess.TimeoutExpired:
            причина = "claude -p: 600 с"
            облік["повторів"] += 1
            time.sleep(пауза)
            continue
        ітог = None
        for л in п.stdout.splitlines():
            try:
                о = json.loads(л)
            except ValueError:
                continue
            if о.get("type") == "result":
                ітог = о
        if ітог and ітог.get("subtype") == "success" and not ітог.get("is_error"):
            моделі = list(ітог.get("modelUsage") or {})
            if any(не != МОДЕЛЬ for не in моделі):
                raise ПК.Зупинка(6, f"claude -p відповів моделями {моделі!r}, не {МОДЕЛЬ}")
            u = ітог["usage"]
            облік["вх"] += u.get("input_tokens", 0)
            облік["кеш_зап"] += u.get("cache_creation_input_tokens", 0)
            облік["кеш_чит"] += u.get("cache_read_input_tokens", 0)
            облік["вих"] += u.get("output_tokens", 0)
            облік["викликів"] += 1
            return ітог.get("result") or ""
        причина = (str((ітог or {}).get("result")) + " " + п.stderr)[-300:]
        if any(с in причина.lower() for с in ("authentication", "invalid api key", "please run /login", "401")):
            raise ПК.Зупинка(4, f"claude -p: вхід відхилено: {причина}")
        облік["повторів"] += 1
        time.sleep(пауза)
    raise RuntimeError(f"claude -p: {причина}"[:300])


# ---------------------------------------------------------------- одиниця читання
def прочитати(поля, к, фото, облік, частина=None):
    """Читання названих полів речі чи частини: {"код": {…}, "збої": […], "відповідь": сира} чи виняток після `СПРОБ` спроб."""
    сирі, помилка = [], None
    for _ in range(СПРОБ):
        сира = []

        def модель(системний, текст, ф, сира=сира):
            відп = виклик(системний, текст, ф, облік)
            сира.append(відп)
            return ПК.чистий_json(відп)

        try:
            код, відповідь = З.прочитати_поля(поля, к["слова"], фото, модель, к["таблиця"], частина)
        except ПК.Зупинка:
            raise
        except Exception as е:  # noqa: BLE001 — збій виклику: ще спроба
            помилка = f"{type(е).__name__}: {е}"[:300]
            сирі += сира
            continue
        сирі += сира
        if any(з.startswith("*: не JSON") for з in відповідь["збої"]):
            помилка = відповідь["збої"][0]
            continue
        головне = поля[0]
        if any(з.startswith(головне + ":") for з in відповідь["збої"]):
            помилка = "; ".join(відповідь["збої"])[:300]  # значення поза визначенням поля: така відповідь — не читання
            continue
        if головне not in код:
            помилка = f"поле {головне} відсутнє у відповіді"
            continue
        return {"код": код, "збої": відповідь["збої"], "відповідь": сирі[-1]}
    raise RuntimeError(помилка or "збій читання")


def вхідний_відбиток(відбиток_картки):
    """Відбиток входу + запитів читання: міняється, коли міняється картка речі чи означення читаних полів."""
    return hashlib.sha1(json.dumps([відбиток_картки, З.підказка_полів(ПОЛЯ_ОШАТНОСТІ), З.підказка_полів(ПОЛЯ_ВИДУ)],
                                   ensure_ascii=False).encode()).hexdigest()[:16]


def обробити_вид(поз, к, відбиток_картки, група):
    """Лише вид однієї речі (повторне читання тих, де перший прохід не привів вид до переліку чи місця): рядок без `річ`."""
    облік = {"вх": 0, "кеш_зап": 0, "кеш_чит": 0, "вих": 0, "викликів": 0, "повторів": 0}
    рядок = {"ід": поз["ід"], "вхід": "вид:" + вхідний_відбиток(відбиток_картки), "група_виду": група, "лише_вид": True}
    фото, причини = ПК.кадри_речі(к)
    рядок["фото"] = len(фото)
    if not фото:
        рядок.update({"статус": "без_фото", "причина": причини[:3]})
        return рядок
    try:
        рядок["вид"] = прочитати(ПОЛЯ_ВИДУ, к, фото, облік)
        рядок["статус"] = "ok"
    except ПК.Зупинка as е:
        рядок.update({"статус": "збій", "причина": str(е), "стоп": {"код": е.код, "текст": str(е)}})
    except Exception as е:  # noqa: BLE001
        рядок.update({"статус": "збій", "причина": f"{type(е).__name__}: {е}"[:300]})
    рядок.update({"токени": облік, "$": round(ПК.ціна(облік), 6),
                  "дата": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    return рядок


def обробити(поз, к, відбиток_картки, запис, група):
    """Усі читання однієї речі: річ, її частини, вид (група А/Б) → рядок журналу."""
    поч = time.time()
    облік = {"вх": 0, "кеш_зап": 0, "кеш_чит": 0, "вих": 0, "викликів": 0, "повторів": 0}
    рядок = {"ід": поз["ід"], "вхід": вхідний_відбиток(відбиток_картки), "група_виду": група}
    фото, причини = ПК.кадри_речі(к)
    рядок["фото"] = len(фото)
    if not фото:
        рядок.update({"статус": "без_фото", "причина": причини[:3]})
        return рядок
    try:
        рядок["річ"] = прочитати(ПОЛЯ_ОШАТНОСТІ, к, фото, облік)
        частини = (запис["код"].get("parts") or []) if isinstance(запис["код"].get("parts"), list) else []
        рядок["частини"] = []
        for н, ч in enumerate((x for x in частини if isinstance(x, dict)), 1):
            вид = ч.get("kind") if isinstance(ч.get("kind"), str) else "part"
            рядок["частини"].append(прочитати(ПОЛЯ_ОШАТНОСТІ, к, фото, облік, (вид, н, len(частини))))
        if група:
            рядок["вид"] = прочитати(ПОЛЯ_ВИДУ, к, фото, облік)
        рядок["статус"] = "ok"
    except ПК.Зупинка as е:
        рядок.update({"статус": "збій", "причина": str(е), "стоп": {"код": е.код, "текст": str(е)}})
    except Exception as е:  # noqa: BLE001
        рядок.update({"статус": "збій", "причина": f"{type(е).__name__}: {е}"[:300]})
    рядок.update({"токени": облік, "$": round(ПК.ціна(облік), 6), "с": round(time.time() - поч, 1),
                  "дата": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    return рядок


# ---------------------------------------------------------------- прохід
def головна():
    а = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    а.add_argument("--стан", default="/tmp/пер")
    а.add_argument("--файл", default=os.path.join(П.КОРІНЬ, "каталог_записи_речей_v1.json.gz"))
    а.add_argument("--вибірка", action="store_true", help="лише речі вибірки 300 (`запис-речі-вибірка-300/дані/вибірка.json`)")
    а.add_argument("--ід-файл", default="", help="лише речі з цього файлу (id рядка на рядок)")
    а.add_argument("--паралельно", type=int, default=10)
    а.add_argument("--ліміт", type=int, default=10 ** 9)
    а.add_argument("--гілка-стану", default="")
    а.add_argument("--лише-вид", action="store_true", help="читати лише вид речей груп А і Б файлу `--файл` (повтор після першого проходу)")
    а.add_argument("--відновити", action="store_true")
    а.add_argument("--частина", type=int, default=1000)
    арг = а.parse_args()
    os.makedirs(арг.стан, exist_ok=True)
    журнал = os.path.join(арг.стан, "журнал.jsonl")

    with gzip.open(арг.файл, "rt", encoding="utf-8") as ф:
        файл = json.load(ф)
    v1 = П.v1()
    пул_, _ = П.пул(П.рядки_каталогу(), v1)
    чергу = [п for п in пул_ if п["ід"] in файл]
    if арг.вибірка:
        виб = {в["ід"] for в in json.load(open(os.path.join(
            П.КОРІНЬ, "аудит/проби/запис-речі-вибірка-300/дані/вибірка.json"), encoding="utf-8"))}
        чергу = [п for п in чергу if п["ід_v1"] in виб]
    if арг.ід_файл:
        відібрані = {л.strip() for л in open(арг.ід_файл, encoding="utf-8") if л.strip()}
        чергу = [п for п in чергу if п["ід"] in відібрані]
    групи = {п["ід"]: група_виду(файл[п["ід"]]) for п in чергу}
    print(f"у файлі {len(файл)} записів, у черзі {len(чергу)}, група виду А {sum(g == 'А' for g in групи.values())}, "
          f"Б {sum(g == 'Б' for g in групи.values())}", flush=True)

    тека_гілки = None
    if арг.гілка_стану:
        тека_гілки, є = ПК.гілка_стану(арг.стан, арг.гілка_стану, арг.відновити)
        print(f"гілка стану {арг.гілка_стану}: {'є' if є else 'нова'}", flush=True)
    стан_речей, запушені = {}, set()
    ключ_рядка = lambda л: hashlib.sha1(json.dumps(л, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    if тека_гілки:
        for л in ПК.прочитати_частини(тека_гілки):
            стан_речей[л["ід"]] = л
            запушені.add(ключ_рядка(л))
    локальні = []
    if os.path.exists(журнал):
        for л in open(журнал, encoding="utf-8"):
            if л.strip():
                р = json.loads(л)
                стан_речей[р["ід"]] = р
                локальні.append(р)
    elif тека_гілки:
        with open(журнал, "w", encoding="utf-8") as ф:
            for л in стан_речей.values():
                ф.write(json.dumps(л, ensure_ascii=False, separators=(",", ":")) + "\n")

    if арг.лише_вид:
        чергу = [п for п in чергу if групи[п["ід"]]]
    картки, черга = {}, []
    for п in чергу:
        к, в = П.картка(v1[п["ід_v1"]], п["слот"], п["фото_рядка"])
        картки[п["ід"]] = (к, в)
        старий = стан_речей.get(п["ід"])
        відб = ("вид:" if арг.лише_вид else "") + вхідний_відбиток(в)
        if старий and старий.get("статус") == "ok" and старий.get("вхід") == відб:
            continue
        черга.append(п)
    черга = черга[:арг.ліміт]
    print(f"готових у стані {sum(1 for л in стан_речей.values() if л.get('статус') == 'ok')}, у черзі {len(черга)}", flush=True)

    замок = threading.Lock()
    підсумок = {"ok": 0, "збій": 0, "без_фото": 0, "$": 0.0, "викликів": 0, "повторів": 0, "поспіль_збоїв": 0}
    нові = [л for л in локальні if ключ_рядка(л) not in запушені] if тека_гілки else []
    стоп = {"код": 0, "текст": ""}
    ф_журнал = open(журнал, "a", encoding="utf-8")
    номер_частини = [len(glob.glob(os.path.join(тека_гілки, "частини", "*.jsonl.gz"))) if тека_гілки else 0]
    поч = time.time()

    def скинути(кінець=False):
        if not тека_гілки or not нові or (not кінець and len(нові) < арг.частина):
            return
        номер_частини[0] += 1
        if ПК.запушити(тека_гілки, арг.гілка_стану, list(нові), номер_частини[0]):
            нові.clear()
        else:
            номер_частини[0] -= 1
            print("ПУШ СТАНУ НЕ ВДАВСЯ — частина лишається в черзі", flush=True)

    def одна(п):
        if стоп["код"]:
            return
        к, в = картки[п["ід"]]
        р = обробити_вид(п, к, в, групи[п["ід"]]) if арг.лише_вид else обробити(п, к, в, файл[п["ід"]], групи[п["ід"]])
        with замок:
            ф_журнал.write(json.dumps(р, ensure_ascii=False, separators=(",", ":")) + "\n")
            ф_журнал.flush()
            нові.append(р)
            if р.get("стоп") and not стоп["код"]:
                стоп.update(р["стоп"])
            підсумок[р["статус"]] += 1
            підсумок["поспіль_збоїв"] = підсумок["поспіль_збоїв"] + 1 if р["статус"] == "збій" else 0
            if "токени" in р:
                підсумок["$"] += р["$"]
                підсумок["викликів"] += р["токени"]["викликів"]
                підсумок["повторів"] += р["токени"]["повторів"]
            if підсумок["поспіль_збоїв"] >= 40 and not стоп["код"]:
                стоп.update({"код": 7, "текст": "40 збоїв поспіль: " + str(р.get("причина"))[:200]})
            скинути()
            зроблено = підсумок["ok"] + підсумок["збій"] + підсумок["без_фото"]
            if зроблено % 100 == 0:
                print(f"{time.time() - поч:6.0f} с: {зроблено}/{len(черга)}  ok {підсумок['ok']} збій {підсумок['збій']} "
                      f"без_фото {підсумок['без_фото']}  ${підсумок['$']:.2f}  викликів {підсумок['викликів']}", flush=True)

    with ThreadPoolExecutor(арг.паралельно) as пул_потоків:
        list(пул_потоків.map(одна, черга))
    with замок:
        скинути(кінець=True)
    ф_журнал.close()
    підсумок["секунд"] = round(time.time() - поч)
    підсумок["у_черзі"] = len(черга)
    print(json.dumps(підсумок, ensure_ascii=False), flush=True)
    if стоп["код"]:
        open(os.path.join(арг.стан, "стоп.txt"), "w", encoding="utf-8").write(стоп["текст"] + "\n")
        print("СТОП:", стоп["текст"], flush=True)
    return стоп["код"]


if __name__ == "__main__":
    sys.exit(головна())
