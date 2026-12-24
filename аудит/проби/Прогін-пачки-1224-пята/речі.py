#!/usr/bin/env python3
"""#7114: речі карток рук 1–2 з номером каталогу й основним кольором запису (`code.colour`, найбільша частка), а рядки
пулів складання — з тим самим кольором. Вжиток (/usr/bin/python3.12): речі.py <вихід.json>"""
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
за_описом = {}
for р in каталог:
    з = р.get("мітки_речі") or {}
    if з.get("опис"): за_описом.setdefault(з["опис"].strip(), з)


def кольори(з):
    код = з.get("код") or з.get("code") or {}
    к = код.get("colour") or []
    return sorted(к, key=lambda x: -(x.get("share") or 0)) if isinstance(к, list) else []


def укр(відтінок):
    return ВІДТІНКИ.get(відтінок, {}).get("uk", відтінок)


її = {f"own-{i}": р["каталожний_ід"] for i, р in enumerate(json.loads((Т / "гардероб.json").read_text(encoding="utf-8")))}
вих = {}
for д in sorted(Т.glob("*__ПІСЛЯ")):
    н = д.name.replace("__ПІСЛЯ", "")
    зб = json.loads((д / "знімки/вихід_збору_seed3.json").read_text(encoding="utf-8"))
    картки = []
    for к in зб["картки"]:
        if к["рука"] not in (1, 2): continue
        речі = []
        for р in к["речі"]:
            іd = її.get(р["id"], р["id"])
            ряд = за_ід.get(іd) if "@" in іd else None
            кл = кольори(ряд["мітки_речі"]) if ряд else []
            речі.append({"id": р["id"], "номер": (іd.split("@")[0] + (" (її)" if р["id"] in її else "")) if "@" in іd else "без номера",
                         "назва": р["назва"], "слот": р["слот"], "відтінок": кл[0]["shade"] if кл else None,
                         "колір": укр(кл[0]["shade"]) if кл else "кольору в записі нема"})
        картки.append({"рука": к["рука"], "речі": речі, "текст": к.get("текст")})
    пули = []
    for в in а.виклики(д):
        if в["вид"] != "складання": continue
        кол = в["п"]["pool"]["cols"]
        ряди = [dict(zip(кол, р)) for р in в["п"]["pool"]["rows"]]
        зел, без = [], 0
        for р in ряди:
            з = за_описом.get((р.get("description") or "").strip())
            if not з: без += 1; continue
            кл = кольори(з)
            if кл and ВІДТІНКИ.get(кл[0]["shade"], {}).get("родина") in ("green", "olive"):
                зел.append({"вид": р.get("kind"), "відтінок": кл[0]["shade"]})
        пули.append({"рядків": len(ряди), "без запису": без, "зелених": len(зел), "за видом": {в_: sum(1 for x in зел if x["вид"] == в_) for в_ in sorted({x["вид"] for x in зел})}, "shorts": sum(1 for р in ряди if "short" in str(р.get("kind"))), "вихід": в["вихід"], "с": round(в["с"], 1)})
    вих[н] = {"картки": картки, "пули": пули}
Path(sys.argv[1]).write_text(json.dumps(вих, ensure_ascii=False, indent=1), encoding="utf-8")
print(sorted({ВІДТІНКИ[x]["родина"] for x in ВІДТІНКИ}))
