"""Той самий опис, прочитаний двічі: чи дістає правило ту саму відповідь -> сталість.json. Лише код над відповідями."""
import json
from collections import Counter
from pathlib import Path

import облік as О
from лічба import відповідь, код_обліку, лист
from мовчить import питає

ТУТ = Path(__file__).resolve().parent
ПУСТО = {"невідомо", "unknown", "hidden"}


def коди(в):
    return {ч for x in лист(в) for ч in x.split("–")} - ПУСТО if в is not None else set()


def лічба():
    сума = {р: Counter() for р in ("чинна", "облік")}
    приклади = []
    for р in json.loads((ТУТ / "вибірка.json").read_text(encoding="utf-8"))[::2]:
        for рука in сума:
            пара = [відповідь(рука + т, р["id"]) for т in ("", "-2")]
            пара = [код_обліку(в) if рука == "облік" else в["код"] for в in пара]
            for п in питає(р["місце"]):
                а, б = (коди(к.get(п)) for к in пара)
                як = ("обидва мовчать" if not а and not б else "одне мовчить" if not а or not б else
                      "ті самі коди" if а == б else "спільний код" if а & б else "різне")
                сума[рука][як] += 1
                if як in ("різне", "одне мовчить"):
                    приклади.append([р["id"], рука, п, sorted(а), sorted(б)])
    return {"речей": 24, **{р: dict(с) for р, с in сума.items()}, "приклади": приклади}


if __name__ == "__main__":
    в = лічба()
    (ТУТ / "сталість.json").write_text(json.dumps(в, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print({к: з for к, з in в.items() if к != "приклади"})
    print(Counter((р, п) for _, р, п, *_ in в["приклади"]).most_common(30))
    for п in [п for п in в["приклади"] if п[1] == "облік"][:45]:
        print(п)
