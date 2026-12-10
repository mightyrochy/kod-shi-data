"""Дошка 17732: ДО — із записів прогонів пачки 07.12 і 07.12-3 (`аудит/проби/Прогін-пачки-0712…/ж3_мороз_зміна_з_чату__1/
VIDPOVIDI`), модель не кличеться. Для кожного запиту тексту картки з знахідкою морозу (`outer_length_state_chosen_for_warmth`)
друкує: речі знахідки (`items`), класи силуету верхнього шару (cut, length, garment_length) і речення відповіді
(text і advice), що спираються на клас верхнього шару чи на знахідку. Запуск із кореня репозиторію:
  python3 аудит/звіти/показ-довжина-по-теплу-0712/виміряти.py"""
import json
from pathlib import Path

ТЕКИ = [Path(f"аудит/проби/{п}/ж3_мороз_зміна_з_чату__1/VIDPOVIDI") for п in ("Прогін-пачки-0712", "Прогін-пачки-0712-3")]
ЗНАХІДКА = "outer_length_state_chosen_for_warmth"
for файл in [ф for тека in ТЕКИ for ф in sorted(тека.glob("seed3_*_інший_промпт.txt"))]:
    з = файл.read_text(encoding="utf-8")
    if '{"task"' not in з or "── ВІДПОВІДЬ" not in з:
        continue
    запит, відповідь = з.split("── ВІДПОВІДЬ", 1)
    факти = json.JSONDecoder().raw_decode(запит[запит.index('{"task"'):])[0]["facts"]
    знахідка = [н for н, ф in факти.items() if ф.get("state") == ЗНАХІДКА]
    if not знахідка:
        continue
    верхні = {н for н, ф in факти.items() if ф.get("state") == "item" and ф.get("slot") == "outerwear"}
    класи = {н: (ф["field"], ф.get("value")) for н, ф in факти.items()
             if ф.get("field") in ("cut", "length", "garment_length") and верхні & set(ф.get("items", ()))}
    речення = json.JSONDecoder().raw_decode(відповідь[відповідь.index("{"):])[0]
    print(f"== {файл.parent.parent.parent.name}/{файл.name}: знахідка {знахідка[0]} items={факти[знахідка[0]].get('items', [])}; верхній шар "
          f"{sorted(верхні)}; його класи {класи}")
    for де in ("text", "advice"):
        for р in речення.get(де, ()):
            опора = set(р["about"]) | {н for н in факти if f"({н})" in р["says"]}
            if опора & (set(класи) | set(знахідка)):
                print(f"   {де}: {р['says']}")
