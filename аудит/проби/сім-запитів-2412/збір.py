"""Збір образів живцем за днями дні.py: python3 збір.py <дні.json> <вихід.json> [номери] (з дерева з каталогом проб /джерела)"""
import sys,os,json,threading,time,concurrent.futures as cf
sys.path.insert(0,os.getcwd()); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from дні import мод
from ядро import протокол
марта={"стать":"ж","skin":["#d5977e","#eec4b1","#ba8e73"],"hair":["#624a3a"],"eyes":"#5a4030","ring":"#3a2a22","мірки":{"плечі":104,"груди":92,"талія":74,"стегна":100,"зріст":168}}
замок=threading.Lock()
def збір(д):
    сит=д["ходи"][-1]["ситуація"]; обміни=[]
    вх={"розмова":f"р{д['запит']}-{д['повтор']}","сід":7+д["повтор"],"дата":"2026-12-24","ситуація":сит,"профіль":марта,"каталог":КАТ,"модель":{"вихід":8000,"межа_повідомлень":476000,"мова_картки":"uk"}}
    with замок: о=протокол.почати(вх)
    черга=list(о["запити"]); картка=None; збій=о.get("збій"); звіт=list(о.get("звіт") or [])
    while черга and картка is None:
        з=черга.pop(0)
        if з.get("рука") not in (0,1,None): continue
        т=з["модель"]["messages"][0]["content"]; т=т if isinstance(т,str) else "".join(b.get("text","") for b in т)
        в=None
        for _ in range(2):
            try: в=мод(т); break
            except Exception as e: err=repr(e)
        обміни.append({"ключ":з["ключ"],"вид":з["вид"],"запит":т,"відповідь":в})
        with замок: о=протокол.відповідь(з["сесія"],з["ключ"],{"текст":в} if в else {"збій":{"вид":"інше","що":err}})
        черга+=o if (o:=o_z(о)) else []
        for к in о.get("картки") or []:
            if к.get("рука")==1: картка=к
        звіт+=о.get("звіт") or []
    return {"запит":д["запит"],"повтор":д["повтор"],"картка":картка,"збій":збій,"звіт":звіт,"обміни":обміни}
def o_z(о): return list(о.get("запити") or [])
if __name__=="__main__":
    КАТ="каталог_повний.xml"
    дні=json.load(open(sys.argv[1])); ном=[int(x) for x in sys.argv[3].split(",")] if len(sys.argv)>3 else None
    дні=[д for д in дні if not ном or д["запит"] in ном]
    with cf.ThreadPoolExecutor(4) as п: р=list(п.map(збір,дні))
    json.dump(р,open(sys.argv[2],"w"),ensure_ascii=False,default=str)
