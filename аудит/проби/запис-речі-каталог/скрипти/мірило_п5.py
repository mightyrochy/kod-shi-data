#!/usr/bin/env python3
"""Мірило п.5 наряду `Каталог-прохід-Haiku` (#5206): 40 речей кроку 2, прочитані приладом проходу (два проходи й третій
виклик — зведення опису), проти проби менеджера 03.12 (`аудит/проби/опис-речі-повний-0312`, речення 2: 492 правильних
кодів із 608 записаних) і #5154:

  (1) правильних кодів із записаних проти ручної розмітки — тим самим правилом, що `зведення_коду.py` (сума колонок
      «записано (рука)» і «правильно»); ті самі речі, що в пулі приладу, — для проби й #5154 теж;
  (2) у скількох зведених описах є чужа річ із кадра («worn with», «shown with»…), оцінка тепла чи ошатності або згадка
      двох описів — збіги за словами, їх читає людина; тексти спірних речей — у виводі `--описи`.

  мірило_п5.py <журнал приладу> [--описи]"""
import json
import os
import re
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ТУТ)
import пул as П  # noqa: E402
sys.path.insert(0, os.path.join(П.КОРІНЬ, "аудит/проби/запис-речі-вибірка-300/скрипти"))
import збіг_коду  # noqa: E402
import зведення_коду as ЗК  # noqa: E402
from ядро import запис as З  # noqa: E402

D = os.path.join(П.КОРІНЬ, "аудит/проби/запис-речі-вибірка-300/дані")
ПРОБА = os.path.join(П.КОРІНЬ, "аудит/проби/опис-речі-повний-0312/дані")
ЧУЖА = re.compile(r"\b(worn with|shown with|styled with|paired with|model (is )?wear|matching (bandeau|top|pink)|"
                  r"with a (bandeau|pink|matching))\b", re.I)
ОЦІНКА = re.compile(r"\b(dressy|smart|formal|elegant|casual|everyday|office|business|occasions?|dress codes?|party|"
                    r"evening|sporty|holidays|walks|warmth|warm enough|cosy|cozy|ceremonial)\b", re.I)
ДВА = re.compile(r"\b(one source|in one (reading|account|description|version)|the other (reading|account|source|"
                 r"description|version)|other description|both descriptions|first description|second description|"
                 r"some accounts|one account|two descriptions|sources?|readings?)\b", re.I)


# Спірні речі проби 03.12 (ЗВІТ, п.5 і 6): № у `зведені.jsonl` → ід і слова, за якими шукати спірне місце в описі.
СПІРНІ = {3: ("ж-01590", "length|floor|calf|hem"), 4: ("ж-12408", "toe"), 7: ("ж-09983", "zip|zipper"),
          9: ("ж53-1f0604cfb3ed39b4c76d", "shine|sheen|gloss|polish"), 17: ("ж-11771", "size|long|cm|length|drop"),
          19: ("ж53-f281452ccb7266c5049d", "length|shorts|thigh|knee"), 23: ("ж-16333", "sleeve|print|pattern|motif"),
          24: ("ж-11919", "colou?r|purple|black|red|plum"), 30: ("ж-00105", "pocket"), 31: ("ж-05307", "belt"),
          34: ("ж53-cf6f6813bd3e883a55cc", "thigh|knee|length|hem"), 40: ("ж-03119", "pocket|belt")}


def з_приладу(шлях):
    вихід, описи = {}, {}
    for л in open(шлях, encoding="utf-8"):
        р = json.loads(л)
        if р["статус"] == "ok":
            ід = р["ід"].split("@")[0]
            вихід[ід] = З.звести(р["проходи"][0], р["проходи"][1], р["місце"])
            описи[ід] = р["опис"]
    return вихід, описи


def з_проби(варіант):
    а = ЗК.проходи(os.path.join(ПРОБА, f"в{варіант}_1.jsonl"))
    б = ЗК.проходи(os.path.join(ПРОБА, f"в{варіант}_2.jsonl"))
    return ЗК.записи(а, б, None)[0]


def з_5154():
    а = ЗК.проходи(os.path.join(D, "перезапис_40_1.jsonl"))
    б = ЗК.проходи(os.path.join(D, "перезапис_40_2.jsonl"))
    return ЗК.записи(а, б, None)[0]


def лічба(зап, ід_ів=None):
    """(записано з ручним кодом, правильно) за всіма полями, як у `зведення_коду.py`."""
    рука = {ід: р["запис"]["код"] for ід, р in збіг_коду.ручний().items()}
    п = [0, 0]
    for ід, з in зап.items():
        if ід_ів is not None and ід not in ід_ів:
            continue
        for поле in З.ПОЛЯ:
            if поле in З.ВИВЕДЕНІ or not З.діє(поле, з["місце"]):
                continue
            в = з["код"].get(поле, "невідомо")
            if ід in рука and поле in рука[ід] and ЗК.відоме(в):
                п[0] += 1
                п[1] += bool(ЗК.правильно(поле, в, рука[ід][поле]))
    return п


def головна():
    зап, описи = з_приладу(sys.argv[1])
    спільні = set(зап)
    рядки = [("прилад (ці 40 речей у пулі)", зап, None), ("#5154 — ті самі речі", з_5154(), спільні),
             ("#5154 — усі 40", з_5154(), None)]
    print("| набір | записано (рука) | правильно | частка |\n|---|---|---|---|")
    for н, з, ід_ів in рядки:
        к, п = лічба(з, ід_ів)
        print(f"| {н} | {к} | {п} | {100 * п / max(к, 1):.1f} % |")
    print("Проба 03.12 (`ЗВІТ.md`, речення 2): 492 із 608 = 80,9 % (журнали проби без сирих відповідей, не перераховано)")
    чужа = [ід for ід, о in описи.items() if ЧУЖА.search(о)]
    оцінка = [ід for ід, о in описи.items() if ОЦІНКА.search(о)]
    два = [ід for ід, о in описи.items() if ДВА.search(о)]
    print(f"\nОписів {len(описи)}; чужа річ: {len(чужа)} {чужа}; оцінка тепла чи ошатності: {len(оцінка)} {оцінка}; "
          f"згадка двох описів: {len(два)} {два}")
    if "--спірні" in sys.argv:
        for н, (ід, ключі) in СПІРНІ.items():
            print(f"\n№{н} {ід}:")
            for речення in re.split(r"(?<=[.!?])\s+", описи.get(ід, "")):
                if re.search(ключі, речення, re.I):
                    print("  -", речення)
    if "--описи" in sys.argv:
        for ід, о in sorted(описи.items()):
            print(f"\n## {ід}\n{о}")


if __name__ == "__main__":
    головна()
