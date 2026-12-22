import gzip,json,hashlib,sys
from collections import defaultdict
import проба
зб=json.load(gzip.open('/tmp/w/головна/джерела/каталог_збагачення.json.gz'))
г=defaultdict(list)
for l in gzip.open('/tmp/w/головна/джерела/каталог_записи_речей_v2.jsonl.gz','rt'):
    i,z=json.loads(l); e=зб.get(i) or {}; h=e.get('колір_основний') or {}
    if not(h.get('hex') and (h.get('частка') or 0)>=.7 and (e.get('впевненість') or 0)>=.7 and z.get('опис')): continue
    c=z['код'].get('colour'); c=c[0].get('shade') if isinstance(c,list) and c and isinstance(c[0],dict) else None
    if c: г[c].append((hashlib.md5(i.encode()).hexdigest(),i,z['опис'],h['hex'],c))
в=[x for v in г.values() for x in sorted(v)[:35]]
json.dump({x[1]:[x[3],x[4]] for x in в},open('велика.json','w')); print(sum(map(len,г.values())),len(г),len(в))
if len(sys.argv)>1:
    for а in sys.argv[1]: проба.прогін(а,'вел',1,{x[1]:x[2] for x in в})
