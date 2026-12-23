import gzip,json,sys,os,re,io,zipfile,pickle,base64
sys.path.insert(0,'/home/user/kod-do/джерела')
def load(p): return {json.loads(l)[0]:json.loads(l)[1] for l in gzip.open(p,'rt')}
a=load('/tmp/rec_a604741.gz'); b=load('/tmp/rec_3d71eaa.gz')
def col(r): return [c.get('shade') if isinstance(c,dict) else c for c in (r.get('код',{}).get('colour') or []) if isinstance(c,dict)]
cand=[k for k in a if a[k]!=b[k] and col(a[k]) and col(b[k]) and col(a[k])[0]!=col(b[k])[0]]
print('змінених',sum(a[k]!=b[k] for k in a),'з іншим основним кольором',len(cand))
gz=gzip.open('/home/user/kod-do/каталог_прочитаний.bin','rb')
items={}
U=pickle.Unpickler(gz); n=U.load(); 
got=0
while got<n:
    part=U.load()
    for р,_ in part:
        items[р.__dict__.get('id') or р.__dict__.get('ід')]=р
    got+=len(part)
    if not part: break
print('речей у прочитаному каталозі',n, list(items.values())[0].__dict__.keys())
seen=0
for k in cand:
    if k in items:
        к=items[k].код
        c=к.get('colour'); ki=к.get('kind')
        print(k,items[k].назва,'| main (стара)',col(a[k]),a[k]['код'].get('kind'),'| 3d71eaa (нова)',col(b[k]),b[k]['код'].get('kind'),'| ЗІБРАНИЙ:',c and c.значення,ki and ki.значення)
        seen+=1
        if seen>=6: break
