# Крок 3 з ЧАС.md: `python3.12.1 час_кроки.py <архів|гілка> <чисто|профіль>` — повтор викликів у CPython із часом кроків.
import sys,os,json,time,cProfile,pstats,importlib,functools
бік,режим=sys.argv[1],sys.argv[2]; корінь=f"/tmp/роб/проф/вантаж-{бік}"
sys.path.insert(0,корінь); os.chdir(корінь)
import bridge
from ядро import готовий_каталог as г
дані=open(f"/tmp/збірка-{бік}/каталог_прочитаний.bin","rb").read(); г.прийняти(дані,*г.підпис(дані))
КРОКИ={"збір пулу":[("ядро.пул","зібрати")],"запит складання":[("ядро.запит","запит")],"суд":[("ядро.суд","судити")],"картка":[("ядро.картка","зібрати"),("ядро.протокол","_картка_до_показу")]}
стек=["решта"]; час={}; проф={}; від=[0]
def перемкнути(дія,крок=None):
    т=time.perf_counter(); поточний=стек[-1]
    if режим=="профіль": проф.setdefault(поточний,cProfile.Profile()).disable()
    час[поточний]=час.get(поточний,0)+т-від[0]
    стек.append(крок) if дія=="вхід" else стек.pop()
    if режим=="профіль": проф.setdefault(стек[-1],cProfile.Profile()).enable()
    від[0]=time.perf_counter()
def обгорнути(к,ф):
    @functools.wraps(ф)
    def в(*а,**кв):
        перемкнути("вхід",к)
        try: return ф(*а,**кв)
        finally: перемкнути("вихід")
    return в
for к,пари in КРОКИ.items():
    for м,ім in пари:
        ф=getattr(importlib.import_module(м),ім); н=обгорнути(к,ф)
        for мод in list(sys.modules.values()):
            if getattr(мод,ім,None) is ф: setattr(мод,ім,н)
        setattr(sys.modules[м],ім,н); ОБГОРТКИ=globals().setdefault("ОБГОРТКИ",[]); ОБГОРТКИ.append((ф,н,ім))
сесії={}; n=0
for л in open(f"/tmp/роб/проф/{бік}/виклики.jsonl"):
    з=json.loads(л); р=з["р"]
    for а,б_ in сесії.items(): р=р.replace(а,б_)
    for ф,н,ім in ОБГОРТКИ:   # модулі, завантажені вже під час викликів
        for мод in list(sys.modules.values()):
            if getattr(мод,ім,None) is ф: setattr(мод,ім,н)
    від[0]=time.perf_counter()
    if режим=="профіль": проф.setdefault("решта",cProfile.Profile()).enable()
    вих=bridge.виклик(з["ім"],р)
    if режим=="профіль": проф["решта"].disable()
    час["решта"]=час.get("решта",0)+time.perf_counter()-від[0]
    n+=len(вих)==len(з["в"]); 
    старе=json.loads(з["в"])
    if isinstance(старе,dict) and старе.get("сесія"): сесії[старе["сесія"]]=json.loads(вих).get("сесія")
топ={}
if режим=="профіль":
    for к,п in проф.items():
        s=pstats.Stats(п).stats
        def назва(f): return (f[0].split(f'вантаж-{бік}/')[-1] if 'вантаж-' in f[0] else f[0].rsplit('/',1)[-1])+":"+f[2]
        топ[к]=[(назва(k),round(v[2],2),v[1]) for k,v in sorted(s.items(),key=lambda x:-x[1][2])[:5]]
print(json.dumps({"час":час,"топ":топ,"збіг":n},ensure_ascii=False))
