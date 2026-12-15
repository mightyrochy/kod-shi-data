"""Порівнює настанови стилістці на записі 14.12-3 і в повторі без моделі."""

import argparse
import json
from pathlib import Path
import sys


КОРІНЬ = Path(__file__).resolve().parents[3]
АРХІВ = КОРІНЬ / "аудит/проби/Прогін-пачки-1214-хмара-3"
ЕТАПИ = ("складання", "ремонт", "вибір")
АНАЛОГОВА = "K-PAL-04"
НАГОДА = "outfit_dressiness_off_occasion"
ОШАТНІСТЬ_ОБРАЗУ = "K-KOH-01"


def без_мережі(подія, _аргументи):
    if подія in {"socket.connect", "socket.connect_ex", "socket.getaddrinfo"}:
        raise RuntimeError("Проба читає лише локальні файли")


def запис(сцена, крок):
    шлях, = (сцена / "VIDPOVIDI").glob(f"seed3_{крок:02d}_*.txt")
    _, _, запит, _, відповідь, *_ = шлях.read_text(encoding="utf-8").split("──")
    return json.loads(запит), json.JSONDecoder().raw_decode(відповідь.lstrip())[0]


def архівна_сцена(назва, номери):
    сцена = АРХІВ / f"{назва}__ПІСЛЯ"
    return {етап: запис(сцена, номер)[0] for етап, номер in zip(ЕТАПИ, номери, strict=True)}


def кількість(дані, ключ):
    if isinstance(дані, dict):
        return int(ключ in дані) + sum(кількість(далі, ключ) for далі in дані.values())
    if isinstance(дані, list):
        return sum(кількість(далі, ключ) for далі in дані)
    return 0


def без_каналу(дерево):
    реєстр = json.loads((дерево / "джерела/ядро/дані/чеклісти.json").read_text(encoding="utf-8"))
    return {f"{група}.{ключ}" for група, пункти in реєстр.items() for ключ, опис in пункти.items()
            if опис["перевірка"] == "немає_каналу"}


def перелік(дані, недоступні):
    правила = {порада["id"]: порада for порада in дані.get("style_rules", ())}
    пропуски = sum(map(len, дані.get("not_run_everywhere", {}).values()))
    службові = sum(кількість(дані, ключ) for ключ in недоступні)
    прогалини = sum("missing_input" in правило for правило in правила.values())
    колір_нагоди = int("K-KOH-08" in правила or "K-KOH-08" in дані.get("occasion_rules", ()))
    return int(АНАЛОГОВА in правила), пропуски, службові, прогалини, колір_нагоди


def день_із_запису():
    from ядро.тести.ситуації import прогнати

    сцена = АРХІВ / "ж2_похорон_срібло__ПІСЛЯ"
    вхід = json.loads((сцена / "вердикти.txt").read_text(encoding="utf-8"))["спільне"]["вхід_прогону"]
    if isinstance(вхід, str):
        вхід = json.loads(вхід)
    _, відповідь = запис(сцена, 1)
    день, збій, _ = прогнати([{"хто": "вона", "текст": вхід["слова"]}],
                             [{"текст": json.dumps(відповідь)}], дата="2026-12-14")
    assert збій is None, "Архівну відповідь розмови відхилено"
    return день


def каталог():
    записи = (
        ("dress", "сукня", {"kind": "dress", "dressiness": "everyday", "warmth": "warm"}),
        ("formal", "сукня", {"kind": "dress", "dressiness": "formal", "warmth": "warm"}),
        ("boots", "взуття", {"kind": "boots", "dressiness": "smart", "insulation": {"degree": "warm"}}),
        ("coat", "верхній_шар", {"kind": "coat", "warmth": "warm", "sleeve_length": "wrist"}),
    )
    return [{"id": ід, "назва": ід, "слот": слот, "ціна": 100,
             "мітки_речі": {"місце": слот, "код": код}}
            for ід, слот, код in записи]


def відтворити(схема, *, є_пальто=True):
    from ядро import пул, розбір, запит, суд
    from ядро.поняття import Збій
    from ядро.ситуація import з_профілем
    from ядро.тести.величини_спільне import _план

    день = з_профілем(день_із_запису(), _план(схема), {})
    рядки = каталог()
    склад = ("dress", "boots", "coat") if є_пальто else ("dress", "boots")
    добір = пул.зібрати(день, 1, 3, рядки if є_пальто else рядки[:-1])
    адреси = {річ.ід: номер for номер, річ in добір.записи.items()}
    відповідь = {"version": "1", "outfits": [{"id": "o1", "items": [
        адреси[ід] for ід in склад]}]}
    образи = розбір.прочитати({"текст": json.dumps(відповідь)}, "складання", добір)
    assert not isinstance(образи, Збій), ("Склад відхилено", образи.поле)
    образ, = образи
    вирок = суд.судити(образ, день, добір, {})
    assert not isinstance(вирок, Збій), ("Образ не дійшов до суду", вирок.поле)
    модель = {"вікно": 1_000_000, "джерело_вікна": "model_docs", "вихід": 4_000, "мова_картки": "uk"}
    запити = {}
    for етап in ЕТАПИ:
        результат = запит.запит(етап, добір, день, {}, модель=модель, без_фото=True,
                                **({} if етап == "складання" else {
                                    "образи": образи, "вироки": {образ.ід: вирок}}))
        assert not isinstance(результат, Збій), ("Запит не побудовано", результат.поле)
        запити[етап] = json.loads(результат.модель["messages"][0]["content"])
    return запити


def показники(назва, запити, недоступні):
    головні = ("occasion", "weather_band", "weather_band_range", "stages")
    print(назва)
    for етап, дані in запити.items():
        день = дані["day"]
        палітра = дані.get("person", {}).get("palette", {})
        схема = палітра.get("value", палітра).get("scheme")
        судження = [рядок for образ in дані.get("verdict", ()) for рядок in образ["findings"]]
        ошатність = [рядок for рядок in судження if рядок["code"] == НАГОДА]
        щабель = next((п for п in дані.get("style_rules", ()) if п["id"] == ОШАТНІСТЬ_ОБРАЗУ), {})
        настанова_щабля = "правило" if щабель.get("rule") else "пропуск" if щабель else "—"
        print(f"  {етап}: схема {схема}; K-PAL-04/пропуски/без каналу/прогалини/K-KOH-08 {перелік(дані, недоступні)};"
              f" {ОШАТНІСТЬ_ОБРАЗУ} {настанова_щабля}; судження {len(судження)}; про нагоду {len(ошатність)},"
              f" з ремонтом {sum(bool(р.get('repair')) for р in ошатність)};"
              f" потрібні види {дані.get('required_kinds')};"
              f" відсутні потрібні види {[п['kind'] for п in дані.get('needed', ())]}")
    перший = запити["складання"]
    однакові = all(all(дані["day"].get(поле) == перший["day"].get(поле)
                      for поле in головні)
                   and дані.get("required_kinds") == перший.get("required_kinds")
                   for дані in запити.values())
    print(f"  Нагода, погода, етапи й потрібні види однакові: {однакові}")


def перевірити(запити, аналогова, є_пальто, недоступні):
    потрібні = {"shoes", "outerwear"} if є_пальто else {"shoes"}
    дні = [дані["day"] for дані in запити.values()]
    assert дні.count(дні[0]) == len(дні), "День відрізняється між кроками"
    день = дні[0]
    assert день["occasion"]["value"] == "mourning"
    assert день["weather_band"] == {"value": ["deep_frost", "frost", "cold"], "source": "дата"}
    assert день["weather_band_range"] == "below 10 C"
    етап, = день["stages"]
    assert (етап["stage"], етап["part_of_day"], етап["formality_range"]) == (0, "morning", "formal")

    судження = []
    for крок, дані in запити.items():
        assert set(дані["required_kinds"]) == потрібні, крок
        нестача = {умова["kind"] for умова in дані.get("needed", ())}
        if крок in ("складання", "ремонт"):
            assert нестача == (set() if є_пальто else {"outerwear"}), крок
        поради, пропуски, службові, _, колір_нагоди = перелік(дані, недоступні)
        assert поради == int(аналогова and крок == "складання"), крок
        assert "not_run_everywhere" not in дані and пропуски == 0 and службові == 0, крок
        assert колір_нагоди == 0, крок
        настанова = next((п for п in дані.get("style_rules", ()) if п["id"] == ОШАТНІСТЬ_ОБРАЗУ), {})
        assert настанова.get("rule") and "missing_input" not in настанова, крок
        if крок == "складання":
            continue
        образ, = дані["verdict"]
        за_кодом = {рядок["code"]: рядок for рядок in образ["findings"]}
        судження.append(за_кодом)
        ошатність = за_кодом[НАГОДА]
        assert ошатність["rule"] == ОШАТНІСТЬ_ОБРАЗУ, крок
        значення = ошатність["values"]
        assert значення["direction"] == "below" and значення["level"] == ["neat", "neat"], крок
        assert значення["occasion"] == ["formal", "formal"], крок
        джерело_нагоди, = значення["stages"]
        assert джерело_нагоди["stage"] == 0 and джерело_нагоди["part_of_day"] == "morning", крок
        заміна = дані["fixes"][ошатність["repair_ref"]] if "repair_ref" in ошатність else ошатність["repair"]
        assert заміна and all(рядок["options"] for рядок in заміна), крок
        assert за_кодом["she_asked_jewellery_none_in_outfit"]["values"]["wish"] == "silver", крок
    ремонт, вибір = судження
    assert ремонт.keys() == вибір.keys(), "Крок вибору втратив судження"
    for код in ремонт:
        assert ремонт[код]["values"] == вибір[код]["values"], "Крок вибору змінив факти судження"


def головна():
    парсер = argparse.ArgumentParser(description=__doc__)
    парсер.add_argument("--дерево", type=Path, default=КОРІНЬ)
    парсер.add_argument("--було", action="store_true", help="Вивести показники початкового дерева без перевірок після зміни")
    арг = парсер.parse_args()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(арг.дерево.resolve() / "джерела"))
    sys.addaudithook(без_мережі)
    недоступні = без_каналу(арг.дерево)
    показники("14.12-3 · похорон, 08/14/18", архівна_сцена("ж2_похорон_срібло", (8, 14, 18)), недоступні)
    показники("14.12-3 · зима, 07/13/15", архівна_сцена("ж8_зима", (7, 13, 15)), недоступні)
    for схема, є_пальто in (("тональна", True), ("аналогова", True), ("тональна", False)):
        запити = відтворити(схема, є_пальто=є_пальто)
        показники(f"Повтор · {схема}, {'з пальтом' if є_пальто else 'без пальта'}", запити, недоступні)
        if not арг.було:
            перевірити(запити, схема == "аналогова", є_пальто, недоступні)
    if not арг.було:
        print("PASS · настанови, судження й вимоги дня")


if __name__ == "__main__":
    головна()
