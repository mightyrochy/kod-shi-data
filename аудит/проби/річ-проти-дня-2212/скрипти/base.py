import sys,json,gzip,collections
sys.path.insert(0,'/tmp/apd/rec2/src/джерела'); Т='/tmp/apd/rec2/'
from pathlib import Path
from ядро import запис as З, картка_речі as К, записи_речей, під_день, ситуація as С
from ядро.поняття import НЕ_ПЕВНИЙ, Факт, Етап
from ядро.річ import читати
В=json.load(open(Т+'вибірка.з-замінами.json')); X={x['n']:x for x in В}
if not Path(Т+'архів40.json').exists():
    ids={x['ід'] for x in В}; A={}
    for l in gzip.open(Т+'src/джерела/каталог_записи_речей_v2.jsonl.gz','rt',encoding='utf-8'):
        i,r=json.loads(l)
        if i in ids: A[i]=r
    json.dump(A,open(Т+'архів40.json','w'),ensure_ascii=False,indent=1)
А=json.load(open(Т+'архів40.json')); assert len(А)==40
def запис(м,n):
    if м=='архів': return А[X[n]['ід']]
    return json.load(open(f'{Т}записи_{м}/{n}.json'))['запис']
