"""Записи готового модуля проти еталонів двох вибірок: читаємо поля запису, як правило, а не відповідь моделі."""
import sys,json
from collections import Counter,defaultdict
from прогін import О,ТУТ,ф
import озн,повна
from ядро import запис as З
def L(x): return x if isinstance(x,list) else [x]
def зі_запису(з,ключ):
    ш=next((x for x in повна.СП if повна.ключ(x)==ключ),ключ); п,_,ч=ш.partition('.'); к=з['код']
    if п not in к: return None,[]
    сире=к[п]; м=з['місце']
    v,_e=З.поле_факту(п,сире,м)
    if п=='register' or ч and isinstance(v,(list,tuple)): return сире,[x.get(ч or 'style') for x in v if isinstance(x,dict)]
    if ч: v=v.get(ч) if isinstance(v,dict) else None
    if isinstance(v,dict) and З.НЕ_ПЕВНИЙ in v: v=list(v[З.НЕ_ПЕВНИЙ])
    f=З.ПОЛЯ[п]['значення']; f=f['частини'][ч] if ч else f
    if isinstance(v,str) and '–' in v: a,b=v.split('–'); v=f['коди'][f['коди'].index(a):f['коди'].index(b)+1]
    return сире,[x for x in L(v) if x not in(None,'невідомо')]
T=defaultdict(Counter); пр=[]
def рахуй(i,ключ,ок,must=()):
    з=json.loads((ТУТ/'записи'/ф(i)).read_text())
    if ключ=='stride_room' and з['місце'] not in('низ','сукня'): return
    п=next((x for x in повна.СП if повна.ключ(x)==ключ),ключ).partition('.')[0]
    if ключ!='kind' and not З.діє(п,з['місце']): return
    сире,є=зі_запису(з,ключ); є={x for x in є if x!='none'}; нема=ок&{'—','?','none'}; ок=ок-{'—','?','none'}
    r='так' if (є and є<=ок) or (not є and нема) else 'мовчить' if not є else 'хибне'
    if r=='хибне' and є&ок: r='частково'
    if r=='так' and set(must)-{'—','?','none'}-є: r='неповне'
    T[ключ][r]+=1
    if r not in('так',): пр.append((ключ,i,r,sorted(map(str,є)),'сире',сире,'еталон',sorted(ок),нема))
if __name__=='__main__':
    Е=json.load(open(О/'еталон.json'))
    for i,e in Е.items():
        for ш,ск,_ in озн.П:
            м=[k for k,_ in озн.межі(ш)]; nm=lambda X,м=м:{('—' if x==0 else '?' if x=='?' else м[x-1]) for x in X}; v=e[озн.ключ(ш)]
            рахуй(i,озн.ключ(ш),nm(v['ok'])|nm(v['must']) if ск=='any' else nm(v),nm(v['must']) if ск=='any' else ())
    for i,e in json.load(open(О/'мітка2/еталон.json')).items():
        for k,ет in e.items():
            if k in('details','colours','heel_cm'): continue
            рахуй(i,k,set(ет['must'])|set(ет['ok']) if isinstance(ет,dict) else set(L(ет)),ет['must'] if isinstance(ет,dict) else ())
    C=Counter()
    for k,c in sorted(T.items(),key=lambda x:-(sum(x[1].values())-x[1]['так'])): C.update(c); print(f'{k:22}',dict(c))
    print(dict(C),f"{(C['так']+C['неповне'])/sum(C.values()):.1%}")
    if '-v' in sys.argv: [print(*x) for x in sorted(пр,key=str) if x[2]!='неповне']
