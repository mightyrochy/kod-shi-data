import json,sys,gzip
from collections import Counter,defaultdict
from statistics import median,mean
sys.path[:0]=['/tmp/w/головна/джерела']
from ядро.вимір_кольору import de00
from ядро.відтінки import ВІДТІНКИ
L=lambda а,д,п:json.load(open(f'в/{а}_{д}_{п}.json'))['в']
def D(x,y): return de00(ВІДТІНКИ[x]['lab'],ВІДТІНКИ[y]['lab'])
арх={i:z for i,z in map(json.loads,gzip.open('/tmp/w/головна/джерела/каталог_записи_речей_v2.jsonl.gz','rt'))}
код2=json.load(gzip.open('/tmp/w/головна/аудит/проби/запис-речі-з-описів/опис-від-фото/вибірка-300/код.json.gz'))
def гол(v):
    if isinstance(v,list) and v and isinstance(v[0],dict): return v[0].get('shade')
A0={i:гол(арх[i]['код'].get('colour')) for i in L('A','d1',1)}
def п2(i):
    т=код2.get(i); 
    try: т=json.loads(т) if isinstance(т,str) else т
    except Exception: return None
    к=(т or {}).get('code',{}).get('colour'); return гол(к)
зап2={i:z for i,z in map(json.loads,gzip.open('/tmp/w/головна/аудит/проби/запис-речі-з-описів/опис-від-фото/вибірка-300/записи.jsonl.gz','rt'))}
A2={i:гол(зап2.get(i,{}).get('код',{}).get('colour')) for i in A0}
def пара(н,a,b):
    с=[i for i in a if a.get(i) in ВІДТІНКИ and b.get(i) in ВІДТІНКИ]; d=[D(a[i],b[i]) for i in с]
    поза=sum(1 for i in a if a.get(i) and a[i] not in ВІДТІНКИ)+sum(1 for i in b if b.get(i) and b[i] not in ВІДТІНКИ)
    print(f'{н:34} n={len(с)} той самий {mean(x==0 for x in d):.0%} середня ΔE {mean(d):.1f} >10: {mean(x>10 for x in d):.0%} >20: {mean(x>20 for x in d):.0%} поза {поза}')
пара('архів d1 ~ великий d2',A0,A2)
for а in 'AB':
    пара(а+' той самий опис, два проходи',L(а,'d1',1),L(а,'d1',2)); пара(а+' два описи',L(а,'d1',1),L(а,'d2',1))
    пара(а+' ~ архів d1',L(а,'d1',1),A0)
пара('A ~ B',L('A','d1',1),L('B','d1',1))
c1,c2,c3=L('C','d1',1),L('C','d1',2),L('C','d2',1)
н=lambda s:str(s).lower().strip()
print('C проходи',mean(н(c1[i])==н(c2[i]) for i in c1),'описи',mean(н(c1[i])==н(c3[i]) for i in c1))
if len(sys.argv)>1:
    a1,a2,a3,b1,b3=L('A','d1',1),L('A','d1',2),L('A','d2',1),L('B','d1',1),L('B','d2',1)
    for i in list(c1)[:90]: print(c1[i],'|',c3[i],'|| A',a1[i],a2[i],a3[i],'|| B',b1[i],b3[i],'|| арх',A0[i],A2[i])
