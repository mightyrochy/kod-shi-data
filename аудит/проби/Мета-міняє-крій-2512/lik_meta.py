import sys,glob,json,re,collections as C
sys.path[:0]=['/tmp/sp']
from meta_an import J,g
from linia import один
import linia
def ознаки(o,R):
    r=один(o,R,[x for x in o.get('additions') or [] if x.get('must_match')],o.get('worn') or [])
    S=C.defaultdict(list)
    for i in o['items']:
        if i in R: S[R[i][2]].append(R[i][3])
    з={}
    sh=(S['shoes'] or [''])[0]; m=re.search(r'toe shape ([^;|¦\n]+)',sh)
    з['носок гострий/мигдаль']=bool(m and re.search('pointed|almond',m[1]))
    з['взуття в тон']=r.get('взуття в тон низу чи колготкам')
    if S['bottom']: з['пояс висок./серед.']=bool(re.search('high|mid',g(S['bottom'][0],'rise') or ''))
    if 'штани до стопи' in r: з['штани до стопи']=r['штани до стопи']
    з['колона: одна барва згори вниз']=bool(r.get('верх і низ одна родина') and r.get('верх і низ світлота ±1')) or bool(S['dress'] or S['set'])
    if S['top'] and S['bottom']: з['верх і низ одна барва']=bool(r.get('верх і низ одна родина') and r.get('верх і низ світлота ±1'))
    if S['outerwear']:
        h=[g(x,'hem') or '' for x in S['outerwear']]; з['довгий верхній шар']=any(re.search('knee|calf|ankle',x) for x in h)
    з['вертикаль у речі']=any(re.search(r'crease|placket|vertical|open front',x) for k in('top','bottom','dress','set','outerwear') for x in S[k])
    з['ремінець']=bool(re.search(r'straps around ankle',sh))
    з['низький виріз взуття']=bool(re.search(r'instep open',sh))
    return з
def рахунок(файли):
    A=C.defaultdict(list); n=0; B=[]
    for f in файли:
        d=json.load(open(f)); R={x[0]:x for x in d['q']['pool']['rows']}
        for o in J(d['r']['text'])['outfits']:
            n+=1; з=ознаки(o,R)
            for k,v in з.items():
                if v is not None: A[k].append(bool(v))
            B.append(sum(bool(з.get(k)) for k in('носок гострий/мигдаль','взуття в тон','колона: одна барва згори вниз','довгий верхній шар','вертикаль у речі')))
    return n,A,B
if __name__=='__main__':
    ж=sys.argv[1]; вар=sys.argv[2].split(','); X=[рахунок(sorted(glob.glob(f'/tmp/sp/povt_meta/{ж}-*__{в}.json'))) for в in вар]
    print(ж,вар,[x[0] for x in X])
    for k in X[0][1]: print(f'  {k:32}',*[f"{round(100*sum(x[1][k])/max(1,len(x[1][k]))):4}%({len(x[1][k])})" for x in X])
    print('  важелів на образ                ',*[f"{sum(x[2])/len(x[2]):.2f}" for x in X],' ≥3:',*[f"{100*sum(b>=3 for b in x[2])/len(x[2]):.0f}%" for x in X])
