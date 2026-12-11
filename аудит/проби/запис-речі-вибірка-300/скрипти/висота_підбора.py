#!/usr/bin/env python3
"""Переносить висоту підбора зі слів кроку 6 у чинний файл записів."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "джерела"))
from ядро.запис import поле_запису  # noqa: E402
from ядро.поняття import НЕВІДОМО  # noqa: E402


def перенести(каталог, частини):
    """Змінює лише невідому висоту, якщо читач прийняв слово цієї речі."""
    лічба = Counter(числа=0, межі=0, взуття=0)
    знайдені = set()
    for частина in sorted(частини.glob("*.jsonl.gz")):
        with gzip.open(частина, "rt", encoding="utf-8") as вхід:
            for рядок in вхід:
                стан = json.loads(рядок)
                ід = стан["ід"]
                if стан["статус"] != "ok" or ід not in каталог:
                    continue
                if ід in знайдені:
                    raise ValueError(f"Другий запис кроку 6 для {ід}")
                знайдені.add(ід)
                запис = каталог[ід]
                код = запис["код"]
                слово = стан["запис"].get("слова", {}).get("code", {}).get("heel_cm")
                if код.get("heel_cm") != НЕВІДОМО or слово is None:
                    continue
                висота, збій = поле_запису("heel_cm", слово, запис["місце"], повний=True)
                if збій or not isinstance(висота, (int, float, dict)):
                    continue
                код["heel_cm"] = висота
                лічба["межі" if isinstance(висота, dict) else "числа"] += 1
                лічба["взуття"] += запис["місце"] == "взуття"
    if відсутні := каталог.keys() - знайдені:
        raise ValueError(f"У кроці 6 бракує {len(відсутні)} записів, зокрема {min(відсутні)}")
    return {"записів": len(каталог), "переносів": лічба["числа"] + лічба["межі"], **лічба}


def зберегти(каталог, шлях):
    """Пише відтворюваний gzip і замінює вихід після повного запису."""
    with NamedTemporaryFile(dir=шлях.parent, delete=False) as файл:
        тимчасовий = Path(файл.name)
        try:
            with gzip.GzipFile(filename="", fileobj=файл, mode="wb", mtime=0) as архів:
                дані = json.dumps(каталог, ensure_ascii=False, separators=(",", ":"))
                архів.write(дані.encode("utf-8"))
            файл.close()
            тимчасовий.replace(шлях)
        finally:
            тимчасовий.unlink(missing_ok=True)


def головна():
    """Читає каталог і частини стану, за наявності шляху пише архів."""
    розбір = argparse.ArgumentParser(description=__doc__)
    розбір.add_argument("каталог", type=Path)
    розбір.add_argument("частини", type=Path)
    розбір.add_argument("вихід", type=Path, nargs="?", help="без шляху лише рахує можливі переноси")
    арг = розбір.parse_args()
    with gzip.open(арг.каталог, "rt", encoding="utf-8") as вхід:
        каталог = json.load(вхід)
    мірило = перенести(каталог, арг.частини)
    if арг.вихід is not None:
        зберегти(каталог, арг.вихід)
    print(json.dumps(мірило, ensure_ascii=False))


if __name__ == "__main__":
    головна()
