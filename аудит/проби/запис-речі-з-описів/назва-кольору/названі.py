"""названі_кольори (що назвала модель) проти код.colour у 3 7xx записах архіву; звідки різниця: синонім, найближчий, порядок чи інше."""
import gzip,json,sys,glob
from collections import Counter
sys.path[:0]=['/tmp/w/головна/джерела']
from ядро.відтінки import ВІДТІНКИ,СИНОНІМИ
from ядро.вимір_кольору import de00
к=Counter();г=Counter();пр=Counter()
def сп(x): return [y.get('shade') if isinstance(y,dict) else y for y in x] if isinstance(x,list) else [x] if isinstance(x,str) else []
for l in gzip.open('/tmp/w/головна/джерела/каталог_записи_речей_v2.jsonl.gz','rt'):
    i,z=json.loads(l); н=z.get('названі_кольори')
    if not н: continue
    a=[x for x in сп(н) if isinstance(x,str)]; b=[x for x in сп(z['код'].get('colour')) if isinstance(x,str)]
    к['записів']+=1
    if not a or not b: к['нема коду чи назви']+=1; continue
    a0,b0=a[0],b[0]
    v=('те саме' if a0==b0 else 'синонім' if СИНОНІМИ.get(a0)==b0 else 'той самий склад, інший порядок' if a0 in b else 'назва з реєстру, код інший' if a0 in ВІДТІНКИ else 'назва поза реєстром і синонімами, код є')
    г[v]+=1
    if v not in('те саме',): пр[(v,a0,b0)]+=1
    усі=all(x in b or СИНОНІМИ.get(x) in b for x in a); к['усі назви знайдено в коді дослівно чи синонімом']+=усі
print(к);print(г)
for v in г: print(v,[(a,b,n) for (q,a,b),n in пр.most_common() if q==v][:14])
