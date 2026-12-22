import sys,ast,json,re,glob,os
sys.path.insert(0,'.')
from ядро.запис import ПОЛЯ
from ядро import картка_речі as К
# що картка може дати: поле(.частина) → коди
дає={}
def add(п,в):
    if isinstance(в,dict):
        for k,x in в.items(): add(f'{п}.{k}',x)
    elif isinstance(в,list):
        for x in в: add(п,x)
    else: дає.setdefault(п,set()).add(в)
for пит in К.ПИТАННЯ.values():
    for с,о in пит['слова'].items():
        for п,в in (о.get('факти') or {}).items():
            if п=='details' and isinstance(в,str): add('details.what',в)
            else: add(п,в)
def коди(зн,шлях):
    if not isinstance(зн,dict): return
    if 'частини' in зн:
        for ч,о in зн['частини'].items(): yield from коди(о,шлях+'.'+ч)
    elif 'за_місцем' in зн:
        for м,о in зн['за_місцем'].items(): yield шлях,о['коди']
    elif 'коди' in зн: yield шлях,зн['коди']
    else: yield шлях,None
# рядкові сталі споживачів
файли=[f for f in glob.glob('ядро/**/*.py',recursive=True) if 'тести' not in f and os.path.basename(f) not in ('запис.py','картка_речі.py','прийом_запису.py','покриття_запису.py','item_record.py')]
ст={}
for f in файли:
    for n in ast.walk(ast.parse(open(f).read())):
        if isinstance(n,ast.Constant) and isinstance(n.value,str): ст.setdefault(n.value,set()).add(f[5:-3])
for п,о in ПОЛЯ.items():
    чит=ст.get(п,set())
    if not чит: continue
    print(f"\n## {п} [{','.join(о['джерела'])}] читають: {', '.join(sorted(чит))}")
    for шлях,к in коди(о['значення'],п):
        k0=шлях
        д=дає.get(k0) or (дає.get(шлях.split('.')[0]) if '.' not in шлях else None) or set()
        if к is None: print('  ',шлях,'вільне; картка:',sorted(map(str,д))[:6]); continue
        нема=[x for x in к if x not in д]
        чутно=[x for x in нема if чит & ст.get(x,set())]
        print('  ',шлях,'картка дає',len(set(к)&д),'з',len(set(к)),'| НЕ дає, а читач поля називає:',чутно)
