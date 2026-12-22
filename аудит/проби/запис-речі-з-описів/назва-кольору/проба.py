"""Мала проба #6829: головний колір з готового опису. Рамена: A — 267 голих назв; B — 267 назв зі зразком hex; C — словами опису."""
import sys,json,gzip,subprocess,re,os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
К=Path('/tmp/w/головна'); sys.path[:0]=[str(К/'джерела')]
from ядро.відтінки import ВІДТІНКИ
ТУТ=Path(__file__).parent
def описи():
    d2=json.load(gzip.open(К/'аудит/проби/запис-речі-з-описів/опис-від-фото/вибірка-300/описи.json.gz'))
    d1={i:z['опис'] for i,z in map(json.loads,gzip.open(К/'джерела/каталог_записи_речей_v2.jsonl.gz','rt')) if i in d2}
    ід=sorted(i for i in d2 if d1.get(i) and d2[i].get('description'))
    return {'d1':{i:d1[i] for i in ід},'d2':{i:d2[i]['description'] for i in ід}}
П='Each item below is a written description of a garment or accessory. For each item give the colour of the main body of the item (the colour that covers most of it; for a print, the ground).\n'
def рамено(а):
    if а=='G': return рамено('F').replace('If the description does not say the main colour, answer "unknown" for the item.','An item with several colours and no single main one (a multicoloured print, a two-faced scarf) still gets the whole list, the largest first. Answer "unknown" only when the description names no colour of the item at all.')
    if а=='F': return (рамено('E').replace('write {"name", "share"}:','write {"name", "depth", "clarity", "share"}:')
      .replace('\nblack: jet','''
After choosing the name, say how the described colour differs from the plain colour of that name, only where the description itself says so:
"depth": "lighter", "as named" or "darker"; "clarity": "muted" (muted, dusty, greyed, soft, faded), "as named" or "brighter" (bright, vivid, saturated, rich, clear). A word that is already part of the name is not a difference: a "pale pink" item named "pale pink" is "as named". If the description says nothing more, "as named".
Names:
black: jet''',1))
    if а=='E': return ('Each item below is a written description of a garment or accessory. List the colours of the item itself, the main one first: the colour that covers most of it (for a print, the ground), then every other colour the description gives to a motif, panel, trim or visible part. Ignore other garments, the model and the background.\n'
      'For each colour write {"name", "share"}: "share" is the part of the visible surface it covers, 0 to 1. "name" is one name from the list below, copied exactly. After each name are other words for the same colour; choose the name whose words and depth (pale, light, mid, dark) fit what the description says about that part. If the description does not say the main colour, answer "unknown" for the item.\n'
      +'\n'.join(f'{a}: {b}' for a,b,_ in json.load(open(ТУТ/'назви2.json'))))
    if а=='A': return П+'Answer with one code from this list (ISCC-NBS colour names):\n'+', '.join(ВІДТІНКИ)
    if а=='B': return П+'Answer with one code from this list. Each ISCC-NBS colour name is followed by a sample of it; choose the sample closest to the colour the description means:\n'+', '.join(f"{k} {v['hex']}" for k,v in ВІДТІНКИ.items())
    if а=='C': return П+'Answer with the words the description itself uses for that colour, without garment words: the colour name with its depth and undertone, for example "pale warm grey".'
    return П+(ТУТ/f'рамено_{а}.txt').read_text()
def виклик(текст):
    for _ in range(3):
        r=subprocess.run(['claude','-p','--model','claude-haiku-5-5','--tools','','--output-format','json','--no-session-persistence'],input=текст,capture_output=True,text=True,cwd='/tmp/w/колір/порожня')
        try:
            о=json.loads(r.stdout); т=о['result']; return json.loads(т[т.index('{'):т.rindex('}')+1]),о.get('usage',{})
        except Exception as е: пом=(str(е),r.stdout[-200:],r.stderr[-200:])
    print(пом,file=sys.stderr); return {},{}
def прогін(а,д,прохід,речі,пачка=20):
    ф=ТУТ/'в'/f'{а}_{д}_{прохід}.json'
    if ф.exists(): return
    ід=sorted(речі,key=lambda i:hash_(i,прохід)); г=рамено(а); з=[]
    for n in range(0,len(ід),пачка):
        ч=ід[n:n+пачка]
        з.append((ч,г+'\n\nItems:\n'+json.dumps({str(j+1):речі[i] for j,i in enumerate(ч)},ensure_ascii=False)+'\n\nReply with one raw JSON object {"<item number>": '+('[{"name": ..., "share": ...}, ...]' if а=='E' else '[{"name": ..., "depth": ..., "clarity": ..., "share": ...}, ...]' if а in 'FG' else '"<colour>"')+'} for all items and nothing else.'))
    with ThreadPoolExecutor(6) as p: в=list(p.map(lambda x:виклик(x[1]),з))
    р={}
    for (ч,_),(о,_u) in zip(з,в):
        for j,i in enumerate(ч): р[i]=о.get(str(j+1))
    u=[x[1] for x in в]; т=sum(x.get('input_tokens',0)+x.get('cache_read_input_tokens',0)+x.get('cache_creation_input_tokens',0)+x.get('output_tokens',0) for x in u)
    ф.write_text(json.dumps({'токени':т,'в':р},ensure_ascii=False,indent=0)); print(а,д,прохід,len(р),sum(v is None for v in р.values()),т,flush=True)
def hash_(i,п):
    import hashlib; return hashlib.md5(f'{п}{i}'.encode()).hexdigest()
if __name__=='__main__':
    о=описи(); print({k:len(v) for k,v in о.items()})
    for а in sys.argv[1]:
        for д,п in (('d1',1),('d1',2),('d2',1)): прогін(а,д,п,о[д])
