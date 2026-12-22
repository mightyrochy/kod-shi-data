import sys,re,gzip,json,collections
sys.path[:0]=['/tmp/w/головна/джерела','/home/user/kod-shi-data/аудит/проби/запис-речі-з-описів/без-судді']
from ядро import кольори_схеми as кс, назва_з_запису as Н
from ядро.відтінки import ВІДТІНКИ
from ядро.вимір_кольору import de00
from ядро.слово_кольору import блоки_коду
import речі as M
K=dict(M.картки())
S=collections.Counter(); ch=collections.Counter(); role=collections.Counter(); dist=collections.defaultdict(list); ex=[]
for l in gzip.open('каталог_записи_речей_v2.jsonl.gz','rt'):
    i,z=json.loads(l); k=K.get(i.split('@')[0]); col=z['код'].get('colour')
    if not k or not isinstance(col,list) or not col or not isinstance(col[0],dict): continue
    s=col[0].get('shade')
    if s not in ВІДТІНКИ: continue
    kol=[v.strip().lower() for a,v in k['п'] if a.lower().strip('~: ')=='колір']
    w=Н._СЛОВА_КРАМНИЦЬ.get(kol[0]) if len(kol)==1 else None
    if not w: S['поля нема чи невідоме слово']+=1; continue
    bl=list(блоки_коду(w[1]))
    if s in bl: S['уже в блоці слова']+=1; continue
    fam=ВІДТІНКИ[s]['родина'] in Н._сім_ї_слів()[w[1]]
    d,n=min((de00(ВІДТІНКИ[s]['lab'],ВІДТІНКИ[б]['lab']),б) for б in bl)
    if s in('light_yellowish_pink','pale_yellowish_pink','pale_yellow','light_bluish_gray'): dist[s,w[0]].append((round(d,1),n))
    if not Н._сумісне(s,w[1]): S['суперечить']+=1; continue
    S['зсунулось би']+=1; ch[s,w[0],n]+=1
    a,b=кс.нейтраль_коду(s).роль,кс.нейтраль_коду(n).роль
    if a!=b: role[a,b,w[0]]+=1; ex.append((i,s,n,w[0]))
print(S); 
for x in ch.most_common(30): print(x)
print('роль',role.most_common(25))
for k,v in sorted(dist.items(),key=lambda x:-len(x[1]))[:16]: print(k,len(v),v[0])
for w in ('milky','cream','beige','silvery','white','pink'): print(w,блоки_коду(w))
