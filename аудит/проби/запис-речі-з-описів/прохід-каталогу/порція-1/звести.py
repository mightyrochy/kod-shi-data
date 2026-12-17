"""Перша порція проходу каталогу методом від фото (#6058, рішення менеджера 7791788436): 100 речей, два окремі
читання. Поля, які читають правила, модель називає значенням із переліку поля (`переліки.json`), «між двома» сусідніми,
«не видно», «нема» чи своїм словом поза переліком. Скрипт моделі не кличе й показує, чи дає та сама річ той самий запис.

Нормалізація — лише форми: межа в дужках, яку модель переписала разом зі значенням, — не значення; «нема» і «none» —
одне; підполе принту чи деталей без відповіді при відсутньому принті — «нема».

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/прохід-каталогу/порція-1/звести.py
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parents[4] / "джерела"))
from ядро import відтінки  # noqa: E402

_ВІДПОВІДІ = ("value", "between", "not_visible", "absent", "other")


def _чисте(значення):
    return re.sub(r"\s*\(.*\)$", "", str(значення)).strip().lower()


def _плоско(поля):
    вихід = {}
    for поле, відповідь in (поля or {}).items():
        if isinstance(відповідь, dict) and not any(к in відповідь for к in _ВІДПОВІДІ):
            вихід.update({f"{поле}.{частина}": в for частина, в in відповідь.items()})
        else:
            вихід[поле] = відповідь
    return вихід


def _норм(відповідь, поле):
    if відповідь is None:
        return ("absent", ()) if поле.startswith(("print.", "details.")) else ("?", ())
    if not isinstance(відповідь, dict):
        return "?", (str(відповідь),)
    if "value" in відповідь:
        значення = відповідь["value"]
        значення = tuple(sorted(_чисте(з) for з in (значення if isinstance(значення, list) else [значення])))
        return ("absent", ()) if значення == ("none",) else ("value", значення)
    if "between" in відповідь:
        return "between", tuple(sorted(_чисте(з) for з in відповідь["between"]))
    if відповідь.get("not_visible"):
        return "not_visible", ()
    if відповідь.get("absent"):
        return "absent", ()
    if "other" in відповідь:
        return "other", (str(відповідь["other"]).lower(),)
    return "?", ()


def _порівняти(а, б):
    if а == б:
        return "той самий"
    if set(а[1]) & set(б[1]):
        return "сумісний (між двома / перетин)"
    if "other" in (а[0], б[0]):
        return "слово поза переліком"
    if "not_visible" in (а[0], б[0]):
        return "видно / не видно"
    return "різний"


def main():
    читання = json.loads((ТУТ / "читання.json").read_text(encoding="utf-8"))
    родина = {к: р for р, коди in відтінки.групи().items() for к in коди}
    разом, за_полем, колір = Counter(), defaultdict(Counter), Counter()
    for ід, а in читання["1"].items():
        б = читання["2"].get(ід)
        if not б:
            continue
        па, пб = _плоско(а.get("fields")), _плоско(б.get("fields"))
        for поле in set(па) | set(пб):
            вид = _порівняти(_норм(па.get(поле), поле), _норм(пб.get(поле), поле))
            разом[вид] += 1
            за_полем[поле.split(".")[0]][вид] += 1
        ка, кб = (а.get("colour") or {}).get("body"), (б.get("colour") or {}).get("body")
        if ка and кб:
            колір["в обох"] += 1
            колір["той самий відтінок"] += ка == кб
            колір["та сама родина"] += родина.get(ка) == родина.get(кб)
    print(json.dumps({"відповідей полів": sum(разом.values()), "разом": dict(разом), "колір тіла": dict(колір),
                      "за полем": {п: dict(в) for п, в in sorted(за_полем.items(), key=lambda x: -sum(x[1].values()))}},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
