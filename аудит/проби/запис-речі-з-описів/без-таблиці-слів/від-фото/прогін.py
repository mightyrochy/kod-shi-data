"""Нові речі каталогу, спосіб цілком: фото → опис → коди → запис. Вибірка випадкова, не з попередніх проб."""
import sys,json,base64,subprocess,io,hashlib,collections
sys.path[:0]=['/tmp/w/картка/джерела','/tmp/w/колір']
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import проба
from ядро import картка_речі as К
Т=Path('/tmp/w/нез'); (Т/'фото').mkdir(exist_ok=True); (Т/'записи').mkdir(exist_ok=True)
В=json.load(open(Т/'вибірка.json')); СК={'верх':6,'низ':4,'сукня':4,'верхній_шар':5,'взуття':5,'сумка':3}
def кадри(х):
    ф=[]
    for n,u in enumerate(х['фото'][:5]):
        п=Т/'фото'/f"{х['н']:02d}_{n}.jpg"
        if not п.exists():
            r=subprocess.run(['curl','-sL','-A','Mozilla/5.0','-m','40',u],capture_output=True)
            try: o=Image.open(io.BytesIO(r.stdout)).convert('RGB')
            except Exception: continue
            o.thumbnail((1100,1100)); o.save(п,quality=88)
        ф.append(п)
    return ф
def опис(х,ф):
    вм=[{"type":"image","source":{"type":"base64","media_type":"image/jpeg","data":base64.b64encode(п.read_bytes()).decode()}} for п in ф]+[{"type":"text","text":К.запит_опису(х['назва'])}]
    for _ in range(2):
        r=subprocess.run(["claude","-p","--model","claude-haiku-5-5","--tools","","--no-session-persistence","--input-format","stream-json","--output-format","stream-json","--verbose","--system-prompt","You describe clothes and accessories."],input=json.dumps({"type":"user","message":{"role":"user","content":вм}})+"\n",capture_output=True,text=True,cwd='/tmp/w/колір/порожня')
        т=next((json.loads(l).get('result') for l in r.stdout.splitlines() if l.startswith('{') and '"type":"result"' in l),None)
        if т: return т
    print('збій опису',х['н'],r.stdout[-300:])
def річ(х):
    ц=Т/'записи'/f"{х['н']:02d}.json"
    if ц.exists(): return
    о=опис(х,х['кадри']); пом=None
    if not о: return
    for n in range(2):
        в,_=проба.виклик(К.запит_картки(о,помилка=пом))
        try: ц.write_text(json.dumps({'ід':х['ід'],'назва':х['назва'],'сире':в,'запис':К.запис(о,К.прочитати(в))},ensure_ascii=False,indent=1)); return
        except ValueError as е: пом=str(е); print(х['н'],n,пом[:200])
if __name__=='__main__':
    for n,х in enumerate(В): х['н']=n
    with ThreadPoolExecutor(8) as e:
        for х,ф in zip(В,e.map(кадри,В)): х['кадри']=ф
        л=collections.Counter(); бер=[]
        for х in В:
            if х['кадри'] and л[х['місце']]<СК[х['місце']]: л[х['місце']]+=1; бер.append(х)
        print(л,len(бер)); list(e.map(річ,бер))
    print(len(list((Т/'записи').iterdir())))
