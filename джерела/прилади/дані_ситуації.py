"""Схема відповіді розмови `ситуація_v1` даними для ядра (`джерела/ядро/дані/ситуація_v1.json`).

Переліки значень — ті самі коди внутрішньої мови, що їх уже знає контракт розмови (`внутрішня_мова.СЦЕНАРІЙ`,
`РІЧ_У_СЛОВАХ`): ядро не вигадує нових кодів, а бере їх даними. Кожне поле відповіді несе `quote` — її слова
дослівно; поле, якого нема в схемі, і значення поза переліком — `Збій{схема}` у Ч1 (`ядро/ситуація.py`).
Запуск: `python3 прилади/дані_ситуації.py` з `джерела/`; тест Ч1 звіряє, що дані збігаються з переліками.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import внутрішня_мова as ВМ  # noqa: E402

ФАЙЛ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ядро", "дані", "ситуація_v1.json")

# поле відповіді → (поле `Ситуації`, вид, ключ переліку в `СЦЕНАРІЙ`)
ФАКТИ = {
    "occasion": ("подія", "перелік", "occasion"), "role": ("роль", "перелік", "role"),
    "month": ("місяць", "перелік", "month"), "weekday": ("день_тижня", "перелік", "weekday"),
    "weather_band": ("смуга_погоди", "перелік", "weather_band"),
    "precipitation": ("опади", "перелік", "precipitation"), "formality": ("ошатність", "щабель", None),
    "dress_code": ("письмовий_код", "перелік", "dress_code"),
    "movement": ("рух", "перелік", "movement"), "surface": ("поверхня", "перелік", "surface"),
    "duration_h": ("тривалість", "число", None), "walk_min": ("пішки_хв", "число", None),
    "goal": ("мета", "перелік", "goal"), "goal_extra": ("мета_важливо", "список", "goal_extra"),
    "goal_zones": ("мета_зони", "список", "goal_zones"), "palette": ("схема", "перелік", "palette"),
    "intent": ("намір", "перелік", "intent"),
}
# вид відмови → (ключ межі пулу, перелік `РІЧ_У_СЛОВАХ`); відмова від речі (тип, тканина, візерунок) — частковий
# запис речі (вид `item`, поля нижче), а не таблиці `РІЧ_У_СЛОВАХ` (корінь Річ-запис-речі, вада 1)
ВІДМОВИ = {"color_name": ("колір", "color_name"), "zone": ("зона", "zone"), "feature": ("ознака", "feature")}
# Частковий запис речі (відмова від речі, бажання, названа річ): поле `мітки_речі.json` → його частина (null — поле
# цілим); коди кожного бере договір розмови з `ядро/запис.py` (`договір_розмови.коди_поля_запису`)
ПОЛЯ_ЗАПИСУ = {"kind": None, "nickname": None, "material": None, "fiber": "fiber", "fabric_type": None, "surface": None,
               "shine": None, "sheerness": None, "print": "motif", "length": None, "sleeve_length": None, "fit": None,
               "shoe_height": None, "heel_shape": None, "toe_shape": None, "metal_tone": None,
               "register": "style"}


def перелік(вузол):
    if "enum" in вузол:
        return [з for з in вузол["enum"] if з != ВМ.UNKNOWN]
    return перелік(вузол["items"])


def main():
    С, Р = ВМ.СЦЕНАРІЙ, ВМ.РІЧ_У_СЛОВАХ
    вих = {
        "_опис": __doc__.split("\n\n")[0],
        "назва": "ситуація_v1",
        "факти": {д: {"поле": п, "вид": в, **({"значення": перелік(С[к])} if к else {})}
                  for д, (п, в, к) in ФАКТИ.items()},
        "етап": {"place": перелік(С["place"]), "part_of_day": перелік(С["part_of_day"])},
        "відмови": {д: {"межа": м, "значення": перелік(Р[к])} for д, (м, к) in ВІДМОВИ.items()},
        "річ": {"color_name": перелік(Р["color_name"]), "hers": ["yes", "no"], "поля_запису": ПОЛЯ_ЗАПИСУ},
    }
    with open(ФАЙЛ, "w", encoding="utf-8") as ф:
        json.dump(вих, ф, ensure_ascii=False, indent=1)
        ф.write("\n")
    return вих


if __name__ == "__main__":
    main()
