"""Дошка 17713: висота халяви (`shoe_height`) у записі речі проти 40 пар, переглянутих очима.

    python3 аудит/проби/добір-наново-0612/скрипти/халява_запису.py читати <очима.tsv> <журнал.jsonl>
        [--фото ТЕКА] [--паралельно N] [--модель claude-haiku-5-5]
    python3 аудит/проби/добір-наново-0612/скрипти/халява_запису.py порівняти <очима.tsv> <до.jsonl[.gz]>
        <після.jsonl[.gz]> <вихід.md>

(з кореня репозиторію). Читання — прилад проходу (паспорт `Річ-запис-речі`, п.24): картка речі `пул.картка` і кадри
`прохід_каталог.кадри_речі` (`аудит/проби/запис-речі-каталог/скрипти`), один виклик `ядро.запис.записати` — кодом і
словником того знімка репозиторію, де лежить скрипт (ДО — копія скрипта в знімку `main`); модель — Haiku за
підпискою, `claude -p` (п.21). Кадри лягають у теку `--фото` один раз: читання ДО й ПІСЛЯ бачать ті самі байти.
Журнал дописується, готові речі вдруге не йдуть.

Порівняння зводить очі (`висота халяви очима`), запис каталогу зараз (`каталог_записи_речей_v1.json.gz`), ДО й ПІСЛЯ,
висоту халяви крамниці (`shop_measurements`, shaft_height) і вид; пари без фото чи «не видно» очима не лічить, а
запис без поля (None) лічить незгодою."""
import argparse
import base64
import gzip
import json
import os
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
# Очі → коди шкали «тіло», які з ними згодні: «коліно» — на колінній чашці чи трохи нижче; «литка» — на найширшому
# місці литки чи поруч; діапазон запису згоден, коли обидва його кінці в цьому наборі.
ОЧІ = {"коліно": {"knee", "below_knee"}, "під коліном": {"below_knee", "knee"},
       "литка": {"mid_calf", "low_calf", "below_knee"}, "литка чи нижче": {"mid_calf", "low_calf"},
       "нижче литки": {"low_calf", "mid_calf"}, "туфлі": {"foot"}}


def очі(тсв):
    """[(ід, назва, мітка очима без «(на нозі)»)] у порядку таблиці."""
    рядки = []
    with open(тсв, encoding="utf-8") as ф:
        next(ф)
        for л in ф:
            ч = л.rstrip("\n").split("\t")
            рядки.append((ч[1], ч[2], ч[3].replace("(на нозі)", "").strip()))
    return рядки


def модель_claude(модель):
    def виклик(системний, текст, фото):
        бл = [{"type": "text", "text": текст}] + [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                         "data": base64.b64encode(ф).decode()}} for ф in фото]
        вхід = json.dumps({"type": "user", "message": {"role": "user", "content": бл}}, ensure_ascii=False) + "\n"
        with tempfile.TemporaryDirectory(prefix="халява-") as тека:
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


def кадри(ід, к, тека):
    """Кадри речі з теки кешу; нема — завантажити (`прохід_каталог.кадри_речі`) і покласти."""
    шляхи = sorted(f for f in os.listdir(тека) if f.startswith(ід + "#"))
    if шляхи:
        return [open(os.path.join(тека, f), "rb").read() for f in шляхи]
    фото, _ = ПК.кадри_речі(к)
    for н, б in enumerate(фото):
        with open(os.path.join(тека, f"{ід}#{н + 1}.jpg"), "wb") as ф:
            ф.write(б)
    return фото


def читати(арг):
    os.makedirs(арг.фото, exist_ok=True)
    готові = set()
    if os.path.exists(арг.журнал):
        готові = {json.loads(л)["ід"] for л in open(арг.журнал, encoding="utf-8") if '"статус": "ok"' in л}
    пари = [(ід, назва) for ід, назва, мітка in очі(арг.тсв) if ід not in готові]
    v1 = П.v1()
    рядки = {р["id"]: р for р in П.рядки_каталогу() if р["id"] in {ід for ід, _ in пари}}
    замок = threading.Lock()

    def одна(пара):
        ід, назва = пара
        р = рядки.get(ід)
        рядок = {"ід": ід, "назва": назва}
        if р is None:
            рядок["статус"] = "нема в каталозі"
        else:
            к, _ = П.картка(v1[ід.split("@")[0]], р.get("слот"), list(р.get("фото") or []))
            фото = кадри(ід, к, арг.фото)
            рядок["фото"] = len(фото)
            модель = модель_claude(арг.модель)
            for _ in range(3):
                модель.сирі.clear()
                try:
                    запис = З.записати(к["місце"], к["слова"], фото, модель, к["таблиця"])
                    рядок.update({"статус": "ok", "код": {п: запис["код"].get(п) for п in
                                                         ("kind", "shoe_height", "shop_measurements", "nickname")},
                                  "збої": запис["збої"], "моделі": sorted(модель.моделі), "сире": модель.сирі[-1]})
                    break
                except Exception as е:  # noqa: BLE001 — збій виклику: ще спроба, потім у журнал
                    рядок.update({"статус": "збій", "причина": f"{type(е).__name__}: {е}"[:300]})
        with замок, open(арг.журнал, "a", encoding="utf-8") as ф:
            ф.write(json.dumps(рядок, ensure_ascii=False) + "\n")
        return рядок["статус"]

    with ThreadPoolExecutor(арг.паралельно) as п:
        підсумок = list(п.map(одна, пари))
    print("речей", len(пари), "ok", підсумок.count("ok"), "інших", len(підсумок) - підсумок.count("ok"))


def висота(код):
    """Значення поля рядком: «knee», «below_knee–knee», «не певний: a|b», «невідомо»."""
    в = (код or {}).get("shoe_height")
    if isinstance(в, (list, tuple)):
        return "–".join(map(str, в))
    if isinstance(в, dict) and "не_певний" in в:
        return "не певний: " + "|".join(map(str, в["не_певний"]))
    return str(в)


def згода(мітка, значення):
    """Чи згоден запис з очима: кожен код значення (кінці діапазону, кандидати) — з набору мітки."""
    if мітка not in ОЧІ:
        return None
    коди = значення.replace("не певний: ", "").replace("|", "–").split("–")
    return all(к in ОЧІ[мітка] for к in коди)


def халява_крамниці(код):
    м = (код or {}).get("shop_measurements")
    return ", ".join(f"{x.get('value')}" for x in (м if isinstance(м, list) else ())
                     if isinstance(x, dict) and x.get("what") == "shaft_height") or "—"


def журнал(шлях):
    """{ід: рядок ok} журналу читання (.jsonl чи стиснутий .jsonl.gz)."""
    with (gzip.open if шлях.endswith(".gz") else open)(шлях, "rt", encoding="utf-8") as ф:
        return {з["ід"]: з for з in map(json.loads, ф) if з.get("статус") == "ok"}


def порівняти(арг):
    with gzip.open(os.path.join(КОРІНЬ, "каталог_записи_речей_v1.json.gz"), "rt", encoding="utf-8") as ф:
        зараз = json.load(ф)
    до, після = журнал(арг.до), журнал(арг.після)
    лік = {"зараз": [0, 0], "до": [0, 0], "після": [0, 0]}
    т = ["| № | річ | очі | крамниця, см | запис зараз | ДО | ПІСЛЯ | вид ПІСЛЯ |", "|---|---|---|---|---|---|---|---|"]
    for н, (ід, назва, мітка) in enumerate(очі(арг.тсв)):
        з = {"зараз": висота((зараз.get(ід) or {}).get("код")), "до": висота(до.get(ід, {}).get("код")),
             "після": висота(після.get(ід, {}).get("код"))}
        for ключ, значення in з.items():
            г = згода(мітка, значення)
            if г is not None:
                лік[ключ][0] += г
                лік[ключ][1] += 1
        знак = {True: "✓", False: "✗", None: ""}
        т.append(f"| {н} | {назва[:40]} | {мітка} | {халява_крамниці(після.get(ід, до.get(ід, {})).get('код'))} | "
                 + " | ".join(f"{з[к]} {знак[згода(мітка, з[к])]}" for к in ("зараз", "до", "після"))
                 + f" | {(після.get(ід, {}).get('код') or {}).get('kind')} |")
    підсумок = ["| запис | згоден з очима |", "|---|---|"] + [f"| {к} | {з} з {в} |" for к, (з, в) in лік.items()]
    with open(арг.вихід, "w", encoding="utf-8") as ф:
        ф.write("\n".join(підсумок + [""] + т) + "\n")
    print("\n".join(підсумок))


def головна():
    а = argparse.ArgumentParser()
    п = а.add_subparsers(dest="дія", required=True)
    ч = п.add_parser("читати")
    ч.add_argument("тсв")
    ч.add_argument("журнал")
    ч.add_argument("--фото", default="/tmp/халява-фото")
    ч.add_argument("--паралельно", type=int, default=6)
    ч.add_argument("--модель", default="claude-haiku-5-5")
    с = п.add_parser("порівняти")
    for назва in ("тсв", "до", "після", "вихід"):
        с.add_argument(назва)
    арг = а.parse_args()
    (читати if арг.дія == "читати" else порівняти)(арг)


if __name__ == "__main__":
    головна()
