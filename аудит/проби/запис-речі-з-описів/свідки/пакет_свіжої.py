"""Пакети сліпого судді для свіжої вибірки проби #6473: заморожений спосіб на речах, яких не бачила авторка способу.

    python3 пакет_свіжої.py <вибірка речі.json> <тека кадрів> <тека першого свідка> <тека другого свідка>
                            <тека зведених описів> <тека пакетів> <файл ключа> [речей на пакет]

У пакеті кожна клітинка таблиці (коди й числа): відповіді двох свідків після дерева, різні — під літерами в
жеребовому порядку, без імен. Описи — перший свідок як є і зведений із розбіжностей двох описів, D1 і D2 жеребом.
"""
import json, random, sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
import дерево  # noqa: E402
import пакет_судді as П  # noqa: E402
from таблиця import картка, поля, рід  # noqa: E402

if __name__ == "__main__":
    вибірка, кадри, перший, другий, зведені, тека, ключ = (Path(а) for а in sys.argv[1:8])
    на_пакет = int(sys.argv[8]) if len(sys.argv) > 8 else 4
    тека.mkdir(parents=True, exist_ok=True)
    речі = json.loads(вибірка.read_text(encoding="utf-8"))
    random.Random(64731).shuffle(речі)
    ключі = {}
    for н, пакет in enumerate([речі[і:і + на_пакет] for і in range(0, len(речі), на_пакет)], 1):
        т = []
        for річ in пакет:
            ід = річ["id"].split("@")[0]
            жереб = random.Random(ід)
            т.append(f"# ITEM {ід} — {річ['вид'].replace('_', ' ')}\n\nPhotos, in order (photo 1 first):\n"
                     + "\n".join(f"{і}. {кадри / к}" for і, к in enumerate(річ["кадри"], 1)) + "\n")
            описи = [("перший_свідок", перший / f"{ід}_опис.json"), ("зведений", зведені / f"{ід}_опис.json")]
            жереб.shuffle(описи)
            ключі[ід] = {"описи": {}, "клітинки": {}}
            т.append("## Descriptions\n")
            for і, (шлях, ф) in enumerate(описи, 1):
                ключі[ід]["описи"][f"D{і}"] = шлях
                т.append(f"### D{і}\n\n" + json.loads(ф.read_text(encoding="utf-8"))["опис"].strip() + "\n")
            коди = {с: дерево.вивести(json.loads((т_ / f"{ід}_код.json").read_text(encoding="utf-8"))["код"])[0]
                    for с, т_ in (("перший", перший), ("другий", другий))}
            т.append("## Cells\n")
            for поле in поля(річ["місце"]):
                if рід(поле) not in ("код", "число"):
                    continue
                шляхи = {с: П.рядок(поле, код.get(поле)) for с, код in коди.items()}
                рядки = sorted(set(шляхи.values()))
                жереб.shuffle(рядки)
                літери = {chr(97 + і): в for і, в in enumerate(рядки)}
                ключі[ід]["клітинки"][поле] = {"літери": літери, "шляхи": шляхи}
                т.append(f"{картка(поле)}\n\nAnswers to judge:\n"
                         + "\n".join(f"- ({л}) {в}" for л, в in літери.items()) + "\n")
        (тека / f"пакет_{н}.md").write_text("\n".join(т), encoding="utf-8")
        print(тека / f"пакет_{н}.md", [р["id"].split("@")[0] for р in пакет],
              sum(len(ключі[р["id"].split("@")[0]]["клітинки"]) for р in пакет), "клітинок")
    ключ.write_text(json.dumps(ключі, ensure_ascii=False, indent=1), encoding="utf-8")
