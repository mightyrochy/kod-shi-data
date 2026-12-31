"""Прочитані таблиці → джерела/таблиці_картинок.tsv: адреси картинки, місце речі, таблиця тим самим рядком, що й `таблиця_мірок`."""
import json,re,sys,collections,statistics
U=json.load(open('/tmp/zh/usi.json'))
ЗМІНИ=[]
def ч(x):
    м=re.fullmatch(r'\s*(\d+(?:[.,]+\d+)?)(?:\s*[-–—]\s*(\d+(?:[.,]\d+)?))?\s*',x or '')
    if not м: return None
    return tuple(float(re.sub(r'[.,]+','.',y)) for y in м.groups() if y)
def напис(в): return '' if в is None else '-'.join(f'{x:g}' for x in в)
def назва(h,крамниця,примітка,вилка):
    g=h.lower()
    if h.strip()=='' or g.startswith('розмір'):
        return {'Розміри EUR':'Розмір (EU)','Розміри UKR':'Український розмір'}.get(h,'Розмір')
    пів='півоб' in g or 'ширина' in g
    if re.search('груд',g): z='грудей'
    elif re.search('тал',g): z='талії'
    elif re.search('стег|бед',g): z='стегон'
    else: z=None
    if z and not re.match('довж',g):
        if пів: return ('Ширина' if 'ширина' in g else 'Півобхват',z)
        if крамниця=='maxa' and z=='талії':
            if вилка: return 'Обхват талії від вільної до розтягнутої, см'
            if '*' in h or 'резинк' in g: return 'Обхват талії без розтягування резинки, см'
        return f'Обхват {z}, см'
    if 'рукав' in g or 'р-ва' in g: return 'Довжина рукава, см'
    if 'спереду' in g: return 'Довжина спереду, см'
    if 'ззаду' in g: return 'Довжина ззаду, см'
    if re.match('довж',g): return 'Довжина, см'
    return None
def зона(н): return None if not isinstance(н,str) or not н.startswith('Обхват') else 'Г' if 'грудей' in н else 'Т' if 'талії' in н else 'С'
def зростає(ряд):
    """Найдовша неспадна послідовність; решта — описки крамниці."""
    ін=[i for i,в in enumerate(ряд) if в]
    найк={}
    for i in ін:
        к=[найк[j] for j in ін if j<i and all(a<=b for a,b in zip((ряд[j][0],ряд[j][-1]),(ряд[i][0],ряд[i][-1])))]
        найк[i]=max(к,key=len,default=[])+[i]
    return set(max(найк.values(),key=len,default=[]))
def чисто(код,заг,рядки,крамниця,прим):
    шапка,*дані=[[c.strip() for c in r] for r in рядки]
    if any(re.match(r'X*[SML]\b',c) for c in шапка[1:]):      # розміри в заголовку
        дані=[list(c) for c in zip(*([шапка]+дані))]; шапка,дані=дані[0],дані[1:]
    ст=[]
    for i,h in enumerate(шапка):
        кл=[r[i] if i<len(r) else '' for r in дані]
        зн=[ч(x) for x in кл]
        н=назва(h,крамниця,прим,sum(len(x)==2 for x in зн if x)>len(зн)/2)
        if i and h=='' : н=None
        if н is None: ЗМІНИ.append((код,заг,'стовпець пропущено',h,кл[:3])); continue
        if isinstance(н,str) and ('озмір' in н):
            числа=[re.search(r'/\s*(\d\d)$',x) for x in кл]
            чис=[м[1] for м in числа if м]
            if len(set(чис))<len(чис): кл=[re.sub(r'\s*/\s*\d\d$','',x) for x in кл]
            ст.append((н,кл)); continue
        if н=='Обхват талії від вільної до розтягнутої, см' or 1:
            if isinstance(н,tuple) or зона(н): добрі=зростає(зн)
            else:
                м=statistics.median([x[0] for x in зн if x] or [0]); добрі={i for i,x in enumerate(зн) if x and abs(x[0]-м)<=.2*м}
                # описка в одній клітинці: сусіди близькі, а вона ні
                for i in range(1,len(зн)-1):
                    a,b,c=зн[i-1],зн[i],зн[i+1]
                    if a and b and c and abs(a[0]-c[0])<=3 and abs(b[0]-a[0])>5: добрі.discard(i)
            for i,x in enumerate(зн):
                if i not in добрі and кл[i]: ЗМІНИ.append((код,заг,н,'клітинка '+str(i),кл[i],кл)); 
            було=зн; зн=[x if i in добрі else None for i,x in enumerate(зн)]
            if зона(н) and any(було[i] and not зн[i] and i+1<len(зн) and зн[i-1]==зн[i+1] for i in range(1,len(зн))):
                ЗМІНИ.append((код,заг,н,'увесь стовпець відкинуто',кл)); continue
        if isinstance(н,str) and зона(н)=='С' and any(x and x[-1]>220 for x in зн):    # пишна спідниця: код відкине всю таблицю
            ЗМІНИ.append((код,заг,н,'пишна, понад 220',кл)); continue
        if any(m==н for m,_ in ст): ЗМІНИ.append((код,заг,'другий '+str(н))); continue
        ст.append((н,зн))
    return ст
def рядком(ст):
    n=len(ст[0][1])
    р=[' | '.join(н for н,_ in ст)]
    for i in range(n):
        р.append(' | '.join(к[i] if isinstance(к[i],str) else напис(к[i]) for _,к in ст))
    return ' ; '.join(р)
def зони(ст): return {з for н,_ in ст if (з:=зона(н))}
def середнє(ст,з):
    к=next(к for н,к in ст if зона(н)==з); к=[(x[0]+x[-1])/2 for x in к if x]; return sum(к)/len(к)
def розміри(ст): return next(к for н,к in ст if 'озмір' in н)
def за(ст,н): return dict(zip(розміри(ст),next(к for m,к in ст if m==н)))
def злити(верхи,низи):
    в=min(верхи,key=lambda с:середнє(с,'Г')) if верхи else None
    if not низи: return в
    н=низи[0]
    if в is None: return н
    мітки=list(dict.fromkeys(розміри(в)+розміри(н)))
    ст=[('Розмір',мітки)]
    for т,які in ((в,lambda z:z=='Г'),(н,lambda z:z in ('Т','С'))):
        for m,к in т:
            if 'озмір' in m: continue
            if (z:=зона(m)): 
                if not які(z): continue
            elif т is н: m='Довжина низу, см' if m=='Довжина, см' else m
            elif m=='Довжина, см': m='Довжина верху, см'
            д=dict(zip(розміри(т),к)); ст.append((m,[д.get(x) for x in мітки]))
    return ст
групи={}
for a,(k,ts,p) in U.items(): групи.setdefault(k,([],ts,p))[0].append(a)
ВИХІД=[]
for k,(адреси,ts,p) in sorted(групи.items()):
    кр='feel' if 'feelyou' in адреси[0] else 'maxa'
    перша=ts[0][1]
    ts=[(з,р if р[0][0]=='' or re.match('розмір',р[0][0],re.I) else [[x[0],*r] for x,r in zip(перша,р,strict=True)]) for з,р in ts]
    сирі=[(з or '',чисто(k,з,р,кр,p)) for з,р in ts]
    if кр=='feel':
        сітки=[]; 
        for з,с in сирі:
            м='Заміри' in з
            if not м:
                низ=re.search('штани|палаццо|шорти|спідниц|лосин|легінс',з.lower()) and not re.search('сукн',з.lower())
                if низ and 'Г' in зони(с) and 'Т' not in зони(с):
                    с=[('Обхват талії, см' if зона(н)=='Г' else н,к) for н,к in с]; ЗМІНИ.append((k,з,'груди низу → талія'))
                сітки.append([з,с])
            elif сітки and all(len(x)==2 for н,кк in сітки[-1][1] if зона(н) for x in кк if x) and not any('Довжина' in н for н,_ in сітки[-1][1]) and розміри(с)==розміри(сітки[-1][1]):
                сітки[-1][1]=сітки[-1][1]+[(н,к) for н,к in с if isinstance(н,str) and н.startswith('Довжина')]
            else: ЗМІНИ.append((k,з,'заміри без пари',[н for н,_ in с],сітки and розміри(сітки[-1][1]),розміри(с)));  
        сирі=сітки or [(з,[x for x in с]) for з,с in сирі]
    ст=[[( f'{н[0]} {н[1]}, см' if isinstance(н,tuple) else н,к) for н,к in с] for _,с in сирі]
    ст=[с for с in ст if зони(с) or len(сирі)==1]
    верхи=[с for с in ст if 'Г' in зони(с)]; низи=[с for с in ст if 'Г' not in зони(с)]
    for с in ст:
        if not зони(с): ЗМІНИ.append((k,'без зон',[н for н,_ in с]))
        if len({н for н,_ in с})<len(с): ЗМІНИ.append((k,'двічі той самий стовпець',[н for н,_ in с]))
        if кр=='maxa' and not any('Довжина' in н for н,_ in с): ЗМІНИ.append((k,'maxa без довжини'))
    адр=' '.join(sorted(адреси))
    if len(ст)==1: ВИХІД.append((адр,'',рядком(ст[0])))
    else:
        if верхи: ВИХІД.append((адр,'',рядком(верхи[0])))
        ВИХІД.append((адр,'комплект',рядком(злити(верхи,низи))))
        if низи: ВИХІД.append((адр,'низ',рядком(низи[0])))
if __name__=='__main__':
    for z in ЗМІНИ: print(*z)
    ш=sys.argv[1]
    with open(ш,'w') as w:
        w.write('картинка\tмісце\tтаблиця\n'); w.writelines('\t'.join(r)+'\n' for r in ВИХІД)
    print(len(групи),len(ВИХІД))
