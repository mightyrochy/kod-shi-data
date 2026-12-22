"""Скільки коду лишається від виміряного кольору: ΔE зразка до (а) місця коду в таблиці, (б) медіани решти речей того ж коду (leave-one-out — однакова мірка для обох переліків)."""
import json,sys,gzip
from collections import defaultdict,Counter
from statistics import median,mean
sys.path[:0]=['/tmp/w/головна/джерела']
from ядро.вимір_кольору import de00,hx
from ядро.відтінки import ВІДТІНКИ
в=json.load(open('велика.json')); P={a:c for a,b,c in json.load(open('назви.json'))}
I={k:x['lab'] for k,x in ВІДТІНКИ.items()}
код={'архів':({i:x[1] for i,x in в.items()},I),'A вузький·267':(json.load(open('в/A_вел_1.json'))['в'],I),'D вузький·66':(json.load(open('в/D_вел_1.json'))['в'],P)}
спільні=[i for i in в if all(к.get(i) in t for к,t in код.values())]
print('речей',len(спільні))
def міра(н,к,t,сп):
    г=defaultdict(list)
    for i in сп: г[к[i]].append(i)
    a=[];b=[]
    for i in сп:
        m=hx(в[i][0]); a.append(de00(m,t[к[i]]))
        r=[hx(в[j][0]) for j in г[к[i]] if j!=i]
        c=[median(q[z] for q in r) for z in range(3)] if len(r)>=3 else t[к[i]]
        b.append(de00(m,c))
    print(f"{н:16} кодів {len(г):3} | до місця: мед {median(a):.1f} сер {mean(a):.1f} >15 {mean(x>15 for x in a):.0%} | до своєї медіани: мед {median(b):.1f} сер {mean(b):.1f} >10 {mean(x>10 for x in b):.0%} >20 {mean(x>20 for x in b):.0%}")
    return dict(zip(сп,b)),dict(zip(сп,a))
р={н:міра(н,к,t,спільні) for н,(к,t) in код.items()}
светлі=[i for i in спільні if hx(в[i][0])[0]>78 and abs(hx(в[i][0])[1])<12 and abs(hx(в[i][0])[2])<16]
print('світлі нейтралі',len(светлі))
for н,(к,t) in код.items(): міра(н,к,t,светлі); print('   ',Counter(к[i] for i in светлі).most_common(12))
if len(sys.argv)>1:
    г=defaultdict(list)
    к=код['D вузький·66'][0]
    for i in в: 
        if к.get(i) in P: г[к[i]].append(hx(в[i][0]))
    for н in P:
        q=г[н]
        if q:
            m=[round(median(x[z] for x in q)) for z in range(3)]; print(н,len(q),P[н],m,'ΔE',round(de00(P[н],m),1),'розкид',round(median(de00(m,x) for x in q),1))
        else: print(н,0)
