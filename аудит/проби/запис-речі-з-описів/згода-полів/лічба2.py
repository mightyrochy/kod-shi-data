"""Згода після зведення самих лише форм: тиша всіма словами, список із одного, а–а. Складені поля — за частинами. Причина розбіжності окремо."""
import sys
sys.argv=['x']
exec(open('/tmp/w/поля/лічба.py').read().split("р={}\nfor f")[0])
from itertools import zip_longest
ТИХІ={'unknown':'?','невідомо':'?','n/a':'-','none':'0','':'?','not said':'?','hidden':'?'}
def ф(v):
    if v is None: return frozenset('?')
    if isinstance(v,dict) and 'uncertain' in v: 
        q=v['uncertain']; return frozenset().union(*[ф(x) for x in (q if isinstance(q,list) else [q])])
    if isinstance(v,dict) and 'unknown' in v: return frozenset('?')
    if isinstance(v,list): return frozenset().union(*[ф(x) for x in v]) if v else frozenset('0')
    if isinstance(v,dict): return frozenset([json.dumps(v,sort_keys=True,ensure_ascii=False)])
    s=str(v).strip().lower(); s=ТИХІ.get(s,s)
    if '–' in s:
        a,b=s.split('–',1)
        if a==b: s=a
    return frozenset([s])
def тиша(x): return x<= {'?','-','0'}
def рядок(f,пари,дозв=None):
    r=Counter(); ex=Counter()
    for u,v in пари:
        a,b=ф(u),ф(v)
        if тиша(a) and тиша(b): 
            r['тиша різна' if a!=b else 'тиша']+=1; continue
        k='те саме' if a==b else 'одне мовчить' if тиша(a) or тиша(b) else 'перетин' if a&b else 'різне'
        r[k]+=1
        if k!='те саме': ex[f"{'|'.join(sorted(a))[:45]} ≠ {'|'.join(sorted(b))[:45]}"]+=1
    n=sum(r[k] for k in('те саме','одне мовчить','перетин','різне'))
    return n,r,ex
вихід=[]
for f in З.ПОЛЯ:
    сп=З.ПОЛЯ[f]['значення']
    x3=[(x['d11'][0].get(f),x['d12'][0].get(f),x['d21'][0].get(f)) for x in T.values() if len(x)==3]
    if 'текст' in сп: continue
    if 'частини' in сп and 'реєстр' not in сп:
        for ч in сп['частини']:
            q=[];q2=[]
            for u,v,w in x3:
                г=lambda y:[z.get(ч) for z in y if isinstance(z,dict)] if isinstance(y,list) else y.get(ч) if isinstance(y,dict) else y
                q.append((г(u),г(v)));q2.append((г(u),г(w)))
            вихід.append((f+'.'+ч,*рядок(f,q),рядок(f,q2),'текст' in сп['частини'][ч]))
    else: вихід.append((f,*рядок(f,[(u,v) for u,v,_ in x3]),рядок(f,[(u,w) for u,_,w in x3]),False))
print('поле n | той самий опис: те саме / одне мовчить / перетин / різне | два описи: те саме')
for f,n,r,ex,(n2,r2,_),txt in sorted(вихід,key=lambda q:q[2]['те саме']/max(q[1],1)):
    if n<8: continue
    print(f"{f:28}{'(вільні слова)' if txt else ''} {n:3} | {r['те саме']/n:.0%} / {r['одне мовчить']/n:.0%} / {r['перетин']/n:.0%} / {r['різне']/n:.0%} | {r2['те саме']/max(n2,1):.0%} | тиша різним словом {r['тиша різна']}")
    if r['те саме']/n<.8 and not txt: print('       ',' ;; '.join(k for k,_ in ex.most_common(3)))
