#!/usr/bin/env python3
"""Запис речі, що суперечить сам собі: вид взуття проти висоти халяви за означеннями `мітки_речі.json`, і вид чи
довжина проти опису, який дала та сама модель (дошка 17725–17727, прогін пачки 07.12-3).

Запуск із кореня робочої копії: python3 аудит/проби/запис-суперечності-0712/скрипти/суперечності.py <вихід.json>
[<записи.json>] — без другого аргументу міряє записи каталогу (`ядро.записи_речей.записи()`), з ним — словник
{ід: запис} того самого вигляду (новий прохід чи вибірка).

Клас А (код рахує з означень): низькі види (shoes, loafers, moccasins, lace_ups, mules, clogs: «the upper ends below
the ankle bone and leaves it bare») — висота лише foot; ankle_boots («reaches or covers the ankle bone, shaft no higher
than the low calf») — ankle чи low_calf; boots («shaft above the low calf») — від mid_calf. Суперечність — коли кожен
кандидат `shoe_height` поза дозволеним (певне значення, діапазон шкали «від–до», розгорнутий за шкалою `тіло`, чи
«не певний» цілком поза ним); вид «не певний» — дозволене кожним його кандидатом разом, а кандидат без висоти в
означенні (кросівки, сандалі, кеди, в'єтнамки) запис не міряє.
Класи Б і В (слова опису моделі, лише для виміру): лофери, чий опис каже «court shoe» чи «pump» без «loafer»;
ботильйони, чий опис каже «knee-high», «tall boot» чи «over-the-knee» без «ankle boot»; довжина `floor` одягу, чий опис
каже «midi», «midaxi», «mid-calf» чи «knee» без «floor» і «maxi».
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "джерела"))

ВИСОТИ = ["foot", "ankle", "low_calf", "mid_calf", "below_knee", "knee", "above_knee", "mid_thigh"]
НИЗЬКІ = ("shoes", "loafers", "moccasins", "lace_ups", "mules", "clogs")
ДОЗВОЛЕНО = {**{в: {"foot"} for в in НИЗЬКІ}, "ankle_boots": {"ankle", "low_calf"},
             "boots": set(ВИСОТИ[ВИСОТИ.index("mid_calf"):])}
ВІДМА = {"17725": "ж53-9226ca1108a063d512ae@miraton.ua", "17726": "ж-09425@favoriteshoes.com.ua",
         "17727": "ж-17391@wearme.ua"}
ОДЯГ = ("верх", "низ", "сукня", "комплект", "верхній_шар")


def кандидати(в):
    if isinstance(в, dict) and isinstance(в.get("не_певний"), list):
        return [к for к in в["не_певний"] if isinstance(к, str)]
    return [в] if isinstance(в, str) else []


def висоти(значення):
    """Висоти халяви запису: кожен кандидат, діапазон «від–до» — усі щаблі шкали `тіло` між його краями."""
    from ядро.запис import ШКАЛИ, межі_шкали
    шкала, вихід = ШКАЛИ["тіло"], []
    for к in кандидати(значення):
        межі = sorted(межі_шкали("тіло", к) or ())  # «від–до» будь-якого порядку
        вихід += шкала[межі[0]:межі[1] + 1] if межі else []
    return [к for к in dict.fromkeys(вихід) if к in ВИСОТИ]


def класи(запис):
    код, опис = запис.get("код") or {}, запис.get("опис") or ""
    вид, місце = код.get("kind"), запис.get("місце")
    види = кандидати(вид)
    знайдено = []
    if місце == "взуття" and види and all(в in ДОЗВОЛЕНО for в in види):
        дозволено = set().union(*(ДОЗВОЛЕНО[в] for в in види))
        висоти_халяви = висоти(код.get("shoe_height"))
        if висоти_халяви and all(к not in дозволено for к in висоти_халяви):
            знайдено.append(f"А: {'/'.join(види)} при висоті {'/'.join(висоти_халяви)}")
    if вид == "loafers" and re.search(r"court shoe|\bpumps?\b", опис, re.I) and not re.search(r"loafer", опис, re.I):
        знайдено.append("Б: loafers, опис — court shoes / pumps")
    if вид == "ankle_boots" and re.search(r"knee[- ]high|tall boot|over[- ]the[- ]knee", опис, re.I) \
            and not re.search(r"ankle boot", опис, re.I):
        знайдено.append("Б: ankle_boots, опис — knee-high / tall boots")
    if місце in ОДЯГ and код.get("length") == "floor" and re.search(r"\bmid(i|axi)\b|mid-calf|\bknee", опис, re.I) \
            and not re.search(r"floor|\bmaxi\b", опис, re.I):
        знайдено.append(f"В: {місце} floor, опис — midi / midaxi / коліно")
    return знайдено


def main():
    вихід = Path(sys.argv[1])
    if len(sys.argv) > 2:
        записи = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    else:
        from ядро.записи_речей import записи as всі
        записи = всі()
    обсяг, клас, проходи, ріди = Counter(), Counter(), Counter(), {}
    for ід, запис in записи.items():
        місце = запис.get("місце")
        обсяг[місце] += 1
        for к in класи(запис):
            клас[к] += 1
            ріди.setdefault(к, []).append(ід)
            проходи[(запис.get("дата") or "")[:10]] += 1
    узуття = обсяг["взуття"]
    а = sum(н for к, н in клас.items() if к.startswith("А:"))
    підсумок = {
        "записів": len(записи), "взуття": узуття, "клас А (вид проти висоти) усього": а,
        "класи": dict(sorted(клас.items())), "дата запису суперечних": dict(sorted(проходи.items())),
        "дошка": {н: {"ід": ід, "класи": класи(записи[ід]) if ід in записи else "нема запису"}
                  for н, ід in ВІДМА.items()},
        "ід": {к: sorted(в) for к, в in sorted(ріди.items())},
    }
    вихід.write_text(json.dumps(підсумок, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({к: в for к, в in підсумок.items() if к != "ід"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
