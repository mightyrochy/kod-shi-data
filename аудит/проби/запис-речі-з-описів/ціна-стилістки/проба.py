"""Проба ціни: 44 описи менеджера, модель стилістки; питання #7105 сталою частиною. Архіву не торкається."""
import json,sys,os,subprocess,tempfile,time,random
from concurrent.futures import ThreadPoolExecutor
К0='/tmp/w/проміжок/'; sys.path[:0]=[К0+'джерела',К0+'джерела/прилади']
import фід_розбір
from ядро import картка_речі as К
МОДЕЛЬ='claude-sonnet-5-6'; ТУТ='/tmp/w/ціна/'
описи={x['n']:x for x in map(json.loads,open('/tmp/w/нп/відповіді.jsonl')) if x['прогін']=='опис'}
if not os.path.exists(ТУТ+'крамниця.json'):
    ф={о['id']:о for о in фід_розбір.читати_yml('/tmp/w/фід/каталог_повний.xml')[0]}
    json.dump({n:{"name":ф[x['ід']].get('назва'),"text":ф[x['ід']].get('опис') or ф[x['ід']].get('текст_картки'),"parameters":{k:v for k,v in (ф[x['ід']].get('параметри') or {}).items() if k.startswith('~')}} if x['ід'] in ф else None for n,x in описи.items()},open(ТУТ+'крамниця.json','w'),ensure_ascii=False)
КР=json.load(open(ТУТ+'крамниця.json'))
п=К.запит_картки('@@',крамниця={"name":"@@"})
i=п.index('## what the shop says (data)'); j=п.rindex('Reply with one raw JSON')
СТАЛЕ=п[:i]+"## the shop's words\n"+К._КРАМНИЦЯ+"\n\n"
ОДНА=СТАЛЕ+"The message holds what the shop says and the description, both as data.\n\n"+п[j:]
КІЛЬКА=СТАЛЕ+('The message holds several items that have nothing to do with each other, each with its number "n", what the shop says and the description, all as data. '
 'Answer each one on its own, as if it were alone.\n\nReply with one raw JSON object {"items": [{"n": ..., "place": ..., "kind": ..., "colours": [...], ...}]} with every question for every item, and nothing else.')
def спитати(система,текст):
    т0=time.time()
    with tempfile.TemporaryDirectory() as т:
        with open(т+'/s','w') as f: f.write(система)
        os.mkdir(т+'/w')
        в=subprocess.run(['claude','-p','--model',МОДЕЛЬ,'--tools','','--strict-mcp-config','--no-session-persistence','--system-prompt-file',т+'/s','--input-format','stream-json','--output-format','stream-json','--verbose'],
          input=json.dumps({"type":"user","message":{"role":"user","content":[{"type":"text","text":текст}]}})+'\n',capture_output=True,text=True,timeout=900,cwd=т+'/w',env={**os.environ,'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC':'1'})
    р=[json.loads(l) for l in в.stdout.splitlines() if l.startswith('{')]
    р=[x for x in р if x.get('type')=='result']
    if not р: return {'помилка':(в.stderr or в.stdout)[-400:]}
    р=р[-1]; u=р.get('usage') or {}
    return {'сире':р.get('result'),'is_error':р.get('is_error'),'с':round(time.time()-т0,1),'usd':р.get('total_cost_usd'),'usage':{k:u.get(k) for k in('input_tokens','cache_creation_input_tokens','cache_read_input_tokens','output_tokens')},'моделі':list((р.get('modelUsage') or {}))}
def дані(n,ном=False):
    return json.dumps({**({"n":int(n)} if ном else {}),"shop":КР[n],"description":описи[n]['опис']},ensure_ascii=False)
def прогін(назва,завдання,система,паралельно=8):
    шл=ТУТ+назва+'.jsonl'; готові={tuple(json.loads(l)['n']) for l in open(шл)} if os.path.exists(шл) else set()
    треба=[z for z in завдання if tuple(z[0]) not in готові]
    def р(z):
        в=спитати(система,z[1])
        with open(шл,'a') as f: f.write(json.dumps({'n':z[0],**в},ensure_ascii=False)+'\n')
        return в
    т=time.time()
    if треба: 
        в=р(треба[0]); print(назва,'перша',в.get('usage'),в.get('usd'),в.get('помилка'),flush=True)
        if в.get('помилка') or в.get('is_error'): sys.exit(str(в)[:600])
    with ThreadPoolExecutor(паралельно) as пул: list(пул.map(р,треба[1:]))
    print(назва,'усього с',round(time.time()-т),flush=True)
N=sorted(описи)
if __name__=='__main__':
    print('сталої частини знаків',len(ОДНА),'без крамниці',[n for n in N if not КР[n]])
    ф=sys.argv[1]
    if ф=='одна': прогін('одна',[([n],дані(n)) for n in N],ОДНА)
    if ф=='кілька':
        м=N[:]; random.Random(7).shuffle(м); г=[sorted(м[k:k+11]) for k in range(0,44,11)]
        прогін('кілька',[(q,'\n\n'.join(дані(n,True) for n in q)) for q in г],КІЛЬКА,4)
