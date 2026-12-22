"""Порівняння старого й нового запиту фактів за описом на тих самих 30 описах каталогу.

Кожну відповідь розбирає той самий `запис.з_опису`, яким іде продукт. Скрипт лічить поля зі значенням, «none» теж, і чи є
в записі візерунок, довжина, підбор і блиск там, де вони стосуються місця речі. Моделі не кличе.

З теки `джерела`: python3 ../аудит/проби/запис-речі-з-описів/запит-фактів/порівняти.py
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, ".")
from ядро import запис  # noqa: E402

ТУТ = Path(__file__).resolve().parent
НЕМА = (None, "невідомо", "unknown", "")

речі = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
ід = {x["ід"] for x in речі.values()}
описи = {}
with gzip.open("каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as ф:
    for рядок in ф:
        і, р = json.loads(рядок)
        if і in ід:
            описи[і] = р["опис"]
for назва in ("старі", "нові"):
    відповіді = json.loads((ТУТ / f"відповіді-{назва}.json").read_text(encoding="utf-8"))
    лік, полів = Counter(), 0
    for n, x in речі.items():
        код = (запис.з_опису(описи[x["ід"]], json.dumps(відповіді[n], ensure_ascii=False), x["місце"]) or {}).get("код", {})
        полів += sum(1 for v in код.values() if v not in НЕМА)
        for поле in ("print", "length", "heel_cm", "shine"):
            if запис.діє(поле, x["місце"]):
                лік[(поле, "є" if код.get(поле) not in НЕМА else "нема")] += 1
    print(назва, "полів зі значенням:", полів, dict(sorted(лік.items())))
