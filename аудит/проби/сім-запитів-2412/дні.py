"""Сім затверджених запитів: що з її слів лягло в день. З теки джерела: python3 дні.py <повторів> <вихід.json> [номери]"""
import sys,os,json,subprocess,tempfile,concurrent.futures as cf
sys.path.insert(0,os.getcwd())
import conversation_tools as CT
from ядро import ситуація as ч1
З={1:("мені завтра в офіс, нічого особливого, але вже нудить від светра з джинсами. на вулиці десь нуль і мокро","дрес-коду нема, їду автобусом"),
2:("в суботу у подруги др в ресторані. хочу гарно, але щоб не виглядало ніби я три години збиралась. підбори не вдягну","ввечері, туди на таксі"),
3:("купила темно-сині прямі джинси і не знаю з чим їх носити. треба щоб в п'ятницю і на роботу, і потім одразу в кіно","холодно, але сухо"),
4:("кличуть на весілля в лютому, я там майже нікого не знаю. сукні якось не моє, і чорне не хочу","ресторан, з обіду до ночі"),
5:("їдемо на вихідні в карпати, не кататись, просто гуляти. обіцяють -8 і сніг. хочу щоб тепло, але не як капуста","гулятимемо по кілька годин"),
6:("в четвер співбесіда, айтішна компанія, сказали що в них вільно. костюм то занадто, а в чому на каву теж не піду","вранці, в офісі, надворі холодно"),
7:("все набридло, хочу щось нове на щодень. навіть не знаю що","зима, місто, багато ходжу пішки")}
i=CT.для_ядра({})
def мод(т):
    with tempfile.TemporaryDirectory() as d:
        r=subprocess.run(["claude","-p","--model","sonnet","--effort","low","--tools","","--strict-mcp-config","--no-session-persistence","--system-prompt","Answer exactly as the task asks.","--output-format","json"],input=т,capture_output=True,text=True,timeout=400,cwd=d,env={**os.environ,"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC":"1"})
    return json.loads(r.stdout)["result"]
def розм(x):
    н,повтор=x; репл,сит,ходи=[],None,[]
    for сл in З[н]:
        репл.append({"хто":"вона","текст":сл}); відп=None; сирі=[]
        г=ч1.хід({"репліки":репл,"ситуація":сит,"дата":"2026-12-24","модель":{"вихід":4000,"межа_повідомлень":476000},"інструменти":i})
        try:
            while True:
                з=г.send(відп) if відп else next(г)
                т=з.модель["messages"][0]["content"]; т=т if isinstance(т,str) else "".join(b.get("text","") for b in т)
                for _ in range(3):
                    try: в=мод(т); break
                    except Exception as e: в=""
                if "{" in в and "результат" not in з.ключ: в=в[в.index("{"):в.rindex("}")+1]
                сирі.append((з.ключ,в)); відп={"текст":в}
        except StopIteration as e: с,збій,ч=e.value
        ч=ч or {}; репл.append({"хто":"стилістка","текст":ч.get("reply") or "…"})
        сит=json.loads(json.dumps(с.в_json(),ensure_ascii=False,default=str))
        ходи.append({"слова":сл,"відповідь":ч.get("reply"),"need":ч.get("need"),"tool":ч.get("tool"),"збій":str(збій or ""),"сирі":сирі,"ситуація":сит,"картка":ч1.картка_сценарію(с,репл)})
    return {"запит":н,"повтор":повтор,"репліки":репл,"ходи":ходи}
if __name__=="__main__":
    N=int(sys.argv[1]); ном=[int(x) for x in sys.argv[3].split(",")] if len(sys.argv)>3 else list(З)
    with cf.ThreadPoolExecutor(4) as п: р=list(п.map(розм,[(н,k) for н in ном for k in range(N)]))
    json.dump(р,open(sys.argv[2],"w"),ensure_ascii=False,default=str)
