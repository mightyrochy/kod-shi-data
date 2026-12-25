import sys,json,re,glob,collections as C
sys.path.insert(0,'/tmp/sp'); from zv8 import обмін
from zv9 import поле
Т=sys.argv[1:]; L={'very dark':1,'dark':2,'medium':3,'light':4,'very light':5}
def світ(r):
    m=re.search(r'c base, main, [^¦:]*?\b(very dark|very light|dark|medium|light)\b',re.sub(r'(light|dark) (blue|grey|green|brown|pink)','',r)); return L[m[1]] if m else None
A=C.defaultdict(list); Pr={}
for t in Т:
  for d in sorted(glob.glob(f'/tmp/sim/{t}/*__*__с*/результат.json')):
    d=d.rsplit('/',1)[0]; w,q,_=d.split('/')[-1].split('__')
    X=[(json.loads(x),a) for n,x,a in обмін(d) if x.startswith('{"version"')]; X=[(j,a) for j,a in X if 'verdict' not in j and 'pool' in j][-2:]
    for j,a in X:
        a=a if isinstance(a,dict) else json.loads(a[a.find('{'):a.rfind('}')+1]); R={r[0]:r for r in j['pool']['rows']}
        Pr[t,w]=(j['person']['colouring'].get('contrast'),[r['rule'] for r in j['style_rules'] if 'contrast' in r['rule'] or r['id'] in('K-CON-01','K-LEN-01','K-BOD-02')])
        for o in a.get('outfits',[]):
            its=[R[i] for i in o['items'] if i in R]; A[t,w].append((q,its))
print(*[f'{k}: {v}' for k,v in Pr.items()],sep='\n')
def ч(xs): return round(sum(xs)/max(1,len(xs)),2)
for k,V in A.items():
    o={'образів':len(V)}
    г=lambda i: i[2] in('dress','top','bottom','set','outerwear')
    м=[[світ(i[3]) for i in its if г(i)] for _,its in V]; м=[[x for x in y if x] for y in м]
    o['розмах світлоти']=ч([max(x)-min(x) for x in м if len(x)>1]); o['середня світлота']=ч([sum(x)/len(x) for x in м if x])
    o['сукня/спідниця']=ч([any(i[2]=='dress' or 'skirt' in (поле(i[3],'kind') or '') for i in its) for _,its in V])
    o['верх/сукня прилягає']=ч(['fitted' in (поле(i[3],'fit') or '') for _,its in V for i in its if i[2] in('dress','top','set')])
    o['вільне']=ч(['loose' in (поле(i[3],'fit') or '') or 'volum' in (поле(i[3],'fit') or '') for _,its in V for i in its if i[2] in('dress','top','set','bottom')])
    o['край вище коліна']=ч([any(w in (поле(i[3],'hem') or '') for w in('above knee','mid-thigh')) for _,its in V for i in its if i[2]=='dress' or 'skirt' in (поле(i[3],'kind') or '')])
    o['край нижче литки']=ч([any(w in (поле(i[3],'hem') or '') for w in('below calf','ankle','floor')) for _,its in V for i in its if i[2]=='dress' or 'skirt' in (поле(i[3],'kind') or '')])
    o['пальто довге']=ч([any(w in (поле(i[3],'hem') or '') for w in('calf','ankle','floor')) for _,its in V for i in its if i[2]=='outerwear'])
    o['талія видима']=ч([any('waist' in (поле(i[3],'waistline') or '') or i[2]=='belt' for i in its) for _,its in V])
    print(k,json.dumps(o,ensure_ascii=False))
print('--- великий розмах світлоти (3+ щаблі з 5) і край на ній')
for k,V in A.items():
    м=[[світ(i[3]) for i in its if i[2] in('dress','top','bottom','set','outerwear')] for _,its in V]; м=[[x for x in y if x] for y in м]; м=[x for x in м if len(x)>1]
    б=[[світ(i[3]) for i in its if i[2] in('dress','top','set','outerwear','scarf')] for _,its in V]; б=[[x for x in y if x] for y in б]; б=[x for x in б if len(x)>1]
    print(k,'усього',ч([max(x)-min(x)>=3 for x in м]),'біля обличчя',ч([max(x)-min(x)>=3 for x in б]),ч([max(x)-min(x) for x in б]))
