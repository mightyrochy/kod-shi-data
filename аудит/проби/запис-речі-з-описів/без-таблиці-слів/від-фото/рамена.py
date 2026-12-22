"""Рамена на тих самих 27 речах: опис і коди різними моделями, чинні питання. python3 рамена.py <опис: h|s> <коди: h|s> [прохід]"""
import sys,json,subprocess,shutil
sys.argv,А=sys.argv[:1],sys.argv[1:]
import прогін as П
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
М={'h':'claude-haiku-5-5','s':'claude-sonnet-5-6'}
о,к,пр=А[0],А[1],(А+['1'])[2]; Т=П.Т/f'рамено_{о}{к}{пр}'; Т.mkdir(exist_ok=True); О=П.Т/f'описи_{о}'; О.mkdir(exist_ok=True)
import base64
_run=subprocess.run
def run(c,*a,**kw):
    if c[0]=='claude': c=[М[run.м] if x.startswith('claude-haiku') else x for x in c]
    return _run(c,*a,**kw)
def текст(х):
    ф=О/f"{х['n']}.txt"
    if о=='h': return х['опис']
    if ф.exists(): return ф.read_text()
    т=П.опис({'н':х['n'],'назва':х['назва']},[Path(p) for p in х['photos']][:5]); ф.write_text(т); return т
def річ(х):
    ц=Т/f"{х['n']}.json"
    if ц.exists(): return
    пом=None
    for _ in range(2):
        в,_u=П.проба.виклик(П.К.запит_картки(х['т'],помилка=пом))
        try: ц.write_text(json.dumps({'запис':П.К.запис(х['т'],П.К.прочитати(в)),'сире':в},ensure_ascii=False,indent=1)); return
        except ValueError as е: пом=str(е); print(х['n'],пом[:150])
if __name__=='__main__':
    Р=json.load(open(П.Т/'перевірка/речі.json')); subprocess.run=run
    run.м=о
    with ThreadPoolExecutor(8) as e:
        for х,т in zip(Р,e.map(текст,Р)): х['т']=т
        run.м=к; list(e.map(річ,Р))
    print(А,len(list(Т.iterdir())))
