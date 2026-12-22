"""Показує, що змінюється від добору до картки для плаща без утеплення."""
from argparse import ArgumentParser
from pathlib import Path
import runpy
import sys


def головна():
    """Проганяє ту саму сцену на поточних джерелах або зрізі до виправлення."""
    джерела = Path(__file__).resolve().parents[3] / "джерела"
    парсер = ArgumentParser(description=__doc__)
    парсер.add_argument("--до", type=Path, metavar="ДЖЕРЕЛА", help="шлях до джерел попереднього зрізу")
    аргументи = парсер.parse_args()
    sys.path.insert(0, str(аргументи.до.resolve() if аргументи.до else джерела))
    шлях = runpy.run_path(str(джерела / "ядро" / "тести" / "тест_смуги_виду.py"))["шлях_плаща"]
    очікуване = {
        "грудень надворі": (bool(аргументи.до), not аргументи.до, True, not аргументи.до, True),
        "явний мороз": (False, True, True, True, True),
        "лише зал": (True, False, False, False, True),
    }
    є_розбіжність = False
    print("ДО" if аргументи.до else "ПІСЛЯ")
    print("Сцена | Плащ закриває вид | Потреба в запиті | Зауваження суду | Брак тепла на картці | Плащ на картці")
    for назва, поля in (("грудень надворі", {}), ("явний мороз", {"смуга": "frost"}),
                        ("лише зал", {"надворі": False})):
        добір, запит, вирок, картка = шлях(**поля)
        факт = (
            "плащ" in добір.допустимі,
            any(п["kind"] == "outerwear" for п in запит.get("needed", ())),
            any(з.правило == "K-OUT-20" for з in вирок.заяви),
            {"код": "day_kind_unavailable", "вид": "outerwear", "поле": "тепло"} in картка.невідоме,
            any(р["ід"] == "плащ" for р in картка.речі),
        )
        print(назва, *("так" if є else "ні" for є in факт), sep=" | ")
        if факт != очікуване[назва]:
            print(f"Очікувалося {очікуване[назва]}")
            є_розбіжність = True
    return int(є_розбіжність)


if __name__ == "__main__":
    raise SystemExit(головна())
