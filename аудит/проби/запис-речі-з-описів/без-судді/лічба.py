"""Способи проти правди крамниці, проти тієї самої моделі в іншому кольорі й проти власного другого читання -> лічба.json."""
import collections, importlib.util, json, sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path[:0] = [str(ТУТ.parent / "усі-кадри"), str(ТУТ.parent / "разом"), str(ТУТ.parent / "повернення" / "ламання")]
_с = importlib.util.spec_from_file_location("лічба_кадри", ТУТ.parent / "усі-кадри" / "лічба.py")
Л = importlib.util.module_from_spec(_с)
_с.loader.exec_module(Л)
СПОСОБИ = ("архів", "разом", "фото", "фото-2")


def відповіді(р, д, поле):
    опис = set().union(set(), *(Л.коди(поле, ч[3]) for ч in д["сказане"].get(поле, [])))
    опис = опис - {"none"} if len(опис) > 1 else опис
    return {"архів": Л.коди(поле, р["код"].get(поле)), "разом": опис or Л.коди(поле, д["дописане"].get(поле)),
            "фото": Л.коди(поле, д["фото"].get(поле)), "фото-2": Л.коди(поле, д["фото-2"].get(поле))}


def збіг(поле, а, б):
    if not а and not б:
        return "обидва мовчать"
    if not а or not б:
        return "мовчить одне"
    if поле == "heel_height_by_eye":
        а, б = (sorted(map(float, х)) for х in (а, б))
        return "те саме" if max(а[0], б[0]) - min(а[-1], б[-1]) <= 1 else "різне"
    return "те саме" if а & б else "сусідній щабель" if Л.сусід(а, б) else "різне"


def головна():
    речі = [(р, json.loads(ш.read_text(encoding="utf-8"))) for р in json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
            for ш in [ТУТ / "відповіді" / f'{р["id"]}.json'] if ш.exists()]
    т, поля, пари, двічі = (collections.defaultdict(collections.Counter) for _ in range(4))
    рядки, за_парою = [], collections.defaultdict(list)
    for р, д in речі:
        for поле, чесні in р["правда"].items():
            if р["набір"] != "крамниця" or поле not in д["фото"]:
                continue
            є = відповіді(р, д, поле)
            суди = {с: Л.суд(поле, чесні, к) for с, к in є.items()}
            for с, в in суди.items():
                т[с][в] += 1
                поля[f"{поле}: {с}"][в] += 1
            рядки.append([р["id"], поле, "|".join(чесні), р["звідки"][поле],
                          {с: ["–".join(sorted(к)) or "?", суди[с]] for с, к in є.items()}])
        for поле in д["фото"]:
            є = відповіді(р, д, поле)
            двічі["фото"][збіг(поле, є["фото"], є["фото-2"])] += 1
        if р["набір"] == "пара":
            за_парою[р["пара"]].append((р, д))
    різне = []
    for пара in за_парою.values():
        if len(пара) != 2:
            continue
        for поле in пара[0][1]["фото"]:
            а, б = (відповіді(р, д, поле) for р, д in пара)
            for с in СПОСОБИ[:3]:
                в = збіг(поле, а[с], б[с])
                пари[с][в] += 1
                if в == "різне":
                    різне.append([пара[0][0]["назва"][:40], с, поле, "–".join(sorted(а[с])), "–".join(sorted(б[с]))])
    о = {"крамниця": т, "поля": поля, "пари": пари, "двічі": двічі, "рядки": рядки, "різне в парах": різне}
    (ТУТ / "лічба.json").write_text(json.dumps(о, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for н in ("крамниця", "пари", "двічі", "поля"):
        print("==", н, len(за_парою) if н == "пари" else "")
        for к, в in о[н].items():
            print(к, dict(в))
    for р in рядки:
        if any(в[1] != "правильно" for в in р[4].values()):
            print(*р[:4], "|", " ; ".join(f"{с}={в[0]}{'' if в[1] == 'правильно' else ' ✗' + в[1]}" for с, в in р[4].items()))
    print("РІЗНЕ", *різне, sep="\n")


if __name__ == "__main__":
    головна()
