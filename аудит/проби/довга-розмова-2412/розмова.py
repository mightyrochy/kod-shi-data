import sys,os,json,subprocess,tempfile
sys.path.insert(0,os.getcwd())
import conversation_tools as CT
from ядро import ситуація as ч1
режим,файл=sys.argv[1],sys.argv[2]
СЦ=json.load(open(файл,encoding="utf-8"))
вих=open(f"/tmp/довга-{режим}-{os.path.basename(файл)}.txt","w",encoding="utf-8")
def p(*a): print(*a,file=вих,flush=True)
def модель(т):
    for _ in range(2):
        with tempfile.TemporaryDirectory() as d:
            r=subprocess.run(["claude","-p","--model","sonnet","--effort","low","--tools","","--strict-mcp-config","--no-session-persistence","--system-prompt","Answer exactly as the task asks.","--output-format","json"],input=т,capture_output=True,text=True,timeout=400,cwd=d,env={**os.environ,"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC":"1"})
        try: return json.loads(r.stdout)["result"]
        except Exception as e: p("!!",repr(e),r.stdout[-300:],r.stderr[-300:])
    return ""
репліки,сит,було=[],None,{}
інстр=CT.для_ядра({})
мод={"вихід":4000,"межа_повідомлень":476000}
if режим!="повне": мод.update(вікно=int(режим),джерело_вікна="model_docs")
for н,сл in enumerate(СЦ,1):
    репліки.append({"хто":"вона","текст":сл})
    г=ч1.хід({"репліки":репліки,"ситуація":сит,"дата":"2026-12-24","модель":мод,"інструменти":інстр})
    p(f"\n=== {н}. ВОНА: {сл}")
    відп=None
    try:
        while True:
            з=г.send(відп) if відп is not None else next(г)
            т=з.модель["messages"][0]["content"]; т=т if isinstance(т,str) else "".join(b.get("text","") for b in т)
            в=модель(т)
            if з.вид=="зведення": p("  [ЗВЕДЕННЯ]",в)
            else:
                m=json.loads(т) if т.startswith("{") else {}
                p(f"  [{з.ключ}] {len(т)} зн., реплік у вікні {len(m.get('conversation',()))}, повтор {json.dumps(m.get('retry',{}).get('rejected'),ensure_ascii=False)}")
                try: в=в[в.index("{"):в.rindex("}")+1] if з.ключ.startswith("розмова") and "результат" not in з.ключ else в
                except ValueError: pass
            відп={"текст":в}
    except StopIteration as e: с,збій,част=e.value
    if збій: p("  ЗБІЙ",збій)
    част=част or {}
    p("  СТИЛІСТКА:",част.get("reply")); p("  need",част.get("need"),"tool",json.dumps(част.get("tool"),ensure_ascii=False,default=str))
    репліки.append({"хто":"стилістка","текст":част.get("reply") or "…"})
    сит=json.loads(json.dumps(с.в_json(),ensure_ascii=False,default=str))
    for к,ф in с.сказала.items():
        if not hasattr(ф,'значення'): continue
        з=json.dumps(ф.значення,ensure_ascii=False,default=str)
        if було.get(к)!=з:
            if з!='"невідомо"' or к in було: p(f"   ~ {к}: {з}  «{ф.уривок if not isinstance(ф.уривок,(list,tuple,dict)) else json.dumps(ф.уривок,ensure_ascii=False,default=str)}»")
            було[к]=з
    if с.не_прийнято: p("   НЕ ПРИЙНЯТО",с.не_прийнято)
json.dump({"с":сит,"р":репліки},open(вих.name+".json","w"),ensure_ascii=False)
p("\nКАРТКА",json.dumps(ч1.картка_сценарію(с,репліки),ensure_ascii=False,indent=1,default=str))
