import sys,json,hashlib,random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0]=['/tmp/w/нова/зб','/tmp/w/картка/джерела','/tmp/w/колір']
import звірка2 as Z
from ядро import картка_речі as К
import проба
Т=Path('/tmp/w/кольори/'+sys.argv[1]); Т.mkdir(exist_ok=True)
ід=json.load(open('/tmp/w/кольори/ід.json')); r=random.Random(5)
Ф=['bright saturated green','bright kelly green','saturated kelly green','bright green','neon green','bright neon lime-green','bright lime green','vivid emerald','bright emerald','green','light green','pale aqua','soft aqua','light aqua','aqua','light turquoise','bright turquoise','turquoise','pale mint','bright pink','vivid hot pink','hot pink','saturated hot pink','fuchsia','vivid fuchsia','magenta','coral-red','bright orange-red','vivid coral red','coral','bright orange','orange','dark reddish-brown','rich reddish-brown','reddish-brown','rose-gold','rose gold','bright neon yellow','bright yellow','lemon-yellow','bright blue','electric blue','saturated cobalt','light sky-blue','lilac','dusty lilac','deep purple','violet','deep plum','deep teal','soft sage','light olive']
В=[(ф,i) for ф in Ф if ф in ід for i in r.sample(ід[ф],1) if i in Z.З]
def крок(а):
    ф,i,n=а; п=Т/f"{hashlib.md5((i+ф).encode()).hexdigest()}_{n}.json"
    if п.exists(): return ф,i,n,json.loads(п.read_text())
    try: к=К.прочитати(проба.виклик(К.запит_картки(Z.З[i]['опис']))[0])
    except (ValueError,TypeError) as е: return ф,i,n,str(е)
    п.write_text(json.dumps(к,ensure_ascii=False)); return ф,i,n,к
if __name__=='__main__':
    with ThreadPoolExecutor(12) as e: р=list(e.map(крок,[(ф,i,n) for ф,i in В for n in (1,2)]))
    одн=0
    for a,b in zip(р[::2],р[1::2]):
        г=lambda x:(max(x[3][0].get('colours') or [{'share':0,'name':'-'}],key=lambda c:c['share'])['name'] if isinstance(x[3],list) else x[3])
        одн+=г(a)==г(b); print(a[0],'→',г(a),'' if г(a)==г(b) else '/ '+г(b))
    print('однакових',одн,'з',len(В))
