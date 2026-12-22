"""Сліпе порівняння: 24 нові речі, опис Haiku й опис Sonnet тим самим запитом, коди обом ставить Haiku. Суддя бачить А і Б навмання."""
import json,random,sys,time
import прогін as П; sys.argv=['x','h','h']; import рамена as Р
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess
subprocess.run=Р.run
Т=Path('/tmp/w/сліпа'); [(Т/x).mkdir(parents=True,exist_ok=True) for x in('фото','h','s')]
П.Т=Т
def зробити(х,о):
    ц=Т/о/f"{х['n']}.json"
    if ц.exists(): return
    т=П.опис({'н':х['n'],'назва':х['назва']},х['кадри']); return т
def коди(а):
    х,о,т=а; ц=Т/о/f"{х['n']}.json"
    if ц.exists() or not т: return
    пом=None
    for _ in range(3):
        в,_u=П.проба.виклик(П.К.запит_картки(т,помилка=пом))
        try: ц.write_text(json.dumps(П.К.запис(т,П.К.прочитати(в)),ensure_ascii=False,indent=1)); return
        except ValueError as е: пом=str(е); print(х['n'],о,пом[:120])
if __name__=='__main__':
    В=json.load(open(Т/'вибірка.json')); л={}; бер=[]
    for н,х in enumerate(В): х['н']=н; х['n']=f'{н:02d}'
    with ThreadPoolExecutor(8) as e:
        for х,ф in zip(В,e.map(П.кадри,В)): х['кадри']=ф
        for х in В:
            if х['кадри'] and л.get(х['місце'],0)<х['треба']: л[х['місце']]=л.get(х['місце'],0)+1; бер.append(х)
        з=[]
        for о in 'hs':
            Р.run.м=о; t=time.time(); з+=[(х,о,т) for х,т in zip(бер,e.map(lambda х,о=о:зробити(х,о),бер))]; print(о,time.time()-t)
        Р.run.м='h'; list(e.map(коди,з))
    r=random.Random(29); ключ={}; вих=[]
    for х in бер:
        а=['h','s']; r.shuffle(а); ключ[х['n']]=а; з=[json.loads((Т/о/f"{х['n']}.json").read_text()) for о in а]
        вих.append({'n':х['n'],'назва':х['назва'],'photos':[str(p) for p in х['кадри']],**{м:{'опис':y['опис'],'code':{k:v for k,v in y['код'].items() if v is not None and k not in('slot','colour_placements','stretch','toe_shape')}} for м,y in zip('АБ',з)}})
    (Т/'для_судді').mkdir(exist_ok=True); (Т/'для_судді/речі.json').write_text(json.dumps(вих,ensure_ascii=False,indent=1)); Path('/tmp/w/нез/ключ_сліпої.json').write_text(json.dumps(ключ)); print(л,len(вих))
