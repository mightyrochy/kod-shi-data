# повторне питання: лише речі, де відповіді бракує чи вона поза переліком
import sys,json,re,base64,subprocess,collections as C,concurrent.futures as F
sys.path.insert(0,'/tmp/проба14');import читати as Ч
import os
Т='/tmp/проба15/';R,_=Ч.читати(Т+'відп/К300.json');V=json.load(open(Т+'відп/вхід_300.json'));П=json.load(open('/tmp/перелік.json'))
сир={}
for x in json.load(open(Т+'відп/К300.json')):
    for b in re.split(r'^=\s*',x['текст'],flags=re.M)[1:]:
        n,_,t=b.partition('\n');сир[re.search(r'\d+',n)[0]]=t
ТІЛО={x.strip() for x in open('/tmp/шкала.txt').read().split('|')}
треба={}
for n,t in сир.items():
    в=C.Counter();c=re.split(r'^\+.*$',t,flags=re.M)
    if len(c)>1:
        for y in c[1:]: b=Ч.блок(y,в);Ч.доставити(b,b.get('місце'),в,True)
    else: b=Ч.блок(t,в);Ч.доставити(b,b.get('місце'),в)
    q=[k[5:] for k in в if k.startswith('брак ')]
    # поза переліком — прості питання з одним переліком
    for p in [R[n]]+(R[n].get('речі') or []):
        for k,v in p.items():
            if k in('деталі','кольори','ще','речі','стиль','справжнє','край','вид','опис виду','голос'): continue
            L=П.get(k)
            for z in (v if isinstance(v,list) else [v]):
                if isinstance(z,str) and isinstance(L,list) and L and z not in L and z not in('?','нема') and not z.startswith('інш') and z not in ТІЛО and 'за шкалою тіла' not in L: q.append(k+'!'+z)
                if isinstance(z,dict) and isinstance(L,dict):
                    for a,w in z.items():
                        for s in (w if isinstance(w,list) else [w]):
                            if a!='?' and a in L and L[a] and s not in L[a] and s not in('?','нема') and not str(s).startswith('інш') and 'за шкалою тіла' not in L[a] and s not in('облягає','прямо','просторо',"об'ємно"): q.append(f'{k}!{a} {s}')
    if q: треба[n]=sorted(set(q))
print(len(треба),sum(map(len,треба.values())),json.dumps(треба,ensure_ascii=False))
json.dump(треба,open(Т+'повтор_треба.json','w'),ensure_ascii=False)
if len(sys.argv)>1:
    кл=list(треба);пач=[кл[i:i+5] for i in range(0,len(кл),5)]
    def один(г):
        c=[]
        for n in г:
            v=V[n];сп='; '.join(('`'+q.split('!')[0]+'` — слово «'+q.split('!')[1]+'» не з переліку' if '!' in q else '`'+q+'` — нема відповіді') for q in треба[n])
            c.append({"type":"text","text":f"Річ {n}. {v['назва']}\nСлова крамниці: {v['слова крамниці']}\nПараметри: {json.dumps(v['параметри крамниці'],ensure_ascii=False)}\nТвій запис:\n{сир[n]}\nБракує: {сп}\nФото речі {n}:"})
            for f in v['фото']:
                d=open(f,'rb').read();c.append({"type":"image","source":{"type":"base64","media_type":"image/png" if d[:4]==b'\x89PNG' else "image/webp" if d[8:12]==b'WEBP' else "image/jpeg","data":base64.b64encode(d).decode()}})
        c.append({"type":"text","text":"Ці речі ти вже записала. Подивись на фото ще раз і напиши лише те, чого бракує: рядок `=` з номером, далі самі ці питання з відповіддю точно словом із переліку; ні — «нема», не видно — «?». Решти не повторюй."})
        p=json.dumps({"type":"user","message":{"role":"user","content":c}})+'\n'
        o=subprocess.run(['claude','-p','--model',os.environ['MODEL'],'--input-format','stream-json','--output-format','stream-json','--verbose','--system-prompt-file',Т+'сис_укр.md','--tools','','--no-session-persistence','--setting-sources','','--strict-mcp-config','--effort','low'],input=p,capture_output=True,text=True,cwd=Т+'порожня',timeout=560)
        r=[json.loads(l) for l in o.stdout.splitlines() if l.startswith('{')];r=[x for x in r if x.get('type')=='result'][-1]
        return {'речі':г,'текст':r['result'],'$':r['total_cost_usd'],'сек':r.get('duration_api_ms',0)/1000}
    with F.ThreadPoolExecutor(4) as e: o=list(e.map(один,пач))
    json.dump(o,open(Т+'відп/К300п.json','w'),ensure_ascii=False,indent=1);print(sum(x['$'] for x in o))
    for x in o: print(x['текст'])
