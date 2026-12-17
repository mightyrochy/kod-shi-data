import json,glob,itertools,sys
sys.argv=['x']
exec(open('/tmp/малий/згода.py').read().split("одиничні=Counter()")[0])
рез=json.load(open('/tmp/малий/код_high.json'))
кодh={}
for р in рез: кодh.setdefault(р['ід'],{})[р['раз']]=запис.з_опису(оп[р['ід']]['description'], р['текст'], з[р['ід']]['місце'])['код']
from ядро.договір_розмови import ЧАСТИНИ_ЗАПИСУ
c=Counter(); cr=Counter()
for і,р in кодh.items():
    правил=set(запис.поля_правил(з[і]['місце']))|set(ЧАСТИНИ_ЗАПИСУ)
    for п in set(прості(р[11]))|set(прості(р[12])):
        x,y=р[11].get(п,НЕВІДОМО),р[12].get(п,НЕВІДОМО)
        if x==НЕВІДОМО and y==НЕВІДОМО: continue
        c[порівняти(x,y)]+=1
        if п in правил and п not in ("dressiness","warmth"): cr[порівняти(x,y)]+=1
def частки(c):
    t=sum(c.values()); return {k:f"{v/t:.0%}" for k,v in c.most_common()}, round(t)
print("effort high, усі прості:", частки(c)); print('effort high, поля правил:', частки(cr))
