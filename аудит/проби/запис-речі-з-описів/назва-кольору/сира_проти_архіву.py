import gzip,glob,json,sys
from collections import Counter,defaultdict
sys.path[:0]=['/tmp/w/головна/джерела']
from ядро.відтінки import ВІДТІНКИ,СИНОНІМИ
from ядро import запис as З, читач
from ядро.вимір_кольору import de00
А=dict(map(json.loads,gzip.open('/tmp/w/головна/джерела/каталог_записи_речей_v2.jsonl.gz','rt')))
сир={}; к=Counter()
for x in sorted(glob.glob('/tmp/w/стан/вид/частини/*.gz')):
    for l in gzip.open(x,'rt'):
        d=json.loads(l)
        if d.get('статус')!='ok' or not d.get('сирі_відповіді'): к['без відповіді']+=1; continue
        о,_,_п=читач.перший_обʼєкт(d['сирі_відповіді'][-1])
        c=(о or {}).get('code')
        if isinstance(c,dict): сир[d['ід']]=(c,d['запис']['код'],d['запис'].get('опис'))
        else: к['не читається']+=1
print('сирих',len(сир),'архів',len(А),'спільних',len(set(сир)&set(А)),к)
print('опис той самий',sum(А[i].get('опис')==сир[i][2] for i in сир if i in А))
def н(v):
    if v in('unknown',): return 'невідомо'
    if isinstance(v,dict): return {('не_певний' if k=='uncertain' else k):н(x) for k,x in v.items()}
    if isinstance(v,list): return [н(x) for x in v]
    return v
кл=Counter(); п=defaultdict(Counter); кол=Counter(); dE=[]
for i in set(сир)&set(А):
    c=сир[i][0]; a=А[i]['код']
    for f in З.ПОЛЯ:
        if f in c:
            s=н(c[f]); t=a.get(f)
            v='те саме' if s==t else 'зникло' if t is None else 'значення→невідомо' if t=='невідомо' else 'невідомо→значення' if s in('невідомо','none') else 'інше'
        elif f in a: v='додано'
        else: continue
        кл[v]+=1; п[f][v]+=1
    s=c.get('colour'); 
    if isinstance(s,list) and s:
        g=s[0].get('shade') if isinstance(s[0],dict) else s[0]; кол['голов']+=1
        if not isinstance(g,str): кол['не рядок']+=1; continue
        if g in ВІДТІНКИ: кол['у переліку']+=1
        elif g in СИНОНІМИ: кол['синонім']+=1; dE.append(1)
        else: кол['поза всім']+=1
        q=a.get('colour'); q=q[0].get('shade') if isinstance(q,list) and q and isinstance(q[0],dict) else q
        кол['архів=сирий' if q==СИНОНІМИ.get(g,g) and g not in СИНОНІМИ else 'архів=синонім' if q==СИНОНІМИ.get(g) else 'архів невідомо' if q in(None,'невідомо') else 'архів інший']+=1
print(кл); print(кол)
for f,v in sorted(п.items(),key=lambda x:-sum(m for k,m in x[1].items() if k!='те саме'))[:45]: print(f,dict(v))
