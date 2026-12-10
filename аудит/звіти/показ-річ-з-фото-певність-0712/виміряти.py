"""Дошка 17738 (друга частина): ДО — із записів прогонів пачки 06.12 і 07.12-3 (`аудит/проби/Прогін-пачки-…/
ж1_робота_блуза_фото…/VIDPOVIDI`), модель не кличеться. Для кожного запиту тексту картки друкує: номер факту
«речі_з_фото» (сирий опис шару фото, `state: known`) і що він несе — матеріал, колір, ошатність числом, рамку, виміри
кадру; її річ складу (верх) і її `details`; речення відповіді (text, advice), що кажуть тканину її речі. Запуск із
кореня репозиторію:
  python3 аудит/звіти/показ-річ-з-фото-певність-0712/виміряти.py"""
import json
import re
from pathlib import Path

ТЕКИ = [Path("аудит/проби/Прогін-пачки-0612/ж1_робота_блуза_фото/VIDPOVIDI"),
        Path("аудит/проби/Прогін-пачки-0712-3/ж1_робота_блуза_фото__1/VIDPOVIDI")]
ТКАНИНА = re.compile(r"бавовн|cotton", re.I)
запитів = з_сирим = 0
for файл in [ф for тека in ТЕКИ for ф in sorted(тека.glob("seed3_*_інший_промпт.txt"))]:
    з = файл.read_text(encoding="utf-8")
    if '{"task"' not in з or "── ВІДПОВІДЬ" not in з:
        continue
    запит, відповідь = з.split("── ВІДПОВІДЬ", 1)
    факти = json.JSONDecoder().raw_decode(запит[запит.index('{"task"'):])[0].get("facts") or {}
    if not факти:
        continue
    запитів += 1
    сирі = [н for н, ф in факти.items() if isinstance(ф, dict) and ф.get("field") == "речі_з_фото"]
    print(f"== {файл.parents[1].parent.name}/{файл.name}")
    for н in сирі:
        з_сирим += 1
        річ = факти[н]["value"]["значення"][0]
        несе = {к: річ.get(к) for к in ("назва", "колір", "матеріал", "ошатність", "чия") if річ.get(к) is not None}
        print(f"   {н} known речі_з_фото: {json.dumps(несе, ensure_ascii=False)}; ще ключі: "
              f"{sorted(к for к in річ if к in ('рамка', 'вимір'))}")
    for н, ф in факти.items():
        # її річ у цій сцені — верх складу (жовта сорочка з фото); річ, чий факт каже тканину бавовною, — теж
        if isinstance(ф, dict) and ф.get("state") == "item" and (ф.get("slot") == "top"
                                                                  or ТКАНИНА.search(json.dumps(ф))):
            print(f"   {н} річ ({ф.get('slot')}): label={ф.get('label')!r} details={ф.get('details')!r}")
    try:
        речення = json.JSONDecoder().raw_decode(відповідь[відповідь.index("{"):])[0]
    except ValueError:
        continue
    for де in ("text", "advice"):
        for р in речення.get(де, ()) if isinstance(речення, dict) else ():
            if isinstance(р, dict) and ТКАНИНА.search(р.get("says", "")):
                print(f"   {де}: {р['says']}")
print(f"\nзапитів тексту картки: {запитів}; із сирим «речі_з_фото» фактом known: {з_сирим}")
