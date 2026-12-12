"""Звірка словника та шляху запису до Речі. Друкує JSON без зміни каталогу."""

import argparse
from collections import Counter, defaultdict
import gzip
import json

from ядро import запис, записи_речей, річ
from ядро.договір_розмови import ЧАСТИНИ_ЗАПИСУ
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ
from ядро.правила_речі import ПРАВИЛА
from ядро.величини import ВЕЛИЧИНИ


ПОЛЯ = {
    "kind", "slot", "parts", "colour", "dressiness", "warmth", "thickness", "length", "sleeve_length",
    "neckline", "rise", "silhouette", "fit", "fabric_type", "fiber", "construction", "lining", "insulation",
    "shop_season", "water_resistance", "water_protection", "surface", "material", "sole_material", "tread",
    "shoe_height", "toe_shape", "heel_back", "heel_cm", "heel_shape", "front_closure", "drop", "metal_tone", "hardware_tones",
    "details", "trim", "print", "shine", "sheerness", "hood", "extras", "exposure", "purpose",
    *ЧАСТИНИ_ЗАПИСУ,
}
НЕВІДОМЕ = (None, "", НЕВІДОМО, "unknown", "не_стосується")


def розріз(значення, шлях):
    """Шляхи відомих частин, без позицій у масиві й обгортки невпевненості."""
    if значення in НЕВІДОМЕ:
        return set()
    if isinstance(значення, dict):
        if НЕ_ПЕВНИЙ in значення:
            return розріз(значення[НЕ_ПЕВНИЙ], шлях)
        return set().union(*(розріз(в, f"{шлях}.{к}") for к, в in значення.items()))
    if isinstance(значення, (tuple, list)):
        return set().union(*(розріз(в, шлях) for в in значення))
    return {шлях}


def збіг(факт):
    if факт is None:
        return None
    return факт.межі if факт.значення == НЕ_ПЕВНИЙ else факт.значення


def мірки():
    міра = {"value": 94, "unit": "cm", "source": "крамниця", "reference": "shoulder", "uncertainty_cm": 1}
    ключ = "мірки_крамниці"
    запис_речі = {
        "місце": "сукня", "код": {"kind": "dress"}, "повний_запис": True,
        ключ: {"довжина_виробу": міра},
    }
    основа = {"id": "приклад", "слот": "сукня", "фото": ("example.jpg",)}
    вкладений = dict(основа, мітки_речі=запис_речі)
    приєднаний, = записи_речей.вкласти([основа], {"приклад": запис_речі})
    з_фіду, = записи_речей.вкласти([dict(основа, **{ключ: запис_речі[ключ]})], {"приклад": запис_речі})
    return {
        назва: {
            "ключ_на_рядку": ключ in рядок,
            "ключ_у_мітках": ключ in рядок["мітки_речі"],
            "довжина": річ.читати(рядок).поля["довжина_виробу"].значення,
            "збої": [з.що for з in річ.читати(рядок).збої],
        }
        for назва, рядок in (("прямо", вкладений), ("після_вкладення", приєднаний), ("мірка_фіду", з_фіду))
    }


def каталог(шлях):
    підсумок = Counter()
    конверт = Counter()
    відкинуто, втрачено, не_для_місця, без_факту = (defaultdict(Counter) for _ in range(4))
    діагнози = defaultdict(Counter)
    приклади = defaultdict(list)
    with gzip.open(шлях, "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ід, дані = json.loads(рядок)
            підсумок["записи"] += 1
            підсумок["повні_записи"] += дані.get("повний_запис") is True
            конверт.update(дані.keys())
            приєднаний, = записи_речей.вкласти(
                [{"id": ід, "слот": дані["місце"], "фото": ("example.jpg",)}], {ід: дані},
            )
            прочитана = річ.читати(приєднаний)
            підсумок["позначені_без_показу"] += bool(приєднаний.get("без_показу"))
            підсумок["змінене_місце"] += прочитана.слот != дані["місце"]
            місце = дані["місце"] if дані["місце"] in запис.МІСЦЯ else прочитана.слот
            for збій in прочитана.збої:
                діагнози[збій.поле][збій.що] += 1
            for поле, сире in дані["код"].items():
                if поле not in ПОЛЯ or поле in запис.ВИВЕДЕНІ or сире in НЕВІДОМЕ:
                    continue
                if not запис.діє(поле, місце):
                    не_для_місця[поле][місце] += 1
                    continue
                факт = збіг(прочитана.код.get(поле))
                if факт in НЕВІДОМЕ:
                    ключ = json.dumps(сире, ensure_ascii=False, sort_keys=True)
                    без_факту[поле][місце] += 1
                    відкинуто[поле][ключ] += 1
                    if len(приклади[поле]) < 3:
                        приклади[поле].append([ід, місце, сире])
                else:
                    втрачено[поле].update(розріз(сире, поле) - розріз(факт, поле))
    return {
        "підсумок": підсумок,
        "ключі_конверта": конверт,
        "без_факту_за_місцем": без_факту,
        "найчастіші_відкинуті_значення": {п: к.most_common(5) for п, к in відкинуто.items()},
        "приклади_без_факту": приклади,
        "зниклі_вкладені_шляхи_за_наявності_факту": {п: в for п, в in втрачено.items() if в},
        "поза_місцем_поля": не_для_місця,
        "діагнози": {п: к.most_common(5) for п, к in діагнози.items()},
    }


def словник():
    return {
        "правила_речі": {код: функція.__name__ for код, функція in ПРАВИЛА},
        "величини": {назва: модуль.ПРАВИЛА for назва, модуль in ВЕЛИЧИНИ.items()},
        "частковий_запис": ЧАСТИНИ_ЗАПИСУ,
        "шкали": {ш: запис.ШКАЛИ[ш] for ш in ("тіло", "рука", "тепло", "ошатність")},
        "поля": {п: запис.ПОЛЯ[п] for п in sorted(ПОЛЯ) if п in запис.ПОЛЯ},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("каталог", nargs="?")
    parser.add_argument("--словник", action="store_true")
    args = parser.parse_args()
    дані = словник() if args.словник else {"мірки": мірки(), "каталог": каталог(args.каталог)}
    print(json.dumps(дані, ensure_ascii=False, indent=2, sort_keys=True))
