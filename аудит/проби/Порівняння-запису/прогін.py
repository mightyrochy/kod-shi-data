#!/usr/bin/env python3
"""Прогони порівняння: один запуск стенда = сцена + сід + бік.

    python3 прогін.py --дні сім.txt [--сіди 3,13,23] [--боки архів,гілка] [--воркерів 2] [--куди прогони]
    python3 прогін.py --без-моделі …        # заглушка стенда замість живої моделі (перевірка самого скрипта)

Уривається й продовжується: завершений запуск (`результат.json` з тим самим SHA й станом «картки» чи «збій продукту») не
повторюється; обірваний і той, де впало середовище, перекладається в `…__спроба<N>` (лог лишається) і йде наново.
Стани: «картки» — зібрано образ руки 1; «збій середовища» — не відповів `claude`, упав браузер, мережа чи диск, або
стенд не зробив жодного виклику моделі; «збій продукту» — модель відповідала, а карток нема чи картка руки 1 — збій.
Три збої середовища поспіль — пачка спиняється. Дерева й збірки: /tmp/дерево-<бік>, /tmp/збірка-<бік>.
"""
import argparse, json, os, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
from дні import ДНІ  # noqa: E402

СЕРЕДОВИЩЕ = re.compile(r"browserType\.launch|Target (page, context or browser )?(has been )?closed|Target crashed|ENOSPC|No space left|"
                        r"ERR_PROXY|ECONNRESET|ENOTFOUND|EAI_AGAIN|Cannot find module|MemoryError|out of memory", re.I)
СТЕЛЯ_С = 1500
замок = threading.Lock()
поспіль = 0


def стан_прогону(тека, rc, без_моделі):
    лог = (тека / "лог.txt").read_text(encoding="utf-8", errors="replace")
    ціна = тека / "ціна.jsonl"
    виклики = [json.loads(л) for л in ціна.read_text(encoding="utf-8").splitlines()] if ціна.exists() else []
    впалі = [в for в in виклики if в["rc"] != 0 or not в["result"] or в["result"].get("is_error")]
    вихід = next((тека / "знімки").glob("вихід_збору_seed*.json"), None)
    картки = json.loads(вихід.read_text(encoding="utf-8"))["картки"] if вихід else []
    перша = next((к for к in картки if str(к.get("рука")) == "1"), None)
    if перша and not перша.get("збій") and перша.get("речі"):
        return "картки", ""
    if впалі:
        р = впалі[0]["result"] or {}
        return "збій середовища", f"claude rc {впалі[0]['rc']}: {str(р.get('result'))[:200]}"
    if (м := СЕРЕДОВИЩЕ.search(лог)):
        return "збій середовища", м.group(0)
    if rc is None:
        return "збій середовища", f"стенд не скінчився за {СТЕЛЯ_С} с"
    if not без_моделі and not виклики:
        return "збій середовища", "жодного виклику моделі"
    return "збій продукту", f"картка руки 1: {json.dumps(перша, ensure_ascii=False)[:300]}" if перша else "карток нема"


def прогнати(день, сід, бік, а):
    global поспіль
    тека = а.куди / f"{день['сцена']}__с{сід}__{бік}"
    корінь = Path(f"/tmp/дерево-{бік}")
    sha = subprocess.check_output(["git", "-C", str(корінь), "rev-parse", "HEAD"], text=True).strip()
    запис = тека / "результат.json"
    if запис.exists():
        р = json.loads(запис.read_text(encoding="utf-8"))
        if р["sha"] == sha and р["стан"] != "збій середовища" and р["без_моделі"] == а.без_моделі:
            return р
    if поспіль >= 3:
        return None
    if тека.exists():
        н = 1
        while (стара := тека.with_name(f"{тека.name}__спроба{н}")).exists():
            н += 1
        тека.rename(стара)
    (тека / "VIDPOVIDI").mkdir(parents=True)
    (тека / "знімки").mkdir()
    env = dict(os.environ, SCENA=день["сцена"], CHAT_TEXT=день["слова"], SMUGA_POGODY=день["смуга"], OTSINKA="0", FOTO="1",
               ZHYVA_EFFORT="low", ZHINKA=str(корінь / f"аудит/проби/жінки/{день['жінка']}.json"),
               VIDPOVIDI=str(тека / "VIDPOVIDI"), ZNIMKY=str(тека / "знімки"), ZVIT_OUT=str(тека / "вердикти.txt"),
               CHROMIUM="/opt/pw-browsers/chromium", NODE_PATH="/opt/node-tools/node_modules")
    for к in ("MODEL", "MODEL_MOVA", "ZHYVA", "PASPORT", "FOTO_RECHI"):
        env.pop(к, None)
    if день["фото"]:
        env["FOTO_RECHI"] = день["фото"]
    if а.без_моделі:
        env["PASPORT"] = json.dumps(день["паспорт"], ensure_ascii=False)
        env["FOTO"] = "0"
    else:
        env.update(ZHYVA="sonnet", ZHYVA_BIN=str(ТУТ / "claude_обгортка.py"))
    поч, ч0 = datetime.now(timezone.utc).isoformat(), time.time()
    with open(тека / "лог.txt", "w", encoding="utf-8") as л:
        try:
            rc = subprocess.run(["node", "аудит/проби/рв6_стенд.js", "http://127.0.0.1:8765", f"/tmp/збірка-{бік}", "/tmp/pyodide", str(сід)],
                                cwd=корінь, env=env, stdout=л, stderr=subprocess.STDOUT, timeout=СТЕЛЯ_С).returncode
        except subprocess.TimeoutExpired:
            rc = None
    стан, чому = стан_прогону(тека, rc, а.без_моделі)
    р = {"сцена": день["сцена"], "сід": сід, "бік": бік, "sha": sha, "стан": стан, "чому": чому, "rc": rc, "початок": поч,
         "секунд": round(time.time() - ч0), "воркерів": а.воркерів, "без_моделі": а.без_моделі, "слова": день["слова"],
         "фото": день["фото"]}
    запис.write_text(json.dumps(р, ensure_ascii=False, indent=1), encoding="utf-8")
    with замок:
        поспіль = поспіль + 1 if стан == "збій середовища" else 0
        print(f"{тека.name}: {стан} {чому} · {р['секунд']} с · rc {rc}", flush=True)
    return р


def головна():
    п = argparse.ArgumentParser(description=__doc__)
    п.add_argument("--дні", required=True, help="файл (по сцені на рядок) або сцени через кому")
    п.add_argument("--сіди", default="3,13,23")
    п.add_argument("--боки", default="архів,гілка")
    п.add_argument("--воркерів", type=int, default=1)
    п.add_argument("--куди", type=Path, default=ТУТ / "прогони")
    п.add_argument("--без-моделі", dest="без_моделі", action="store_true")
    а = п.parse_args()
    а.куди = а.куди.resolve()
    назви = Path(а.дні).read_text(encoding="utf-8").split() if Path(а.дні).is_file() else а.дні.split(",")
    дні = {д["сцена"]: д for д in ДНІ}
    чужі = [н for н in назви if н not in дні]
    if чужі:
        п.error(f"нема таких днів у дні.py: {чужі}")
    # Обидва боки одного дня й сіду — поруч: перерваний прогін лишає цілі пари.
    роботи = [(дні[н], int(с), б) for с in а.сіди.split(",") for н in назви for б in а.боки.split(",")]
    with ThreadPoolExecutor(а.воркерів) as х:
        рез = list(х.map(lambda р: прогнати(*р, а), роботи))
    стани = [р["стан"] if р else "не запускався" for р in рез]
    print({с: стани.count(с) for с in sorted(set(стани))})
    sys.exit(0 if all(с == "картки" for с in стани) else 1)


if __name__ == "__main__":
    головна()
