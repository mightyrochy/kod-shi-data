#!/usr/bin/env python3
"""#7192: кольори обраної схеми (`person.palette.scheme_colours` запиту складання) на речах рук 1–2 — за родинами всіх
кольорів запису речі (`code.colour`, основний і додаткові). Вжиток (/usr/bin/python3.12 -I): схеми.py <вихід.json>"""
import importlib.util, json, sys
from pathlib import Path
Т = Path(__file__).resolve().parent
sys.path.insert(0, str(Т.parents[2] / "джерела"))
from ядро import протокол, пул  # noqa: E402
from ядро.відтінки import ВІДТІНКИ  # noqa: E402
s = importlib.util.spec_from_file_location("а", Т / "аналіз.py"); а = importlib.util.module_from_spec(s); s.loader.exec_module(а)
каталог = протокол._каталог({"каталог": str(Т.parents[2] / "джерела/каталог_повний.xml")})
пул.прочитаний_каталог(каталог)
за_ід = пул.рядки_за_ід(каталог)
РЕЧІ = json.loads((Т / "речі.json").read_text(encoding="utf-8"))
вих = {}
for н in ("ж2_побачення_вечір_тріада", "колір_без_речі", "ж1_робота_блуза_фото", "ж4_пошук_театр"):
    п = [к for к in а.виклики(Т / (н + "__ПІСЛЯ")) if к["вид"] == "складання"][0]["п"]["person"]["palette"]["value"]
    вих[н] = {"схема": п["scheme"], "кольори": п["palette_colours"], "scheme_colours": п["scheme_colours"], "руки": {}}
    for карт in РЕЧІ[н]["картки"]:
        речі = []
        for і in карт["речі"]:
            ряд = за_ід.get(і["id"]) if "@" in і["id"] else None
            код = (ряд or {}).get("мітки_речі", {}).get("code") or (ряд or {}).get("мітки_речі", {}).get("код") or {}
            речі.append({"назва": і["назва"], "родини": [(ВІДТІНКИ.get(c["shade"], {}).get("родина"), c["shade"], c.get("share"))
                                                          for c in (код.get("colour") or [])]})
        вих[н]["руки"][str(карт["рука"])] = речі
Path(sys.argv[1]).write_text(json.dumps(вих, ensure_ascii=False, indent=1), encoding="utf-8")
