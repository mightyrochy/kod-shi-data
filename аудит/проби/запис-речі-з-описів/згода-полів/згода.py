"""#6829: згода двох читань того самого опису на ВСІХ полях чинним запитом кодування (main). d1 двічі, d2 — інший опис тієї ж речі."""
import sys,json,gzip,hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0]=['/tmp/w/колір','/tmp/w/головна/джерела']
import проба
from ядро import запис as З, читач
Т=Path(__file__).parent; N=60
о=проба.описи()
місця={i:z.get('місце') for i,z in map(json.loads,gzip.open('/tmp/w/головна/джерела/каталог_записи_речей_v2.jsonl.gz','rt')) if i in о['d1']}
ід=sorted(о['d1'],key=lambda i:hashlib.md5(('поля'+i).encode()).hexdigest())[:N]
def крок(х):
    d,p,i=х; ф=Т/'в'/f"{d}_{p}_{hashlib.md5(i.encode()).hexdigest()[:12]}.json"
    if ф.exists(): return json.loads(ф.read_text())['т']
    в,u=проба.виклик(З.підказка_кодування(о[d][i],місця[i]))
    т=sum(u.get(k,0) for k in('input_tokens','cache_read_input_tokens','cache_creation_input_tokens','output_tokens'))
    if в: ф.write_text(json.dumps({'ід':i,'місце':місця[i],'т':т,'в':в},ensure_ascii=False))
    return т
if __name__=='__main__':
    n=int(sys.argv[1]) if len(sys.argv)>1 else N
    з=[(d,p,i) for i in ід[:n] for d,p in(('d1',1),('d1',2),('d2',1))]
    with ThreadPoolExecutor(8) as п: т=list(п.map(крок,з))
    print(len(т),'викликів, порожніх',sum(x==0 for x in т),'токенів',sum(т))
