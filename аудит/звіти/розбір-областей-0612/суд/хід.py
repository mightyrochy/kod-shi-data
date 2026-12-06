import sys,re,json; sys.path.insert(0,'.')
from спільне import *
for sc in СЦЕНИ:
    print('=====',sc)
    for f,вид,q,a,d in обміни(sc):
        if вид=='інше': continue
        pool=q.get('pool') or q.get('candidates')
        sig=f"{len(pool['rows'])}r:{pool['rows'][0][0]}" if pool and pool.get('rows') else '-'
        extra=''
        if 'retry' in q: extra+=' RETRY:'+json.dumps(q['retry'],ensure_ascii=False)[:200]
        if вид=='складання':
            outs=(a or {}).get('outfits') or []
            extra+=f" offered={len(outs)} " + ' '.join(o.get('id','?')+'('+str(len(o.get('items',[])))+')' for o in outs)
        else:
            vs=q.get('verdict') or []
            extra+=' verdicts='+' '.join(v['id'] for v in vs)
            if вид=='вибір': extra+=' CHOSEN='+str((a or {}).get('chosen'))
            if вид=='ремонт':
                outs=(a or {}).get('outfits') or []
                extra+=f" | repaired={len(outs)} "+' '.join(o.get('id','?') for o in outs)
        print(f,вид,sig,extra)
    log=open(f'{R}/{sc}/лог.txt').read()
    for m in re.finditer(r'   рука ([12]) (\{.*)',log):
        j=json.loads(m.group(2)) if m.group(2).endswith('}') else None
        try: j=json.loads(m.group(2))
        except Exception: j=None
        print(' КАРТКА рука',m.group(1), (j or {}).get('речей'), (j or {}).get('назви_обидві') if j else m.group(2)[:300])
