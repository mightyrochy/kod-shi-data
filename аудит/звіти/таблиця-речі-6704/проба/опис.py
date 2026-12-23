# повний опис речі складає код із рядків запису
import sys,json;sys.path.insert(0,'/tmp/проба14');import читати as Ч
def с(v): return ' чи '.join(v) if isinstance(v,list) else str(v)
def кол(k): return (f"{с(k['де'])}: " if k['де']!='основа' else '')+f"{k['назва']} ({', '.join(с(k[q]) for q in('світлота','чистота','тепло') if k.get(q) and k[q]!='?')})"
def опис(r,назва=''):
    ч=[]
    def d(q,ф='{}'):
        v=r.get(q)
        if v in(None,[],'?','нема',['ніде']): return
        ч.append(ф.format(с(v)))
    ч.append(с(r.get('вид') or r.get('місце') or '?').capitalize()+(f", {с(r['край'])}" if r.get('край') else ''))
    if r.get('кольори'): ч.append('Колір — '+'; '.join(map(кол,r['кольори'])))
    if r.get('матеріал'): ч.append('Матеріал — '+'; '.join(с(m.get('що','?'))+('' if с(m.get('де'))=='зверху' else f" ({с(m.get('де'))})") for m in r['матеріал'] if isinstance(m,dict)))
    if r.get('справжнє'): ч.append('Чи справжнє — '+', '.join(f"{m['що']}: {'не знаю' if m['яке']=='?' else m['яке']}" for m in r['справжнє']))
    for q in('товщина','тягнеться','просвічує','поверхня','рельєф','тримає форму','рукав','рукав обсяг','плече','спина','ще видно тіло','лінія талії','пояс низу','донизу','додає ширини','під нього влізе','метал','знак бренду'): d(q,q.capitalize()+' — {}')
    for q in('виріз','комір','застібка','свій пояс','обсяг','блиск','взуття','сумка','прикраса','доповнення'):
        v=r.get(q)
        if isinstance(v,dict) and set(v.values() if all(isinstance(x,str) for x in v.values()) else ['x'])-{'нема'}: ч.append(q.capitalize()+' — '+', '.join(f"{a} {с(b)}" for a,b in v.items() if a!='?'))
    if r.get('рисунок'): ч.append('Рисунок — '+'; '.join(', '.join(с(x) for x in m.values()) for m in r['рисунок'] if isinstance(m,dict)))
    if r.get('деталі'): ч.append('Деталі: '+'; '.join(f"{z['назва']} [{с(z['де'])}, {z['помітно']}]" for z in r['деталі']))
    г=r.get('голос')
    if isinstance(г,dict): ч.append('Помітність — '+с(г.get('наскільки'))+', погляд іде: '+с(г.get('погляд іде')))
    for q in('рівень','характер','гріє','пора','дощ і сніг','вітер','крок','тримається'): d(q,q.capitalize()+' — {}')
    if r.get('стиль'): ч.append('Стиль — '+', '.join(f"{a} ({b})" for a,b in r['стиль'].items()))
    if r.get('ще'): ч.append(r['ще'][0].upper()+r['ще'][1:])
    т='. '.join(ч)+'.'
    for i,p in enumerate(r.get('речі') or [],1): т+=f"\n  Річ {i}. "+опис(p)
    return т
if __name__=='__main__':
    R,_=Ч.читати('/tmp/проба14/відп/Р5Л.json');L=[len(опис(r)) for r in R.values()];print(sum(L)/len(L))
    for n in list(R)[:3]: print(n,опис(R[n]),'\n')
