"""Значення моделі поза кодом словника → `{"value": код, "exact": слово}` у записах каталогу — після того, як словник
дістав коди для слів, що повторюються в записах (мірки, деталі, силует).

Пари «поле, слово» зібрав `зібрати.py`: слово моделі в полі чи частині з кодами словника, яке не є кодом (колір —
окремий реєстр, сюди не входить). Кожну пару без фото й опису прочитали двічі, двома окремими викликами малої моделі
за підпискою (Haiku): `відповіді/` і `відповіді-перевірка/`, запит — `запит.txt`. Код береться лише там, де обидва
читання назвали той самий код поля. Слово лишається в записі ключем `exact`. Скрипт моделі не кличе.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/словник-з-записів/доповнити.py джерела/каталог_записи_речей_v2.jsonl.gz
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
НЕ_ПЕВНИЙ = "не_певний"


def коди():
    пари = json.loads((ТУТ / "пари.json").read_text(encoding="utf-8"))
    а, б = {}, {}
    for тека, куди in (("відповіді", а), ("відповіді-перевірка", б)):
        for файл in sorted((ТУТ / тека).glob("*.json")):
            куди.update(json.loads(файл.read_text(encoding="utf-8")))
    відкинуто = {(ш, с) for ш, с, _ in json.loads((ТУТ / "відкинуто.json").read_text(encoding="utf-8"))}
    return {(ш, с): а[str(і)] for і, (ш, с, _) in enumerate(пари)
            if а.get(str(і)) == б.get(str(і)) and а.get(str(і)) not in (None, "none") and (ш, с) not in відкинуто}


def замінити(в, шлях, за_парою, лік):
    if isinstance(в, list):
        return [замінити(x, шлях, за_парою, лік) for x in в]
    if isinstance(в, dict):
        if set(в) == {"value", "exact"}:
            return в
        if НЕ_ПЕВНИЙ in в:
            return {**в, НЕ_ПЕВНИЙ: замінити(в[НЕ_ПЕВНИЙ], шлях, за_парою, лік)}
        return {к: замінити(x, f"{шлях}.{к}", за_парою, лік) for к, x in в.items()}
    if isinstance(в, str) and (шлях, в) in за_парою:
        лік[шлях.split(".")[0]] += 1
        return {"value": за_парою[(шлях, в)], "exact": в}
    return в


def main(архів):
    за_парою = коди()
    рядки, лік, записів = [], Counter(), 0
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, запис = json.loads(рядок)
            код = запис.get("код")
            if isinstance(код, dict):
                до = sum(лік.values())
                запис["код"] = {поле: в if поле in ("colour", "parts") else замінити(в, поле, за_парою, лік)
                                for поле, в in код.items()}
                записів += sum(лік.values()) > до
            рядки.append(json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps({"пар_з_кодом": len(за_парою), "значень": sum(лік.values()), "записів": записів,
                      "за_полем": dict(лік.most_common())}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
