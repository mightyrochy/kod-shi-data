"""Розмова над готовим образом: DAYS=<дні.json> розмова.py <образи.json> <сцени.json> <вихід.json> [повторів]. Сцена: {"образ": номер запиту, "слова": [репліки]}"""
import sys,os,json,copy,traceback,concurrent.futures as cf
sys.path.insert(0,os.getcwd()); ТУТ=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(ТУТ,"..","сім-запитів-2412"))
import збір as zbir; from дні import мод
import conversation_tools as CT
from ядро import протокол
зам=zbir.замок
def текст(з):
    т=з["модель"]["messages"][0]["content"]
    return т if isinstance(т,str) else "".join(b.get("text","") for b in т)
import base64,subprocess,tempfile
ФОТО={"ф1":os.environ.get("PHOTO1",""),"ф2":os.environ.get("PHOTO2","")}
def мод_з(з):
    т=з["модель"]["messages"][0]["content"]
    if isinstance(т,str) or not any(b.get("type")=="image" for b in т): return мод(текст(з))
    бл=[{"type":"image","source":{"type":"base64","media_type":"image/jpeg","data":base64.b64encode(open(ФОТО[b["фото"]],"rb").read()).decode()}} if b.get("type")=="image" else {"type":"text","text":b["text"]} for b in т]
    with tempfile.TemporaryDirectory() as d:
        r=subprocess.run(["claude","-p","--model","sonnet","--effort","low","--tools","","--strict-mcp-config","--no-session-persistence","--system-prompt","Answer exactly as the task asks.","--input-format","stream-json","--output-format","stream-json","--verbose"],input=json.dumps({"type":"user","message":{"role":"user","content":бл}})+"\n",capture_output=True,text=True,timeout=400,cwd=d,env={**os.environ,"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC":"1"})
    return next(json.loads(l)["result"] for l in r.stdout.splitlines()[::-1] if '"type":"result"' in l)
def вести(о,обміни):
    while not о.get("кінець") and о.get("запити"):
        з=о["запити"][0]; т=текст(з); в=мод_з(з); обміни.append({"ключ":з["ключ"],"вид":з["вид"],"запит":т,"відповідь":в})
        with зам: о=протокол.відповідь(з["сесія"],з["ключ"],{"текст":в})
    return о
def рядок(р,поз):
    виг=bool(р.get("вигадана") or р.get("без_каталогу"))
    return {"ід":f"{поз}·{р['ід']}","річ":"" if виг else р["ід"],"вигадана":виг or bool(р.get("її")),"образ":поз+1,**({} if виг else {"url":р.get("url"),"image":(р.get("фото") or [None])[0],"hue":р.get("барва")}),"слот":р["слот"],"назва":р.get("назва") or "","деталі":""}
def екран(к,попередня):
    ряд=[{**рядок(р,0),"перед_нею":True,**({"лише":"new_looks"} if р.get("її") else {"лише":"remove"} if (р.get("без_каталогу") or р.get("вид_доповнення")) else {}),**({"повернути":True} if попередня else {}),**({"ціна":р.get("ціна")} if ЦІНА and р.get("ціна") else {})} for р in к["речі"]]
    return {"збережені":[],"гардероб":[],"день_образу":к["запис_заміни"]["ситуація"],"дії_речей":[],"екрани":[],"образи":[],"палітра":None,"на_екрані":ряд,"останні_образи":[],"знайдене":[],"профілі":[]}
ЦІНА=True
def нове(а): return {k:а[k] for k in("record","max_price") if а.get(k)} or None
def сцена(а):
    сц,о,д,п=а; к=copy.deepcopy(о["картка"]); вх=о["вх"]; було=None; ходи=[]
    репл=copy.deepcopy(д["репліки"]) if "репліки" in д else [р for х in д["ходи"] for р in ({"хто":"вона","текст":х["вона"]},{"хто":"стилістка","текст":х["відповідь"]})]
    сит=вх["ситуація"]; ім=f"{сц['образ']}-{п}-{abs(hash(json.dumps(сц)))}"; знайдене=[]
    try:
        for сл in сц["слова"]:
            репл.append({"хто":"вона","текст":сл,**({"фото":[сц["фото"]]} if сц.get("фото") and сл==сц["слова"][0] else {})}); обм=[]
            ек=екран(к,було); ек["знайдене"]=знайдене
            ввід={"розмова":ім,"репліки":репл,"ситуація":сит,"дата":"2026-12-24","модель":{"вихід":4000,"межа_повідомлень":476000},"інструменти":CT.для_ядра(ек),"профіль":вх["профіль"],"каталог":вх["каталог"],"довідка":{"довідка":"","стан":{}}}
            with зам: r=протокол.розмова(ввід)
            r=вести(r,обм); в=r.get("відповідь") or {}; хід={"вона":сл,"відповідь":в.get("reply"),"need":в.get("need"),"tool":в.get("tool"),"картка":в.get("результат") or {к1:v for к1,v in в.items() if к1 not in("reply","need","tool")},"збій":r.get("збій"),"склад_до":[(x["слот"],x["назва"],x.get("ціна")) for x in к["речі"]]}
            до=сит; сит=r.get("ситуація") or сит
            хід["зміна_дня"]={k:v for k,v in (сит.get("сказала") or {}).items() if v!=(до.get("сказала") or {}).get(k)}
            т=в.get("tool") or {}
            for в2 in [*((хід["картка"] or {}).get("варіанти") or []),*((хід["картка"] or {}).get("названі") or [])]:
                знайдене=[*знайдене,{"ід":str(len(знайдене)+1),"річ":в2["id"],"назва":в2["назва"],"ціна":в2.get("ціна")}]
            if т.get("name")=="change_look":
                ар=т["args"]; ід=str(ар["item"]).split("·",1)[1]
                if ар.get("action")=="undo": хід["зміна"]="повернуто" if було else "нема куди"; к,було=(було or к),None
                else:
                    ввід={"запис":к["запис_заміни"],"розмова":ім,"позиція":0,"прибрати":ід,"сід":вх["сід"],"слова":ар.get("wish"),"слот_нової":ар.get("slot"),"зняти":ар.get("action")=="remove","додати":ар.get("action")=="add",**({"саме":т["річ"]} if т.get("річ") else {}),"нове":нове(ар),"ще":[{"прибрати":str(з["item"]).split("·",1)[1],"зняти":з.get("action")=="remove","додати":з.get("action")=="add","слот_нової":з.get("slot"),"нове":нове(з)} for з in ар.get("also") or []],"не_ця":[],"профіль":вх["профіль"],"каталог":вх["каталог"] if к.get("рука",1)<3 or (т.get("річ") or {}).get("каталог") else [],"модель":вх["модель"],"речі_картки":к["речі"],"гардероб":[]}
                    with зам: r=протокол.заміна(ввід)
                    r=вести(r,обм)
                    if r.get("картки"): було,к=к,r["картки"][0]; хід["зміна"]="так"
                    else: хід["зміна"]=r.get("збій") or r.get("відмови")
                    хід["звіт"]=r.get("звіт"); хід["не_змінено"]=(r["картки"][0]["запис_заміни"].get("не_змінено") if r.get("картки") else None)
                хід["склад_після"]=[(x["слот"],x["назва"],x.get("ціна"),x["ід"]) for x in к["речі"]]; хід["речення"]=к.get("речення")
            хід["обміни"]=обм; ходи.append(хід); репл.append({"хто":"стилістка","текст":в.get("reply") or "…"})
    except Exception: ходи.append({"виняток":traceback.format_exc()[-1500:]})
    return {**сц,"повтор":п,"ходи":ходи}
def друк(р):
    for с in р:
        print(f"\n===== образ {с['образ']} · {с['повтор']}")
        for х in с["ходи"]:
            if "виняток" in х: print("ВИНЯТОК",х["виняток"]); continue
            print("ВОНА:",х["вона"]); print("  СТ:",х["відповідь"]); print("  need",х["need"],"| tool",json.dumps(х["tool"],ensure_ascii=False)[:500],"| виклики",[(о['ключ'],len(о['запит'])) for о in х['обміни']])
            if х.get("збій"): print("  ЗБІЙ",str(х["збій"])[:300])
            if х["зміна_дня"]: print("  ДЕНЬ+",json.dumps({k:(v.get('значення'),v.get('межі'),v.get('уривок')) if isinstance(v,dict) else v for k,v in х["зміна_дня"].items() if k!='опис_дня'},ensure_ascii=False)[:400])
            if "зміна" in х:
                print("  ЗМІНА:",str(х["зміна"])[:400]); до={(a,b) for a,b,_ in х["склад_до"]}; п={(a,b) for a,b,_,_ in х.get("склад_після",[])}; print("   знято",до-п,"нове",[x for x in х.get("склад_після",[]) if (x[0],x[1]) not in до])
if __name__=="__main__":
    об={р["запит"]:р for р in json.load(open(sys.argv[1])) if р.get("картка")}; дні={}
    for д in json.load(open(os.environ["DAYS"])): дні.setdefault(д["запит"],д)
    N=int(sys.argv[4]) if len(sys.argv)>4 else 1
    роб=[(с,об[с["образ"]],дні[с["образ"]],п) for с in json.load(open(sys.argv[2])) for п in range(N)]
    with cf.ThreadPoolExecutor(5) as п: р=list(п.map(сцена,роб))
    json.dump(р,open(sys.argv[3],"w"),ensure_ascii=False,default=str); друк(р)
