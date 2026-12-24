"""Одна її відмова різними словами → як її записала жива модель і скільки речей каталогу проб вона знімає.

З теки `джерела`: python3 ../аудит/проби/відмови-словами-2412/проба.py <повторів> [ключі через кому]
Модель — `claude -p` за підпискою. Три числа в кінці рядка: певно · на межі · не знаємо (із 329 речей).
"""
import sys,os,json,gzip,subprocess,tempfile,collections,concurrent.futures as cf
sys.path.insert(0,os.getcwd())
from ядро import ситуація as ч1, умови_речі as у
from читання_запису import зі_збереженого
ФР={
"прозоре1":"Нічого прозорого.","прозоре2":"Не хочу, щоб просвічувало.",
"обтисле1":"Нічого обтислого.","обтисле2":"Облягаючого не ношу.","обтисле3":"Щоб нічого не обтягувало живіт.",
"блиск1":"Без блиску.","блиск2":"Нічого блискучого.","блиск3":"Без блискіток.",
"виріз":"Без глибокого декольте.","міні":"Міні не ношу.","рукав":"Без рукавів не хочу.","плечі":"Плечі мають бути закриті.",
"принт":"Без принтів.","яскраве":"Нічого яскравого.","шкіра":"Без шкіри.","підбор1":"Без підборів.","підбор2":"Каблуки не для мене.","підбор3":"Не на високих підборах.","носок":"Без відкритих носків.","коротке":"Нічого коротшого за коліно."}
Z=[(i,зі_збереженого(з)) for i,з in (r for r in (json.loads(l) for l in gzip.open("ядро/тести/фікстури/каталог_проб/джерела/каталог_записи_таблиці.jsonl.gz","rt")) if isinstance(r,list) and len(r)==2 and isinstance(r[1],dict))]
from ядро import відмови
def одна(к,н):
    г=ч1.хід({"репліки":[{"хто":"вона","текст":"Завтра в театр увечері. "+ФР[к]}],"ситуація":None,"дата":"2026-12-24","модель":None,"екран":{}})
    т=next(г).модель["messages"][0]["content"]
    т=т if isinstance(т,str) else "".join(b.get("text","") for b in т)
    with tempfile.TemporaryDirectory() as d:
        r=subprocess.run(["claude","-p","--model","sonnet","--effort","low","--tools","","--strict-mcp-config","--no-session-persistence","--system-prompt","Answer exactly as the task asks.","--output-format","json"],input=т,capture_output=True,text=True,timeout=400,cwd=d,env={**os.environ,"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC":"1"})
    try:
        в=json.loads(r.stdout)["result"]; в=в[в.index("{"):в.rindex("}")+1]; j=json.loads(в)
        try: г.send({"текст":в}); return к,None,"ЩЕ ЗАПИТ",""
        except StopIteration as e: с,збій,_=e.value
        м=с.сказала["відмови"].значення; б=с.сказала["бажання"].значення
        return к,м,str(збій or ""),json.dumps(б,ensure_ascii=False,default=str)
    except Exception as e: return к,None,repr(e)+r.stdout[-200:],""
N=int(sys.argv[1]); ключі=sys.argv[2].split(",") if len(sys.argv)>2 else list(ФР)
рез=collections.defaultdict(list)
with cf.ThreadPoolExecutor(4) as п:
    for к,м,з,б in п.map(lambda x: одна(*x),[(к,н) for к in ключі for н in range(N)]): рез[к].append((м,з,б))
for к in ключі:
    print("##",ФР[к])
    for м,з,б in рез[к]:
        л=collections.Counter()
        if isinstance(м,dict):
            for i,р in Z:
                л[max((у.порушує(р,меж,зн[0] if isinstance(зн,(list,tuple)) else зн) for _,меж,зн in відмови.умови(м)),default=у.Збіг.НІ).name]+=1
        print("   ",json.dumps(м,ensure_ascii=False,default=str) if isinstance(м,dict) else м,"| бажання",б,"|",з,"|",л["ТАК"],л["МЕЖА"],л["НЕ_ЗНАЄМО"],flush=True)
