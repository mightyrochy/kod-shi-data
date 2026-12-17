"""Повнота записів вибірки проти чинного архіву: відомі поля (без «невідомо», «none» і порожніх об'єктів) і довжина опису.
З `джерела/`: PYTHONPATH=. python3 ../аудит/проби/запис-речі-з-описів/опис-від-фото/вибірка-60/повнота.py <записи.jsonl.gz>"""
import json,gzip,statistics,sys
from collections import Counter
from ядро.записи_речей import записи
from ядро.поняття import НЕВІДОМО
ПОРОЖНЄ=(None,НЕВІДОМО,"unknown","none","",)
def відоме(в):
    if isinstance(в,dict):
        if "не_певний" in в: return True
        return any(відоме(x) for x in в.values())
    if isinstance(в,list): return any(відоме(x) for x in в)
    return в not in ПОРОЖНЄ
з=записи(); а=[];б=[];ла=[];лб=[]
for l in gzip.open(sys.argv[1],'rt'):
    і,н=json.loads(l)
    а.append(sum(відоме(в) for в in з[і]['код'].values())); б.append(sum(відоме(в) for в in н['код'].values()))
    ла.append(len(з[і].get('опис') or '')); лб.append(len(н.get('опис') or ''))
print(len(а),'відомих полів: чинні',statistics.median(а),'нові',statistics.median(б),'менше в',sum(y<x for x,y in zip(а,б)),'більше в',sum(y>x for x,y in zip(а,б)))
print('опис: чинний',statistics.median(ла),'новий',statistics.median(лб))
