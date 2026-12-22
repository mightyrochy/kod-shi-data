import json,sys,hashlib
sys.path.insert(0,'.'); import озн
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
def зкоду(f):
    f=f if not (isinstance(f.get('parts'),list) and f['parts'] and isinstance(f['parts'][0],dict)) else {**f['parts'][0],**{k:v for k,v in f.items() if k!='parts'}}; из={}
    for ш,ск,_ in озн.П:
        ч=ш.split('.'); v=f.get(ч[0])
        if ч[0]=='print': v=(v[0].get('placement') if isinstance(v,list) and v and isinstance(v[0],dict) else None)
        elif len(ч)>1: v=v.get(ч[1]) if isinstance(v,dict) else None
        if isinstance(v,dict): v=v.get('value')
        м=[k for k,_ in озн.межі(ш)]; L=v if isinstance(v,list) else [v]; o=[]
        for x in L:
            if isinstance(x,str) and '–' in x:
                a,b=x.split('–'); o+=м[м.index(a):м.index(b)+1] if a in м and b in м else []
            elif isinstance(x,str) and x in м: o.append(x)
        из[ш]=o or ['—']
    return из
def ф(i,a,n): return Path('в')/f"{a}_{hashlib.md5(i.encode()).hexdigest()}_{n}.json"
I=озн.ід()
for i in I:
    for n in (1,2): ф(i,'V',n).write_text(json.dumps(зкоду(озн.Н[i]['код']),ensure_ascii=False))
# C: ті самі питання й означення, але варіант названо кодом
def запитC(опис):
    t=озн.запит(опис)
    for ш,ск,q in озн.П:
        for n,(k,т) in enumerate(озн.межі(ш),1): pass
    р=[]
    for р0 in t.split('\n'): р.append(р0)
    out=[];тек=None;мм={озн.ключ(ш):озн.межі(ш) for ш,_,_ in озн.П}
    for s in р:
        for k in мм:
            if s.startswith(k+' ('): тек=мм[k]
        if тек and s.startswith('  ') and s.strip().split('.')[0].isdigit():
            n=int(s.strip().split('.')[0]); s=f'  {тек[n-1][0]} = {тек[n-1][1]}'
        out.append(s)
    return '\n'.join(out).replace('with the number of the statement that is true of this item','with the code that is true of this item').replace('the single closest statement','the single closest code').replace('Judge by the meaning of the statement','Judge by the meaning of the code').replace('none of the statements is true','none of the codes is true').replace('instead of a number','instead of a code')
def крокC(a):
    i,n=a; p=ф(i,'C',n)
    if p.exists(): return
    for _ in range(3):
        try:
            в=озн.проба.виклик(запитC(озн.Н[i]['опис']))[0]; из={}
            for ш,ск,_ in озн.П:
                м=[k for k,_ in озн.межі(ш)]; д=в.get(озн.ключ(ш)); д=д if isinstance(д,list) else [д]
                из[ш]=[x if x in м else ('—' if x in(0,None,'0') else '?'+str(x)) for x in д]
            p.write_text(json.dumps(из,ensure_ascii=False)); return
        except Exception as e: print(e)
print(запитC('x')[:1500])
with ThreadPoolExecutor(10) as e: list(e.map(крокC,[(i,n) for i in I for n in (1,2)]))
