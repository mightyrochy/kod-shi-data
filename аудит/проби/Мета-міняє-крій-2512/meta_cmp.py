import sys,re,glob,json,collections as C
sys.path[:0]=['/tmp/sp']
from meta_an import сеанс,g
Q=('робота','день_народження','співбесіда')
def д(r,k):
    v=g(r[3],k); return v
def fit(r,k):
    m=re.search(r'\bfit ([^|¦]*)',r[3]); 
    if not m: return None
    m=re.search(r'\b'+k+r' ([^;|¦]+)',m[1]); return m[1].strip() if m else None
def риси(r):
    c=r[3]; м=r[2]; x={}
    if м in('top','dress','bottom','set','outerwear'):
        b=fit(r,'belly') or fit(r,'waist')
        if м!='outerwear' and b: x['живіт облягає']=b.startswith('fitted') and '/' not in b; x['живіт облягає хоч трохи']='fitted' in b
        if м!='outerwear' and b: x['живіт вільно']='loose' in b or 'voluminous' in b
    if м in('dress','set','top','outerwear'):
        w=д(r,'waistline')
        if w: x[м+' має лінію талії']=not w.startswith('none')
        f=fit(r,'waist')
        if f: x[м+' талія облягає']='fitted' in f
    if м=='bottom':
        ri=д(r,'rise')
        if ri: x['посадка висока/середня']=ri.startswith(('high','mid')); x['посадка висока']='high' in ri
    if м=='shoes':
        x['ремінець на щиколотці']='ankle strap' in c
    if м in('bottom','dress','set') :
        v=д(r,'vertical lines')
        if v: x['вертикалі']=not v.startswith('none')
    return x
def ч(рр):
    с=C.defaultdict(list)
    for r in рр:
        for k,v in риси(r).items(): с[k].append(v)
    return {k:(round(100*sum(v)/len(v)),len(v)) for k,v in с.items()}
L={'very light':5,'light':4,'medium':3,'dark':2,'very dark':1}
def світ(r):
    m=re.search(r'\bc base, main, ([^¦|]+)',r[3]); 
    if not m: return None
    ч_=[x.strip() for x in m[1].split(':')[0].split(',')]
    for x in ч_[2:3]: return L.get(x.split(' / ')[0])
if __name__=='__main__':
  for ж in('оксана','леся','ніна'):
    P={}; O={}; М={}
    for t in('мета0','мета1'):
        P[t]=[];O[t]=[];М[t]=C.Counter()
        for q in Q:
            ds=[d for d in glob.glob(f'/tmp/sim/{t}/{ж}__{q}__с*01')if glob.glob(d+'/результат.json')]
            if not ds: continue
            s,п,о=сеанс(ds[0]); P[t]+=п; O[t]+=о
            М[t]['зборів']+=1
        М[t]['образів']=len(O[t])
    print('\n===',ж,dict(М['мета0']),dict(М['мета1']))
    a,b,c,d_=ч(P['мета0']),ч(P['мета1']),ч([r for o in O['мета0'] for r in o]),ч([r for o in O['мета1'] for r in o])
    for k in sorted(set(a)|set(b)|set(c)|set(d_)): print(f'{k:32}| пул {a.get(k)} → {b.get(k)} | образи {c.get(k)} → {d_.get(k)}')
    for t in O:
        n=len(O[t]) or 1; м=[{r[2] for r in o} for o in O[t]]
        тон=[abs(світ(x)-світ(y)) for o in O[t] for x in o if x[2]=='top' for y in o if y[2]=='bottom' if світ(x) and світ(y)]
        вз=[abs(світ(x)-світ(y)) for o in O[t] for x in o if x[2]=='shoes' for y in o if y[2] in('bottom',) if світ(x) and світ(y)]
        print(t,{k:round(100*sum(k in x for x in м)/n) for k in('belt','dress','set','bottom')},'верх-низ та сама світлота',round(100*sum(x==0 for x in тон)/max(1,len(тон))),len(тон),'взуття-низ',round(100*sum(x<=1 for x in вз)/max(1,len(вз))),len(вз))
