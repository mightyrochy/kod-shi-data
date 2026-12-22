import sys,json,copy,hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0]=['/tmp/w/картка/джерела','/tmp/w/колір']
import проба
from ядро import картка_речі as К
from ядро.драбина import НОМЕР
Р={1:(1,3),2:(3,4),3:(2,4),4:(1,2),5:(1,3),6:(1,2),7:(3,5),8:(3,5),9:(1,2),10:(1,1),11:(3,4),12:(2,3),13:(0,1),14:(1,2),15:(1,1),16:(1,2),17:(3,4),18:(2,3),19:(1,2),20:(1,2),21:(1,2),22:(0,1),23:(1,2),24:(1,2),25:(2,3),26:(1,3),27:(2,4),28:(1,1),29:(2,3),30:(1,4),31:(1,2)}
Н=json.load(open('набір.json')); О=json.load(open('ошатні.json'))
DR={"поле":"dressy","скільки":"any","питання":"How dressy is it? Every level it can be part of, judged by its cloth, cut and finish.","слова":{
"loungewear":{"пояснення":"soft rest wear or plain sports gear","факти":{"dressiness":"home"}},
"casual":{"пояснення":"practical matte cloth, an easy or sporty cut","факти":{"dressiness":"everyday"}},
"neat":{"пояснення":"clean lines, smooth cloth, a tidy finish: an ordinary office","факти":{"dressiness":"neat"}},
"dressy":{"пояснення":"refined cut, soft lustre or a deliberate accent: a cocktail party","факти":{"dressiness":"smart"}},
"formal":{"пояснення":"precise, controlled and refined: a strict dress code","факти":{"dressiness":"formal"}},
"evening":{"пояснення":"strong lustre, rich texture or elaborate decoration: black tie","факти":{"dressiness":"very_smart"}},
"grand":{"пояснення":"a floor-length ball gown and what goes with it: white tie","факти":{"dressiness":"ceremonial"}}}}
def варіант(в):
    if в=='C': DR['питання']='What outfits does it belong in? Every level that fits, from the plainest to the dressiest.'
    if в in 'BC':
        п=К.ПИТАННЯ; н={}
        for k,v in п.items():
            if k=='wear_to':
                v=copy.deepcopy(v); [o['факти'].pop('dressiness',None) for o in v['слова'].values()]; del v['слова']['wedding'],v['слова']['formal meeting'],v['слова']['black tie']
                v['питання']='What is it for? Every use it is made for.'
                v['слова']['celebration']={"пояснення":"party, wedding, ceremony","факти":{"purpose":"ceremony"}}
            н[k]=v
            if k=='wear_to': н['dressy']=DR
        п.clear(); п.update(н)
варіант(sys.argv[1]); Т=Path(sys.argv[1]); Т.mkdir(exist_ok=True)
def крок(а):
    i,n=а; ф=Т/f"{hashlib.md5(i.encode()).hexdigest()}_{n}.json"
    if ф.exists(): return json.loads(ф.read_text())
    for _ in range(2):
        try: к=К.прочитати(проба.виклик(К.запит_картки(Н[i]['опис']))[0]); break
        except (ValueError,TypeError) as е: к=None; print(е)
    if к: ф.write_text(json.dumps(к,ensure_ascii=False))
    return к
with ThreadPoolExecutor(10) as e: R=list(e.map(крок,[(О[k],n) for k in Р for n in (1,2)]))
sm=0;нх=0;вх=0;ст=0;N=0;поза=0
for j,k in enumerate(Р):
    м=[]
    for к in R[2*j:2*j+2]:
        ф=[К.код([ч]).get('dressiness') for ч in к]; z=sorted({x for f in ф if f for x in f.split('–')},key=НОМЕР.get); d='–'.join([z[0],z[-1]]) if z else ''; м.append(tuple(НОМЕР[x] for x in (d.split('–') if d else [])) or None)
    м=[(x[0],x[-1]) if x else None for x in м]
    ст+=м[0]==м[1]
    for x in м:
        if x: N+=1; нх+=abs(x[0]-Р[k][0]); вх+=abs(x[1]-Р[k][1]); поза+=(abs(x[0]-Р[k][0])>1)+(abs(x[1]-Р[k][1])>1)
    print(k,Н[О[k]]['місце'],Р[k],м,Н[О[k]]['код'].get('dressiness'))
print('низ',нх/N,'верх',вх/N,'межі далі за щабель',поза,'з',2*N,'стабільні',ст,'з',len(Р))
