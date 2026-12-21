"""Чотири способи проти правди незалежного судді -> лічба.json.

`архів` — чинний запис; `разом` — сказане в описі, а за мовчання — фото крізь ракурс; `фото` — контроль: усе з фото;
`фото+ракурс` — той самий контроль крізь ракурс. Правду (`правда.json`) суддя записав з фото, не бачивши відповідей.
"""
import collections, json, sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "повернення" / "ламання"))
from суд import вирок  # noqa: E402
import re  # noqa: E402
import разом as Р  # noqa: E402

НЕМА = {"hidden", "unknown", "невідомо", "None", "", None}
ЧАСТИНА = {"print": "motif", "neckline": "shape", "neckline_depth": "depth", "vamp": "depth"}


def коди(поле, в):
    if isinstance(в, dict) and "answer" in в:
        в = в["answer"]
    if isinstance(в, dict) and (set(в) & {"uncertain", "не_певний"}):
        в = в.get("uncertain") or в["не_певний"]
        return set().union(*(коди(поле, х) for х in в)) if isinstance(в, list) else коди(поле, в)
    if isinstance(в, list):
        return set().union(set(), *(коди(поле, х) for х in в))
    if isinstance(в, dict):
        ч = ЧАСТИНА.get(поле)
        return коди(поле, в.get(ч)) if ч in в else set()
    if поле == "neckline_depth" and isinstance(в, str) and в == "none":
        return {"none"}
    return {ч.strip() for ч in re.split("–|/", str(в)) if ч.strip() and ч.strip() not in НЕМА}


def запис(р, д, поле):
    """-> {спосіб: коди}, звідки взято «разом»."""
    корінь = "neckline" if поле == "neckline_depth" else поле
    фото = коди(поле, д["фото"].get(корінь))
    дає = Р.ракурс_дає(корінь, д["ракурс"])
    в = д["фото"].get(корінь)
    крізь = коди(поле, Р.після(корінь, д["ракурс"], в.get("answer") if isinstance(в, dict) else в)) if дає else set()
    лінії = д["сказане"].get(корінь, [])
    лінії = [ч for ч in лінії if ч[1] == "whole"] or лінії
    if лінії:
        разом, звідки = коди(поле, [ч[3] for ч in лінії]), "опис"
        if len(разом) > 1 and "none" in разом:
            разом.discard("none")
    else:
        разом, звідки = коди(поле, д["дописане"].get(корінь)), "фото" if корінь in д["питано"] else "ракурс"
    return {"архів": коди(поле, р["архів"].get(корінь)), "разом": разом, "фото": фото, "фото+ракурс": крізь}, звідки


if __name__ == "__main__":
    правда = json.loads((ТУТ / "правда.json").read_text(encoding="utf-8"))
    т, п_поле, за_джерелом = (collections.defaultdict(collections.Counter) for _ in range(3))
    рядки = []
    for р in json.loads((ТУТ / "речі.json").read_text(encoding="utf-8")):
        д = json.loads((ТУТ / "відповіді" / f'{р["id"]}.json').read_text(encoding="utf-8"))
        for поле, п in правда[р["id"]].items():
            чесні = "|".join(map(str, п["чесні"]))
            є, звідки = запис(р, д, поле)
            суди = {}
            for с, к in є.items():
                try:
                    суди[с] = вирок(поле, чесні, к)
                except ValueError:
                    суди[с] = "хибне"
                т[с][суди[с]] += 1
                п_поле[f"{поле}: {с}"][суди[с]] += 1
            за_джерелом[звідки][суди["разом"]] += 1
            рядки.append([р["id"], р["місце"], поле, чесні, звідки, {с: ["–".join(sorted(к)) or "?", суди[с]] for с, к in є.items()},
                          п.get("нотатка", "")])
    (ТУТ / "лічба.json").write_text(json.dumps({"разом": т, "поля": п_поле, "звідки": за_джерелом, "рядки": рядки},
                                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for н, х in (("СПОСОБИ", т), ("ЗВІДКИ", за_джерелом), ("ПОЛЯ", п_поле)):
        print(н)
        for к, в in х.items():
            print("  ", к, dict(в))
