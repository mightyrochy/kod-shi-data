import json,sys
from statistics import mean,median
from itertools import permutations
sys.path[:0]=['/tmp/w/головна/джерела']
from ядро.вимір_кольору import de00,hx
from ядро.відтінки import ВІДТІНКИ
P={a:c for a,b,c in json.load(open('назви2.json'))}; I={k:x['lab'] for k,x in ВІДТІНКИ.items()}
L=lambda ф:json.load(open(f'в/{ф}.json'))['в']
def сп(v):
    if isinstance(v,str): return [(v,1)]
    return [(x.get('name'),x.get('share') or 0) for x in (v or []) if isinstance(x,dict)]
def пара(x,y,t,н):
    с=[i for i in x if x.get(i) and y.get(i)]; г=[(сп(x[i])[0][0],сп(y[i])[0][0]) for i in с if сп(x[i]) and сп(y[i])]
    г2=[(a,b) for a,b in г if a in t and b in t]; d=[de00(t[a],t[b]) for a,b in г2]
    мн=mean(len({a for a,_ in сп(x[i])}&{a for a,_ in сп(y[i])})/max(1,len({a for a,_ in сп(x[i])}|{a for a,_ in сп(y[i])})) for i in с)
    print(f'{н}: {len(г2)} головний той самий {mean(q==0 for q in d):.0%} ΔE {mean(d):.1f} >10 {mean(q>10 for q in d):.0%}; спільних кольорів {мн:.0%}; поза переліком', [q for p in г for q in p if q not in t][:12])
пара(L('E_d1_1'),L('E_d1_2'),P,'E проходи'); пара(L('E_d1_1'),L('E_d2_1'),P,'E описи'); пара(L('E_d1_1'),L('D_d1_1'),P,'E~D')
п=json.load(open('правда.json')); без={'ж-00098@twice.com.ua','ж-03040@solmar.com.ua'}
арх={x['ід']:[{'name':c.get('shade'),'share':c.get('share')} for c in x['код']] if isinstance(x['код'],list) else None for x in п}
def правда(н,v,t):
    один=[];усі=[]
    for x in п:
        if x['ід'] in без: continue
        k=[a for a,_ in сп(v.get(x['ід'])) if a in t]
        if not k: continue
        зр=[hx(z[2]) for z in x['зразки']]
        if len(зр)==1: один.append(de00(зр[0],t[k[0]]))
        else: усі.append(mean(min(de00(z,t[a]) for a in k) for z in зр))
    print(f'{н}: одноколірні {len(один)} мед {median(один):.1f} сер {mean(один):.1f} >15 {mean(q>15 for q in один):.0%} | двоколірні {len(усі)} мед {median(усі):.1f} сер {mean(усі):.1f}')
правда('архів',арх,I)
for k in(1,2): правда(f'A{k}',L(f'A_прав_{k}'),I); правда(f'D{k}',L(f'D_прав_{k}'),P); правда(f'E{k}',L(f'E_прав_{k}'),P)
if len(sys.argv)>1:
    for x in п: print(x['ід'][:8],[(z[1][:4],z[2]) for z in x['зразки']],сп(L('E_прав_1').get(x['ід']))[:3],'|',[(a) for a,_ in сп(арх[x['ід']])][:3])
