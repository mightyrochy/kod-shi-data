import json,sys,hashlib
sys.path.insert(0,'.'); import озн,повна,друга
from collections import Counter,defaultdict
Е=json.load(open('мітка2/еталон.json')); T=defaultdict(Counter); пр=[]
п=озн.ПОЛЯ
def L(x): return x if isinstance(x,list) else [x]
for i,e in Е.items():
    for n in (1,2):
        s=json.load(open(f"сирі/R_{hashlib.md5(i.encode()).hexdigest()}_{n}.json"))
        for k,ет in e.items():
            д=L(s.get(k))
            if k=='heel_cm':
                if ет=='—' or ет==['—']: r='так' if д in([0],[None],['0']) else 'хибне'
                else:
                    ч=[x for x in д if type(x) in(int,float)]; a,b=(L(ет)+L(ет))[0],L(ет)[-1]
                    r='мовчить' if not ч else 'так' if all(a-1<=x<=b+1 for x in ч) else 'хибне'
            elif k=='colours':
                нз=[c.get('name') for c in д if isinstance(c,dict)]; дз=set(ет['main'])|{x for o in ет['other'] for x in L(o)}
                r='так' if нз and нз[0] in ет['main'] else 'хибне'
                T['colours_інші'].update(['так' if x in дз else 'хибне' for x in нз[1:]]); T['colours_інші'].update(['мовчить' for o in ет['other'] if not set(L(o))&set(нз)])
            elif k=='details':
                д={x.get('what') for x in д if isinstance(x,dict)}; з=д-set(ет['must'])-set(ет['ok']); г=set(ет['must'])-д
                T['details_код'].update({'так':len(д-з),'хибне':len(з),'мовчить':len(г-{'—','?'})})
                if (з or г) and n==1: пр.append((k,i,'зайве',sorted(map(str,з)),'пропущено',sorted(г)))
                continue
            else:
                вл=[x for x in д if isinstance(x,str)]; м=None
                try: м={c for c,_ in (повна.види() if k=='kind' else озн.межі(next(ш for ш in повна.СП if повна.ключ(ш)==k)))}
                except StopIteration: print('?',k); continue
                є={x for x in вл if x in м}; своє=[x for x in вл if x not in м]
                ok=set(ет['must'])|set(ет['ok']) if isinstance(ет,dict) else set(L(ет)); нема=ok&{'—','?','none'}
                r='так' if (є and є<=ok) or (not є and нема) or (є=={'none'} and нема) else 'мовчить' if not є else 'хибне'
                if isinstance(ет,dict) and r=='так' and set(ет['must'])-є-{'—','?'}: r='неповне'
            T[k][r]+=1
            if r in('хибне','мовчить') and n==1: пр.append((k,i,Е and озн.Н[i]['місце'],д,ет))
C=Counter()
for k,c in sorted(T.items(),key=lambda x:-(x[1]['хибне']+x[1]['мовчить'])):
    if k not in('details_код','colours_інші'): C.update(c)
    print(f'{k:24}',dict(c))
print(dict(C),f"{(C['так']+C['неповне'])/sum(C.values()):.1%}")
if '-v' in sys.argv: [print(*x) for x in sorted(пр,key=str)]
