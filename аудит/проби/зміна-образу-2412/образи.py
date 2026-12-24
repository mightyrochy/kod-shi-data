"""Перший образ дня (рука 1) карткою з записом заміни: RUKA=1 образи.py <дні.json> <вихід.json> <номери>; моделі — живі."""
import sys,os,json,concurrent.futures as cf
sys.path.insert(0,os.getcwd()); ТУТ=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(ТУТ,"..","сім-запитів-2412"))
import збір as zbir; from дні import мод
from ядро import протокол
РУКА=int(os.environ.get("RUKA","1")); зам=zbir.замок
def збір(д):
    вх={"розмова":f"р{д['запит']}-{д['повтор']}","сід":7+д["повтор"],"дата":"2026-12-24","ситуація":д["ходи"][-1]["ситуація"],"профіль":zbir.марта,"каталог":"каталог_повний.xml","модель":{"вихід":8000,"межа_повідомлень":476000,"мова_картки":"uk"}}
    with зам: о=протокол.почати(вх,поступово=True)
    черга=list(о["запити"]); сес=о["сесія"]
    while True:
        for к in о.get("картки") or []:
            if к.get("рука")==РУКА: return {"запит":д["запит"],"повтор":д["повтор"],"вх":вх,"картка":к}
        свої=[з for з in черга if з.get("рука") in (0,РУКА,None)]
        if свої:
            з=свої[0]; черга.remove(з)
            т=з["модель"]["messages"][0]["content"]; т=т if isinstance(т,str) else "".join(b.get("text","") for b in т)
            в=мод(т)
            with зам: о=протокол.відповідь(з["сесія"],з["ключ"],{"текст":в})
        else:
            with зам: о=протокол.наступна_рука(сес)
            if not о["запити"] and not о.get("ще_руки") and not о.get("картки"): return {"запит":д["запит"],"повтор":д["повтор"],"збій":о}
        черга+=о.get("запити") or []
if __name__=="__main__":
    ном=[int(x) for x in sys.argv[3].split(",")]; бачені=set(); дні=[]
    for д in json.load(open(sys.argv[1])):
        if д["запит"] in ном and д["запит"] not in бачені: бачені.add(д["запит"]); дні.append(д)
    with cf.ThreadPoolExecutor(4) as п: json.dump(list(п.map(збір,дні)),open(sys.argv[2],"w"),ensure_ascii=False,default=str)
