#!/usr/bin/env python3
"""#7064: кольори, названі словами R-CHEV-15 і K-COMP-03 у запитах складання, проти барв записів речей того самого запиту.
Рядок пулу знаходиться в каталозі за описом; барва — `code.colour` запису. Вжиток (з джерела/): кольори.py <вихід.json>"""
import json, re, sys, glob, importlib.util
from pathlib import Path
Т = Path(__file__).resolve().parent
К = Т.parents[2]
sys.path.insert(0, str(К / "джерела"))
from ядро import протокол  # noqa: E402
from ядро.item_record import decode  # noqa: E402,F401
from ядро.відтінки import ВІДТІНКИ  # noqa: E402

s = importlib.util.spec_from_file_location("а", Т / "аналіз.py"); а = importlib.util.module_from_spec(s); s.loader.exec_module(а)
описи = {}
for р in протокол._каталог({"каталог": str(К / "джерела/каталог_повний.xml")}):
    з = р.get("мітки_речі") or {}
    if з.get("опис") or з.get("description"):
        описи.setdefault((з.get("description") or з.get("опис")).strip(), з)
вих = {}
for д in sorted(Т.glob("*__ПІСЛЯ")):
    ряд = []
    for к in а.виклики(д):
        if к["вид"] != "складання": continue
        п = к["п"]; кол = п["pool"]["cols"]
        речі, нема = [], 0
        for р in п["pool"]["rows"]:
            р = dict(zip(кол, р)); з = описи.get(р["description"].strip())
            if not з: нема += 1; continue
            код = з.get("code") or з.get("код") or {}
            кольори = код.get("colour") or код.get("колір") or []
            відт = [c.get("shade") for c in кольори] if isinstance(кольори, list) else []
            речі.append({"вид": р["kind"], "відтінки": відт, "комір": код.get("collar")})
        слова = {x["id"]: x["rule"] for x in п["style_rules"] if x.get("id") in ("R-CHEV-15", "K-COMP-03")}
        числа = {}
        for ід, текст in слова.items():
            for колір in [c for c in ВІДТІНКИ if re.search(r"(?<![\w])%s(?![\w])" % c, текст)]:
                де = [x for x in речі if колір in x["відтінки"]]
                родина = [x for x in речі if any(ВІДТІНКИ.get(в, {}).get("родина") == ВІДТІНКИ[колір]["родина"] for в in x["відтінки"])]
                види = lambda гр: {в: sum(1 for x in гр if x["вид"] == в) for в in sorted({x["вид"] for x in гр})}
                числа.setdefault(ід, {})[колір] = {"цей відтінок": види(де), "шарфів цієї родини": sum(1 for x in родина if x["вид"] == "scarf")}
        ряд.append({"№": к["№"], "рядків": len(п["pool"]["rows"]), "без запису": нема, "слова": слова, "числа": числа})
    вих[д.name.replace("__ПІСЛЯ", "")] = ряд
Path(sys.argv[1]).write_text(json.dumps(вих, ensure_ascii=False, indent=1), encoding="utf-8")
