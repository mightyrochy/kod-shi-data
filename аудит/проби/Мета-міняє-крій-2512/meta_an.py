import sys,json,glob,os,re,collections as C
sys.path[:0]=['/tmp/sp']
from zv8 import обмін
def J(a): return a if isinstance(a,dict) else json.loads(a[a.find('{'):a.rfind('}')+1])
def g(r,k):
    m=re.search(r'(?:^|[|¦\n])\s*'+re.escape(k)+r' ([^|¦\n]+)',r); return m[1].strip() if m else None
def сеанс(d):
    X=[(json.loads(t),a) for n,t,a in обмін(d) if t.startswith('{"version"')]
    S=[(j,J(a)) for j,a in X if 'verdict' not in j and 'pool' in j][-2:]
    сит=S[-1][0]; s=json.dumps(сит,ensure_ascii=False)
    пул={}; обр=[]
    for j,a in S:
        R={r[0]:r for r in j['pool']['rows']}; пул.update({r[2]+r[3]:r for r in j['pool']['rows']})
        обр+=[[R[i] for i in o['items'] if i in R] for o in a['outfits']]
    return s,list(пул.values()),обр
if __name__=='__main__':
    d=glob.glob(sys.argv[1])[0]; s,п,о=сеанс(d)
    print(len(п),len(о)); print(C.Counter(r[2] for r in п)); 
    for r in п[:3]+[x for x in п if x[2] in('dress','bottom')][:4]: print(r)
