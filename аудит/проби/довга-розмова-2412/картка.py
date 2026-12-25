import sys,os,json,subprocess,tempfile,collections,concurrent.futures as cf
sys.path.insert(0,os.getcwd())
import conversation_tools as CT
from ядро import ситуація as ч1
ФР=["Завтра на роботу, плюс шість і вітер.","Сьогодні плюс десять, сиро, і я на велосипеді з малим.","Ну і ще хочу якусь прикрасу, тільки не золото, срібло ношу.",
"В суботу весілля подруги, свекруха теж буде, а вона любить робити зауваження.","До речі минулого разу мама сказала що я в чорному як на похороні, тому чорне не хочу.",
"Слухай, а якщо не сукня, а костюм? Теж добре буде.","Йду на батьківські збори, потім заскочу в магазин, руки будуть зайняті пакетами.","Хрестини похресниці, у мами вдома взуття знімаємо.",
"На вулиці десь мінус три, сніг обіцяють, а я мерзну завжди.","Завтра співбесіда в банк, дуже нервую, хочу виглядати впевнено.","Концерт на стадіоні, стоятимемо години три, рюкзак не пустять.","Їдемо до Львова на вихідні, багато ходити, в готелі прасувати нема чим."]
i=CT.для_ядра({})
def одна(x):
    ф,_=x; р=[{"хто":"вона","текст":ф}]
    г=ч1.хід({"репліки":р,"ситуація":None,"дата":"2026-12-24","модель":{"вихід":4000,"межа_повідомлень":476000},"інструменти":i}); відп=None
    try:
        while True:
            з=г.send(відп) if відп else next(г)
            т=з.модель["messages"][0]["content"]; т=т if isinstance(т,str) else "".join(b.get("text","") for b in т)
            with tempfile.TemporaryDirectory() as d:
                r=subprocess.run(["claude","-p","--model","sonnet","--effort","low","--tools","","--strict-mcp-config","--no-session-persistence","--system-prompt","Answer exactly as the task asks.","--output-format","json"],input=т,capture_output=True,text=True,timeout=400,cwd=d,env={**os.environ,"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC":"1"})
            в=json.loads(r.stdout)["result"]
            if "{" in в and "результат" not in з.ключ: в=в[в.index("{"):в.rindex("}")+1]
            відп={"текст":в}
    except StopIteration as e: с,збій,ч=e.value
    except Exception as e: return ф,repr(e),"",""
    к=ч1.картка_сценарію(с,р); о=с.сказала["опис_дня"].значення
    return ф,к["не_записано"],[(x["про"],x["текст"],x["уривок"]) for x in (о if о!="невідомо" else ())],[x["поле"].split(":")[0]+"«"+str(x["уривок"])+"»" for x in к["рядки"]]
N=int(sys.argv[1]); рез=collections.defaultdict(list)
with cf.ThreadPoolExecutor(4) as п:
    for ф,*r in п.map(одна,[(ф,н) for ф in ФР for н in range(N)]): рез[ф].append(r)
for ф in ФР:
    print("##",ф)
    for a,b,c in рез[ф]:
        print("  ТВОЇМИ СЛОВАМИ:",a); 
        for x in b: print("      ",*x,sep=" | ")
        print("      поля:",c)
