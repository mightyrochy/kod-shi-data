"""Принцип на малому (#6058): крок коду з опису й картки разом, 12 описів вибірки 60, кожна річ — один окремий виклик
`claude -p` (Haiku, без інструментів і історії), двічі. Фото не читає. З `джерела/`; описи — /tmp/в60 (`вибірка-60/описи.json.gz`)."""
import json, glob, gzip, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.getcwd()); sys.path.insert(0, "../аудит/проби/запис-речі-з-описів/опис-від-фото")
import фід_розбір
from ядро import запис
from ядро.записи_речей import записи
from код import слова_крамниці
оп={}
for f in glob.glob('/tmp/в60/опис_*.json'):
    for r in json.load(open(f)): оп[r['id']]=r
оффери={о["id"]:о for о in фід_розбір.читати_yml("/tmp/br/каталог_повний.xml")[0]}
з=записи()
def має(в): return в not in (None,"невідомо","none")
ids=[і for і in оп if any(має(з[і]['код'].get(п)) and not (isinstance(з[і]['код'].get(п),list) and all(isinstance(x,dict) and x.get('fiber')=='невідомо' for x in з[і]['код'][п])) for п in ('fiber','lining','shop_measurements','shop_season','heel_cm'))][:12]
def виклик(арг):
    і, н = арг; р=оп[і]
    текст=(запис.підказка_фактів(р['description'], з[і]['місце'], картка=True, слова_крамниці=слова_крамниці(оффери.get(і,{})))
           + "\nWarmth seen in the photos: " + json.dumps(р.get('warmth')) + ". Keep it as warmth unless the shop evidence about fabric, lining or insulation contradicts it or adds to it.")
    вхід=json.dumps({"type":"user","message":{"role":"user","content":[{"type":"text","text":текст}]}},ensure_ascii=False)+"\n"
    п=subprocess.run(["/opt/node22/bin/claude","-p","--model","haiku","--effort","low","--tools","","--strict-mcp-config","--no-session-persistence","--input-format","stream-json","--output-format","stream-json","--verbose","--system-prompt","You write the code record of one clothing item. Return only JSON."],input=вхід,capture_output=True,text=True,timeout=600,cwd="/tmp/малий",env=dict(os.environ,CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for л in п.stdout.splitlines():
        try: о=json.loads(л)
        except Exception: continue
        if о.get("type")=="result":
            u=о.get("usage",{})
            return {"ід":і,"раз":н,"текст":о.get("result"),"вхід":u.get("input_tokens",0)+u.get("cache_creation_input_tokens",0)+u.get("cache_read_input_tokens",0),"кеш_читання":u.get("cache_read_input_tokens",0),"вихід":u.get("output_tokens"),"с":о.get("duration_ms")}
    return {"ід":і,"раз":н,"помилка":п.stderr[-300:]}
with ThreadPoolExecutor(6) as пул: рез=list(пул.map(виклик,[(і,н) for і in ids for н in (1,2)]))
json.dump(рез,open('/tmp/малий/код_двічі.json','w'),ensure_ascii=False)
print(len(ids), sum('текст' in р for р in рез), [р.get('помилка') for р in рез if 'помилка' in р][:2])
