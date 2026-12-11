"""Словник на записаних таблицях без моделі: що стало б з кодом, якби знайдене словником (`знайти`) замінило значення
моделі так, як у записі (`ядро.запис._знайдене`, `_за_знайденим`). Запуск з кореня: python3 <цей файл> <журнал.jsonl>.
За кожним полем: той_самий — як у моделі; замінено — інше; модель_мовчала — у моделі «none» чи «невідомо»; «/вибір» —
словник знайшов кілька значень; «→не_певний» — вибір моделі поза ними."""
import collections
import copy
import json
import os
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ТУТ)
sys.path.insert(0, os.path.join(ТУТ, "..", "..", "..", "..", "..", "джерела"))
import знайти as Зн  # noqa: E402
from ядро import запис as З  # noqa: E402

лічба = collections.defaultdict(collections.Counter)
for р in map(json.loads, open(sys.argv[1], encoding="utf-8")):
    if р.get("статус") != "ok":
        continue
    з = copy.deepcopy(р["запис"])
    if not isinstance(з.get("місце"), str) or not isinstance(з.get("опис"), str):
        continue
    знайдене, _ = З._знайдене(Зн.знайти, з["опис"], з["місце"])
    було = copy.deepcopy(з["код"])
    з.setdefault("крамниця", [])
    З._за_знайденим(з, знайдене)
    for поле, к in знайдене.items():
        б, с = було.get(поле, "невідомо"), з["код"][поле]
        один = all(len(x) == 1 for x in (к.values() if isinstance(к, dict) else [к]))
        вид = "той_самий" if б == с else "модель_мовчала" if б in ("невідомо", "none") else "замінено"
        вид += "" if один else "/вибір"
        вид += "→не_певний" if isinstance(с, dict) and "не_певний" in с else ""
        лічба[поле][вид] += 1
for поле, л in лічба.items():
    print(поле, dict(л))
