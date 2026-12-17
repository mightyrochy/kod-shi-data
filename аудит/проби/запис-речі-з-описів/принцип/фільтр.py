exec(open('/tmp/малий/згода.py').read().split("одиничні=Counter()")[0])
def частки(c):
    t=sum(c.values()); return {k:f"{v/t:.0%}" for k,v in c.most_common()}, round(t)
from ядро.договір_розмови import ЧАСТИНИ_ЗАПИСУ
def одностайно(записи_, поле):
    знач=[р.get(поле, НЕВІДОМО) for р in записи_]
    ks=[ключ(в) for в in знач]
    if len(set(ks))==1: return знач[0]
    відомі=[json.loads(k) for k in dict.fromkeys(ks) if json.loads(k)!=НЕВІДОМО]
    if not відомі: return НЕВІДОМО
    return відомі[0] if len(відомі)==1 else {"не_певний": відомі}
c=Counter(); рішучих=Counter()
for і,р in код.items():
    if len(р)<6: continue
    правил=(set(запис.поля_правил(з[і]['місце']))|set(ЧАСТИНИ_ЗАПИСУ))-{"dressiness","warmth"}
    поля=set().union(*(прості(х) for х in р.values())) & правил
    for п in поля:
        A=одностайно([р[1],р[2],р[3]],п); B=одностайно([р[4],р[5],р[6]],п)
        if A==НЕВІДОМО and B==НЕВІДОМО: continue
        c[порівняти(A,B)]+=1
        рішучих['певне' if not (isinstance(A,dict) and "не_певний" in A) else 'між']+=1
print('одностайність трьох (інакше «між» усіх названих), поля правил: два незалежні записи —', частки(c), рішучих)
