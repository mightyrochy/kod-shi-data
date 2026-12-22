import json,glob,sys,hashlib
from collections import defaultdict,Counter
from statistics import mean
sys.path[:0]=['/tmp/w/головна/джерела']
from ядро import запис as З
from pathlib import Path
T=defaultdict(dict)
for f in glob.glob(str(Path(__file__).parent/'в/*.json')):
    d=json.loads(open(f).read()); n=Path(f).name.split('_'); T[d['ід']][n[0]+n[1]]=(d['в'].get('code') or {}, d['місце'])
def н(v):
    if isinstance(v,str): return v.strip().lower().replace('-','–') if '–' in v else v.strip().lower()
    if isinstance(v,list):
        return tuple(sorted((json.dumps(н(x),ensure_ascii=False,sort_keys=True) for x in v)))
    if isinstance(v,dict): return {k:(sorted(map(str,x)) if k=='uncertain' and isinstance(x,list) else н(x)) for k,x in v.items() if k not in('share','confidence')}
    return v
def к(v): return json.dumps(н(v),ensure_ascii=False,sort_keys=True)
МОВ={'unknown','невідомо','none','n/a','не діє'}
def мовчить(v): return v is None or v=='' or v==[] or (isinstance(v,str) and v.strip().lower() in МОВ)
р={}
for f in З.ПОЛЯ:
    сп=З.ПОЛЯ[f]['значення']
    if 'текст' in сп: continue
    a=[];b=[];пр=Counter();кол=0;прикл=Counter();поза=0;усього=0
    дозв=set(сп.get('коди') or [])|{x for g in (сп.get('за_місцем') or {}).values() for x in g['коди']}
    for i,x in T.items():
        if len(x)<3: continue
        u,v,w=(x[k][0].get(f) for k in('d11','d12','d21'))
        if not(мовчить(u) and мовчить(v)):
            s=к(u)==к(v); a.append(s)
            if not s: прикл[f'{к(u)[:70]} ≠ {к(v)[:70]}']+=1; пр['мовчить/каже' if мовчить(u)!=мовчить(v) else 'інше значення']+=1
        if not(мовчить(u) and мовчить(w)): b.append(к(u)==к(w))
        for y in(u,v,w):
            for z in (y if isinstance(y,list) else [y]):
                if isinstance(z,str) and дозв and not мовчить(z):
                    усього+=1; поза+= any(q.strip() not in дозв for q in z.split('–'))
    if len(a)>=6: р[f]=(mean(a),len(a),mean(b),пр,прикл,поза,усього,len(дозв))
print('поле | той самий опис | n | два описи | розбіжність | поза переліком | кодів')
for f,(m,n,m2,пр,ex,по,ус,дз) in sorted(р.items(),key=lambda x:x[1][0]):
    print(f'{f:18} {m:.0%} {n} | {m2:.0%} | {dict(пр)} | {по}/{ус} | {дз}')
    if m<.85: print('      ',' ;; '.join(k for k,_ in ex.most_common(4)))
