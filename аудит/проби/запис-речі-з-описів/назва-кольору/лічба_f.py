import json,sys
from statistics import mean,median
from collections import Counter
sys.path[:0]=['/tmp/w/головна/джерела']
from ядро.вимір_кольору import de00,hx
P={a:c for a,b,c in json.load(open('назви2.json'))}
L=lambda ф:json.load(open(f'в/{ф}.json'))['в']
def г(v): return next((x for x in v if isinstance(x,dict) and x.get('name') in P),None) if isinstance(v,list) else None
def lab(x,dL,k):
    l,a,b=P[x['name']]; d={'lighter':1,'darker':-1}.get(x.get('depth'),0); c={'muted':1/k,'brighter':k}.get(x.get('clarity'),1)
    return [min(98,max(5,l+d*dL)),a*c,b*c]
f1,f2,f3=L('F_d1_1'),L('F_d1_2'),L('F_d2_1'); e=L('E_d1_1')
def пара(x,y,н):
    q=[(г(x[i]),г(y[i])) for i in x if г(x.get(i)) and г(y.get(i))]
    d=[de00(lab(a,7,1.3),lab(b,7,1.3)) for a,b in q]; d0=[de00(P[a['name']],P[b['name']]) for a,b in q]
    print(н,len(q),'назва',f"{mean(a['name']==b['name'] for a,b in q):.0%}",'глибина',f"{mean(a.get('depth')==b.get('depth') for a,b in q):.0%}",'чистота',f"{mean(a.get('clarity')==b.get('clarity') for a,b in q):.0%}",'усе',f"{mean((a['name'],a.get('depth'),a.get('clarity'))==(b['name'],b.get('depth'),b.get('clarity')) for a,b in q):.0%}",f'ΔE {mean(d):.1f} (лише назва {mean(d0):.1f})')
пара(f1,f2,'F проходи');пара(f1,f3,'F описи')
print(Counter((г(v).get('depth'),г(v).get('clarity')) for v in f1.values() if г(v)))
п=json.load(open('правда.json')); без={'ж-00098@twice.com.ua','ж-03040@solmar.com.ua'}; pr=L('F_прав_1')
од=[(hx(x['зразки'][0][2]),г(pr[x['ід']]),x) for x in п if x['ід'] not in без and len(x['зразки'])==1 and г(pr.get(x['ід']))]
for dL in(0,4,7,10):
    for k in(1,1.3,1.6):
        d=[de00(z,lab(a,dL,k)) for z,a,_ in од]; print(dL,k,f'мед {median(d):.1f} сер {mean(d):.1f} >15 {mean(q>15 for q in d):.0%}')
зм=[(z,a,x) for z,a,x in од if a.get('depth')!='as named' or a.get('clarity')!='as named']; print('з уточненням',len(зм),'з',len(од))
for z,a,x in зм: print(a['name'],a['depth'],a['clarity'],'правда L',round(z[0]),'назва L',P[a['name']][0],'ΔE назва',round(de00(z,P[a['name']]),1),'з уточн',round(de00(z,lab(a,7,1.3)),1))
