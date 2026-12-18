"""Доказ #6473: наскільки два незалежні переклади тих самих описів у код збігаються і чи стоять цитати в описі.

    python3 порівняння.py <тека описів> <модель опису> <тека кодів> <мітка 1> <мітка 2>

Клітинку зводить до множини значень таблиці (`значення`); різницю називає:
  вужче↔ширше — одне значення проти «між двома», де одне з двох те саме;
  невідомо↔значення — один переклад промовчав, другий назвав;
  суперечність — значення, що не перетинаються;
  інший край — оцінка-проміжок з іншим краєм; перелік — інший склад переліку (деталі, принт).
"""
import collections, json, re, sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
from код import цитата_є  # noqa: E402
from таблиця import таблиця  # noqa: E402

ПЕРЕЛІКИ = {"details", "print"}
ПРОМІЖКИ = {"warmth", "dressiness"}


def рядки(кл):
    if isinstance(кл, str):
        yield кл
    elif isinstance(кл, list):
        for е in кл:
            yield from рядки(е)
    elif isinstance(кл, dict):
        for е in кл.values():
            yield from рядки(е)


def значення(поле, кл, картка):
    """Клітинка відповіді → ("невідомо" | множина значень таблиці | число см, цитати, чужі слова на місці значення)."""
    усі = list(рядки(кл))
    дозволені = картка["values"]
    if not isinstance(дозволені, (dict, list)):          # число сантиметрів
        числа = re.findall(r"\d+(?:[.,]\d+)?", усі[0]) if усі else []
        return ("см " + "–".join(числа)) if числа else "невідомо", [р for р in усі[1:] if р.strip()], []
    дозволені = set(дозволені)
    свої = [р for р in усі if р in дозволені]
    цитати = [р for р in усі if р not in дозволені and р != "unknown" and " " in р.strip()]
    чужі = [р for р in усі if р not in дозволені and р != "unknown" and р.strip() and " " not in р.strip()]
    if not свої:
        порожній = поле in ПЕРЕЛІКИ and "unknown" not in усі       # «[]» — опис каже, що нема
        return (frozenset() if порожній else "невідомо"), цитати, чужі
    if поле in ПРОМІЖКИ:
        шкала = list(картка["values"])
        н = sorted(шкала.index(р) for р in свої)
        return (шкала[н[0]], шкала[н[-1]]), цитати, чужі
    return frozenset(свої), цитати, чужі


def рід(поле, а, б):
    if а == б:
        return None
    if поле in ПРОМІЖКИ and "невідомо" not in (а, б):
        return "інший край"
    if "невідомо" in (а, б) or frozenset() in (а, б):
        return "невідомо↔значення" if поле not in ПЕРЕЛІКИ else "перелік"
    if поле in ПЕРЕЛІКИ:
        return "перелік"
    if isinstance(а, str) or isinstance(б, str):
        return "суперечність"
    return "вужче↔ширше" if (а <= б or б <= а) else "суперечність"


def читати(описи, модель, коди, мітка):
    речі = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    вихід = {}
    for р in речі:
        ід = р["id"].split("@")[0]
        опис = json.loads((Path(описи) / f"{ід}_{модель}.json").read_text(encoding="utf-8"))["опис"]
        в = json.loads((Path(коди) / f"{ід}_{модель}_{мітка}.json").read_text(encoding="utf-8"))
        т = таблиця(р["місце"])
        вихід[ід] = ({п: значення(п, в["код"].get(п, "unknown"), т[п]) for п in т}, опис, в.get("cost") or 0)
    return вихід


def друк(з):
    if isinstance(з, tuple):
        return з[0] if з[0] == з[1] else f"{з[0]}–{з[1]}"
    if isinstance(з, frozenset):
        return "~".join(sorted(з)) if з else "нема"
    return з


if __name__ == "__main__":
    описи, модель, коди, м1, м2 = sys.argv[1:6]
    а, б = читати(описи, модель, коди, м1), читати(описи, модель, коди, м2)
    for назва, x in ((м1, а), (м2, б)):
        ліч = collections.Counter()
        for ід, (код, опис, _) in x.items():
            for п, (з, цитати, чужі) in код.items():
                ліч["клітинок"] += 1
                ліч["невідомо"] += з == "невідомо"
                ліч["між двома"] += isinstance(з, frozenset) and len(з) > 1 and п not in ПЕРЕЛІКИ
                ліч["значень поза таблицею"] += len(чужі)
                for ц in цитати:
                    ліч["цитат"] += 1
                    ліч["цитат нема в описі"] += not цитата_є(ц, опис)
        print(назва, dict(ліч), "ціна", round(sum(ц for _, _, ц in x.values()), 4))
    роди, поля, n = collections.Counter(), collections.Counter(), 0
    for ід in а:
        for п in а[ід][0]:
            n += 1
            р = рід(п, а[ід][0][п][0], б[ід][0][п][0])
            if р:
                роди[р] += 1
                поля[п] += 1
                print(f"  {р}: {ід} {п}: {друк(а[ід][0][п][0])} | {друк(б[ід][0][п][0])}")
    print("різних клітинок", sum(роди.values()), "з", n, dict(роди))
    print("за полями", поля.most_common())
