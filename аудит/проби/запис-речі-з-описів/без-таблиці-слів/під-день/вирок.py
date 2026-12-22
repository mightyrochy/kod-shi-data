"""Вироки «річ під день» на 51 речі проти сліпої правди з фото: архів і теки нових записів."""
import sys; теки=[t for t in sys.argv[1:] if t!='-v']; V='-v' in sys.argv; sys.argv=['x']; sys.path.insert(0,'/tmp/w/п30')
import os; os.chdir('/tmp/w/п30')
from вирок import *
import gzip
Т='/tmp/w/око/'; R=json.load(open(Т+'речі_ід.json')); О=json.load(open(Т+'правда.json')); іди={x['ід'] for x in R}
ак=Т+'архів51.json'
if not os.path.exists(ак):
    A={}
    for l in gzip.open('/tmp/w/картка/джерела/каталог_записи_речей_v2.jsonl.gz','rt'):
        i,z=json.loads(l)
        if i in іди: A[i]=z
    json.dump(A,open(ак,'w'),ensure_ascii=False)
A=json.load(open(ак))
ДН={'мороз':'мороз −15, сніг','+5 дощ':'+5, дощ','+20 сухо':'+20, сухо','спека':'спека +30','офіс':'офіс, +8','театр':'театр увечері, +8','весілля':'весілля, гостя, +24','похорон':'похорон, +12','пляж':'пляж, +30','прогулянка':'прогулянка, +14'}
Щ=['home','everyday','neat','smart','formal','very_smart','ceremonial']
def ш(v,L):
    if isinstance(v,str) and '–' in v: a,b=v.split('–'); return set(L[L.index(a):L.index(b)+1])
    return {v} if v in L else set(v) if isinstance(v,list) else set()
res={}
for t in ['архів',*теки]:
    c=collections.Counter(); п=collections.Counter(); дм=collections.Counter()
    for x in R:
        try: з=A.get(x['ід']) if t=='архів' else json.load(open(f'{Т}{t}/{x["n"]}.json'))['запис']
        except FileNotFoundError: з=None
        if з is None: c['нема']+=1; continue
        try: р=річ(x['ід'],з,x['назва'])
        except Exception as e: c['збій']+=1; continue
        if р.збої: c['збої']+=1
        o=О[x['n']]
        for поле,к,L in (('dressiness','dress',Щ),('warmth','warmth',['light','medium','warm'])):
            if o[к]:
                a,b=ш(з['код'].get(поле),L),set(o[к]); дм[поле+(' мовчить' if not a else ' спільне' if a&b else ' повз')]+=1; дм[поле+' зайве']+=len(a-b); дм[поле+' бракує']+=len(b-a)
        for k,н in ДН.items():
            if o['days'][k]=='межа': continue
            v=вирок(р,Д[н]); ok=v[0]==o['days'][k]; c['вірно' if ok else 'мовчить' if v[0]=='мовчить' else 'хибне «так»' if v[0]=='так' else 'хибне «не»']+=1
            if not ok: п[(v[0],k)]+=1
            if V and not ok and t!='архів': print(t,x['n'],x['назва'][:28],'|',k,'|',v[:2],'|',o['days'][k],'|',з['код'].get('dressiness'),з['код'].get('warmth'),'правда',o['dress'],o['warmth'])
    print(t,dict(c)); print('   ',dict(дм)); print('   ',п.most_common(9))
