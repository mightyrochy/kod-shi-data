"""Пакети сліпого судді для проби #6473 «свідки»: суддя бачить фото, питання з означенням і відповіді без імен.

Суддя — не та сесія, що придумала спосіб, і не знає, де чия відповідь: у пакеті відповіді клітинки зведено до різних
рядків, перемішано й позначено літерами; описи — так само. Ключ (котра літера чия) лежить окремо від пакетів.

    python3 пакет_судді.py <тека кадрів> <тека пакетів> <файл ключа> [речей на пакет]

Клітинки: кожна, де шляхи дали різне, і по п'ять на річ із тих, де всі дали те саме (зерно — ід речі).
"""
import json, random, sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
import звести as З  # noqa: E402
from таблиця import картка, поля, рід  # noqa: E402

НАДІЙНО = ТУТ.parent / "надійно"
АНГЛ = {З.НЕ_ВИДНО: "hidden (cannot be seen in the photos)", З.НЕ_СТОСУЄТЬСЯ: "n/a (no meaning for this item)",
        З.НЕМА: "none (the feature is absent)"}


def рядок(поле, в):
    if isinstance(в, str) and ":" in в:
        в = в.split(":")[0].strip()  # «free: бо холоші широкі» — пояснення після коду до відповіді не належить
    р = З.рядок(поле, З.відповідь(поле, в))
    return АНГЛ.get(р, р.replace("~", " | "))


def відповіді_речі(ід):
    """{шлях: {поле: рядок}} і зведення двох читачів."""
    читати = lambda ф: json.loads(Path(ф).read_text(encoding="utf-8"))["код"]  # noqa: E731
    сирі = {"переклад_haiku": читати(НАДІЙНО / "коди" / f"{ід}_haiku_а.json"),
            "переклад_sonnet": читати(НАДІЙНО / "коди" / f"{ід}_sonnet_а.json"),
            "читач_в": читати(ТУТ / "в" / f"{ід}_код.json"), "читач_г": читати(ТУТ / "г" / f"{ід}_код.json")}
    суди = {м: (читати(ТУТ / f"суд_{м}" / f"{ід}.json") if (ТУТ / f"суд_{м}" / f"{ід}.json").exists() else {})
            for м in ("haiku", "sonnet")}
    return сирі, суди


def клітинки_речі(річ):
    ід = річ["id"].split("@")[0]
    сирі, суди = відповіді_речі(ід)
    вихід = {}
    for поле in поля(річ["місце"]):
        if рід(поле) not in ("код", "число"):
            continue
        к = {шлях: рядок(поле, код.get(поле)) for шлях, код in сирі.items()}
        згода, записане = З.звести(поле, _без_пояснення(сирі["читач_в"].get(поле)),
                                   _без_пояснення(сирі["читач_г"].get(поле)))
        if згода == "спір":
            к["згода"] = None
            for м, код in суди.items():
                к[f"суд_{м}"] = рядок(поле, код.get(поле))
        else:
            р = З.рядок(поле, записане)
            к["згода"] = АНГЛ.get(р, р.replace("~", " | "))
        вихід[поле] = (згода, к)
    return вихід


def _без_пояснення(в):
    return в.split(":")[0].strip() if isinstance(в, str) and ":" in в else в


if __name__ == "__main__":
    кадри, тека, ключ = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    на_пакет = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    тека.mkdir(parents=True, exist_ok=True)
    речі = json.loads((НАДІЙНО / "речі.json").read_text(encoding="utf-8"))
    random.Random(6473).shuffle(речі)
    ключі, пакети = {}, [речі[і:і + на_пакет] for і in range(0, len(речі), на_пакет)]
    for н, пакет in enumerate(пакети, 1):
        т = []
        for річ in пакет:
            ід = річ["id"].split("@")[0]
            жереб = random.Random(ід)
            т.append(f"# ITEM {ід} — {річ['вид'].replace('_', ' ')}\n\nPhotos, in order (photo 1 first):\n"
                     + "\n".join(f"{і}. {кадри / к}" for і, к in enumerate(річ["кадри"], 1)) + "\n")
            описи = [("переклад_haiku", НАДІЙНО / "описи" / f"{ід}_haiku.json"),
                     ("переклад_sonnet", НАДІЙНО / "описи" / f"{ід}_sonnet.json"),
                     ("читач_в", ТУТ / "в" / f"{ід}_опис.json")]
            жереб.shuffle(описи)
            ключі[ід] = {"описи": {}, "клітинки": {}}
            т.append("## Descriptions\n")
            for і, (шлях, ф) in enumerate(описи, 1):
                ключі[ід]["описи"][f"D{і}"] = шлях
                т.append(f"### D{і}\n\n" + json.loads(ф.read_text(encoding="utf-8"))["опис"].strip() + "\n")
            усі = клітинки_речі(річ)
            різні = [п for п, (_, к) in усі.items() if len({в for в in к.values() if в is not None}) > 1]
            однакові = [п for п in усі if п not in різні]
            взяті = різні + sorted(жереб.sample(однакові, min(5, len(однакові))))
            т.append("## Cells\n")
            for поле in [п for п in усі if п in взяті]:
                рядки = sorted({в for в in усі[поле][1].values() if в is not None})
                жереб.shuffle(рядки)
                літери = {chr(97 + і): в for і, в in enumerate(рядки)}
                ключі[ід]["клітинки"][поле] = {"літери": літери, "шляхи": усі[поле][1], "згода": усі[поле][0]}
                т.append(f"{картка(поле)}\n\nAnswers to judge:\n"
                         + "\n".join(f"- ({л}) {в}" for л, в in літери.items()) + "\n")
        (тека / f"пакет_{н}.md").write_text("\n".join(т), encoding="utf-8")
        print(тека / f"пакет_{н}.md", [р["id"].split("@")[0] for р in пакет],
              sum(len(ключі[р["id"].split("@")[0]]["клітинки"]) for р in пакет), "клітинок")
    ключ.write_text(json.dumps(ключі, ensure_ascii=False, indent=1), encoding="utf-8")
