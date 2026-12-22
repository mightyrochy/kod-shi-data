import sys,re,gzip,json,collections
sys.path[:0]=['/tmp/w/головна/джерела','/home/user/kod-shi-data/аудит/проби/запис-речі-з-описів/без-судді']
from ядро import кольори_схеми as кс
from ядро.відтінки import ВІДТІНКИ
import речі as M
K=dict(M.картки())
U=[('молочн/крем/айв/біл',r'молоч|айвор|крем|біл|екрю|ваніл|milk|ivory|cream|white|ecru|слонов|перл'),('беж/пісок/капуч',r'беж|пісоч|капуч|нюд|тілес|beige|кемел|лате|мокко|sand|nude'),('рожев/пудр/персик',r'рожев|пудр|персик|pink|powder|peach|лосос|корал|блаш'),('сір',r'сір|gr[ea]y'),]
E=[('cream/off-white',r'cream|ivory|off-white|milky|milk|ecru|white|vanilla|oatmeal|eggshell'),('beige',r'beige|sand|nude|taupe|greige|champagne|tan'),('pink',r'pink|blush|peach|rose|powder|salmon|coral|apricot')]
rx=re.compile('|'.join('(?P<g%d>\\b(?:%s))'%(n,r) for n,(_,r) in enumerate(E)))
f=lambda s:next((n for n,r in U if re.search(r,s)),'інше')
R=collections.defaultdict(collections.Counter); D=collections.defaultdict(collections.Counter); oth=collections.Counter(); place=collections.Counter(); X=collections.Counter()
for l in gzip.open('каталог_записи_речей_v2.jsonl.gz','rt'):
    i,z=json.loads(l); col=z['код'].get('colour')
    if not isinstance(col,list) or not col or not isinstance(col[0],dict): continue
    s=col[0].get('shade')
    if s not in('pale_yellowish_pink','light_yellowish_pink'): continue
    k=K.get(i.split('@')[0]); kol=[v.strip().lower() for a,v in (k or {'п':[]})['п'] if a.lower().strip('~: ')=='колір' and not re.search('[/,]',v)]
    a=f(kol[0]) if kol else 'поля нема'; R[s][a]+=1
    if a=='інше': oth[kol[0][:22]]+=1
    t=str(z['код'].get('colour_regions'))
    if not rx.search(t.lower()): t=z.get('опис','')
    m=rx.search(t.lower()); b=E[int(m.lastgroup[1])][0] if m else 'нема'
    D[s][b]+=1; X[a,b]+=1
    if a.startswith('рож') or b=='pink': place['рожеве хоч за одним']+=1
print({s:(ВІДТІНКИ[s]['lab']) for s in('pale_yellowish_pink','light_yellowish_pink','pale_yellow','yellowish_white','pale_pink')},кс.ВОРОТА_ТОНУ)
for s in R: print(s,sum(R[s].values()),dict(R[s]),dict(D[s]))
print(X.most_common(20)); print(oth.most_common(14)); print(place)
