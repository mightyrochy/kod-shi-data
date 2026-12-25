import sys,json,re,glob,collections as C,statistics as st
sys.path[:0]=['/tmp/sp','/tmp/дерево-сім/джерела']; from zv8 import обмін; from zv9 import поле
from ядро.мірка_подолу import _ЧАСТКИ
H={'леся':154,'ніна':160,'оксана':165,'marta':168}
def на_ній(r,h):
    w=[x.strip() for x in (поле(r[3],'hem') or '').split('/')]; w=[_ЧАСТКИ[x] for x in w if x in _ЧАСТКИ]
    if not w: return None
    в=.6483 if r[2]=='bottom' else .8198
    return в-(в-sum(w)/len(w))*172.5/h
def смуга(f): return 'вище коліна' if f>.315 else 'коліно' if f>.215 else 'литка' if f>.155 else 'нижче литки' if f>.05 else 'щиколотка й нижче'
def є(r): return r[2]=='dress' or r[2]=='bottom' and 'skirt' in (поле(r[3],'kind') or '')
for t in sys.argv[1:]:
    П,О,Пл,пар=C.defaultdict(C.Counter),C.defaultdict(C.Counter),C.defaultdict(C.Counter),C.defaultdict(C.Counter)
    for d in sorted(glob.glob(f'/tmp/sim/{t}/*__*__с*/результат.json')):
        d=d.rsplit('/',1)[0]; w,q,_=d.split('/')[-1].split('__')
        X=[(json.loads(x),a) for n,x,a in обмін(d) if x.startswith('{"version"')]; X=[(j,a) for j,a in X if 'verdict' not in j and 'pool' in j][-2:]
        for j,a in X:
            a=a if isinstance(a,dict) else json.loads(a[a.find('{'):a.rfind('}')+1]); R={r[0]:r for r in j['pool']['rows']}
            for r in R.values():
                if є(r) and (f:=на_ній(r,H[w])) is not None: П[w][смуга(f)]+=1; пар[w]['позначка' if any('hem' in n and 'step' not in n and 'stairs' not in n for n in (r[7] if len(r)>7 else [])) else 'без']+=1
                if r[2]=='outerwear' and (f:=на_ній(r,H[w])) is not None: Пл[w,'пул'][смуга(f)]+=1
            for o in a['outfits']:
                for i in o['items']:
                    r=R.get(i)
                    if not r: continue
                    f=на_ній(r,H[w])
                    if f is None: continue
                    if є(r): О[w][смуга(f)]+=1
                    if r[2]=='outerwear': Пл[w,'образи'][смуга(f)]+=1
    def п(c): s=sum(c.values()); return s,{k:round(100*c[k]/s) for k in ('вище коліна','коліно','литка','нижче литки','щиколотка й нижче')}
    for w in О: print(t,w,'\n   сукні й спідниці: пул',п(П[w]),'\n                 обрано',п(О[w]),dict(пар[w]),'\n   верхнє: пул',п(Пл[w,'пул']),'обрано',п(Пл[w,'образи']))
