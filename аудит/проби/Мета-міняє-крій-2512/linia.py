import sys,re,glob,json,collections as C
sys.path[:0]=['/tmp/sp']
from zv8 import обмін
from meta_an import J,g
from meta_cmp import L
def кол(c):
    m=re.search(r'\bc base, main, ([^¦|]+)',c)
    if not m: return None
    ч=[x.strip() for x in m[1].split(':')[0].split(',')]
    н=ч[0].split(' / ')[0]; р=ч[1].split(' / ')[0] if len(ч)>1 else н; р=н if р=='=' else р
    return н,р,L.get(ч[2].split(' / ')[0]) if len(ч)>2 else None
НОГИ=('trousers','jeans')
def один(o,R,додатки,worn):
    r={}; м={R[i][2]:R[i][3] for i in o['items'] if i in R}
    сл=C.defaultdict(list)
    for i in o['items']:
        if i in R: сл[R[i][2]].append((i,R[i][3]))
    взу=сл['shoes'][0][1] if сл['shoes'] else None
    низ=(сл['bottom'] or сл['dress'] or сл['set'] or [(None,None)])[0][1]
    верх=(сл['top'] or [(None,None)])[0][1]
    if взу:
        r['гострий носок']=bool(re.search(r'toe shape pointed',взу)); r['гострий/мигдаль']=bool(re.search(r'toe shape (pointed|almond)',взу))
    if взу and низ:
        a,b=кол(взу),кол(низ); кол_=[x.get('must_match',{}).get('colour_family') for x in додатки if x.get('kind') in('tights','stockings')]
        штани=bool(re.search(r'\bkind [^|¦]*(trousers|jeans|joggers|leggings|suit|jumpsuit)',низ)) or bool(сл['set'])
        ціль=b if штани or not кол_ else None
        if a and (ціль or кол_):
            r['взуття в тон низу чи колготкам']= (a[1]==ціль[1] and abs((a[2] or 3)-(ціль[2] or 3))<=1) if ціль else (a[1] in кол_ or a[0] in кол_)
    if верх and сл['bottom']:
        a,b=кол(верх),кол(низ)
        if a and b: r['верх і низ одна родина']=a[1]==b[1]; r['верх і низ світлота ±1']=abs((a[2] or 3)-(b[2] or 3))<=1
    if сл['bottom']:
        h=g(низ,'hem') or ''
        if re.search(r'\bkind [^|¦]*(trousers|jeans)',низ): r['штани до стопи']=bool(re.search('foot|floor',h)); r['штани коротші щиколотки']=not re.search('ankle|foot|floor',h)
        r['спідниця']=bool(re.search(r'\bkind [^|¦]*skirt',низ))
    if сл['outerwear']: 
        h=g(сл['outerwear'][0][1],'hem') or ''; r['пальто до коліна й нижче']=bool(re.search('knee|calf|ankle|foot',h))
        w=[x for x in worn if x.get('item')==сл['outerwear'][0][0]]
    r['сукня чи костюм (одна барва)']=bool(сл['dress'] or сл['set'])
    return r
def тека(pat):
    A=C.defaultdict(list); W=C.Counter(); n=0
    for d in sorted(glob.glob(pat)):
        X=[(json.loads(t),a) for _,t,a in обмін(d) if t.startswith('{"version"')]
        S=[(j,J(a)) for j,a in X if 'verdict' not in j and 'pool' in j][-2:]
        for j,a in S:
            R={x[0]:x for x in j['pool']['rows']}
            for o in a['outfits']:
                n+=1
                for k,v in один(o,R,o.get('additions') or [],o.get('worn') or []).items(): A[k].append(v)
    return n,{k:(round(100*sum(v)/len(v)),len(v)) for k,v in A.items()}
if __name__=='__main__':
    for ж in sys.argv[1].split(','):
        T=sys.argv[2].split(','); X=[тека(f'/tmp/sim/{t}/{ж}__*__с*01') for t in T]
        print(ж,[x[0] for x in X])
        for k in X[0][1]: print(f'  {k:34}',*[x[1].get(k) for x in X])
