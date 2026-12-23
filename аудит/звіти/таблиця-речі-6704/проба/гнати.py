#!/usr/bin/env python3
# гнати.py НАЗВА формат(json|рядки) речей_у_запиті зусилля [набори через кому] [перших N]
import sys,json,base64,subprocess,concurrent.futures as F,os,time,re
наз,фор,k,зус,наб=sys.argv[1:6];k=int(k);N=int(sys.argv[6]) if len(sys.argv)>6 else 99
Т='/tmp/проба14/';П='/tmp/проба13/'
корп=open(П+'корпус.md').read();пит=open('/tmp/план/ПИТАННЯ.md').read()
if фор=='рядки':
    пит=пит[:пит.index('## Форма відповіді')]
    a=пит.index(' Наприкінці додай `опис`');b=пит.index('- Відповідай лише');пит=пит[:a]+'\n'+пит[b:]
    пит=пит.replace('обидві сусідні відповіді списком','обидві сусідні відповіді')+open(Т+'формат.md').read()
сис=корп+'\n\n'+пит;open(Т+f'сис_{фор}.md','w').write(сис)
V={}
for x in наб.split(','): V.update(dict(list(json.load(open(П+f'відп/вхід_{x}.json')).items())[:N]))
if os.environ.get('ЗВОРОТНО'): V=dict(reversed(V.items()))
кл=list(V);пач=[кл[i:i+k] for i in range(0,len(кл),k)]
def один(і):
    c=[]
    for n in пач[і]:
        v=V[n];c.append({"type":"text","text":f"Річ {n}. {v['назва']}\nСлова крамниці: {v['слова крамниці']}\nПараметри: {json.dumps(v['параметри крамниці'],ensure_ascii=False)}\nФото речі {n}:"})
        if os.environ.get('KADRY'):
            import io;from PIL import Image;import кадри_речі as Кр
            м=os.environ['KADRY'];м=None if м=='none' else int(м)
            for _,зн in Кр.підготувати([Image.open(f).convert('RGB') for f in v['фото']],межа=м,сторона=int(os.environ.get('SIDE','1000'))):
                q=io.BytesIO();зн.save(q,'JPEG',quality=90);c.append({"type":"image","source":{"type":"base64","media_type":"image/jpeg","data":base64.b64encode(q.getvalue()).decode()}})
            continue
        for f in v['фото']:
            d=open(f,'rb').read();c.append({"type":"image","source":{"type":"base64","media_type":"image/png" if d[:4]==b'\x89PNG' else "image/webp" if d[8:12]==b'WEBP' else "image/jpeg","data":base64.b64encode(d).decode()}})
    c.append({"type":"text","text":"Запиши всі речі: "+', '.join(пач[і])+'.'})
    p=json.dumps({"type":"user","message":{"role":"user","content":c}})+'\n'
    a=['claude','-p','--model',os.environ['MODEL'],'--input-format','stream-json','--output-format','stream-json','--verbose','--system-prompt-file',Т+f'сис_{фор}.md','--tools','','--no-session-persistence','--setting-sources','','--strict-mcp-config']
    if зус!='-': a+=['--effort',зус]
    t=time.time();o=subprocess.run(a,input=p,capture_output=True,text=True,cwd=Т+'порожня',timeout=560)
    r=[json.loads(l) for l in o.stdout.splitlines() if l.startswith('{')];r=[x for x in r if x.get('type')=='result']
    if not r: return {'речі':пач[і],'помилка':(o.stderr or o.stdout)[-400:]}
    r=r[-1];u=r['usage'];return {'речі':пач[і],'текст':r.get('result'),'сек':r.get('duration_api_ms',0)/1000,'вихід':u['output_tokens'],'роздуми':u.get('output_tokens_details',{}).get('thinking_tokens'),'вхід':u['input_tokens'],'пише':u['cache_creation_input_tokens'],'читає':u['cache_read_input_tokens'],'$':r['total_cost_usd']}
р=[один(0)]
with F.ThreadPoolExecutor(8) as e: р+=list(e.map(один,range(1,len(пач))))
json.dump(р,open(Т+f'відп/{наз}.json','w'),ensure_ascii=False,indent=1)
д=[x for x in р if 'текст' in x];n=sum(len(x['речі']) for x in д)
print(наз,'речей',n,'помилок',len(р)-len(д),[x.get('помилка') for x in р if 'помилка' in x][:1])
if n:
    s=lambda q:sum(x[q] or 0 for x in д)/n
    print({q:round(s(q),1) for q in('вихід','роздуми','сек','вхід','пише','читає')},'$ на річ, як є',round(s('$'),4))
