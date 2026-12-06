import json,glob,os
R='/home/user/kod-shi-data/аудит/проби/Прогін-пачки-0612'
СЦЕНИ=sorted(s for s in os.listdir(R) if os.path.isdir(f'{R}/{s}/VIDPOVIDI/обмін'))
def повідомлення(d):
    m=d['запит'].get('messages') or []
    out=[]
    for x in m:
        c=x['content']
        if isinstance(c,list): c=' '.join(p.get('text','') for p in c if isinstance(p,dict) and p.get('type')=='text')
        out.append(c)
    return out
def тіло(d):
    b=d['відповідь'].get('body')
    try:
        j=json.loads(b); return ''.join(p.get('text','') for p in j.get('content',[]) if p.get('type')=='text')
    except Exception: return b
def jsonлоад(t):
    try: return json.loads(t)
    except Exception:
        try:
            i=t.index('{'); k=t.rindex('}'); return json.loads(t[i:k+1])
        except Exception: return None
def обміни(sc):
    for f in sorted(glob.glob(f'{R}/{sc}/VIDPOVIDI/обмін/*.json')):
        d=json.load(open(f))
        ms=повідомлення(d)
        q=jsonлоад(ms[-1]) if ms else None
        роль=(q or {}).get('task',{}).get('role','') if isinstance(q,dict) else ''
        вид=('складання' if 'Build outfits' in роль else 'ремонт' if 'Improve the outfits' in роль else
             'вибір' if 'Choose one' in роль else 'інше')
        yield os.path.basename(f), вид, q, jsonлоад(тіло(d) or ''), d
