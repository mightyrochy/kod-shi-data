import sys,json,collections
import pathlib;Т=pathlib.Path(__file__).parent;sys.path.insert(0,str(Т))
from рахунок import П,О,Д,S,знач,ядро
Щ=['домашнє','буденне','охайне','ошатне','строге','вечірнє','урочисте'];Н={k:i for i,k in enumerate(Щ)}
СМ={d:(1,2) for d in Д};СМ.update({'офіс':(2,2),'театр':(2,3),'побачення':(2,3),'весілля':(3,3),'зала/йога':(0,0)})
л=lambda v:v if isinstance(v,list) else [v]
def части(o): return [o]+[x for x in (o.get('речі') or []) if isinstance(x,dict)]
def межі(a):
    lo=min(Н[x] for x in л(a['від']));hi=max(Н[x] for x in л(a['до']));return lo,hi
def офіс(o):
    r=2
    for x in части(o):
        if 'бретелі' in str(x.get('рукав')) and isinstance(x.get('рукав'),str): r=min(r,0)
        elif 'бретелі' in str(x.get('рукав')): r=min(r,1)
        v=x.get('виріз') or {}
        for y in л(v):
            if isinstance(y,dict) and 'глибоко між грудьми' in л(y.get('низ')): r=min(r,0 if y.get('низ')=='глибоко між грудьми' else 1)
        if 'відкрита' in str(x.get('спина')): r=min(r,0 if isinstance(x['спина'],str) else 1)
        if x.get('просвічує')=='прозоре': r=0
        if 'живіт' in str(x.get('ще видно тіло')): r=0
        if 'картинка чи напис' in str(x.get('рисунок')) or x.get('знак бренду')=='великий': r=0
        if 'пів стегна' in str(x.get('край')): r=min(r,1)
    return r
def білий(o):
    if not S(o['місце'])&{'сукня','комплект'}: return False
    for x in части(o):
        for k in л(x.get('кольори') or []):
            if isinstance(k,dict) and k.get('де')=='основа' and k.get('скільки')=='основний' and k.get('родина')=='білий': return True
    return False
def вирок(L,n,д):
    o=О[n];a=L[n];lo,hi=межі(a['ошатність']);от,до=СМ[д]
    в=max(0,lo-до,от-hi);v=[2 if в==0 else 1 if в==1 else 0]
    пр=S(a['призначення'])
    if д=='зала/йога':
        v=[2 if 'тренування' in пр else 0]
    elif 'звичайне' not in пр: v.append(0)
    if д=='офіс': v.append(офіс(o))
    if д=='весілля' and білий(o): v.append(0)
    н,п,дощ=Д[д]
    if п:
        b=знач(o,'погода',п)
        if b is not None: v.append(b)
    if дощ and o.get('дощ і сніг') is not None:
        x=S(o['дощ і сніг'])
        if x=={'зіпсується'}: v.append(0)
        elif 'зіпсується' in x: v.append(1)
    return min(v)
if __name__=='__main__':
    N={x['n']:x for x in []}
    LL=[json.load(open(Т/f'драбина_{i}.json')) for i in (1,2)]
    for i,L in enumerate(LL,1):
        c=collections.Counter();bad=[];дн=collections.Counter()
        for n in П:
            for д in Д:
                t=П[n][д]
                if t=='межа': continue
                f=вирок(L,n,д);k='вірно' if (t=='так')==(f==2) and f!=1 else 'межа' if f==1 else 'хибне '+('ні' if t=='так' else 'так')
                c[k]+=1
                if 'хибне' in k: bad.append((n,д,k,L[n]))
        print('ПРОГІН',i,dict(c))
        for b in bad: print('  ',*b)
    з=collections.Counter();
    for n in LL[0]:
        a,b=межі(LL[0][n]['ошатність']),межі(LL[1][n]['ошатність']);з[(abs(a[0]-b[0]),abs(a[1]-b[1]))]+=1
    print('різниця меж (від,до)',з); print('призначення однакове',sum(S(LL[0][n]['призначення'])==S(LL[1][n]['призначення']) for n in LL[0]))
