#!/usr/bin/env python3
"""Додаткове мірило вибірки 300 (`аудит/звіти/суд-з-корпусу/ЗАПИТ-ПРОХОДУ.md`, «Мірило вибірки 300») і заповненість комплектів:
коктейльні й вечірні сукні, вид взуття (`lace_ups`), розподіл `print.scale`, група А комплектів «на рівні набору або в усіх частинах».
Крок 4 наряду #5657. Без мережі й моделей.

  python3 аудит/проби/запис-речі-вибірка-300/скрипти/додаткові_виміри.py <журнал.jsonl> <вихід.md>"""
import collections
import gzip
import html
import json
import os
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
КОРІНЬ = os.path.abspath(os.path.join(ТУТ, "../../../.."))
sys.path[:0] = [ТУТ, os.path.join(КОРІНЬ, "джерела")]
os.chdir(КОРІНЬ)
import мірило_кроку_4 as М  # noqa: E402
from вхід import слова_крамниці  # noqa: E402

НИЗЬКІ = ("lace_ups", "shoes", "loafers", "moccasins", "mules", "clogs")
ЩИКОЛОТКА_Й_ВИЩЕ = ("ankle", "low_calf", "mid_calf", "below_knee", "knee", "above_knee", "mid_thigh")
ЩАБЛІ = ["home", "everyday", "neat", "smart", "formal", "very_smart", "ceremonial"]


def проміжок(в):
    ш = М.ширина("dressiness", в) if в is not None else None
    return None if not ш else (ЩАБЛІ[ш[0]] if ш[0] < len(ЩАБЛІ) else ш[0], ЩАБЛІ[ш[1]] if ш[1] < len(ЩАБЛІ) else ш[1])


def значення_scale(в):
    """Коди `scale` усіх позицій `print` (список словників)."""
    вихід = []
    for п in в if isinstance(в, list) else []:
        if isinstance(п, dict) and "scale" in п:
            вихід.append(str(п["scale"]))
    return вихід


def головна():
    журнал, вихід = sys.argv[1:3]
    нові, _, _ = М.нові_записи(журнал)
    старі = М.старі_записи()
    v1 = {}
    for л in gzip.open(os.path.join(КОРІНЬ, "каталог_записи_v1.jsonl.gz"), "rt", encoding="utf-8"):
        р = json.loads(л)
        if "ід" in р:
            v1[р["ід"]] = р
    рядки = ["# Додаткове мірило вибірки 300 — ДО (запис 03.12) → ПІСЛЯ (нове читання), %d речей" % len(нові), ""]

    # 1. Сукні за словами крамниці: коктейльні й вечірні
    рядки += ["## Сукні: коктейльні й вечірні за словом крамниці", "",
              "Слово крамниці — «коктейл…» / «вечірн…» у назві чи в усіх словах картки. Проміжок — межі на драбині `home … ceremonial`.", ""]
    гр = collections.defaultdict(list)
    for к, з in нові.items():
        if з["місце"] != "сукня":
            continue
        р = v1.get(к.split("@")[0])
        if not р:
            continue
        т = (р["назва"] + " " + слова_крамниці(р)).lower()
        тип = "вечірня" if "вечірн" in т else "коктейльна" if "коктейл" in т else None
        if тип:
            гр[тип].append((к, р["назва"][:60], проміжок(старі.get(к, {}).get("код", {}).get("dressiness")), проміжок(з["код"].get("dressiness"))))
    for тип in ("коктейльна", "вечірня"):
        речі = гр.get(тип, [])
        вимога = "smart у проміжку" if тип == "коктейльна" else "very_smart чи вище у верхній межі"
        def добре(п):
            if not п:
                return False
            return (ЩАБЛІ.index(п[0]) <= ЩАБЛІ.index("smart") <= ЩАБЛІ.index(п[1])) if тип == "коктейльна" else ЩАБЛІ.index(п[1]) >= ЩАБЛІ.index("very_smart")
        до = sum(добре(р[2]) for р in речі)
        піс = sum(добре(р[3]) for р in речі)
        рядки += ["- %s (%s): речей %d; ДО %d, ПІСЛЯ %d" % (тип, вимога, len(речі), до, піс)]
        for р in речі:
            рядки.append("    - %s · %s · ДО %s · ПІСЛЯ %s" % (р[0], р[1], р[2], р[3]))
    рядки.append("")

    # 2. Вид взуття
    рядки += ["## Вид взуття: низький вид із халявою на кісточці й вище (`lace_ups`, `shoes`, лофери, мокасини, мюлі, сабо)", ""]
    for назва, дж in (("ДО", lambda к, з: старі.get(к, {}).get("код", {})), ("ПІСЛЯ", lambda к, з: з["код"])):
        лік, види = collections.Counter(), collections.Counter()
        for к, з in нові.items():
            if з["місце"] != "взуття":
                continue
            код = дж(к, з)
            вид, х = код.get("kind"), код.get("shoe_height")
            види[str(вид)] += 1
            if вид in НИЗЬКІ:
                лік["низьких видів"] += 1
                if х in ЩИКОЛОТКА_Й_ВИЩЕ:
                    лік["з халявою на кісточці й вище"] += 1
                    лік["з них lace_ups" if вид == "lace_ups" else "з них інші низькі"] += 1
        рядки.append("- %s: %s; види: %s" % (назва, dict(лік), dict(види.most_common(12))))
    рядки.append("")

    # 3. print.scale
    рядки += ["## `print.scale` — розподіл кодів (усі позиції `print`)", ""]
    for назва, дж in (("ДО", lambda к, з: старі.get(к, {}).get("код", {})), ("ПІСЛЯ", lambda к, з: з["код"])):
        л = collections.Counter()
        for к, з in нові.items():
            for с in значення_scale(дж(к, з).get("print")):
                л[с] += 1
        рядки.append("- %s: %s" % (назва, dict(л.most_common())))
    рядки.append("")

    # 4. Комплекти: група А на рівні набору або в усіх частинах
    рядки += ["## Комплекти: поле групи А — на рівні набору чи в усіх частинах (`parts`)", ""]
    ком = [(к, з) for к, з in нові.items() if з["місце"] == "комплект"]
    рядки.append("Комплектів у вибірці: %d." % len(ком))
    for поле in ("warmth", "water_protection", "purpose", "dressiness"):
        на_рівні = у_частинах = всі = 0
        for к, з in ком:
            код = з["код"]
            на_рівні += М.стан(код.get(поле)) in ("відомо", "не певний")
            ч = код.get("parts") if isinstance(код.get("parts"), list) else []
            д = [isinstance(p, dict) and М.стан(p.get(поле)) in ("відомо", "не певний") for p in ч]
            у_частинах += bool(д) and all(д)
            всі += (М.стан(код.get(поле)) in ("відомо", "не певний")) or (bool(д) and all(д))
        рядки.append("- %s: на рівні набору %d, в усіх частинах %d, або те, або те %d з %d (%.0f %%)" % (поле, на_рівні, у_частинах, всі, len(ком), 100 * всі / max(1, len(ком))))
    open(вихід, "w", encoding="utf-8").write("\n".join(рядки) + "\n")
    print(open(вихід, encoding="utf-8").read())


if __name__ == "__main__":
    головна()
