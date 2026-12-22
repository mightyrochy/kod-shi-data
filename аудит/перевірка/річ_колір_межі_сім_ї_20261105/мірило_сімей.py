"""Мірило кроку 05.11 (третя доробка 06.11) кореня Річ-колір-межі: сім'ї модуля `колір_тон` на каталозі.

Запуск із кореня репозиторію (потрібні розпакований `джерела/каталог_повний.xml` і бібліотеки лабораторії
з `джерела/лабораторія/колір_сім_ї_контури.requirements.txt`):

    python3 -W ignore аудит/перевірка/річ_колір_межі_сім_ї_20261105/мірило_сімей.py [--кеш вибірка.npz]

`--кеш` — вибірка H/V/C генератора решітки (без нього вибірку породжено наново, кілька хвилин).
Пише поруч `мірило.json`: розподіл ДО → ПІСЛЯ, причину кожного переходу, пари одного слова,
згоду решітки з точним блоком ISCC–NBS точки речі, звірку з гранями лабораторії, частку ахроматичної в
барвних блоках за воротами тону та 40 граничних свотчів (`свотчі.html` — аркуш для приймання очима).

Вердикт ПІСЛЯ — `колір_тон.сім_ї_кольору`: сім'я чи пара «a+b» (друга значна за тим самим σ). Пара одного
слова — «так», коли сім'ї двох речей перетинаються (колір на межі належить обом), «ні» — коли ні.
"""
import argparse
import collections
import hashlib
import html
import importlib.util
import json
import math
import re
import statistics
import sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[2]
ДЖЕРЕЛА = КОРІНЬ / "джерела"
sys.path.insert(0, str(ДЖЕРЕЛА))

import колір_простір_перетворення as КП  # noqa: E402
import колір_річ as КР  # noqa: E402
import колір_тон as КТ  # noqa: E402
import фід_каталог as ФК  # noqa: E402
from реєстр_правил import C as ПРАВИЛА  # noqa: E402

НЕВІДОМО = КТ.НЕВІДОМО


def генератор():
    """Модуль генератора решітки під власним іменем: Pool генератора шукає функції за ним."""
    шлях = ДЖЕРЕЛА / "лабораторія" / "колір_сім_ї_решітка.py"
    spec = importlib.util.spec_from_file_location("колір_сім_ї_решітка", шлях)
    модуль = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = модуль
    spec.loader.exec_module(модуль)
    return модуль


def причина_до(lab):
    """Чому чинна `колір_річ.сім_я` дала свою відповідь: гілка K-COL-06 чи дуга кута."""
    L, Cc, h = КП.lch(lab)
    if Cc < ПРАВИЛА["neutral_C"]:
        return f"C*<{ПРАВИЛА['neutral_C']} і b* за порогами"
    if КР._темне_буре(L, Cc, h):
        return "вікно темного бурого"
    lo, hi, cmax = ПРАВИЛА["warm_neutral"]
    if lo - 1e-9 <= h <= hi + 1e-9 and Cc <= cmax + 1e-9:
        return f"коридор теплої нейтралі h {lo}–{hi}, C*≤{cmax}"
    lo, hi, _ = ПРАВИЛА["cool_neutral"]
    if lo - 1e-9 <= h <= hi + 1e-9 and КР.нейтраль(lab) == "холодна":
        return f"коридор холодної нейтралі h {lo}–{hi}"
    for lo, hi, назва in КР.FAMILIES:
        if (lo <= h < hi) if lo < hi else (h >= lo or h < hi):
            return f"дуга h {lo}–{hi}"
    return "поза дугами"


def описи_сімей():
    """Опис області кожної сім'ї з таблиці `колір_сім_ї_вікна.md` (останній стовпчик рядка)."""
    описи = {}
    for рядок in (ДЖЕРЕЛА / "колір_сім_ї_вікна.md").read_text(encoding="utf-8").splitlines():
        м = re.match(r"\| `(\w+)` \| [^|]+ \| ([^|]+) \| [^|]+ \| ([^|]+) \|", рядок)
        if м:
            описи[м.group(1)] = {"блоки": м.group(2).strip(), "область": м.group(3).strip()}
    return описи


def точні_блоки(Г, кеш, labs):
    """Блок ISCC–NBS і сім'я самої точки кожної речі: обернення решітки + уточнення прямим образом."""
    import numpy as np
    Г._робітник_старт()
    точки, межа = Г.вибірка(кеш)
    вузли = np.array(labs, dtype=float)
    H, V, C = Г.обернути(точки, вузли)
    відхил = np.full(len(labs), math.inf)
    for і in range(len(labs)):
        if np.isfinite(V[і]) and 1 <= V[і] <= 9 and C[і] > 1e-9:
            H[і], V[і], C[і], відхил[і], _ = Г.звірити_вузол((tuple(вузли[і]), float(H[і]), float(V[і]), float(C[і])))
        elif np.isfinite(V[і]):
            відхил[і] = 0.0   # нейтраль, V < 1 чи V > 9: прямого образу Colour нема, лінійно між точками джерела
    сім_ї, клітинки = Г.клітинки_сімей()
    є = np.isfinite(V) & (V >= 0) & (відхил <= Г.РЕЄСТР["межа_звороту"]["val"])
    є &= (V < 1) | (C <= Г.межа_C(np.nan_to_num(H, nan=1.0), np.nan_to_num(V, nan=1.0), межа) + 1e-9)
    блок, сім_я = Г.мітки(np.nan_to_num(H, nan=1.0), np.nan_to_num(V), np.nan_to_num(C), клітинки)
    тон, частка = Г.тон_і_ворота(H, V, C, сім_я, сім_ї, клітинки, КТ.РЕЄСТР["значна_сила"]["val"])
    рівні = Г.РЕЄСТР["рівні_воріт"]["val"]
    вихід = []
    for і in range(len(labs)):
        if not є[і]:
            причина = "поза оболонкою точок renotation" if not np.isfinite(V[і]) else "поза даними renotation"
            вихід.append({"блок": None, "сім_я": None, "причина": причина})
        else:
            вихід.append({"блок": int(блок[і]), "сім_я": сім_ї[int(сім_я[і])] if сім_я[і] < len(сім_ї) else None,
                          "H": round(float(H[і]), 2), "V": round(float(V[і]), 2), "C": round(float(C[і]), 2),
                          "відхил": round(float(відхил[і]), 4), "темна_смуга": bool(V[і] < 1),
                          "тон": сім_ї[int(тон[і])], "частка_тону": round(int(частка[і]) / (рівні - 1), 2),
                          "очікувана": сім_ї[int(тон[і])] if частка[і] * 2 >= рівні - 1 else "achromatic",
                          "світла_смуга": bool(V[і] > 9)})
    return вихід


def причина_невідомо(сили, точне):
    """Чому вердикт — «невідомо»: межа сімей (сили поділено) чи нема даних (вузли без мітки)."""
    без = сили.get(НЕВІДОМО, 0.0)
    сім_ї = [(к, с) for к, с in сили.items() if к != НЕВІДОМО]
    if без >= 0.5:
        return "без даних: " + (точне["причина"] if точне["блок"] is None else "ядро біля краю даних")
    if len(сім_ї) >= 2:
        return f"межа {сім_ї[0][0]}/{сім_ї[1][0]}"
    return "частково без даних"


def медіана(значення):
    return round(statistics.median(значення), 1) if значення else None


def переходи(записи, описи):
    """Матриця ДО → ПІСЛЯ: кожна клітинка з причинами обох боків і медіанами положення."""
    клітинки = collections.defaultdict(list)
    for з in записи:
        клітинки[(з["до"], з["після"])].append(з)
    вихід = []
    for (до, після), р in sorted(клітинки.items(), key=lambda п: -len(п[1])):
        причини_до = collections.Counter(з["причина_до"] for з in р).most_common(3)
        if після == НЕВІДОМО:
            причини_після = collections.Counter(з["причина_після"] for з in р).most_common(4)
        else:
            блоки = collections.Counter(з["точне"]["блок"] for з in р if з["точне"]["блок"]).most_common(4)
            причини_після = [(f"блок {б} ({описи[після.split('+')[0]]['блоки']})", н) for б, н in блоки]
        lch = [КП.lch(з["lab"]) for з in р]
        V = [з["точне"]["V"] for з in р if з["точне"]["блок"]]
        Cм = [з["точне"]["C"] for з in р if з["точне"]["блок"]]
        вихід.append({
            "до": до, "після": після, "речей": len(р),
            "чому_до": [f"{п} ×{н}" for п, н in причини_до],
            "чому_після": [f"{п} ×{н}" for п, н in причини_після],
            "медіана_L*_C*_h": [медіана([x[0] for x in lch]), медіана([x[1] for x in lch]),
                                медіана([x[2] for x in lch])],
            "медіана_Munsell_V_C": [медіана(V), медіана(Cм)],
            "приклади": [з["id"] for з in sorted(р, key=lambda з: з["id"])[:3]],
        })
    return вихід


def сім_ї_вердикту(вердикт):
    """Множина сімей вердикту: «a+b» — обидві, «невідомо» — порожня."""
    return frozenset() if вердикт == НЕВІДОМО else frozenset(вердикт.split("+"))


def пари_слова(записи, ключ):
    """Пари речей з одним словом кольору крамниці: сім'ї перетинаються — так, ні — ні, хоч одна невідома — невідомо."""
    за_словом = collections.defaultdict(list)
    for з in записи:
        if з["слово"]:
            за_словом[з["слово"].strip().lower()].append(сім_ї_вердикту(з[ключ]))
    лічба = collections.Counter()
    for сім_ї in за_словом.values():
        н = collections.Counter(сім_ї)
        відомі = [(м, к) for м, к in н.items() if м]
        невід = н.get(frozenset(), 0)
        усі, всіх_відомих = len(сім_ї), sum(к for _, к in відомі)
        так = sum(к * (к - 1) // 2 for _, к in відомі)
        так += sum(к1 * к2 for і, (м1, к1) in enumerate(відомі) for м2, к2 in відомі[і + 1:] if м1 & м2)
        лічба["так"] += так
        лічба["ні"] += всіх_відомих * (всіх_відомих - 1) // 2 - так
        лічба["невідомо"] += усі * (усі - 1) // 2 - всіх_відомих * (всіх_відомих - 1) // 2
    return dict(лічба)


def слова_вгорі(записи, n=15):
    """Розподіл сімей ДО і ПІСЛЯ для найчастіших слів кольору крамниць."""
    за_словом = collections.defaultdict(list)
    for з in записи:
        if з["слово"]:
            за_словом[з["слово"].strip().lower()].append(з)
    вихід = []
    for слово, р in sorted(за_словом.items(), key=lambda п: -len(п[1]))[:n]:
        вихід.append({"слово": слово, "речей": len(р),
                      "до": dict(collections.Counter(з["до"] for з in р).most_common(4)),
                      "після": dict(collections.Counter(з["після"] for з in р).most_common(5))})
    return вихід


def звірка_граней():
    """Вузли Lab-граней лабораторії (C- і H/V-грані між двома сім'ями): чи ділять їх саме ці дві сім'ї."""
    лічба = collections.Counter()
    розриви = []
    for файл in ("колір_сім_ї_контури.json", "колір_сім_ї_контури_hv.json"):
        дані = json.loads((ДЖЕРЕЛА / "лабораторія" / файл).read_text(encoding="utf-8"))
        for грань in дані["грані"]:
            пара = set(грань["джерело"]["сім_ї"])
            for ділянка in грань["ділянки"]:
                for вузол in ділянка["вузли"][::4]:
                    lab = вузол[0]
                    сили = КТ.сили_сімей(lab)
                    if сили.get(НЕВІДОМО, 0) >= 0.5:
                        лічба["без даних (поза полем sRGB чи V<1)"] += 1
                        continue
                    дві = [к for к, _ in КТ.сім_ї_кольору(lab)]
                    if set(дві) == пара:
                        лічба["вердикт — пара грані"] += 1
                    elif пара & set(дві[:1]):
                        лічба["найсильніша з пари, вердикт без другої чи з іншою"] += 1
                    else:
                        лічба["найсильніша поза парою"] += 1
                        розриви.append({"грань": грань["грань"], "пара": sorted(пара), "lab": lab,
                                        "сили": {к: round(с, 3) for к, с in list(сили.items())[:3]}})
    return dict(лічба), розриви[:10]


def найсильніша(з):
    """Найсильніша сім'я вердикту ПІСЛЯ."""
    return з["після"].split("+")[0]


def ворота_блоків(записи):
    """Барвні блоки ISCC–NBS приглушеного (точний блок речі барвний, Munsell C ≤ 4): речей, медіана C* і C Мансела,
    медіана сили ахроматичної в речі (ворота хроми Мансела за тоном і світлотою) і скільки з них — бура сім'я
    приглушеного (`приглушене` генератора: помаранчева, жовта й рожева поза рожевим підтоном, V < 8)."""
    за_блоком = collections.defaultdict(list)
    for з in записи:
        т = з["точне"]
        if т["блок"] and т["сім_я"] not in (None, "achromatic") and т["C"] <= 4.0:
            за_блоком[(т["блок"], т["сім_я"])].append(
                (КП.lch(з["lab"])[1], т["C"], з["сили"].get("achromatic", 0.0), найсильніша(з) == "brown"))
    return [{"блок": б, "сім_я": с, "речей": len(р), "медіана_C*": медіана([x[0] for x in р]),
             "медіана_C_Мансела": медіана([x[1] for x in р]),
             "медіана_сили_ахроматичної": round(statistics.median(x[2] for x in р), 2),
             "найсильніша_бура": sum(x[3] for x in р)}
            for (б, с), р in sorted(за_блоком.items(), key=lambda п: -len(п[1]))]


def hex_з_lab(lab):
    r, g, b = КП.to_rgb(*lab)
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(255 * x))) for x in (r, g, b))


def свотчі(записи, n=40):
    """Граничні речі: на кожну пару сусідніх сімей — одна на самій межі (сили майже порівну: проба хибної
    відмови) і одна з іншого боку з вердиктом сили 0.55–0.85 (проба хибного прийняття біля межі)."""
    за_парою = collections.defaultdict(list)
    for з in записи:
        сили = [(к, с) for к, с in з["сили"].items() if к != НЕВІДОМО]
        if len(сили) < 2 or з["сили"].get(НЕВІДОМО, 0) >= 0.2:
            continue
        (к1, с1), (к2, с2) = сили[:2]
        if с2 < 0.1:
            continue
        за_парою[tuple(sorted((к1, к2)))].append((к1, с1, с2, з))
    вибрані = []
    for пара, р in sorted(за_парою.items(), key=lambda п: (-len(п[1]), п[0])):
        межа = min(р, key=lambda x: (x[1] - x[2], x[3]["id"]))
        інший = [x for x in р if x[0] != межа[0] and 0.55 <= x[1] <= 0.85]
        if not інший:
            continue
        біля = min(інший, key=lambda x: (abs(x[1] - 0.7), x[3]["id"]))
        вибрані += [(пара, межа[3]), (пара, біля[3])]
        if len(вибрані) >= n:
            break
    return [{"пара": list(пара), "id": з["id"], "слово": з["слово"], "назва": з["назва"], "lab": з["lab"],
             "hex": hex_з_lab(з["lab"]), "до": з["до"], "після": з["після"],
             "блок": з["точне"].get("блок"),
             "munsell": [round(з["точне"][к], 2) if з["точне"].get(к) is not None else None for к in ("H", "V", "C")],
             "сили": {к: round(с, 3) for к, с in list(з["сили"].items())[:3]},
             "температура": None if з["температура"] is None else round(з["температура"], 2)}
            for пара, з in вибрані[:n]]


# Назви практиків кольору й одягу в блоці ISCC–NBS — дослівно з «Dictionary of Color Names» (Kelly–Judd 1976,
# NBS SP 440, archive.org/details/coloruniversalla00kell; M&P — Maerz & Paul 1930, TKG — Taylor–Knoche–Granville 1950,
# TCCA — Textile Color Card Association, AATCC — Dye Colors). Свотч судять за джерелом (рішення менеджера 06.11):
# аркуш показує назви блоку точки й сусіднього блоку межі. Таблиця сімей — `джерела/колір_сім_ї_вікна.md`.
ДЖЕРЕЛА_БЛОКІВ = {
    8: "grayish pink — TKG «Cloud Pink», «Rose Mist»; AATCC «Pink»",
    11: "vivid red — TCCA «Scarlet», «Apple Red», «Geranium», «Old Glory Red»; TKG «Scarlet», «Cherry Red»",
    17: "very dark red — M&P «Port», «Oporto», «Vineyard», «Catawba»; TKG «Claret Wine», «Dark Wine», «Maroon», «Wine»",
    18: "light grayish red — M&P «Colonial Rose», «Corinthian Pink», «Grecian Rose», «Rosebloom»; Plochere «Rose "
        "Mist», «Rose Smoke»; TKG «Ashes of Rose», «Dusty Coral», «Rose Gray»; AATCC «Pink»",
    19: "grayish red — M&P «Dry Rose», «Faded Rose», «Old Rose», «Cambridge Red», «Pompeian Red», «Cameo Brown»; "
        "TCCA «Bois de Rose»",
    32: "grayish yellowish pink — M&P «Rose Nude», «Opera Pink»; TKG «Light Rose Beige», «Powder Rose», «Dusty "
        "Peach»; AATCC «Yellowish Pink»",
    34: "vivid reddish orange — TKG «Tomato Red», «Poppy Red», «Lobster Red», «Vermilion»; M&P «Fiery Red», «Flame "
        "[Scarlet]», «Flame Orange»; TCCA «Orange», «Indian Orange», «Golden Poppy»",
    44: "dark reddish brown — M&P «Old Burgundy», «Maroon», «Wine Dregs»; TKG «Burgundy», «Dark Wine», «Deep Maroon», "
        "«Cordovan», «Dark Rose Brown», «Deep Red Mahogany»; AATCC «Dull Reddish Brown»",
    73: "pale orange yellow — TCCA «Champagne», «Sunset»",
    89: "pale yellow — M&P «Cream», «Ivory [Yellow]», «Ecru», «Beige», «Vanilla»; TCCA «Eggshell», «Leghorn»",
    92: "yellowish white — TCCA «Cream», «Ivory», «White»",
    188: "blackish blue — TCCA «Midnight», «Graphite Blue»; TKG «Dark Navy», «Midnight Blue»; AATCC «Navy»",
    230: "blackish purple — TCCA «Eggplant»; M&P «Aubergine», «Navy 2», «Oxford Blue»; TKG «Dark Navy», «Midnight Blue»",
    261: "light grayish purplish red — M&P «Laelia Pink»; Plochere «Mauve Orchid»; AATCC «Pink», «Bluish Pink»",
}
СУСІД_МЕЖІ = {17: 44, 44: 17, 11: 34, 34: 11, 73: 92, 89: 92, 92: 89, 18: 19, 19: 18, 188: 230, 230: 188,
              32: 8, 8: 18, 261: 18}


НАЗВИ = {"red": "червона", "pink": "рожева", "orange": "помаранчева", "yellow": "жовта",
         "yellow_green": "жовто-зелена", "green": "зелена", "blue_green": "синьо-зелена", "blue": "синя",
         "violet": "фіолетова", "brown": "бура", "olive": "оливкова", "achromatic": "ахроматична",
         НЕВІДОМО: "невідомо"}


def мансел(з):
    H, V, C = з.get("munsell") or (None, None, None)
    return "" if H is None else f"<br>Munsell H {H} V {V} C {C} · блок {з.get('блок')}"


def джерело_свотча(з):
    """Назви практиків у блоці точки й у сусідньому блоці межі (дослівно, Kelly–Judd 1976)."""
    блоки = [б for б in (з.get("блок"), СУСІД_МЕЖІ.get(з.get("блок"))) if б in ДЖЕРЕЛА_БЛОКІВ]
    return "".join(f'<br><span class="д">{б}. {html.escape(ДЖЕРЕЛА_БЛОКІВ[б])}</span>' for б in блоки)


def аркуш(вибрані):
    """HTML-аркуш свотчів для приймання очима: колір, слово крамниці, вердикт і дві найсильніші сім'ї."""
    клітинки = []
    for н, з in enumerate(вибрані, 1):
        сили = ", ".join(f"{НАЗВИ.get(к, к)} {с:.2f}" for к, с in з["сили"].items())
        вердикт = " + ".join(НАЗВИ[к] for к in з["після"].split("+"))
        клітинки.append(
            f'<div class="к"><div class="п" style="background:{з["hex"]}"></div><div class="т">'
            f'<b>{н}. {html.escape(вердикт)}</b><br>{html.escape(сили)}<br>'
            f'слово: {html.escape(з["слово"] or "—")}<br>ДО: {html.escape(з["до"])}<br>'
            f'<span class="д">L*a*b* {з["lab"][0]:.1f} {з["lab"][1]:.1f} {з["lab"][2]:.1f} · {з["hex"]}'
            f'{мансел(з)}</span>{джерело_свотча(з)}'
            f'</div></div>')
    return ("<!doctype html><meta charset='utf-8'><style>body{font:13px sans-serif;margin:12px;background:#fff}"
            ".с{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}.к{border:1px solid #ccc;padding:6px}"
            ".п{height:90px;border:1px solid #888}.т{margin-top:4px;line-height:1.35}.д{color:#666;font-size:11px}"
            "</style><h3>Граничні свотчі сімей кольору (06.11: блоки 18 і 261 — за джерелом практиків; ворота без зони «-ish gray» — від /0 (13668), модуль колір_тон)</h3>"
            "<p>Вердикт — сім'я чи пара (колір на межі належить обом). Свотч пройдено, коли вердикт містить сім'ю, "
            "яку бачить око, і не містить тієї, якої око не бачить; «невідомо» — хибна відмова, якщо сім'я "
            "очевидна. Під свотчем — блок ISCC–NBS точки й назви практиків кольору й одягу в ньому та в сусідньому блоці "
            "межі (Kelly–Judd 1976, Dictionary of Color Names): свотч судять за джерелом (рішення менеджера 06.11).</p>"
            "<div class='с'>" + "".join(клітинки) + "</div>")


def головна():
    парсер = argparse.ArgumentParser()
    парсер.add_argument("--кеш")
    парсер.add_argument("--записи", help="pickle проміжних записів: є — читаємо, нема — пишемо")
    арг = парсер.parse_args()
    шлях = Path(ФК.каталог_на_диску("каталог_повний.xml"))
    if арг.записи and Path(арг.записи).exists():
        import pickle
        речей, записи = pickle.loads(Path(арг.записи).read_bytes())
    else:
        речей, записи = зібрати(шлях, арг.кеш)
        if арг.записи:
            import pickle
            Path(арг.записи).write_bytes(pickle.dumps((речей, записи)))
    звітувати(шлях, речей, записи)


def зібрати(шлях, кеш):
    """Записи речей з виміром: стара й нова сім'я, сили, температура, точний блок."""
    каталог = ФК.прочитати_каталог(шлях, 0)["каталог"]
    записи = []
    for річ in каталог:
        lab = КР.точка_кольору(річ)
        if lab is None:
            continue
        lab = [float(x) for x in lab]
        сили = КТ.сили_сімей(lab)
        після = "+".join(к for к, _ in КТ.сім_ї_кольору(lab))
        записи.append({"id": річ["id"], "lab": lab, "слово": річ.get("колір_назва"), "назва": річ.get("назва"),
                       "до": КР.сім_я(lab), "причина_до": причина_до(lab), "після": після, "сили": сили,
                       "температура": КТ.температура_сім_ї(lab)[1]})
    Г = генератор()
    for з, точне in zip(записи, точні_блоки(Г, кеш, [з["lab"] for з in записи])):
        з["точне"] = точне
        з["причина_після"] = причина_невідомо(з["сили"], точне) if з["після"] == НЕВІДОМО else None
    return len(каталог), записи


def звітувати(шлях, речей, записи):
    """Пише `мірило.json` і `свотчі.html`, друкує підсумок."""
    описи = описи_сімей()
    відомі = [з for з in записи if з["після"] != НЕВІДОМО and з["точне"]["сім_я"]]
    # Згода — переважна сім'я самої точки (тон блоку після приглушеного, коли ворота дають йому ≥ ½, інакше
    # ахроматична) входить у вердикт ядра.
    згода = sum(з["точне"]["очікувана"] in сім_ї_вердикту(з["після"]) for з in відомі)
    грані, розриви = звірка_граней()
    вибрані = свотчі(записи)
    (ТУТ / "свотчі.html").write_text(аркуш(вибрані), encoding="utf-8")
    звіт = {
        "каталог": {"файл": шлях.name, "sha256": hashlib.sha256(шлях.read_bytes()).hexdigest(),
                    "речей": речей, "з_виміром": len(записи)},
        "решітка_sha256": КТ._РЕШІТКА_СІМЕЙ["sha256"],
        "розподіл_до": dict(collections.Counter(з["до"] for з in записи).most_common()),
        "розподіл_після": dict(collections.Counter(з["після"] for з in записи).most_common()),
        "розподіл_після_найсильніша": dict(collections.Counter(найсильніша(з) for з in записи).most_common()),
        "пар_у_вердикті": sum("+" in з["після"] for з in записи),
        "ворота_тону_за_блоком": ворота_блоків(записи),
        "невідомо_причини": dict(collections.Counter(з["причина_після"] for з in записи if з["причина_після"]).most_common()),
        "згода_з_точним_блоком": {"відомих_вердиктів_з_блоком": len(відомі), "збіг": згода,
                                  "розбіжності": [{"id": з["id"], "lab": з["lab"], "після": з["після"],
                                                   "точне": з["точне"], "сили": {к: round(с, 3) for к, с in з["сили"].items()}}
                                                  for з in відомі
                                                  if з["точне"]["сім_я"] not in сім_ї_вердикту(з["після"])][:15]},
        "звірка_граней_лабораторії": грані, "грані_поза_парою": розриви,
        "пари_одного_слова": {"до": пари_слова(записи, "до"), "після": пари_слова(записи, "після")},
        "слова": слова_вгорі(записи),
        "температура": {к: [медіана([з["температура"] for з in записи if найсильніша(з) == к and з["температура"] is not None]),
                            sum(з["температура"] is None for з in записи if найсильніша(з) == к)]
                        for к in КТ._РЕШІТКА_СІМЕЙ["сім_ї"]},
        "переходи": переходи(записи, описи),
        "свотчі": вибрані,
    }
    (ТУТ / "мірило.json").write_text(json.dumps(звіт, ensure_ascii=False, indent=1), encoding="utf-8")
    print("речей з виміром:", len(записи))
    print("ДО:", звіт["розподіл_до"])
    print("ПІСЛЯ:", звіт["розподіл_після"])
    print("невідомо:", звіт["невідомо_причини"])
    print("згода з точним блоком:", згода, "/", len(відомі))
    print("грані:", грані)
    print("пари одного слова:", звіт["пари_одного_слова"])
    print("переходів (клітинок):", len(звіт["переходи"]), "свотчів:", len(вибрані))


if __name__ == "__main__":
    головна()
