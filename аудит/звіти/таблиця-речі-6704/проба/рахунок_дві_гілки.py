import sys,json,collections,io,contextlib
import pathlib;Т=pathlib.Path(__file__).parent;sys.path.insert(0,str(Т))
with contextlib.redirect_stdout(io.StringIO()):
    from рахунок import П,О,Д,S,знач,ядро
    from рахунок_драбини import Щ,Н,межі,білий
Д=dict(Д);Д['строгий офіс']=('строгий офіс','прохолодно',0)
СМ={'театр':('т',2,3),'побачення':('т',2,3),'весілля':('т',3,3),'офіс':('р',2,2),'строгий офіс':('р',4,4)}
p1,p2=[json.load(open(Т/f'правда_строгий_офіс_{i}.json')) for i in(1,2)]
сл={'т':'так','н':'ні','м':'межа'}
ВСЯ={n:dict(П[n]) for n in П}
for n in П: ВСЯ[n]['строгий офіс']=сл[p1[n]['вирок']] if p1[n]['вирок']==p2[n]['вирок'] else 'межа'
def сеп(lo,hi,a,b):
    x=max(0,lo-b,a-hi);return 2 if x==0 else 1 if x==1 else 0
def вирок(L,n,д,гілки=True):
    o=О[n];a=L[n];пр=S(a['призначення']);v=[]
    if д=='зала/йога': return 2 if 'тренування' in пр else 0
    г,x,y=СМ.get(д,('т',1,2))
    q=a['ошатність']
    if гілки: q=q['у товаристві' if г=='т' else 'на роботі']
    if q=='ні' or q==['ні']: v.append(0)
    else: v.append(сеп(*межі(q),x,y))
    if 'звичайне' not in пр: v.append(0)
    if д=='весілля' and білий(o): v.append(0)
    н,п,дощ=Д[д]
    b=знач(o,'погода',п)
    if b is not None: v.append(b)
    if дощ and o.get('дощ і сніг') is not None:
        s=S(o['дощ і сніг'])
        if s=={'зіпсується'}: v.append(0)
        elif 'зіпсується' in s: v.append(1)
    return min(v)
def список(n,д):
    н,п,дощ=Д[д];v=[z for z in(знач(О[n],'куди',н),знач(О[n],'погода',п) if п else None) if z is not None]
    if дощ and О[n].get('дощ і сніг') is not None:
        s=S(О[n]['дощ і сніг'])
        if s=={'зіпсується'}: v.append(0)
        elif 'зіпсується' in s: v.append(1)
    return min(v)
def лік(наз,f,дні):
    c=collections.Counter();bad=[]
    for n in ВСЯ:
        for д in дні:
            t=ВСЯ[n][д]
            if t=='межа': continue
            r=f(n,д);k='межа' if r==1 else 'вірно' if (t=='так')==(r==2) else 'хибне '+('ні' if r==0 else 'так');c[k]+=1
            if 'хиб' in k: bad.append((д,n,k))
    print(наз,sum(c.values()),dict(c));return bad
if __name__=='__main__':
    print('судді однаково',sum(p1[n]['вирок']==p2[n]['вирок'] for n in П),'протилежно',[n for n in П if {p1[n]['вирок'],p2[n]['вирок']}=={'т','н'}],collections.Counter(ВСЯ[n]['строгий офіс'] for n in П))
    B=[{n:{'ошатність':{'у товаристві':x['ошатність у товаристві'],'на роботі':x['ошатність на роботі']},'призначення':x['призначення']} for n,x in json.load(open(Т/f'дві_гілки_{i}.json')).items()} for i in(1,2)];A=[json.load(open(Т/f'драбина_{i}.json')) for i in(1,2)]
    ст=[d for d in Д if d!='строгий офіс'];о=['офіс'];с=['строгий офіс']
    for імя,дн in(('11 днів',ст),('офіс',о),('строгий офіс',с),('усі 12',ст+с)):
        print('==',імя)
        лік('список',список,дн)
        for i,l in enumerate(A,1): лік(f'одна гілка {i}',lambda n,д:вирок(l,n,д,False),дн)
        for i,l in enumerate(B,1):
            b=лік(f'дві гілки {i}',lambda n,д:вирок(l,n,д),дн)
            if дн is not ст and len(дн)==1: print('   ',b)
    for i,l in enumerate(B,1): print(sorted(лік('дві',lambda n,д:вирок(l,n,д),ст+с)))
    for g in('у товаристві','на роботі'):
        z=collections.Counter()
        for n in B[0]:
            a,b=[x[n]['ошатність'][g] for x in B]
            z['одна ні' if (a=='ні')!=(b=='ні') else 'обидві ні' if a=='ні' else (max(abs(межі(a)[0]-межі(b)[0]),abs(межі(a)[1]-межі(b)[1])))]+=1
        print(g,z)
