"""Ошатність і тепло з фото (вибірка 60, `../опис-від-фото/вибірка-60/описи.json.gz`, розпаковано в /tmp/в60) проти
чинних у записі (15.12, з тексту). Той самий проміжок, перетин чи без перетину. З `джерела/`."""
import json, glob
from collections import Counter
from ядро import запис
from ядро.записи_речей import записи
з = записи(); оп = {}
for f in glob.glob('/tmp/в60/опис_*.json'):
    for r in json.load(open(f)): оп[r['id']] = r
def межі(шкала, в):
    if isinstance(в, dict) and {"from", "to"} <= set(в):
        в = в["from"] if в["from"] == в["to"] else f'{в["from"]}–{в["to"]}'
    try: return запис.межі_шкали(шкала, в)
    except (TypeError, ValueError, KeyError): return None
c = {"ошатність": Counter(), "тепло": Counter()}
for і, r in оп.items():
    for поле, шкала in (("dressiness", "ошатність"), ("warmth", "тепло")):
        a, b = межі(шкала, з[і]['код'].get(поле)), межі(шкала, r.get(поле))
        if a is None or b is None: c[шкала]['нема в одному'] += 1
        elif a == b: c[шкала]['той самий'] += 1
        elif max(a[0], b[0]) <= min(a[1], b[1]): c[шкала]['перетин'] += 1
        else: c[шкала]['без перетину'] += 1
print(c)
