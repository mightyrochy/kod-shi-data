#!/usr/bin/env python3
"""Прохід коду речі над вибіркою (наряд `Запис-речі-код-виконання`, крок 4): один прохід ядра `ядро.запис.прохід` —
підказка з карток місця, розбір відповіді, другий прохід для виду іншого місця, виведені поля й стислий рядок.
Слова крамниці, таблиця мірок і фото — ті самі, що в пробах 21.11 (`вхід.поля_крамниці`, /tmp/запис300/модель від
`фото.py`). Місце — слот речі у вибірці (слот каталогу); «прикраси» без місця — «інше»: вид прикраси дає другий прохід.

Рушії (виклик моделі — тут, поза ядром; обгортку ```json і <think> знімає він):
  claude:<модель>  — `claude -p` за підпискою, як `прохід.py` (effort low, без інструментів);
  lms:<модель>     — OpenAI-сумісний сервер LM Studio ноутбука (`--адреса`, типово http://127.0.0.1:1234/v1);
  міст:<модель>    — міст продукту (`МІСТ`, формат Anthropic Messages; токен підставляє проксі хмарної сесії), без
                     думок, системна частина — з кешем (спільний перший рядок підказки).

Запуск з кореня репозиторію:
  python3 аудит/проби/запис-речі-вибірка-300/скрипти/прохід_код.py <рушій:модель> <журнал.jsonl>
      [--сорок] [--паралельно N] [--ліміт N] [--адреса URL]
  --сорок — лише 40 речей огляду (`аудит/звіти/запис-речі-код/приклади.yaml`), налагодження підказки.
Журнал дописується: готові речі (статус ok) повторно не йдуть."""
import argparse
import base64
import glob
import gzip
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ТУТ = os.path.dirname(os.path.abspath(__file__))
КОРІНЬ = os.path.abspath(os.path.join(ТУТ, "../../../.."))
sys.path.insert(0, ТУТ)
sys.path.insert(0, os.path.join(КОРІНЬ, "джерела"))
from вхід import поля_крамниці, P  # noqa: E402
from ядро import запис as З  # noqa: E402
from ядро.місце_речі import з_каталогу  # noqa: E402

МІСТ = os.environ.get("MIST_URL", "https://lyusterko-mist.mighty-rochy.workers.dev/")
БІН = os.environ.get("CLAUDE_BIN", "/opt/node22/bin/claude")
ТЕКА_Ф = "/tmp/запис300/модель"


def місце(слот):
    м = з_каталогу(слот)
    return м if м in З.МІСЦЯ else "інше"


def чистий_json(текст):
    """Відповідь моделі без міркувань і кодового блоку: від першої «{» до останньої «}»."""
    текст = текст or ""
    if "</think>" in текст:
        текст = текст.rsplit("</think>", 1)[1]
    поч, кін = текст.find("{"), текст.rfind("}")
    return текст[поч:кін + 1] if 0 <= поч < кін else текст


def claude(модель, системний, текст, фото, облік):
    бл = [{"type": "text", "text": текст}]
    for ф in фото:
        бл.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                               "data": base64.b64encode(open(ф, "rb").read()).decode()}})
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": бл}}, ensure_ascii=False) + "\n"
    with tempfile.TemporaryDirectory(prefix="прохід-код-") as тека:
        п = subprocess.run([БІН, "-p", "--model", модель, "--effort", "low", "--tools", "", "--strict-mcp-config",
                            "--no-session-persistence", "--input-format", "stream-json", "--output-format",
                            "stream-json", "--verbose", "--system-prompt", системний],
                           input=вхід, capture_output=True, text=True, timeout=600, cwd=тека,
                           env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    ітог = None
    for л in п.stdout.splitlines():
        try:
            о = json.loads(л)
        except ValueError:
            continue
        if о.get("type") == "result":
            ітог = о
    if not ітог or ітог.get("subtype") != "success" or ітог.get("is_error"):
        raise RuntimeError((str((ітог or {}).get("result")) + " " + п.stderr)[-300:])
    u = ітог["usage"]
    облік["вхід"] += u["input_tokens"] + u["cache_creation_input_tokens"] + u["cache_read_input_tokens"]
    облік["вхід_кеш_читання"] += u["cache_read_input_tokens"]
    облік["вихід"] += u["output_tokens"]
    облік["моделі"] = sorted(set(облік.get("моделі", [])) | set(ітог.get("modelUsage") or {}))
    return ітог.get("result") or ""


def lms(модель, адреса, системний, текст, фото, облік):
    вміст = [{"type": "text", "text": текст}] + [
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,"
                                            + base64.b64encode(open(ф, "rb").read()).decode()}} for ф in фото]
    тіло = {"model": модель, "temperature": 0, "max_tokens": 6000,
            "messages": [{"role": "system", "content": системний}, {"role": "user", "content": вміст}]}
    з = urllib.request.Request(адреса.rstrip("/") + "/chat/completions", data=json.dumps(тіло).encode(),
                               headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(з, timeout=900) as в:
        відп = json.load(в)
    u = відп.get("usage") or {}
    облік["вхід"] += u.get("prompt_tokens", 0)
    облік["вихід"] += u.get("completion_tokens", 0)
    return відп["choices"][0]["message"].get("content") or ""


def міст(модель, системний, текст, фото, облік):
    вміст = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                          "data": base64.b64encode(open(ф, "rb").read()).decode()}} for ф in фото]
    вміст.append({"type": "text", "text": текст})
    тіло = {"model": модель, "max_tokens": 6000, "thinking": {"type": "disabled"},
            "system": [{"type": "text", "text": системний, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": вміст}]}
    з = urllib.request.Request(МІСТ, data=json.dumps(тіло).encode(), headers={
        "Content-Type": "application/json", "x-lyusterko-token": "tok-stub", "Origin": "https://mightyrochy.github.io",
        "User-Agent": "lyusterko-zapys/1.0"})  # Cloudflare відкидає типовий агент urllib (1010)
    with urllib.request.urlopen(з, timeout=600) as в:
        відп = json.load(в)
        облік["модель_моста"] = в.headers.get("x-model")
    u = відп.get("usage") or {}
    облік.setdefault("токени_викликів", []).append(u)
    облік["вхід"] += u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    облік["вхід_кеш_читання"] += u.get("cache_read_input_tokens", 0)
    облік["вихід"] += u.get("output_tokens", 0)
    return "".join(б.get("text", "") for б in відп.get("content", []) if б.get("type") == "text")


def головна():
    а = argparse.ArgumentParser()
    а.add_argument("рушій")
    а.add_argument("журнал")
    а.add_argument("--сорок", action="store_true")
    а.add_argument("--паралельно", type=int, default=4)
    а.add_argument("--ліміт", type=int, default=10 ** 9)
    а.add_argument("--адреса", default="http://127.0.0.1:1234/v1")
    арг = а.parse_args()
    рушій, _, модель = арг.рушій.partition(":")
    if рушій not in ("claude", "lms", "міст") or not модель:
        sys.exit("рушій — claude:<модель>, lms:<модель> чи міст:<модель>")
    виб = json.load(open(os.path.join(ТУТ, "../дані/вибірка.json"), encoding="utf-8"))
    if арг.сорок:
        import yaml
        сорок = [п["ід"] for п in yaml.safe_load(open(os.path.join(КОРІНЬ, "аудит/звіти/запис-речі-код/приклади.yaml"),
                                                       encoding="utf-8"))]
        виб = [в for в in виб if в["ід"] in сорок]
    виб = виб[:арг.ліміт]
    R = {}
    for л in gzip.open(os.path.join(КОРІНЬ, "каталог_записи_v1.jsonl.gz"), "rt", encoding="utf-8"):
        р = json.loads(л)
        if "ід" in р:
            R[р["ід"]] = р
    готові = set()
    if os.path.exists(арг.журнал):
        for л in open(арг.журнал, encoding="utf-8"):
            з = json.loads(л)
            if з.get("статус") == "ok":
                готові.add(з["ід"])
    замок = threading.Lock()

    def одна(в):
        ід = в["ід"]
        р = R[ід]
        фото = sorted(glob.glob("%s/%s-[12].jpg" % (ТЕКА_Ф, ід)))
        таблиця = P(р, "таблиця_мірок")
        облік = {"вхід": 0, "вхід_кеш_читання": 0, "вихід": 0}
        відповіді = []

        def модель_запису(системний, текст, ф):
            сире = (claude(модель, системний, текст, ф, облік) if рушій == "claude"
                    else міст(модель, системний, текст, ф, облік) if рушій == "міст"
                    else lms(модель, арг.адреса, системний, текст, ф, облік))
            відповіді.append(сире)
            return чистий_json(сире)

        з = {"ід": ід, "рушій": рушій, "модель": модель, "слот": в["слот"], "фото": len(фото)}
        поч = time.time()
        for _ in range(3):
            відповіді.clear()
            try:
                # Рядок журналу — один прохід (`З.прохід`); два журнали зводить `зведення_коду.py` тим самим
                # `З.звести`, що й запис продукту (`З.записати` — два проходи).
                п = З.прохід(місце(в["слот"]), поля_крамниці(р), фото, модель_запису,
                             таблиця[:1400] if таблиця else None)
                запис = З.звести(п, п, місце(в["слот"]))
                з.update({"статус": "ok", "запис": запис})
                break
            except Exception as e:  # noqa: BLE001 — збій виклику пишемо в журнал і пробуємо ще
                з.update({"статус": "збій", "помилка": f"{type(e).__name__}: {e}"[:300]})
        з.update({"с": round(time.time() - поч, 1), **облік, "відповіді": відповіді})
        with замок, open(арг.журнал, "a", encoding="utf-8") as ф:
            ф.write(json.dumps(з, ensure_ascii=False) + "\n")
        return з["статус"]

    # Речі лише з чужими кадрами (логотип, банер — `кадри_чужі.json`, крок 6) прохід оминає: модель описала б логотип.
    оминути = set(json.load(open(os.path.join(КОРІНЬ, "аудит/звіти/запис-речі-код/дані/кадри_чужі.json"),
                                 encoding="utf-8"))["оминути"])
    черга = [в for в in виб if в["ід"] not in готові and в["ід"] not in оминути]
    with ThreadPoolExecutor(арг.паралельно) as п:
        підсумок = list(п.map(одна, черга))
    print(арг.рушій, "речей", len(черга), "ok", підсумок.count("ok"), "збоїв", len(підсумок) - підсумок.count("ok"),
          "готових раніше", len(готові))
    return 0


if __name__ == "__main__":
    sys.exit(головна())
