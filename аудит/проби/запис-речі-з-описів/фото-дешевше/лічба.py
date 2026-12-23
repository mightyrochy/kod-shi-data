import sys,json,glob; sys.path.insert(0,'/tmp/w/фч')
import кадри_речі as К, numpy as np
from PIL import Image
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
Р=json.load(open('/tmp/w/фч/речі.json'))
def р(n):
    ім=[Image.open(f'/tmp/w/фч/к/{n}_{j}.jpg').convert('RGB') for j in Р[n]['є']]
    T=lambda v: sum(К.токенів(i.size) for _,i in v)
    в={'як є':К.підготувати(ім,1000,0,0),'без повторів':К.підготувати(ім,1000,0,1),'обрізка':К.підготувати(ім,1000,1,0),'разом':К.підготувати(ім)}
    for s in(900,800,700,600): в[f'разом {s}']=[(н,i.resize((max(1,round(i.width*s/1000)),max(1,round(i.height*s/1000))))) for н,i in в['разом']]
    for m in(900,800,700,600): в[f'межа {m}']=К.підготувати(ім,межа=m)
    сл=[К._слід(i) for i in ім]; пари=[(round(float(np.abs(сл[a]-сл[b]).mean()),1),a,b) for a in range(len(ім)) for b in range(a) if abs(ім[a].width/ім[a].height-ім[b].width/ім[b].height)<.03]
    обр=[(j,ім[j].size,i.size) for j,i in в['обрізка']]
    return n,{k:(len(v),T(v)) for k,v in в.items()},sorted(пари)[:2],обр
if __name__=='__main__':
    with ProcessPoolExecutor(4) as п: X=list(п.map(р,[n for n in Р if Р[n]['є']],chunksize=8))
    json.dump(X,open('/tmp/w/фч/лічба.json','w'))
    for наб in('60','каталог'):
        Y=[x for x in X if (x[0][0]=='r')==(наб=='каталог')]; print(наб,len(Y))
        for k in Y[0][1]: print('  ',k,'кадрів',round(sum(x[1][k][0] for x in Y)/len(Y),2),'токенів',round(sum(x[1][k][1] for x in Y)/len(Y)))
        q=[1-К.токенів(b)/К.токенів(a) for x in Y for _,a,b in x[3]]; print('   кадрів обрізано >10%:',round(sum(v>.1 for v in q)/len(q),2),'>30%',round(sum(v>.3 for v in q)/len(q),2))
    print(sorted([(p[0],x[0],p[1],p[2]) for x in X for p in x[2]])[:45])
