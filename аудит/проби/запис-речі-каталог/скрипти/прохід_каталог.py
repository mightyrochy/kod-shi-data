#!/usr/bin/env python3
"""Прохід усього каталогу Haiku (`ядро.запис.записати`): одне читання — один виклик мосту на річ; другого проходу,
зведення і третього виклику нема (рішення 03.12 (6)). Річ без власного кадра (`без_кадра`) чи з `без_показу` не
пишеться: запис без фото вигадує видиме. Через міст іде лише `claude-haiku-5-5`: заголовок відповіді `x-model` інший —
прохід зупиняється.

Ключ запису — id рядка каталогу. Повторний запуск читає речі без запису чи зі зміненою карткою (`пул.картка`). Модель
бачить усі поля без розділу каталогу; місце дає вид запису, а річ верхнього шару каталогу лишається у верхньому шарі.
Стан — журнал `<стан>/журнал.jsonl` (рядок на річ із записом, усіма сирими відповідями, токенами й ціною)
і його частини в гілці `--гілка-стану`: кожні `--частина` речей
(і наприкінці) нові рядки пакуються в `частини/NNNN.jsonl.gz` і пушаться, тож перезапуск контейнера губить не більше
однієї частини; `--відновити` перед стартом читає частини гілки.

Підписка (кроки 4 і 5 наряду #5657, п.21 паспорта): `--підписка` кличе Haiku не мостом, а командою `claude -p` — той самий запит
(`ядро.запис.записати`), ті самі фото й журнал; токени лічаться за тарифом лише як умовна ціна, грошей і мосту нема.

Стеля грошей: після `--міряти` готових речей прогноз на весь пул (ціна готових / їх число × речей пулу) понад
`--стеля` доларів зупиняє прохід (код виходу 5) — число пишеться в `<стан>/стоп.txt`. Ціна — токени мосту за тарифом
Haiku 5.5 з `слід-проби/ціна_проходу.py` (міст `x-cost-usd` не віддає). Збій мосту 401/403 зупиняє прохід (код 4).

  python3 .../прохід_каталог.py --стан /tmp/каталог [--ліміт 500] [--паралельно 12] [--сорок]
      [--ід-файл ід.txt] [--гілка-стану claude/каталог-прохід-стан --відновити] [--частина 1000]
      [--стеля 120]"""
import argparse
import base64
import datetime
import glob
import gzip
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ТУТ)
import пул as П  # noqa: E402  (змінює cwd на корінь репозиторію)
from ядро import запис as З  # noqa: E402
from ядро.поняття import НЕВІДОМО  # noqa: E402

МІСТ = os.environ.get("MIST_URL", "https://lyusterko-mist.mighty-rochy.workers.dev/")
МОДЕЛЬ = "claude-haiku-5-5"
# USD / млн токенів: вхід, запис кешу, читання кешу, вихід — Haiku 5.5, `ціна_проходу.py` (стандартний тариф, кеш 5 хв).
ТАРИФ = (0.10, 0.125, 0.01, 0.50)
ЛІМІТ_МОСТУ = 6  # повторів одного виклику на 429/5xx/обрив
СПРОБ_ПРОХОДУ = 3  # спроб розібрати відповідь одного проходу


class Зупинка(Exception):
    """Збій, після якого іти далі безглуздо: токен, модель моста, ліміт грошей."""

    def __init__(self, код, текст):
        super().__init__(текст)
        self.код = код


def ціна(л):
    return (л["вх"] * ТАРИФ[0] + л["кеш_зап"] * ТАРИФ[1] + л["кеш_чит"] * ТАРИФ[2] + л["вих"] * ТАРИФ[3]) / 1e6


# ---------------------------------------------------------------- міст
def виклик_моста(системний, текст, фото, облік):
    """Один виклик Haiku через міст: токени — в `облік`; 429/5xx — повтор із паузою; модель моста — перевірка."""
    вміст = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                          "data": base64.b64encode(ф).decode()}} for ф in фото]
    вміст.append({"type": "text", "text": текст})
    тіло = json.dumps({"model": МОДЕЛЬ, "max_tokens": 6000, "thinking": {"type": "disabled"},
                       "system": [{"type": "text", "text": системний, "cache_control": {"type": "ephemeral"}}],
                       "messages": [{"role": "user", "content": вміст}]}).encode()
    for спроба in range(ЛІМІТ_МОСТУ):
        з = urllib.request.Request(МІСТ, data=тіло, headers={
            "Content-Type": "application/json", "x-lyusterko-token": "tok-stub",
            "Origin": "https://mightyrochy.github.io", "User-Agent": "lyusterko-zapys/1.0"})
        пауза = min(60, 2 ** (спроба + 1))
        try:
            with urllib.request.urlopen(з, timeout=300) as в:
                відп = json.load(в)
                модель = в.headers.get("x-model")
        except urllib.error.HTTPError as е:
            if е.code in (401, 403):
                raise Зупинка(4, f"міст {е.code}: {е.read()[:200]!r}")
            if е.code in (429, 500, 502, 503, 504, 529) and спроба < ЛІМІТ_МОСТУ - 1:
                try:
                    пауза = max(пауза, min(120, float(е.headers.get("retry-after") or 0)))
                except ValueError:
                    pass
                облік["повторів"] += 1
                time.sleep(пауза)
                continue
            raise RuntimeError(f"міст {е.code}: {е.read()[:200]!r}")
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as е:
            if спроба < ЛІМІТ_МОСТУ - 1:
                облік["повторів"] += 1
                time.sleep(пауза)
                continue
            raise RuntimeError(f"міст: {type(е).__name__}: {е}"[:300])
        if модель != МОДЕЛЬ:
            raise Зупинка(6, f"міст відповів моделлю {модель!r}, не {МОДЕЛЬ}")
        u = відп.get("usage") or {}
        облік["вх"] += u.get("input_tokens", 0)
        облік["кеш_зап"] += u.get("cache_creation_input_tokens", 0)
        облік["кеш_чит"] += u.get("cache_read_input_tokens", 0)
        облік["вих"] += u.get("output_tokens", 0)
        облік["викликів"] += 1
        return "".join(б.get("text", "") for б in відп.get("content", []) if б.get("type") == "text")

ПІДПИСКА = {"увімкнено": False, "claude": "/opt/node22/bin/claude", "файл": None, "тека": None, "замок": threading.Lock()}


def виклик_claude(системний, текст, фото, облік):
    """Один виклик Haiku командою `claude -p` (підписка): ті самі фото й тексти, що в мосту; токени — в `облік`.
    Модель відповіді — `modelUsage`: не Haiku 5.5 — прохід зупиняється; відмова входу — теж."""
    with ПІДПИСКА["замок"]:
        if not ПІДПИСКА["файл"]:
            ПІДПИСКА["тека"] = tempfile.mkdtemp(prefix="підписка-")
            ПІДПИСКА["файл"] = os.path.join(ПІДПИСКА["тека"], "системний.txt")
        if not os.path.exists(ПІДПИСКА["файл"]) or open(ПІДПИСКА["файл"], encoding="utf-8").read() != системний:
            open(ПІДПИСКА["файл"], "w", encoding="utf-8").write(системний)
    вміст = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                          "data": base64.b64encode(ф).decode()}} for ф in фото]
    вміст.append({"type": "text", "text": текст})
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}, ensure_ascii=False) + "\n"
    команда = [ПІДПИСКА["claude"], "-p", "--model", МОДЕЛЬ, "--effort", "low", "--tools", "", "--strict-mcp-config",
               "--no-session-persistence", "--setting-sources", "", "--input-format", "stream-json",
               "--output-format", "stream-json", "--verbose", "--system-prompt-file", ПІДПИСКА["файл"]]
    середовище = dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", MAX_THINKING_TOKENS="0")
    причина = None
    for спроба in range(ЛІМІТ_МОСТУ):
        пауза = min(60, 2 ** (спроба + 1))
        try:
            п = subprocess.run(команда, input=вхід, capture_output=True, text=True, timeout=600, env=середовище,
                               cwd=ПІДПИСКА["тека"])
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
                raise Зупинка(6, f"claude -p відповів моделями {моделі!r}, не {МОДЕЛЬ}")
            u = ітог["usage"]
            облік["вх"] += u.get("input_tokens", 0)
            облік["кеш_зап"] += u.get("cache_creation_input_tokens", 0)
            облік["кеш_чит"] += u.get("cache_read_input_tokens", 0)
            облік["вих"] += u.get("output_tokens", 0)
            облік["викликів"] += 1
            return ітог.get("result") or ""
        причина = (str((ітог or {}).get("result")) + " " + п.stderr)[-300:]
        if any(с in причина.lower() for с in ("authentication", "invalid api key", "please run /login", "401")):
            raise Зупинка(4, f"claude -p: вхід відхилено: {причина}")
        облік["повторів"] += 1
        time.sleep(пауза)
    raise RuntimeError(f"claude -p: {причина}"[:300])


def чистий_json(текст):
    текст = текст or ""
    if "</think>" in текст:
        текст = текст.rsplit("</think>", 1)[1]
    поч = текст.find("{")
    if поч < 0:
        return текст
    try:  # перший об'єкт: після нього модель інколи дописує ще текст чи другий об'єкт
        _, кінець = json.JSONDecoder().raw_decode(текст, поч)
        return текст[поч:кінець]
    except ValueError:
        кін = текст.rfind("}")
        return текст[поч:кін + 1] if поч < кін else текст


# ---------------------------------------------------------------- фото
def взяти_кадр(url, спроб=3):
    """Кадр крамниці → (jpeg 640 px, None) чи (None, «хост код»)."""
    from PIL import Image
    хост = urllib.parse.urlsplit(url).netloc
    причина = None
    for н in range(спроб):
        try:
            # Адреса з кирилицею в шляху (`3704-ч.webp`) — IRI: браузер кодує її сам, urllib — ні (UnicodeEncodeError).
            з = urllib.request.Request(urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%~"),
                                       headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(з, timeout=25) as в:
                дані = в.read()
            І = Image.open(io.BytesIO(дані))
            І.load()
            І = І.convert("RGB")
            if І.width < 120 or І.height < 120:
                return None, f"{хост} замалий"
            І.thumbnail((640, 640))
            буфер = io.BytesIO()
            І.save(буфер, "JPEG", quality=78)
            return буфер.getvalue(), None
        except urllib.error.HTTPError as е:
            причина = f"{хост} {е.code}"
            if е.code < 500 and е.code != 429:
                break
        except Exception as е:  # noqa: BLE001 — мережа, формат: причина в журнал
            причина = f"{хост} {type(е).__name__}"
        time.sleep(1 + н)
    return None, причина


def кадри_речі(к):
    """До п'яти власних кадрів речі (п.12 паспорта); (список jpeg, причини невдач)."""
    готово, причини = [], []
    for url in к["кадри"][:5]:
        б, п = взяти_кадр(url)
        if б:
            готово.append(б)
        elif п:
            причини.append(п)
    return готово, причини


# ---------------------------------------------------------------- прохід речі
def обробити(поз, к, відбиток):
    """Читання речі → рядок журналу із записом чи причиною збою та всіма відповідями."""
    поч = time.time()
    облік = {"вх": 0, "кеш_зап": 0, "кеш_чит": 0, "вих": 0, "викликів": 0, "повторів": 0}
    відповіді = []
    рядок = {"ід": поз["ід"], "картка": відбиток, "слот": поз["слот"], "місце": к["місце"],
             "сирі_відповіді": відповіді}
    if not к["кадри"]:
        # Власного кадра в каталозі нема: запис без фото вигадує видиме (проба 03.12), тож такої речі не пишемо.
        рядок.update({"статус": "без_кадра"})
        return рядок
    фото, причини = кадри_речі(к)
    рядок["фото"] = len(фото)
    if not фото:
        # Кадри в каталозі є, а завантажити їх звідси не вдалось (хост і код) — запису нема, річ чекає іншого місця.
        рядок.update({"статус": "без_фото", "причина": причини[:3]})
        return рядок
    def модель(системний, текст, ф):
        сирий = (виклик_claude if ПІДПИСКА["увімкнено"] else виклик_моста)(системний, текст, ф, облік)
        відповіді.append(сирий)
        return чистий_json(сирий)

    запис, помилка = None, None
    for спроба in range(СПРОБ_ПРОХОДУ):  # спроба — той самий один виклик, коли відповідь не розібралась
        try:
            запис = З.записати(к["місце"], к["слова"], фото, модель, к["таблиця"])
            if any(з.startswith("*: не JSON") for з in запис["збої"]):
                raise ValueError(запис["збої"][0])  # відповідь не розібралась — не запис, а ще спроба
            частини = запис["код"].get("parts")
            if запис["код"].get("kind") == "set" and not (isinstance(частини, list) and частини) and спроба < СПРОБ_ПРОХОДУ - 1:
                # Набір без жодної частини — така сама недописана відповідь, як огризок: частини читають окремо, а перелік
                # частин, якого модель не дала, код не вгадує (крок 4а #5657, рішення менеджера 10.12).
                рядок["наборів_без_частин"] = рядок.get("наборів_без_частин", 0) + 1
                raise ValueError("набір без частин")
            if запис["опис"] == НЕВІДОМО or len(str(запис["опис"])) < 40 or len(запис["код"]) <= 4 and запис["місце"] != "комплект":
                # Відповідь-огризок (без опису чи з двома-трьома полями, «kind»: «…_placeholder») — не прочитана річ: шапку
                # запиту модель без думання інколи зводить до заглушки. Нове читання замінює старе (п.7 паспорта).
                рядок["огризків"] = рядок.get("огризків", 0) + 1  # лічимо окремо від збоїв (наряд #5657, крок 4а, 5)
                raise ValueError("відповідь-огризок: полів %d, опис %s" % (len(запис["код"]), "є" if запис["опис"] != НЕВІДОМО else "нема"))
            помилка = None
            break
        except Зупинка as е:
            помилка = str(е)
            рядок["стоп"] = {"код": е.код, "текст": помилка}
            break
        except Exception as е:  # noqa: BLE001 — збій виклику чи розбору: ще спроба, потім у журнал
            помилка = f"{type(е).__name__}: {е}"[:300]
    рядок.update({"токени": облік, "$": round(ціна(облік), 6), "с": round(time.time() - поч, 1),
                  "дата": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    if помилка:
        рядок.update({"статус": "збій", "причина": помилка})
    else:
        рядок.update({"статус": "ok", "запис": запис})
    return рядок


# ---------------------------------------------------------------- стан
def прочитати_частини(тека):
    for ф in sorted(glob.glob(os.path.join(тека, "частини", "*.jsonl.gz"))):
        with gzip.open(ф, "rt", encoding="utf-8") as в:
            for л in в:
                if л.strip():
                    yield json.loads(л)


def git(тека, *арг, перевірити=True):
    return subprocess.run(["git", "-C", тека, *арг], capture_output=True, text=True, check=перевірити)


def гілка_стану(стан, гілка, відновити):
    """Клон гілки стану в `<стан>/гілка` (нова порожня гілка, коли її на віддаленому ще нема)."""
    тека = os.path.join(стан, "гілка")
    джерело = subprocess.run(["git", "-C", П.КОРІНЬ, "remote", "get-url", "origin"], capture_output=True,
                             text=True, check=True).stdout.strip()
    if not os.path.isdir(os.path.join(тека, ".git")):
        os.makedirs(тека, exist_ok=True)
        git(тека, "init", "-q")
        git(тека, "remote", "add", "origin", джерело)
        git(тека, "config", "user.name", "Claude")
        git(тека, "config", "user.email", "noreply@anthropic.com")
    є = git(тека, "fetch", "-q", "origin", гілка, перевірити=False).returncode == 0
    if є:
        git(тека, "checkout", "-q", "-B", гілка, "FETCH_HEAD")
    else:
        git(тека, "checkout", "-q", "--orphan", гілка, перевірити=False)
    os.makedirs(os.path.join(тека, "частини"), exist_ok=True)
    return тека, є


def запушити(тека, гілка, рядки, номер):
    """Нова частина стану → коміт → пуш (4 спроби з паузою)."""
    ім = os.path.join(тека, "частини", "%04d.jsonl.gz" % номер)
    with gzip.open(ім, "wt", encoding="utf-8", compresslevel=9) as ф:
        for л in рядки:
            ф.write(json.dumps(л, ensure_ascii=False, separators=(",", ":")) + "\n")
    git(тека, "add", "частини")
    git(тека, "commit", "-q", "-m", f"Стан проходу каталогу: частина {номер}, речей {len(рядки)}")
    for н in range(4):
        if git(тека, "push", "-q", "-u", "origin", гілка, перевірити=False).returncode == 0:
            return True
        time.sleep(2 ** (н + 1))
    return False


def головна():
    а = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    а.add_argument("--стан", default="/tmp/каталог")
    а.add_argument("--ліміт", type=int, default=10 ** 9, help="скільки нових речей прочитати за запуск")
    а.add_argument("--паралельно", type=int, default=12)
    а.add_argument("--сорок", action="store_true", help="лише 40 речей огляду (`приклади.yaml`)")
    а.add_argument("--ід-файл", default="", help="лише речі з цього файлу (id рядка на рядок): повторне читання відібраних записів")
    а.add_argument("--перечитати", default="", help="файл id: ці речі читаються наново, хоч стан має їх готовими (відповідь-огризок)")
    а.add_argument("--гілка-стану", default="")
    а.add_argument("--відновити", action="store_true")
    а.add_argument("--частина", type=int, default=1000)
    а.add_argument("--підписка", action="store_true", help="кликати Haiku командою `claude -p`, а не мостом")
    а.add_argument("--міряти", type=int, default=300, help="після скількох готових речей рахувати прогноз")
    а.add_argument("--стеля", type=float, default=120.0)
    арг = а.parse_args()
    ПІДПИСКА["увімкнено"] = арг.підписка
    os.makedirs(арг.стан, exist_ok=True)
    журнал = os.path.join(арг.стан, "журнал.jsonl")

    # --- пул і стан
    t = time.time()
    рядки = П.рядки_каталогу()
    v1 = П.v1()
    черга_всіх, відсіяно = П.пул(рядки, v1)
    print(f"пул {len(черга_всіх)} речей, відсіяно {відсіяно}, {time.time() - t:.0f} с", flush=True)
    тека_гілки = None
    if арг.гілка_стану:
        тека_гілки, є = гілка_стану(арг.стан, арг.гілка_стану, арг.відновити)
        print(f"гілка стану {арг.гілка_стану}: {'є' if є else 'нова'}", flush=True)
    стан_речей, запушені = {}, set()
    ключ_рядка = lambda л: hashlib.sha1(json.dumps(л, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    if тека_гілки:
        for л in прочитати_частини(тека_гілки):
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
        # Контейнер новий: журнал відновлено з частин, пушити нічого.
        with open(журнал, "w", encoding="utf-8") as ф:
            for л in стан_речей.values():
                ф.write(json.dumps(л, ensure_ascii=False, separators=(",", ":")) + "\n")

    чергу = черга_всіх
    if арг.сорок:
        import yaml
        сорок = [п["ід"] for п in yaml.safe_load(open(os.path.join(П.КОРІНЬ, "аудит/звіти/запис-речі-код/приклади.yaml"),
                                                       encoding="utf-8"))]
        чергу = [п for п in черга_всіх if п["ід_v1"] in сорок]
        print(f"сорок речей огляду, у пулі з них {len(чергу)}", flush=True)

    if арг.ід_файл:
        відібрані = {л.strip() for л in open(арг.ід_файл, encoding="utf-8") if л.strip()}
        чергу = [п for п in чергу if п["ід"] in відібрані]
        print(f"відібрано {len(відібрані)} речей, у пулі з них {len(чергу)}", flush=True)

    перечитати = {л.strip() for л in open(арг.перечитати, encoding="utf-8") if л.strip()} if арг.перечитати else set()
    картки = {}
    черга = []
    for п in чергу:
        старий = стан_речей.get(п["ід"])
        к, в = П.картка(v1[п["ід_v1"]], п["слот"], п["фото_рядка"])
        картки[п["ід"]] = (к, в)
        if старий and старий.get("статус") in ("ok", "без_кадра") and старий.get("картка") == в and п["ід"] not in перечитати:
            continue
        черга.append(п)
    черга = черга[:арг.ліміт]
    print(f"готових у стані {sum(1 for л in стан_речей.values() if л.get('статус') == 'ok')}, у черзі {len(черга)}",
          flush=True)

    # --- прохід
    замок = threading.Lock()
    підсумок = {"ok": 0, "збій": 0, "без_фото": 0, "без_кадра": 0, "$": 0.0, "викликів": 0, "повторів": 0, "токени": [0, 0, 0, 0],
                "поспіль_збоїв": 0}
    нові = [л for л in локальні if ключ_рядка(л) not in запушені] if тека_гілки else []  # ще не запушені
    стоп = {"код": 0, "текст": ""}
    # Ціна — усіх оплачених спроб (і невдалих, і попередніх запусків), а готовими лічаться лише записані речі.
    ціна_готових = sum(л.get("$", 0) for л in стан_речей.values())
    готових = sum(1 for л in стан_речей.values() if л.get("статус") == "ok")
    ф_журнал = open(журнал, "a", encoding="utf-8")
    номер_частини = [len(glob.glob(os.path.join(тека_гілки, "частини", "*.jsonl.gz"))) if тека_гілки else 0]
    поч = time.time()

    def скинути(кінець=False):
        """Нові рядки → частина стану в гілці (пуш); `замок` тримає викликач."""
        if not тека_гілки or not нові or (not кінець and len(нові) < арг.частина):
            return
        номер_частини[0] += 1
        if запушити(тека_гілки, арг.гілка_стану, list(нові), номер_частини[0]):
            нові.clear()
        else:
            номер_частини[0] -= 1
            print("ПУШ СТАНУ НЕ ВДАВСЯ — частина лишається в черзі", flush=True)

    def одна(п):
        nonlocal ціна_готових, готових
        if стоп["код"]:
            return
        к, в = картки[п["ід"]]
        р = обробити(п, к, в)
        with замок:
            ф_журнал.write(json.dumps(р, ensure_ascii=False, separators=(",", ":")) + "\n")
            ф_журнал.flush()
            нові.append(р)
            if р.get("стоп") and not стоп["код"]:
                стоп.update(р["стоп"])
            підсумок[р["статус"]] += 1
            підсумок["поспіль_збоїв"] = підсумок["поспіль_збоїв"] + 1 if р["статус"] == "збій" else 0
            if "токени" in р:
                t = р["токени"]
                підсумок["$"] += р["$"]
                підсумок["викликів"] += t["викликів"]
                підсумок["повторів"] += t["повторів"]
                for н, ключ in enumerate(("вх", "кеш_зап", "кеш_чит", "вих")):
                    підсумок["токени"][н] += t[ключ]
            ціна_готових += р.get("$", 0)
            if р["статус"] == "ok":
                готових += 1
            if готових >= арг.міряти:
                прогноз = ціна_готових / готових * len(черга_всіх)
                if прогноз > арг.стеля and not стоп["код"]:
                    стоп.update({"код": 5, "текст": f"прогноз ${прогноз:.2f} на {len(черга_всіх)} речей за "
                                 f"{готових} готовими, усі оплачені спроби ${ціна_готових:.2f}, понад ${арг.стеля:.0f}"})
            if підсумок["поспіль_збоїв"] >= 40 and not стоп["код"]:
                стоп.update({"код": 7, "текст": "40 збоїв поспіль: " + str(р.get("причина"))[:200]})
            скинути()
            if (підсумок["ok"] + підсумок["збій"] + підсумок["без_фото"] + підсумок["без_кадра"]) % 100 == 0:
                зроблено = підсумок["ok"] + підсумок["збій"] + підсумок["без_фото"] + підсумок["без_кадра"]
                print(f"{time.time() - поч:6.0f} с: {зроблено}/{len(черга)}  ok {підсумок['ok']} збій {підсумок['збій']} "
                      f"без_фото {підсумок['без_фото']} без_кадра {підсумок['без_кадра']}  ${підсумок['$']:.2f}  викликів {підсумок['викликів']}",
                      flush=True)

    with ThreadPoolExecutor(арг.паралельно) as пул_потоків:
        list(пул_потоків.map(одна, черга))
    with замок:
        скинути(кінець=True)
    ф_журнал.close()
    підсумок["секунд"] = round(time.time() - поч)
    if готових:
        підсумок["прогноз_$_на_пул"] = round(ціна_готових / готових * len(черга_всіх), 2)
    підсумок["пул"] = len(черга_всіх)
    підсумок["у_черзі"] = len(черга)
    print(json.dumps(підсумок, ensure_ascii=False), flush=True)
    if стоп["код"]:
        open(os.path.join(арг.стан, "стоп.txt"), "w", encoding="utf-8").write(стоп["текст"] + "\n")
        print("СТОП:", стоп["текст"], flush=True)
    return стоп["код"]


if __name__ == "__main__":
    sys.exit(головна())
