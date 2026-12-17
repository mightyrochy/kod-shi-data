import json,glob,itertools
from collections import Counter
from ядро import запис
from ядро.записи_речей import записи
from ядро.поняття import НЕВІДОМО
з=записи()
оп={}
for f in glob.glob('/tmp/в60/опис_*.json'):
    for r in json.load(open(f)): оп[r['id']]=r
рез=[р for р in json.load(open('/tmp/малий/три_кроки.json')) if р['крок']==3]+json.load(open('/tmp/малий/код_ще4.json'))
код={}
for р in рез:
    код.setdefault(р['ід'],{})[р['раз']]=запис.з_опису(оп[р['ід']]['description'], р['текст'], з[р['ід']]['місце'])['код']
def прості(к):
    return {п:в for п,в in к.items() if "коди" in запис.ПОЛЯ.get(п,{}).get("значення",{}) and запис.ПОЛЯ[п].get("кратність")!="кілька"}
def ключ(в): return json.dumps(в,sort_keys=True,ensure_ascii=False)
def кандидати(в):
    if isinstance(в,dict) and "не_певний" in в: return set(ключ(x) for x in в["не_певний"])
    if isinstance(в,str) and "–" in в: return set(ключ(x) for x in в.split("–"))
    return {ключ(в)}
def ансамбль(записи_, поле):
    знач=[р.get(поле, НЕВІДОМО) for р in записи_]
    c=Counter(ключ(в) for в in знач)
    в,н=c.most_common(1)[0]
    if н>=2: return json.loads(в)
    різні=[json.loads(x) for x in c]
    return {"не_певний": різні}
def порівняти(a,b):
    if ключ(a)==ключ(b): return "той самий"
    if кандидати(a)&кандидати(b): return "сумісний"
    if НЕВІДОМО in (a,b): return "відоме/невідомо"
    return "різний"
одиничні=Counter(); анс=Counter()
for і,р in код.items():
    if len(р)<6: continue
    поля=set().union(*(прості(х) for х in р.values()))
    for п in поля:
        for a,b in itertools.combinations(range(1,7),2):
            x,y=р[a].get(п,НЕВІДОМО),р[b].get(п,НЕВІДОМО)
            if x==НЕВІДОМО and y==НЕВІДОМО: continue
            одиничні[порівняти(x,y)]+=1/15
        A=ансамбль([р[1],р[2],р[3]],п); B=ансамбль([р[4],р[5],р[6]],п)
        if A==НЕВІДОМО and B==НЕВІДОМО: continue
        анс[порівняти(A,B)]+=1
def частки(c):
    t=sum(c.values()); return {k:f"{v/t:.0%}" for k,v in c.most_common()}, round(t)
print('один виклик проти одного:', частки(одиничні))
print('три проти трьох (більшість, інакше «між»):', частки(анс))
пп=Counter(); всі=Counter()
for і,р in код.items():
    if len(р)<6: continue
    поля=set().union(*(прості(х) for х in р.values()))
    for п in поля:
        vals=[ключ(р[k].get(п,НЕВІДОМО)) for k in range(1,7)]
        if all(v==ключ(НЕВІДОМО) for v in vals): continue
        всі[п]+=1
        if len(set(vals))>1: пп[п]+=1
print(sorted(((п,пп[п],всі[п]) for п in пп), key=lambda x:-x[1])[:25])
і=next(iter(код)); р=код[і]
for п in ('structure','drape','sheerness','thickness','fit','surface_prominence'):
    print(п,[р[k].get(п) for k in range(1,7)])
print(оп[і]['description'][:900])
from ядро.договір_розмови import ЧАСТИНИ_ЗАПИСУ
одн=Counter(); анс2=Counter()
for і,р in код.items():
    if len(р)<6: continue
    місце=з[і]['місце']; правил=set(запис.поля_правил(місце))|set(ЧАСТИНИ_ЗАПИСУ)
    поля=(set().union(*(прості(х) for х in р.values())) & правил) - {"dressiness","warmth"}
    for п in поля:
        for a,b in itertools.combinations(range(1,7),2):
            x,y=р[a].get(п,НЕВІДОМО),р[b].get(п,НЕВІДОМО)
            if x==НЕВІДОМО and y==НЕВІДОМО: continue
            одн[порівняти(x,y)]+=1/15
        A=ансамбль([р[1],р[2],р[3]],п); B=ансамбль([р[4],р[5],р[6]],п)
        if A==НЕВІДОМО and B==НЕВІДОМО: continue
        анс2[порівняти(A,B)]+=1
print('ПОЛЯ ПРАВИЛ І ЇЇ СЛІВ (без ошатності й тепла з кроку 1): один проти одного', частки(одн), '; три проти трьох', частки(анс2))
