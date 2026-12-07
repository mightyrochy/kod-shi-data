"""Матеріал підошви (`sole_material`) у записі речі проти слів крамниці: 42 пари каталогу показу.

    python3 аудит/проби/добір-наново-0612/скрипти/підошва_запису.py читати <очима.tsv> <журнал.jsonl>
        [--фото ТЕКА] [--паралельно N] [--модель claude-haiku-5-5]
    python3 аудит/проби/добір-наново-0612/скрипти/підошва_запису.py порівняти <очима.tsv> <до.jsonl[.gz]>
        <після.jsonl[.gz]> <вихід.md>

(з кореня репозиторію). Читання — прилад проходу (паспорт `Річ-запис-речі`, п.24): картка речі `пул.картка` і кадри
`прохід_каталог.кадри_речі` (`аудит/проби/запис-речі-каталог/скрипти`), один виклик `ядро.запис.записати` — кодом і
словником того знімка репозиторію, де лежить скрипт (ДО — копія скрипта в знімку `main`); модель — Haiku за
підпискою, `claude -p` (п.21). Кадри лягають у теку `--фото` один раз: ДО й ПІСЛЯ бачать ті самі байти.

Аркуш очима (`очима.tsv`): матеріал підошви, який називають слова крамниці на картці моделі, кодом запису; «a|b» —
крамниця назвала два (параметр і опис розходяться чи підошва з двох матеріалів), «—» — крамниця матеріалу не назвала.
Запис згоден, коли кожен його код (кандидати «не певний» теж) — серед названих, а коли не названо нічого, — коли запис
каже «невідомо». Поля нема (запис не склався, речі нема в журналі, вид поза взуттям, модель поле пропустила) — незгода. На аркуші порівняння поруч — рядки й речення слів крамниці, що називають підошву."""
import argparse
import base64
import gzip
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor

ТУТ = os.path.dirname(os.path.abspath(__file__))
КОРІНЬ = os.path.abspath(os.path.join(ТУТ, "../../../.."))
sys.path.insert(0, os.path.join(КОРІНЬ, "аудит/проби/запис-речі-каталог/скрипти"))
import пул as П  # noqa: E402  (змінює cwd на корінь репозиторію)
import прохід_каталог as ПК  # noqa: E402
from ядро import запис as З  # noqa: E402

БІН = os.environ.get("CLAUDE_BIN", "/opt/node22/bin/claude")
ПІДОШВА = re.compile(r"(?i)підошв|подошв|\bsole\b")


def очі(тсв):
    """{ід: [коди, названі крамницею]} у порядку аркуша; «—» — порожній список."""
    with open(тсв, encoding="utf-8") as ф:
        next(ф)
        рядки = [л.rstrip("\n").split("\t") for л in ф if л.strip()]
    return {ч[1]: [] if ч[2] == "—" else ч[2].split("|") for ч in рядки}


def слова_підошви(слова):
    """Рядки й речення слів крамниці, що називають підошву."""
    вихід = []
    for рядок in слова.splitlines():
        частини = re.split(r"(?<=[.!?])\s+", рядок) if рядок.startswith("опис:") else [рядок]
        вихід += [ч.strip() for ч in частини if ПІДОШВА.search(ч)]
    return вихід


def модель_claude(модель):
    def виклик(системний, текст, фото):
        бл = [{"type": "text", "text": текст}] + [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                         "data": base64.b64encode(ф).decode()}} for ф in фото]
        вхід = json.dumps({"type": "user", "message": {"role": "user", "content": бл}}, ensure_ascii=False) + "\n"
        with tempfile.TemporaryDirectory(prefix="підошва-") as тека:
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
        виклик.моделі |= set(ітог.get("modelUsage") or {})
        виклик.сирі.append(ітог.get("result") or "")
        return ПК.чистий_json(ітог.get("result") or "")
    виклик.моделі, виклик.сирі = set(), []
    return виклик


def кадри(ід_речі, к, тека):
    """Кадри речі з теки кешу; нема — завантажити (`прохід_каталог.кадри_речі`) і покласти."""
    шляхи = sorted(f for f in os.listdir(тека) if f.startswith(ід_речі + "#"))
    if шляхи:
        return [open(os.path.join(тека, f), "rb").read() for f in шляхи]
    фото, _ = ПК.кадри_речі(к)
    for н, б in enumerate(фото):
        with open(os.path.join(тека, f"{ід_речі}#{н + 1}.jpg"), "wb") as ф:
            ф.write(б)
    return фото


def картки(ідс):
    v1 = П.v1()
    рядки = {р["id"]: р for р in П.рядки_каталогу() if р["id"] in set(ідс)}
    return {і: П.картка(v1[і.split("@")[0]], рядки[і].get("слот"), list(рядки[і].get("фото") or []))[0]
            for і in ідс if і in рядки}


def читати(арг):
    os.makedirs(арг.фото, exist_ok=True)
    готові = set()
    if os.path.exists(арг.журнал):
        готові = {json.loads(л)["ід"] for л in open(арг.журнал, encoding="utf-8") if '"статус": "ok"' in л}
    ідс = [і for і in очі(арг.тсв) if і not in готові]
    к_усі = картки(ідс)
    замок = threading.Lock()

    def одна(і):
        рядок = {"ід": і}
        к = к_усі.get(і)
        if к is None:
            рядок["статус"] = "нема в каталозі"
        else:
            фото = кадри(і, к, арг.фото)
            рядок.update({"фото": len(фото), "слова_підошви": слова_підошви(к["слова"])})
            модель = модель_claude(арг.модель)
            for _ in range(3):
                модель.сирі.clear()
                try:
                    запис = З.записати(к["місце"], к["слова"], фото, модель, к["таблиця"])
                    рядок.update({"статус": "ok", "код": {п: запис["код"].get(п) for п in
                                                         ("kind", "sole_material", "tread", "sole_thickness")},
                                  "збої": запис["збої"], "моделі": sorted(модель.моделі), "сире": модель.сирі[-1]})
                    break
                except Exception as е:  # noqa: BLE001 — збій виклику: ще спроба, потім у журнал
                    рядок.update({"статус": "збій", "причина": f"{type(е).__name__}: {е}"[:300]})
        with замок, open(арг.журнал, "a", encoding="utf-8") as ф:
            ф.write(json.dumps(рядок, ensure_ascii=False) + "\n")
        return рядок["статус"]

    with ThreadPoolExecutor(арг.паралельно) as п:
        підсумок = list(п.map(одна, ідс))
    print("речей", len(ідс), "ok", підсумок.count("ok"), "інших", len(підсумок) - підсумок.count("ok"))


def матеріал(код):
    """(рядок для аркуша, [коди]) значення поля: код, «не певний: a|b», «невідомо», власне слово моделі."""
    в = (код or {}).get("sole_material")
    if isinstance(в, dict) and "не_певний" in в:
        return "не певний: " + "|".join(map(str, в["не_певний"])), [str(x) for x in в["не_певний"]]
    if isinstance(в, (list, tuple)):
        return ", ".join(map(str, в)), [str(x) for x in в]
    return str(в), [str(в)]


def згода(названі, коди):
    """Поля нема («None») — незгода: збій запису не зараховується як «крамниця мовчить»."""
    if "None" in коди:
        return False
    if not названі:
        return all(к in ("невідомо", "unknown") for к in коди)
    return all(к in названі for к in коди)


def журнал(шлях):
    """{ід: рядок ok} журналу читання (.jsonl чи стиснутий .jsonl.gz)."""
    with (gzip.open if шлях.endswith(".gz") else open)(шлях, "rt", encoding="utf-8") as ф:
        return {з["ід"]: з for з in map(json.loads, ф) if з.get("статус") == "ok"}


def порівняти(арг):
    до, після = журнал(арг.до), журнал(арг.після)
    лік = {"до": 0, "після": 0}
    т = ["| № | річ | слова крамниці про підошву | названо | ДО | ПІСЛЯ |", "|---|---|---|---|---|---|"]
    мітки = очі(арг.тсв)
    for н, (і, названі) in enumerate(мітки.items()):
        рядки = (після.get(і) or до.get(і) or {}).get("слова_підошви") or []
        клітинки = []
        for ключ, ж in (("до", до), ("після", після)):
            текст, коди = матеріал(ж.get(і, {}).get("код"))
            г = згода(названі, коди)
            лік[ключ] += г
            клітинки.append(f"{текст.replace('|', '/')} {'✓' if г else '✗'}")
        слова = " · ".join(р.replace("|", "/")[:110] for р in рядки) or "—"
        т.append(f"| {н} | {і} | {слова} | {', '.join(названі) or '—'} | " + " | ".join(клітинки) + " |")
    всього = len(мітки)
    підсумок = ["| запис | згоден зі словами крамниці |", "|---|---|"] + [f"| {к} | {з} з {всього} |"
                                                                          for к, з in лік.items()]
    with open(арг.вихід, "w", encoding="utf-8") as ф:
        ф.write("\n".join(підсумок + [""] + т) + "\n")
    print("\n".join(підсумок))


def головна():
    а = argparse.ArgumentParser()
    п = а.add_subparsers(dest="дія", required=True)
    ч = п.add_parser("читати")
    ч.add_argument("тсв")
    ч.add_argument("журнал")
    ч.add_argument("--фото", default="/tmp/підошва-фото")
    ч.add_argument("--паралельно", type=int, default=6)
    ч.add_argument("--модель", default="claude-haiku-5-5")
    с = п.add_parser("порівняти")
    for назва in ("тсв", "до", "після", "вихід"):
        с.add_argument(назва)
    арг = а.parse_args()
    (читати if арг.дія == "читати" else порівняти)(арг)


if __name__ == "__main__":
    головна()
