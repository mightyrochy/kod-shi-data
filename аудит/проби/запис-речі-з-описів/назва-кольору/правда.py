"""Свотчі власника (97 на 80 речах) + опис і код архіву."""
import sys,gzip,json,importlib.util
from collections import defaultdict
from pathlib import Path
К=Path('/tmp/w/головна'); sys.path[:0]=[str(К/'джерела'),'/tmp/w/колір']
import звірити_ as зв
в=зв.зразки(); арх={}
for l in gzip.open(К/'джерела/каталог_записи_речей_v2.jsonl.gz','rt'):
    i,z=json.loads(l)
    if i in в: арх[i]=z
out=[]
for i,зр in в.items():
    z=арх[i]; out.append(dict(ід=i,зразки=зр,опис=z.get('опис'),код=z['код'].get('colour'),місця=z['код'].get('colour_regions'),місце=str(z.get('місце')),назв=z.get('названі_кольори')))
json.dump(out,open('/tmp/w/колір/правда.json','w'),ensure_ascii=False,indent=1); print(len(out))
for o in out[:80]: print(o['ід'],o['місце'],[(a,b[:9],c) for a,b,c in o['зразки']],'|',[ (c.get('shade'),c.get('share')) for c in o['код']][:3] if isinstance(o['код'],list) else o['код'],'|',str(o['місця'])[:110])
