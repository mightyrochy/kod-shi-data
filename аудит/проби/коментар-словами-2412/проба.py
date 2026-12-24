"""Переклад коментаря до образу на живій моделі: python3 ../аудит/проби/коментар-словами-2412/проба.py х <повторів> (з теки `джерела`); модель — `claude -p` за підпискою."""
import sys,os,json,subprocess,tempfile,collections,concurrent.futures as cf
sys.path.insert(0,os.getcwd())
import мовний_шар as М
РЕЧІ=[dict(id="в1",назва="а",слот="верх",тип="блуза",колір="білий"),dict(id="н1",назва="б",слот="низ",тип="спідниця",колір="чорний"),dict(id="к1",назва="в",слот="взуття",тип="туфлі",колір="чорний"),dict(id="с1",назва="г",слот="сумка",тип="клатч",колір="срібний")]
ФР=["Мені не подобається клатч.","Колір мій, а спідницю я б носила й окремо, з джинсовою сорочкою.","Спідниця гарна, але носила б її з чимось іншим.","Туфлі не мої.","Взуття не моє, хочу без каблука і без принта.","Клатч зайвий.","Каблуки не для мене.","Не на такому високому підборі, до п'яти сантиметрів ще можна.","Без блиску, будь ласка.","Краще світле взуття.","Блуза нудна, решта супер.","Сюди б сумку через плече замість клатча.","Все подобається, але на роботу завтра так не піду.","Надворі буде слизько, туфлі не підійдуть."]
def одна(x):
    ф,н=x
    т=json.loads(М.мова(dict(вхід="verdict_comment",слова=ф,речі=РЕЧІ)))["промпт"]
    with tempfile.TemporaryDirectory() as d:
        r=subprocess.run(["claude","-p","--model","sonnet","--effort","low","--tools","","--strict-mcp-config","--no-session-persistence","--system-prompt","Answer exactly as the task asks.","--output-format","json"],input=т,capture_output=True,text=True,timeout=400,cwd=d,env={**os.environ,"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC":"1"})
    try:
        в=json.loads(r.stdout)["result"]; j=json.loads(М.мова(dict(вхід="verdict_comment",слова=ф,речі=РЕЧІ,відповідь_моделі=в)))
        return ф,len(т),json.dumps(j.get("внутрішня"),ensure_ascii=False,sort_keys=True),j.get("незнайомі")
    except Exception as e: return ф,len(т),repr(e),r.stdout[-200:]
рез=collections.defaultdict(collections.Counter)
with cf.ThreadPoolExecutor(4) as п:
    for ф,дов,в,н in п.map(одна,[(ф,н) for ф in ФР for н in range(int(sys.argv[2]))]): рез[ф][в+(" НЕЗН "+str(н) if н else "")]+=1
print("промпт",дов)
for ф in ФР:
    print("##",ф)
    for в,н in рез[ф].most_common(): print("  ",н,"×",в)
