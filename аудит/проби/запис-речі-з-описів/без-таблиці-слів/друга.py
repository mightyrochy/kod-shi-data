"""Друга вибірка: нові речі всіх місць, повний запит із кольорами."""
import sys,json,random,hashlib
sys.path.insert(0,'.'); import озн,повна
from ядро import картка_речі as К
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
Н=озн.Н
def ід():
    r=random.Random(5); стар=set(озн.ід())|set(json.load(open('/tmp/w/джер/пр/ошатні.json'))); в=[]; м={}
    for i in sorted(Н): 
        if i not in стар: м.setdefault(Н[i]['місце'],[]).append(i)
    for k,L in sorted(м.items()):
        r.shuffle(L); в+=L[:{'верх':4,'сукня':4,'низ':4,'верхній_шар':4,'взуття':4,'сумка':3,'комплект':0,'інше':0}.get(k,1)]
    return в
def кольори():
    return ['colours (any) — the colours of the item, the largest first. A list of {"name": name, "share": part of the visible surface from 0 to 1, "on": '+' | '.join(К._МІСЦЯ_КОЛЬОРУ)+'}']+[f"  {k} = {o['пояснення']}" for k,o in К.КОЛЬОРИ.items()]
def запит(опис):
    t=повна.запит(опис); a,b=t.split('\nneckline_shape (one)',1); return a+'\n'+'\n'.join(кольори())+'\nneckline_shape (one)'+b
def крок(a):
    i,n=a; s=Path('сирі')/f"R_{hashlib.md5(i.encode()).hexdigest()}_{n}.json"
    if s.exists(): return
    for _ in range(3):
        try:
            в=озн.проба.виклик(запит(Н[i]['опис']))[0]; assert len(в)>30; s.write_text(json.dumps(в,ensure_ascii=False)); return
        except Exception as e: print(type(e),str(e)[:80])
if __name__=='__main__':
    I=ід(); print(len(I),[Н[i]['місце'] for i in I]); Path('мітка2').mkdir(exist_ok=True)
    json.dump({i:Н[i]['опис'] for i in I},open('мітка2/описи.json','w'),ensure_ascii=False,indent=1)
    Path('мітка2/питання.txt').write_text('\n'.join(запит('').split('## description')[0].split('\n')[4:]))
    with ThreadPoolExecutor(10) as e: list(e.map(крок,[(i,n) for i in I for n in (1,2)]))
