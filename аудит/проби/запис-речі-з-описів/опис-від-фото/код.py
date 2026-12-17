"""Другий крок запису (#6058; паспорт `Річ-запис-речі`, п.1): код речі з її опису й слів крамниці, без фото. Запит —
`ядро.запис.підказка_фактів` (картка крамниці: назва, опис і параметри з фіду), тепло фото — вхід, який слова крамниці
про тканину, підкладку й утеплення можуть лише уточнити (п.6). Моделі скрипт не кличе.

З `джерела/`: python3 ../аудит/проби/запис-речі-з-описів/опис-від-фото/код.py <фід.xml> <тека>
Читає <тека>/опис_<N>.json першого кроку, пише <тека>/код/запит_<N>.txt — до 8 речей одного місця, словник раз на
пачку; відповідь моделі — <тека>/код/код_<N>.json {ід: відповідь}."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
import фід_розбір  # noqa: E402
from ядро import запис  # noqa: E402
from ядро.записи_речей import записи  # noqa: E402

_СЛУЖБОВІ = {"id_магазину", "канал", "адаптер", "наявність", "власник_кадру"}


def слова_крамниці(оффер):
    """Що каже крамниця: назва, колір проданого варіанта, опис і параметри картки, без службових ключів фіду. Колір
    варіанта — окремо: параметри перелічують кольори всіх варіантів, а кадри бувають іншого кольору (опис тоді каже,
    що проданого кольору не видно)."""
    параметри = {к: в for к, в in (оффер.get("параметри") or {}).items() if к not in _СЛУЖБОВІ}
    return {к: в for к, в in (("name", оффер.get("назва")), ("colour of the variant sold", оффер.get("колір_сирий")),
                              ("description", оффер.get("опис")), ("parameters", параметри)) if в}


_ПАЧКА = 8  # описів одного місця в одному запиті: словник таблиці спільний, тож він іде раз на пачку, а не на річ


def _запит(місце, речі, вихід):
    """Запит коду для кількох речей одного місця: правила й словник `підказка_фактів` один раз, далі речі з описом,
    словами крамниці й теплом з фото. Тепло з фото уточнюють лише слова крамниці про тканину, підкладку й утеплення."""
    загальне = запис.підказка_фактів("", місце, картка=True)
    загальне = загальне[:загальне.rindex("\nDescription: ")]
    return (загальне + "\nWarmth: each item has the warmth seen in its photos. Keep it as warmth unless the item's shop "
            "evidence about fabric, lining or insulation contradicts it or adds to it.\nItems: "
            + json.dumps(речі, ensure_ascii=False)
            + "\n\nAnswer every item separately, from its own description and shop evidence only. Write one JSON "
            "object {<id>: <answer in the form above>} with the Write tool to " + str(вихід) + '. Reply only "done".')


def main(фід, тека):
    тека = Path(тека).resolve()
    (тека / "код").mkdir(exist_ok=True)
    оффери = {о["id"]: о for о in фід_розбір.читати_yml(фід)[0]}
    за_місцем = {}
    for файл in sorted(тека.glob("опис_*.json")):
        for відповідь in json.loads(файл.read_text(encoding="utf-8")):
            ід = відповідь.get("id")
            опис = відповідь.get("description")
            if ід not in записи() or not isinstance(опис, str) or not опис.strip():
                continue
            за_місцем.setdefault(записи()[ід].get("місце"), []).append(
                {"id": ід, "description": опис, "shop_evidence": слова_крамниці(оффери.get(ід, {})),
                 "photo_warmth": відповідь.get("warmth")})
    н = 0
    for місце, речі in за_місцем.items():
        for початок in range(0, len(речі), _ПАЧКА):
            вихід = тека / "код" / f"код_{н}.json"
            (тека / "код" / f"запит_{н}.txt").write_text(
                _запит(місце, речі[початок:початок + _ПАЧКА], вихід), encoding="utf-8")
            н += 1
    print(н, "запитів,", sum(len(р) for р in за_місцем.values()), "речей")


if __name__ == "__main__":
    main(*sys.argv[1:])
