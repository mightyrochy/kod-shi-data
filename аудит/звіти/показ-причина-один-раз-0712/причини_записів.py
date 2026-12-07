"""Перші спроби тексту картки з записаних прогонів → суд межі тексту нинішнього коду: відмови за причиною (вада 17
наряду Область-показ). Лише читання записів; модель не кличеться.

Запуск із кореня репозиторію: `python3 аудит/звіти/показ-причина-один-раз-0712/причини_записів.py > <вихід>.txt`.
Виклик тексту картки — запит із роллю «Ти стилістка Люстерка» і `facts`; перша спроба — без «Розбіжність попередньої
відповіді» (повтор) і без `photo_check_item` (перевірка кадру після заміни). Межа — як `ядро/запит.межа_картки`
(held — за кнопкою, поради, без адрес пулу, about номерами), факти — записані в запиті, відповідь — записана."""
import collections
import json
import os
import sys

КОРІНЬ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(КОРІНЬ, "джерела"))
from межа_текстів import Межа  # noqa: E402

ПРОГОНИ = ("Перегляд-Sonnet-0512", "Прогін-пачки-0612", "Прогін-пачки-0612-2", "Прогін-пачки-0712")


def виклики(прогін):
    for корінь, _, файли in sorted(os.walk(os.path.join(КОРІНЬ, "аудит", "проби", прогін))):
        if not корінь.endswith("VIDPOVIDI"):
            continue
        for ф in sorted(файли):
            if ф.startswith("seed") and ф.endswith(".txt"):
                yield os.path.relpath(os.path.join(корінь, ф), os.path.join(КОРІНЬ, "аудит", "проби", прогін))


def прочитати(шлях):
    з = open(шлях, encoding="utf-8").read()
    if "── ВІДПОВІДЬ" not in з:
        return None
    п, в = з.split("── ВІДПОВІДЬ", 1)
    if "Ти стилістка Люстерка" not in п or '"facts"' not in п or "photo_check_item" in п:
        return None
    if "Розбіжність попередньої відповіді" in п:
        return None
    try:
        запит, _ = json.JSONDecoder().raw_decode(п[п.index('{"task"'):])
        відповідь, _ = json.JSONDecoder().raw_decode(в[в.index("{"):])
    except ValueError:
        return None
    return запит, відповідь


def суд(запит, відповідь):
    м = Межа(лише_невідоме={"held"}, з_порадами=True, без_адрес_пулу=True, опора_номерами=True)
    м.факти = запит["facts"]
    return м, м.судити(відповідь)


def опора(р):
    про = р.get("about") if isinstance(р, dict) else None
    return list(про) if isinstance(про, (list, dict)) else []


def main():
    for прогін in ПРОГОНИ:
        перших = 0
        причини = collections.Counter()
        з_причиною = []
        for шлях in виклики(прогін):
            р = прочитати(os.path.join(КОРІНЬ, "аудит", "проби", прогін, шлях))
            if р is None:
                continue
            перших += 1
            м, с = суд(*р)
            for в in с["відкинуто"]:
                причини[в["чому"]] += 1
                if в["чому"] != "reason_missing":
                    continue
                # чи називає той самий факт із його причиною інше речення тієї самої відповіді
                речення = [ч for де in ("text", "advice", "unknown") for ч in (р[1].get(де) or [])]
                деінде = {н: any(н in опора(ч) and set(м.факти[н]["because"]) & set(опора(ч)) for ч in речення)
                          for н in в["про"]}
                з_причиною.append((шлях, ", ".join(f"{н}: {'так' if д else 'ні'}" for н, д in деінде.items())))
        print(f"== {прогін}: перших спроб тексту картки {перших}")
        print("   відмови межі за причиною: " + (", ".join(f"{к} {ч}" for к, ч in причини.most_common()) or "нема"))
        for шлях, деінде in з_причиною:
            print(f"   reason_missing {шлях} — причину того самого факту дає інше речення: {деінде}")


if __name__ == "__main__":
    main()
