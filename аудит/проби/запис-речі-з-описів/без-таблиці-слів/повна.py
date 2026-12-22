"""Повний набір: усі видимі поля, які читають правила. Питання й варіанти — дослівно з кодбука; у пробі свого тексту нема, крім вступу."""
import json,sys,hashlib,re
sys.path.insert(0,'.'); import озн
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
Пв=озн.ПОЛЯ; I=озн.ід()
СП=['neckline.shape','neckline.depth','collar','sleeve_length','sleeve_shape','armhole','shoulder_position','length','silhouette','fit','rise','front_closure','hood','extras.what','exposure.back_depth','hold_security','stride_room',
 'shoe_height','vamp.depth','toe_contour','toe_opening','heel_back','heel_opening','heel_thickness','heel_profile','sole_thickness','tread',
 'construction','fabric_type','material','surface','surface_prominence','shine','sheerness','thickness','knit_gauge','structure','drape','insulation.degree',
 'print.motif','print.scale','print.contrast','print.placement','print.where','pockets.kind','pockets.where','metal_tone',
 'bag_size','brim','worn_at','drop','settings.what','warmth','dressiness','purpose','register.style']
БАГАТО={'warmth','dressiness','purpose','register.style','print.motif','print.where','pockets.kind','pockets.where','settings.what','extras.what'}
СВОЇ={ш:q for ш,_,q in озн.П}
def пит(ш):
    if ш in СВОЇ: return СВОЇ[ш]
    a=Пв[ш.split('.')[0]]; q=a['означення'].split('. ')[0].rstrip('.')
    return q+(f" — {ш.split('.')[1]}" if '.' in ш else '')
def ключ(ш): return ш.replace('.','_')
def види():
    o=[]
    for м,z in Пв['kind']['значення']['за_місцем'].items():
        for k in z['коди']: o.append((k,(z.get('межі') or {}).get(k,k)))
    return list(dict.fromkeys(o))
def деталі(): return [(k,Пв['details']['значення']['частини']['what']['межі'].get(k,k)) for k in Пв['details']['значення']['частини']['what']['коди']]
ДЕ=Пв['details']['значення']['частини']['where']['коди']
def запит(опис,СП=СП,додатки=True):
    р=['An app that puts outfits together knows an item only by your answers. Read the whole description of the item, then answer each question with the code that is true of this item. "one": the single closest code. "any": a list of all that are true.','',
    'Judge by the meaning of the code and by everything the description says. If the item has no such thing at all (the sleeve of a skirt, the pattern of a plain item), answer 0. If the item has it but none of the codes is true of it, or the description gives nothing to judge by, answer with a few words of your own instead of a code.','']
    if додатки:
        р.append('kind (one) — What is the item?'); р+=[f'  {k} = {t}' for k,t in види()]
    for ш in СП:
        р.append(f"{ключ(ш)} ({'any' if ш in БАГАТО else 'one'}) — {пит(ш)}"); р+=[f'  {k}'+(f' = {t}' if t!=k else '') for k,t in озн.межі(ш)]
    if додатки:
        р.append('heel_cm (one) — Heel height in cm as the description gives it: a number or [from, to]; 0 for a flat sole or no shoe')
        р.append('details (any) — '+Пв['details']['означення'].split(' — ')[0]+'. A list of {"what": code, "where": code}'); р+=[f'  {k} = {t}' for k,t in деталі()]; р.append('  where: '+', '.join(ДЕ))
    return '\n'.join(р+['','## description (data)',json.dumps(опис,ensure_ascii=False),'','Reply with one raw JSON object with every question and nothing else.'])
def крок(i,a,n,сп):
    p=Path('в')/f"{a}_{hashlib.md5(i.encode()).hexdigest()}_{n}.json"; s=Path('сирі')/p.name
    if p.exists(): return
    for _ in range(3):
        try:
            в=озн.проба.виклик(запит(озн.Н[i]['опис'],сп) if a!='P' else запит(озн.Н[i]['опис'],сп))[0]
            assert isinstance(в,dict) and len(в)>len(сп)//2
            s.write_text(json.dumps(в,ensure_ascii=False)); из={}
            for ш in сп:
                м=[k for k,_ in озн.межі(ш)]; д=в.get(ключ(ш)); д=д if isinstance(д,list) else [д]
                из[ш]=[x if x in м else ('—' if x in(0,None,'0') else '?'+str(x)) for x in д]
            p.write_text(json.dumps(из,ensure_ascii=False)); return
        except Exception as e: print(type(e),str(e)[:100])
if __name__=='__main__':
    Path('сирі').mkdir(exist_ok=True); t=запит(''); print(len(t),len(СП)); Path('повний_запит.txt').write_text(t)
    with ThreadPoolExecutor(10) as e: list(e.map(lambda a:крок(*a),[(i,'P',n,СП) for i in I for n in (1,2)]))
