import re,json,sys,collections
sys.path.insert(0,'.')
from ядро import записи_речей as Z, картка_речі as К
from ядро.відтінки import ВІДТІНКИ
from ядро.вимір_кольору import de00
Б="black white grey gray beige brown red orange yellow green blue purple pink violet lilac lavender burgundy olive khaki navy cream ivory turquoise teal mint coral peach mustard gold silver camel taupe sage fuchsia magenta plum mauve rose cobalt emerald terracotta rust lime chartreuse aqua cyan indigo denim salmon apricot wine maroon crimson scarlet tan sand ecru".split()
М="light dark pale deep bright vivid soft muted dusty warm cool medium mid neon hot rich pastel powder baby sky royal electric forest bottle grass kelly acid neutral intense saturated very faded washed icy ice brick chocolate caramel lemon golden steel slate charcoal reddish pinkish bluish greenish yellowish purplish brownish grayish greyish orange lime blood cherry candy fluorescent true bold strong deepest cobalt navy olive sage mint coral rose raspberry berry".split()
рх=re.compile(r"\b((?:(?:%s)(?:,? |-)(?:and |to |slightly )?){0,3}(?:%s))\b"%("|".join(М),"|".join(Б)))
сум=collections.defaultdict(list); n=0
for ід,з,_,в in Z.рядки_архіву('каталог_записи_речей_v2.jsonl.gz'):
    if not з: continue
    c=з['код'].get('colour')
    if not isinstance(c,list) or not c or not isinstance(c[0],dict) or not isinstance(c[0].get('shade'),str) or c[0]['shade'] not in ВІДТІНКИ: continue
    if (c[0].get('share') or 0)<.8: continue
    n+=1
    m=рх.search(з['опис'].lower()[:500])
    if m: сум[m[1].replace(',','').replace('gray','grey')].append((c[0]['shade'],ід))
print('одноколірних',n,'фраз',len(сум),'з фразою',sum(map(len,сум.values())))
вих=[]
for ф,л in сум.items():
    L=[ВІДТІНКИ[s]['lab'] for s,_ in л]; m=[sorted(x)[len(x)//2] for x in zip(*L)]
    d=sorted((de00(m,к['lab']),и) for и,к in К.КОЛЬОРИ.items())
    вих.append((len(л),ф,m,d[0],d[1],л[0][1]))
вих.sort(reverse=True); json.dump(вих,open('/tmp/w/кольори/фрази.json','w'),ensure_ascii=False)
усі=sum(x[0] for x in вих if x[0]>=3)
for п in (6,8,10,12): print(п,round(sum(x[0] for x in вих if x[0]>=3 and x[3][0]>п)/усі,3))
print('--- далекі, від 8 речей')
for x in вих:
    if x[0]>=8 and x[3][0]>7: print(x[0],x[1],[round(a) for a in x[2]],'→',x[3][1],round(x[3][0],1))
import random; random.seed(1)
D=[];кодів=[];одн=0;пар=0
for ф,л in сум.items():
    if len(л)<10 or len(ф.split())+ф.count('-')<2: continue
    кодів.append((len(л),ф,len({s for s,_ in л})))
    for _ in range(min(200,len(л)*2)):
        a,b=random.sample(л,2); пар+=1; одн+=a[0]==b[0]; D.append(de00(ВІДТІНКИ[a[0]]['lab'],ВІДТІНКИ[b[0]]['lab']))
D.sort(); print('та сама фраза у двох речей: той самий код',одн/пар,'медіана ΔE',D[len(D)//2],'3-й квартиль',D[len(D)*3//4]); print(sorted(кодів,reverse=True)[:14])
json.dump({ф:[i for _,i in л] for ф,л in сум.items()},open('/tmp/w/кольори/ід.json','w'),ensure_ascii=False)
