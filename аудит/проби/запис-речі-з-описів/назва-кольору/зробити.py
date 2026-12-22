import json,sys,base64,io,html,os
from PIL import Image
sys.path[:0]=['/tmp/w/головна/джерела','/tmp/w/колір']
import проба
from ядро.відтінки import ВІДТІНКИ
р=json.load(open('речі.json')); G=json.load(open('/tmp/w/колір/в/G_стор_1.json'))['в']; H=json.load(open('hex.json'))
if not os.path.exists('слова.json'):
    q={}
    for s in (0,20):
        о,_=проба.виклик('For each item description give, in Ukrainian, only the words the description uses for the colours of the item itself and where they are, at most 14 words, translated literally and keeping every shade word (deep, pale, muted, warm, and so on). Do not mention other garments. Items:\n'+json.dumps({str(n+1):x['опис'] for n,x in enumerate(р) if s<=n<s+20},ensure_ascii=False)+'\nReply with one raw JSON object {"<number>": "<words>"} and nothing else.'); q.update(о)
    json.dump(q,open('слова.json','w'),ensure_ascii=False,indent=0)
С=json.load(open('слова.json')); assert len(С)==40
УК=dict(zip(json.loads(json.dumps(list(H))),"чорний|вицвілий чорний|вугільний|сірий|світло-сірий|сіро-блакитний|білий|молочний|кремовий|світло-бежевий|бежевий|темно-бежевий|сіро-бежевий|тауп|темний тауп|кемел|карамельний|мокко|коричневий|шоколадний|еспресо|іржавий|палений помаранчевий|помаранчевий|персиковий|кораловий|жовтий|блідо-жовтий|лимонний|гірчичний|золотий|срібний|яскраво-червоний|темно-червоний|бордовий|малиновий|фуксія|рожевий|блідо-рожевий|пудровий|пильно-рожевий|рожево-ліловий|бузковий|фіолетовий|сливовий|крижано-блакитний|блакитний|барвінковий|синій|кобальтовий|пильно-синій|світлий денім|середній денім|темний денім|темно-синій|петрольний|бірюзовий|м’ятний|шавлієвий|оливковий|хакі|темно-оливковий|лаймовий|зелений|смарагдовий|темно-зелений".split('|')))
assert len(УК)==66 and len(H)==66
def фото(п):
    f=Image.open(п).convert('RGB'); f.thumbnail((440,560)); b=io.BytesIO(); f.save(b,'JPEG',quality=80); return base64.b64encode(b.getvalue()).decode()
def рядок(кол):
    return ''.join(f'<li><i style="background:{h}"></i><span>{html.escape(н)}{" · "+str(round(ч*100))+" %" if ч else ""}</span></li>' for h,н,ч in кол if h)
к=[]
for n,x in enumerate(р,1):
    ст=[(ВІДТІНКИ[q['shade']]['hex'],q['shade'].replace('_',' '),q.get('share')) for q in (x['код'] if isinstance(x['код'],list) else []) if q.get('shade') in ВІДТІНКИ]
    но=[(H[q['name']],УК[q['name']]+{'muted':', приглушений','brighter':', насичений'}.get(q.get('clarity'),''),q.get('share')) for q in G[x['ід']] if q.get('name') in H][:5]
    к.append(f'<article><b>{n}</b><img src="data:image/jpeg;base64,{фото(x["фото"])}" alt="{html.escape(x["назва"] or "")}" loading="lazy"><p class="w">{html.escape(С[str(n)])}</p><div class="c"><div><h3>Зараз</h3><ul>{рядок(ст) or "<li>не записано</li>"}</ul></div><div><h3>Новий спосіб</h3><ul>{рядок(но) or "<li>невідомо</li>"}</ul></div></div></article>')
Т='''<!doctype html><html lang="uk"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Колір речі: зараз і новий спосіб</title><style>
:root{color-scheme:light}body{margin:0;background:#f4f4f2;color:#222;font:16px/1.45 system-ui,sans-serif}header{max-width:760px;margin:0 auto;padding:28px 18px 8px}h1{font-size:24px;margin:0 0 10px}header p{margin:0 0 10px}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px;padding:16px;max-width:1360px;margin:auto}article{background:#fff;border-radius:10px;padding:12px;position:relative}article>b{position:absolute;left:18px;top:18px;background:#fff;border-radius:6px;padding:1px 8px}img{width:100%;height:340px;object-fit:contain;background:#fafafa;border-radius:6px}.w{margin:8px 0 10px;font-size:14px;color:#444}.c{display:grid;grid-template-columns:1fr 1fr;gap:12px}h3{font-size:14px;margin:0 0 6px}ul{list-style:none;margin:0;padding:0}li{margin:0 0 8px;font-size:13px;overflow-wrap:anywhere}i{display:block;height:44px;border-radius:6px;border:1px solid #ccc;margin-bottom:3px}</style>
<header><h1>Колір речі: зараз і новий спосіб</h1><p>40 речей каталогу, узятих жеребом; хибних не прибрано. Під фото — слова з готового опису. Ліворуч колір, який зараз записано в каталозі, праворуч — який дає новий спосіб із того самого опису. Перший зразок — головний колір.</p><p>Зразок показує назву, а не точний піксель фото: усі речі з назвою «кемел» мають один зразок.</p></header><main>'''
open('колір-40.html','w').write(Т+''.join(к)+'</main></html>'); print(os.path.getsize('колір-40.html'))
for k in('2','12','23','34','40'): print(k,С[k])
