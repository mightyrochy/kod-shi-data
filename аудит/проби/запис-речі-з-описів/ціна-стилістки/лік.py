import json
from collections import Counter
Щ='home everyday neat smart formal very_smart ceremonial'.split(); П=json.load(open('/tmp/w/нп/правда.json'))
def J(т): return json.loads(т[т.index('{'):т.rindex('}')+1])['items']
Q={}; 
for ф in ('відповіді','відповіді-стилістки'):
    for x in map(json.loads,open(f'/tmp/w/нп/{ф}.jsonl')):
        if x['прогін']!='опис': Q[x['прогін'],x['n']]=J(x['спроби'][-1]['сире'])
for ф in ('одна','кілька'):
    R=[json.loads(l) for l in open(ф+'.jsonl')]; погані=0
    for x in R:
        try: it=J(x['сире'])
        except Exception as e: погані+=1; print(ф,x['n'],'не прочитано',repr(e)[:80],(x.get('сире') or x.get('помилка') or '')[:150]); continue
        for i in it:
            n=x['n'][0] if len(x['n'])==1 else f"{int(i['n']):02d}"; Q.setdefault((ф,n),[]).append(i)
    k=Counter()
    for x in R:
        for a,b in x['usage'].items(): k[a]+=b or 0
        k['usd']+=x['usd']; k['с']+=x['с']
    m=44; print(ф,'викликів',len(R),'погані',погані,'| на річ:',{a:round(b/m,4) for a,b in k.items()},'| без першого запису $/річ:',round(sum(sorted(x['usd'] for x in R)[:-1])/max(1,m-len(R[0]['n'])),4),'моделі',{tuple(x['моделі']) for x in R})
ПУ=(None,0,'none',[],'0')
def мн(v): return set(v if isinstance(v,list) else [v])-{None}
def край(q): m=[Щ.index(z) for z in q if z in Щ]; return (Щ[min(m)],Щ[max(m)]) if m else (None,None)
print('прогін       нарядн.вірна заниж завищ | office вірних/зайвих | evening | зайві everyday')
for p in('до','після1','після2','стиліст1','стиліст2','одна','кілька'):
    c=Counter(); g=Counter()
    for n in П:
        if (p,n) not in Q: c['нема']+=1; continue
        q=Q[p,n][0]; a,b=край(мн(q.get('dressiness')))
        ок=(a in П[n]['низ'],b in П[n]['верх'])
        if all(ок): c['вірно']+=1
        else:
            i=Щ.index(b); в=[Щ.index(z) for z in П[n]['верх']]
            c['заниж' if i<min(в) else 'завищ' if i>max(в) else 'низ']+=1
        pu=мн(q.get('purpose'))
        for u in('office','evening'): g[u,П[n]['нагоди'][u],u in pu]+=1
    print(f'{p:10}',dict(c),*(f"| {u}: {g[u,'Т',True]}/{g[u,'Т',True]+g[u,'Т',False]}, зайвих {g[u,'Н',True]}" for u in('office','evening')))
def к(v): return frozenset(json.dumps(x,sort_keys=True) for x in (v if isinstance(v,list) else [v]) if x not in ПУ)
def рол(v): return frozenset(x.get('style') if isinstance(x,dict) else x for x in (v or []) ) if isinstance(v,list) else v
def розб(p,r):
    o={}
    for f in('dressiness','purpose','register','length','warmth','kind','material','details','fastening','colours','silhouette','fit','fabric_type'):
        g=(lambda q:рол(q.get(f))) if f=='register' else (lambda q:(q['colours'] or [{}])[0].get('name')) if f=='colours' else (lambda q:к(q.get(f)))
        o[f]=sum(g(Q[p,n][0])!=g(Q[r,n][0]) for n in П if (p,n) in Q and (r,n) in Q)
    return o
for a,b in(('після1','після2'),('стиліст1','стиліст2'),('стиліст1','одна'),('стиліст2','одна'),('стиліст1','кілька'),('стиліст2','кілька'),('одна','кілька')): print(a,b,розб(a,b))
