import sys,json,glob,os,re
sys.dont_write_bytecode=True
sys.path.insert(0,"/home/user/kod-shi-data/джерела")
from ядро import ситуація
B="/home/user/kod-shi-data/аудит/проби/Прогін-пачки-0612/"
def репліки(conv):
    return [{"хто":"вона" if r["who"]=="her" else "стилістка","текст":r["text"]} for r in conv]
def recon(r):
    ps=re.findall(r'<parameter name="(\w+)">(.*?)</parameter>',r,re.S)
    o={}
    for k,v in ps:
        try:o[k]=json.loads(v)
        except Exception:o[k]=v
    return json.dumps(o,ensure_ascii=False)
out={}
for f in sorted(glob.glob("відповіді/*.json")):
    b=os.path.basename(f)[:-5]
    вх=json.loads(open(f"вхід/{b}.txt").read())
    р=репліки(вх["conversation"])
    r=json.load(open(f))["result"]
    for вид,текст in (("сире",r),("зібране_з_parameter",recon(r) if "<parameter" in r else None)):
        if текст is None: continue
        try:
            нове,частини,пр=ситуація.розібрати(текст,р)
            out[(b,вид)]=dict(прийняті=sorted(пр.прийняті),відкинуті=[(в.ключ,в.чому) for в in пр.відкинуті],журнал=list(пр.журнал),вид=пр.вид,частини=list(частини))
        except Exception as e:
            out[(b,вид)]=dict(виняток=repr(e))
for k,v in out.items(): print(k,json.dumps(v,ensure_ascii=False))
