"""Вичитка опису для проби #6473 «свідки»: другий свідок звіряє готовий опис із фото.

Опис пише одна модель, і хибне твердження в ньому ніщо не ловить. Тут інша модель бачить ті самі кадри й опис і
виписує лише те, що фото заперечують, — як рецензент у журналі чи друга пара очей у редакції. Проба міряє, скільки
хибних тверджень, названих сліпим суддею, така вичитка знаходить і скільки називає зайвого.

    python3 вичитка.py <тека кадрів> <тека вичитки> <модель>     # вичитати описи Haiku з `надійно/описи`
    python3 вичитка.py звірити <тека вичитки> <ключ> <вироки>     # поруч: що назвав суддя і що назвала вичитка
"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
import читач as Ч  # noqa: E402

СИСТЕМА = ("You check a written description of a clothing item against the shop's photos of it. List every statement "
           "the photos contradict: something described that the photos show differently, or described as seen when "
           "no photo shows it. Leave out matters of wording and taste, and statements the photos neither confirm nor "
           "contradict. Return raw JSON: a list of {\"quote\": the words of the description, \"photos_show\": what "
           "the photos show instead}; an empty list when nothing is contradicted.")


def вичитати(з):
    річ, кадри, тека, модель = з
    ід = річ["id"].split("@")[0]
    вихід = тека / f"{ід}.json"
    if вихід.exists():
        return вихід
    опис = json.loads((Ч.НАДІЙНО / "описи" / f"{ід}_haiku.json").read_text(encoding="utf-8"))["опис"]
    вміст = Ч.кадри_речі(річ, кадри) + [{"type": "text", "text": "Item: " + Ч.опис_доказу.підпис(річ)
                                         + "\n\nDescription:\n" + опис}]
    о = Ч.claude(модель, СИСТЕМА, вміст, тека)
    if о:
        текст = о["result"]
        try:
            зауваги = json.loads(текст[текст.index("["):текст.rindex("]") + 1])
        except ValueError:
            зауваги = [{"_сире": текст}]
        вихід.write_text(json.dumps({"id": річ["id"], "модель": модель, "зауваги": зауваги,
                                     "cost": о.get("total_cost_usd")}, ensure_ascii=False, indent=1),
                         encoding="utf-8")
        return вихід


def звірити(тека, ключ, вироки):
    for ід, річ in ключ.items():
        мітка = next(м for м, шлях in річ["описи"].items() if шлях == "переклад_haiku")
        суд = вироки[ід]["descriptions"].get(мітка) or []
        зауваги = json.loads((тека / f"{ід}.json").read_text(encoding="utf-8"))["зауваги"]
        print(f"\n## {ід}: суддя назвав {len(суд)}, вичитка {len(зауваги)}")
        for х in суд:
            print(f"- СУДДЯ: «{х['quote']}» — {х['why']}")
        for з in зауваги:
            print(f"- ВИЧИТКА: «{з.get('quote', з)}» — {з.get('photos_show', '')}")


if __name__ == "__main__":
    if sys.argv[1] == "звірити":
        звірити(Path(sys.argv[2]).resolve(), json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")),
                json.loads(Path(sys.argv[4]).read_text(encoding="utf-8")))
    else:
        кадри, тека, модель = sys.argv[1], Path(sys.argv[2]).resolve(), sys.argv[3]
        тека.mkdir(parents=True, exist_ok=True)
        речі = json.loads((Ч.НАДІЙНО / "речі.json").read_text(encoding="utf-8"))
        with ThreadPoolExecutor(4) as п:
            for ш in п.map(вичитати, [(р, кадри, тека, модель) for р in речі]):
                print(ш)
