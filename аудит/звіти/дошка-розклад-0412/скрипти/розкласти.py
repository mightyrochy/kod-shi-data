# -*- coding: utf-8 -*-
import sys, re, json, collections
sys.path.insert(0,'/home/user/kod-shi-data/джерела/прилади')
from дошка_поля import РЯДОК, РОЗДІЛЮВАЧ, БЛОК, ранг_рядка
C=collections.Counter
rows=[]
for l in open('/home/user/kod-shi-data/аудит/БЕКЛОГ.md',encoding='utf-8'):
    m=РЯДОК.match(l)
    if not m: continue
    п=[x.start() for x in РОЗДІЛЮВАЧ.finditer(l)]
    if len(п)<5: continue
    поля={}
    for б in БЛОК.findall(l):
        for пара in б.split(';'):
            k,_,v=пара.strip().partition('=')
            if v: поля.setdefault(k,v.strip())
    вага=l[п[2]+1:п[3]].replace('*','').strip().lower()
    w=next((k for k in ('висока','середня','низька') if вага.startswith(k)),'інше')
    rows.append(dict(n=int(m.group(1)),рядок=l.rstrip('\n'),вага=w,ранг=ранг_рядка(l),рід=поля.get('рід','—'),корінь=поля.get('корінь','—'),дата=поля.get('дата','—')))
o=rows
print(len(o),C(r['ранг'] for r in o),'вага',C(r['вага'] for r in o))
print('рід',C(r['рід'] for r in o).most_common())
вид=[r for r in o if r['рід']=='видима']
ін=[r for r in o if r['рід'] in('внутрішня','дані')]
без=[r for r in o if r['рід']=='—']
print('видима',len(вид),C(r['вага'] for r in вид)); print('внутр+дані',len(ін),C(r['вага'] for r in ін)); print('без роду',len(без),C(r['вага'] for r in без), sorted(C(r['n']//2000*2000 for r in без).items()))
вид.sort(key=lambda r:r['n'])
def dump(name,rs):
    open(f'/tmp/пр/{name}.md','w',encoding='utf-8').write('\n'.join(r['рядок'] for r in rs)+'\n')
    print(name,len(rs),sum(len(r['рядок']) for r in rs))
h=len(вид)//2
dump('chast_A',вид[:h]); dump('chast_B',вид[h:])
c=[r for r in ін if r['вага']=='висока']+[r for r in без if r['вага']=='висока']
c.sort(key=lambda r:r['n']); dump('chast_C',c)
d=[r for r in ін if r['вага']!='висока']; dump('chast_D_решта_внутр',d)
k=(len(вид)+2)//3
for i,name in enumerate(('vyd_1','vyd_2','vyd_3')): dump(name,вид[i*k:(i+1)*k])
dump('vnutr_vysoka',sorted([r for r in ін if r['вага']=='висока'],key=lambda r:r['n']))
dump('bez_rodu_vysoka',sorted([r for r in без if r['вага']=='висока'],key=lambda r:r['n']))
