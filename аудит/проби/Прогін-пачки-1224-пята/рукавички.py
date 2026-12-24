#!/usr/bin/env python3
"""#7192: рукавички theoriginals — на яких картках рук 1–2 стоять і скільки різних таких пар було в запитах складання
того самого прогону (рядок пулу знаходиться в каталозі за описом). Вжиток (/usr/bin/python3.12 -I): рукавички.py <вихід>"""
import importlib.util, json, sys
from pathlib import Path
Т = Path(__file__).resolve().parent
sys.path.insert(0, str(Т.parents[2] / "джерела"))
from ядро import протокол, пул  # noqa: E402
s = importlib.util.spec_from_file_location("а", Т / "аналіз.py"); а = importlib.util.module_from_spec(s); s.loader.exec_module(а)
каталог = протокол._каталог({"каталог": str(Т.parents[2] / "джерела/каталог_повний.xml")})
пул.прочитаний_каталог(каталог)
за_ід = пул.рядки_за_ід(каталог)
за_описом = {}
for ід, ряд in за_ід.items():
    оп = (ряд.get("мітки_речі") or {}).get("опис")
    if оп: за_описом.setdefault(оп.strip(), set()).add(ід)
РЕЧІ = json.loads((Т / "речі.json").read_text(encoding="utf-8"))
вих = {}
for д in sorted(Т.glob("*__ПІСЛЯ")):
    н = д.name.replace("__ПІСЛЯ", "")
    пари, усі = set(), []
    першийзбір = [к for к in а.виклики(д) if к["вид"] == "складання"][:2]
    for в in першийзбір:
        кол = в["п"]["pool"]["cols"]
        for р in в["п"]["pool"]["rows"]:
            р = dict(zip(кол, р))
            if р["kind"] != "gloves": continue
            знайдені = за_описом.get((р.get("description") or "").strip(), set())
            усі.append(sorted(знайдені))
            пари.update(i for i in знайдені if i.endswith("@theoriginals.com.ua"))
    на = [(к["рука"], і["id"]) for к in РЕЧІ[н]["картки"] for і in к["речі"]
          if і["id"].endswith("@theoriginals.com.ua") and "рукавич" in і["назва"].lower()]
    вих[н] = {"на_картках": на, "пар_theoriginals_у_запиті": sorted(пари), "рядків_рукавичок_у_двох_запитах": len(усі),
              "без_запису": sum(1 for x in усі if not x)}
Path(sys.argv[1]).write_text(json.dumps(вих, ensure_ascii=False, indent=1), encoding="utf-8")
