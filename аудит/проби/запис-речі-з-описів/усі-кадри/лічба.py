"""Способи проти правди судді, що бачив усі кадри, -> лічба.json. «Грубе» — хибне далі як на сусідній щабель шкали."""
import collections, json, sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path[:0] = [str(ТУТ.parent / "разом"), str(ТУТ.parent / "повернення" / "ламання")]
from суд import вирок  # noqa: E402
import importlib.util as _і  # noqa: E402
_с = _і.spec_from_file_location("лічба_разом", ТУТ.parent / "разом" / "лічба.py")
_м = _і.module_from_spec(_с)
_с.loader.exec_module(_м)
коди = _м.коди

ШКАЛИ = [["underbust", "waist", "high_hip", "hip", "mid_thigh", "above_knee", "knee", "below_knee", "mid_calf", "low_calf",
          "ankle", "foot", "floor"], ["neck", "collarbone", "bust", "underbust", "waist"], ["thin", "medium", "thick"],
         ["straps", "sleeveless", "shoulder", "above_elbow", "elbow", "below_elbow", "wrist", "hand"], ["high", "mid", "low"],
         ["tight", "regular", "relaxed", "oversized"], ["matte", "silky", "glossy", "mirror"], ["fluid", "medium", "crisp"]]


def сусід(є, чесні):
    return any(х in ш and ч in ш and abs(ш.index(х) - ш.index(ч)) <= 1 for ш in ШКАЛИ for х in є for ч in чесні)


def суд(поле, чесні, к):
    try:
        в = вирок(поле, "|".join(чесні), к)
    except ValueError:
        в = "хибне"
    return "сусідній щабель" if в == "хибне" and сусід(к, чесні) else "грубе" if в == "хибне" else в


def головна():
    правда = json.loads((ТУТ / "правда.json").read_text(encoding="utf-8"))
    т, поля, звідки = (collections.defaultdict(collections.Counter) for _ in range(3))
    рядки = []
    сталість = collections.Counter()
    for р in json.loads((ТУТ / "речі.json").read_text(encoding="utf-8")):
        д = json.loads((ТУТ / "відповіді" / f'{р["id"]}.json').read_text(encoding="utf-8"))
        for поле, п in правда[р["id"]].items():
            корінь = "neckline" if поле == "neckline_depth" else поле
            чесні = [str(х) for х in п["чесні"]]
            опис = set().union(set(), *(коди(поле, ч[3]) for ч in д["сказане"].get(корінь, [])))
            опис = опис - {"none"} if len(опис) > 1 else опис
            дописав = коди(поле, д["дописане"].get(корінь))
            є = {"архів": коди(поле, р["архів"].get(корінь)), "разом": опис or дописав,
                 "фото": коди(поле, д["фото"].get(корінь)), "фото-2": коди(поле, д["фото-2"].get(корінь))}
            суди = {с: суд(поле, чесні, к) for с, к in є.items()}
            for с, в in суди.items():
                т[с][в] += 1
                поля[f"{поле}: {с}"][в] += 1
            звідки["опис" if опис else "фото"][суди["разом"]] += 1
            а, б = є["фото"], є["фото-2"]
            сталість["те саме" if а == б else "перетинаються" if а & б else "мовчить одне" if not а or not б else "різне"] += 1
            рядки.append([р["id"], поле, "|".join(чесні), {с: ["–".join(sorted(к)) or "?", суди[с]] for с, к in є.items()},
                          п.get("нотатка", "")])
    (ТУТ / "лічба.json").write_text(json.dumps({"способи": т, "звідки": звідки, "фото двічі": сталість, "поля": поля,
                                                "рядки": рядки}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for х in (т, звідки, {"фото двічі": сталість}, поля):
        for к, в in х.items():
            print(к, dict(в))
    for р in рядки:
        if any(в[1] == "грубе" for в in р[3].values()):
            print(р[0], р[1], "|", р[2], "|", " ; ".join(f"{с}={в[0]}{'✗✗' if в[1] == 'грубе' else ''}" for с, в in р[3].items()),
                  "|", р[4][:80])


if __name__ == "__main__":
    головна()
