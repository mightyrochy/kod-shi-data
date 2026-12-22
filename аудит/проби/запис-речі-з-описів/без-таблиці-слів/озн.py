"""Проба: ті самі описи, дві картки — слова (K, чинна в #6885) й означення (D: варіант = саме означення кодбука, коду нема)."""
import sys,json,random,hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0]=['/tmp/w/картка/джерела','/tmp/w/колір']
import проба
from ядро import картка_речі as К
ПОЛЯ=json.load(open('/tmp/w/картка/джерела/ядро/дані/мітки_речі.json'))['поля']
Н=json.load(open('/tmp/w/джер/пр/набір.json'))
def межі(ш):
    ч=ш.split('.'); з=ПОЛЯ[ч[0]]['значення']
    for x in ч[1:]: з=з['частини'][x]
    return [(k,(з.get('межі') or {}).get(k,k)) for k in з['коди']]
П=[('neckline.depth','one','How low does the front neckline go, at its lowest point?'),
('neckline.shape','one','What line does the neckline make?'),
('exposure.back_depth','one','How far down does the back leave the skin bare?'),
('length','one','Where does the lower edge of the item end on the body?'),
('sleeve_length','one','Where does the sleeve end?'),
('sleeve_shape','one','What is the outline of the sleeve?'),
('silhouette','one','What is the outline of the item?'),
('fit','one','How much room is there between the item and the body?'),
('front_closure','one','How do the front edges of a top or an outer layer meet?'),
('hold_security','one','What holds a strapless upper in place, or the foot in the shoe?'),
('stride_room','one','Does a skirt or dress leave room for a normal step?'),
('print.placement','one','Where on the item is the pattern?'),
('warmth','any','How warm is it?'),
('dressiness','any','What is its look like? All that fit.'),
('purpose','any','What was it designed for?')]
def ключ(ш): return ш.replace('.','_')
def запит(опис):
    р=['An app that puts outfits together knows an item only by your answers. Read the whole description of the item, then answer each question with the number of the statement that is true of this item. "one": the single closest statement. "any": a list of all that are true.',
    '','Judge by the meaning of the statement and by everything the description says. If the item has no such thing at all (the sleeve of a skirt, the pattern of a plain item), answer 0. If the item has it but none of the statements is true of it, or the description gives nothing to judge by, answer with a few words of your own instead of a number.','']
    for ш,ск,q in П:
        р.append(f'{ключ(ш)} ({ск}) — {q}'); р+= [f'  {n}. {т}' for n,(k,т) in enumerate(межі(ш),1)]
    return '\n'.join(р+['','## description (data)',json.dumps(опис,ensure_ascii=False),'','Reply with one raw JSON object {"length": ..., ...} with every question and nothing else.'])
def розбір(в):
    из={}
    for ш,ск,_ in П:
        м=[k for k,_ in межі(ш)]; д=в.get(ключ(ш)); д=д if isinstance(д,list) else [д]
        из[ш]=[м[x-1] if type(x) is int and 0<x<=len(м) else ('—' if x==0 or x is None else '?'+str(x)) for x in д]
    return из
def зК(к):
    f=К.код(к); f=f if 'parts' not in f else f['parts'][0]
    из={}
    for ш,ск,_ in П:
        ч=ш.split('.'); v=f.get(ч[0])
        if ч[0]=='print': v=(v[0].get('placement') if isinstance(v,list) and v else None)
        elif len(ч)>1: v=v.get(ч[1]) if isinstance(v,dict) else None
        if isinstance(v,str) and '–' in v:
            м=[k for k,_ in межі(ш)]; a,b=v.split('–'); v=м[м.index(a):м.index(b)+1]
        из[ш]=v if isinstance(v,list) else [v or '—']
    return из
МІСЦЯ=['верх','сукня','верхній_шар','низ','взуття']
def ід():
    r=random.Random(77); в=[]
    for м in МІСЦЯ:
        a=sorted(i for i in Н if Н[i]['місце']==м); r.shuffle(a); в+=a[:9]
    return в
def крок(а):
    i,арм,n=а; ф=Path('в')/f"{арм}_{hashlib.md5(i.encode()).hexdigest()}_{n}.json"
    if ф.exists(): return json.loads(ф.read_text())
    if арм not in 'KD': return None
    for _ in range(3):
        try:
            if арм=='K': o=зК(К.прочитати(проба.виклик(К.запит_картки(Н[i]['опис']))[0]))
            else: o=розбір(проба.виклик(запит(Н[i]['опис']))[0])
            break
        except (ValueError,TypeError,AttributeError) as е: print(е); o=None
    if o: ф.write_text(json.dumps(o,ensure_ascii=False))
    return o
if __name__=='__main__':
    Path('в').mkdir(exist_ok=True); I=ід(); print(len(I),len(запит('')),len(К.запит_картки('')))
    json.dump({i:Н[i]['опис'] for i in I},open('описи.json','w'),ensure_ascii=False,indent=1)
    from collections import Counter
    print(Counter(Н[i]['місце'] for i in I))
    with ThreadPoolExecutor(10) as e: list(e.map(крок,[(i,a,n) for i in I for a in 'KD' for n in (1,2)]))
    for a in 'KD':
        пар=[(крок((i,a,1)),крок((i,a,2))) for i in I]
        print(a,{ш:sum(bool(x and y and x[ш]==y[ш]) for x,y in пар) for ш,_,_ in П})
