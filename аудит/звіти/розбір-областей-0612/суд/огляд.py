import json,glob,sys,os
R='/home/user/kod-shi-data/аудит/проби/Прогін-пачки-0612'
def msg(d):
    m=d['запит'].get('messages') or []
    out=[]
    for x in m:
        c=x['content']
        if isinstance(c,list): c=' '.join(p.get('text','') for p in c if isinstance(p,dict) and p.get('type')=='text')
        out.append(c)
    return out
def body(d):
    b=d['відповідь'].get('body')
    try:
        j=json.loads(b); t=''.join(p.get('text','') for p in j.get('content',[]) if p.get('type')=='text')
        return t
    except Exception: return b
for sc in sorted(os.listdir(R)):
    p=f'{R}/{sc}/VIDPOVIDI/обмін'
    if not os.path.isdir(p): continue
    print('==',sc)
    names=sorted(os.listdir(f'{R}/{sc}/VIDPOVIDI'))
    for f in sorted(glob.glob(p+'/*.json')):
        d=json.load(open(f))
        ms=msg(d); role=''
        try:
            j=json.loads(ms[-1]); role=j.get('task',{}).get('role','')[:70]; keys=[k for k in j if k not in('task','answer_schema')]
            nv=len(j.get('verdict',[])) if isinstance(j.get('verdict'),list) else '-'
        except Exception: keys=[]; nv='-'
        print(os.path.basename(f), role, '| verdicts',nv, '| body', len(body(d) or ''))
