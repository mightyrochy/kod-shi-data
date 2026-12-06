import json,re,glob,os,sys
B="/home/user/kod-shi-data/аудит/проби/Прогін-пачки-0612/"
def get(txt):
    m=re.search(r'\{.*\}',txt,re.S)
    try: return json.loads(txt)
    except Exception:
        t=txt.strip()
        t=re.sub(r'^```(?:json)?','',t).strip(); t=re.sub(r'```$','',t).strip()
        try: return json.loads(t)
        except Exception as e: return {"_не_розібрано":txt[:1500]}
def show(o,tag):
    print(f"-- {tag}")
    if "_не_розібрано" in o: print(o); return
    print(" reply:",o.get("reply")," need:",o.get("need"))
    f=o.get("facts") or {}
    for k,v in f.items():
        if v: print("  fact",k,v.get("value"),"w",v.get("words"),"derived" if v.get("derived") else "")
    for k in ("stages","refusals","wishes","named_items","story","app_action"):
        if o.get(k): print(" ",k,json.dumps(o[k],ensure_ascii=False))
L=[("ж1_робота_блуза_фато".replace("фато","фото"),[1,2]),("ж1_робота_дощ_замша",[1]),("ж2_йога_зранку",[1]),("ж2_похорон_срібло",[1]),("ж3_мороз_зміна_з_чату",[1]),("ж7_звичайний_день_кеди",[1,2])]
for s,ns in L:
    for n in ns:
        print("=====",s,n)
        d=json.load(open(f"{B}{s}/VIDPOVIDI/обмін/{n:05d}.json"))
        body=json.loads(d["відповідь"]["body"])
        show(get(body["content"][0]["text"]),"місцева")
        if not os.path.exists(f"відповіді/{s}_{n}.json"): continue
        r=json.load(open(f"відповіді/{s}_{n}.json"))["result"]
        if "<parameter" in r:
            o={k:(json.loads(v) if v.strip()[:1] in "[{" else v) for k,v in re.findall(r'<parameter name="(\w+)">(.*?)</parameter>',r,re.S)}
        else: o=get(r)
        show(o,"Sonnet")
