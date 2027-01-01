"""#7905. Незалежна сітка. У джерелах обох версій запустити той самий файл.

python3 -B проби/тріада_7905.py > /tmp/до.json
python3 -B проби/тріада_7905.py /tmp/до.json > /tmp/після.json

Очікуємо не більше однієї тріади, барви з кожної вершини, той самий перший вибір.
"""
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from ядро import кольори_каталогу
from ядро.тести.тест_готові_палітри import ВидимоРізні, гп, кольори, кс, палітри, профіль
from ядро.тести.тест_наявність_палітри import ДАНІ


def сітка():
    осі = dict(eye_family=["blue", "brown", "olive", "green", "grey"],
               hair_depth=["light", "mid_light", "mid_deep", "deep", "very_deep"],
               skin_depth=["very_light", "light", "mid_deep", "deep"],
               hair_tone=["golden", "ash"], skin_undertone=["cool", "warm"], clarity=["soft", "clear"])
    for значення in itertools.product(*осі.values()):
        yield {**ВидимоРізні.КАРООКА, **dict(zip(осі, значення))}


def замір(поля):
    ряд = палітри(профіль(поля))["готові"]
    тріади = []
    for набір in ряд:
        вибір = набір["вибір"]
        if вибір["схема"] != "тріада":
            continue
        родини = {гп._власна(к) for к in кольори(набір).values() if кс.нейтраль_коду(к).роль != "так"}
        групи = гп._план("тріада", вибір["база"], вибір.get("гама"), ())["групи"]
        тріади.append(dict(родин=len(родини), повна=len(родини) == 3 and all(родини.intersection(г) for г in групи)))
    return dict(поля=поля, наборів=len(ряд), перший=ряд[0]["вибір"] if ряд else None, тріади=тріади)


if __name__ == "__main__":
    кольори_каталогу.ФАЙЛ = ДАНІ / "каталог_кольори.json"
    зараз = [замір(п) for п in сітка()]
    json.dump(зараз, sys.stdout, ensure_ascii=False, indent=2)
    усі = [т for з in зараз for т in з["тріади"]]
    print("Тріад", len(усі), "з трьома родинами", sum(т["родин"] == 3 for т in усі),
          "із трьома вершинами", sum(т["повна"] for т in усі), file=sys.stderr)
    if len(sys.argv) == 2:
        до = json.loads(Path(sys.argv[1]).read_text("utf-8"))
        втрати = Counter()
        for н, (а, б) in enumerate(zip(до, зараз, strict=True)):
            assert а["поля"] == б["поля"] and а["перший"] == б["перший"], н
            assert len(б["тріади"]) <= 1 and all(т["повна"] for т in б["тріади"]), н
            if а["наборів"] > б["наборів"]:
                втрати[а["наборів"], б["наборів"], б["поля"]["clarity"]] += 1
                print(н, а["наборів"], "→", б["наборів"], б["поля"], file=sys.stderr)
        print(втрати, file=sys.stderr)
