import sys; sys.path.insert(0,'/tmp/sp'); from vyrva import *
import re,time
from ядро import руки
M={'мова_картки':'uk',"вікно":1_000_000,"джерело_вікна":"model_docs","вихід":4000,"межа_повідомлень":480000}
P=os.environ['PROG']; out=[]
def об(d):
    r=[]
    for x in sorted(glob.glob(d+'/VIDPOVIDI/обмін/*.json')):
        e=json.load(open(x)); t=''.join(y.get('text','') for y in e['запит']['messages'][0]['content'])
        try: r.append((t,call(e)))
        except Exception: r.append((t,None))
    return r
for d in sorted(glob.glob(P+'/*__с*')):
    if 'спроба' in d or not glob.glob(d+'/результат.json'): continue
    q,s=d.split('/')[-1].split('__с'); s=int(s); с,пр=день(d); X=об(d)
    k=next(x for x in json.load(open(glob.glob(d+'/знімки/вихід_збору_seed*.json')[0]))['картки'] if str(x['рука'])=='1')
    log=open(d+'/лог.txt').read()
    п=пул.зібрати(с,1,int(s/1e6*1e9),K,профіль=пр); ід={н:р.ід for н,р in п.записи.items()}; слот={н:р.слот for н,р in п.записи.items()}
    C=[json.loads(t) for t,_ in X if '"outfits_wanted"' in t]
    з=next(руки.рука(1,с,int(s/1e6*1e9),протокол._перемикачі({}),K,пр,M,[])); з=з[0] if isinstance(з,tuple) else з
    мій=json.loads(з.модель['messages'][0]['content']); R=lambda z:{(r[0],r[1]) for r in z['pool']['rows']}
    c=max(C,key=lambda z:len(R(мій)&R(z))); збіг=len(R(мій)&R(c))/len(R(c))
    # запити ремонту руки 1: рядки кандидатів є в її пулі з тими самими записами
    V=[(json.loads(t),a) for t,a in X if t.startswith('{') and '"offered_outfits"' in t and a]
    зап={r[0]:r[3][:60] for r in c['pool']['rows']}
    кат=lambda v:sum(зап.get(r[0])==r[3][:60] for r in v['candidates']['rows'])/max(1,len(v['candidates']['rows']))
    рем=None
    if V:
        v,a=max(V,key=lambda p:кат(p[0]))
        try:
            o=json.loads(re.search(r'\{.*\}',a,re.S)[0])['outfits'][0]; вир=next(x for x in v['verdict'] if x['id']==o['id'])
            було,стало=set(вир['items']),set(o['items']); сл=lambda н: слот.get(н,'?')
            рем=dict(образ=o['id'],запр=len(v['verdict']),заяви=[dict(код=f['code'],правило=f['rule'],речі=[сл(н) for н in f['items']],замін=sum(len(y['options']) for y in f.get('repair') or [] if 'options' in y),
                взято=sorted({сл(н) for y in f.get('repair') or [] for н in y.get('options',[]) if н in стало}),лишила=any(x.get('finding')==f['id'] for x in o.get('deliberate',[]))) for f in вир['findings']],
                знято=sorted(сл(н) for н in було-стало),додано=sorted(сл(н) for н in стало-було),додатки=bool(o.get('addition_choices')))
        except Exception as x: рем=dict(помилка=repr(x)[:200])
    W=c['day'].get('weather_band'); пал=None
    for t,a in X:
        if a and '"ready_palettes"' in t[:200000] and '"palette"' in a:
            m=re.search(r'"palette":\s*"([^"]+)"',a); пал=m and m[1]; break
    видно=collections.defaultdict(list)
    for r in c['pool']['rows']: видно[слот.get(r[0],r[2])].append(ід.get(r[0]))
    out.append(dict(q=q,s=s,збіг=round(збіг,3),погода=W.get('value') if isinstance(W,dict) else W,палітра=пал,речі=[(r['слот'],r['назва'],next((v for v in r.values() if isinstance(v,str) and re.match(r'ж\d*-[0-9a-f]+',v)),None)) for r in k['речі']],
      картка=float(re.search(r'рука 1: картка за ([\d.]+)',log)[1]),усі=float(re.search(r'усі картки: ([\d.]+)',log)[1]),очі=bool(re.search(r'кол[а-яіїєґ]+[^.]{0,120}(?:очей|очі|очам|очима)',k['текст'])),очі_реч=[x.strip()[:260] for x in re.findall(r'[^.\n]*\bоч(?:ей|і|ам|има)\b[^.\n]*',k['текст'])][:2],
      видно=видно,слід={сл:(v['було'],v['під_день']) for сл,v in п.слід.items()},рем=рем))
    print(q,s,round(збіг,2),out[-1]['погода'],пал,out[-1]['картка'],рем and (рем.get('помилка') or [ (з['код'],з['замін'],з['взято'],з['лишила']) for з in рем['заяви']]),flush=True)
json.dump(out,open(sys.argv[1],'w'),ensure_ascii=False,default=list)
