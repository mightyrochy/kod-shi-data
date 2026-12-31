import sys,os,gzip,json,time,cProfile,pstats
sys.path.insert(0,'.'); prof='-p' in sys.argv
from ядро import готовий_каталог as г, протокол as п
д=open(sys.argv[2],'rb').read()
г.лише_з_файла(); print('прийнято', г.прийняти(д, *г.підпис(д)))
t=time.time()
for _ in п.каталог_кроками({'каталог':'каталог_brief.xml'}): pass
print('каталог',round(time.time()-t,1))
import bridge
ід={}; r=[json.loads(l) for l in gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'prof_ob_%s.txt.gz'%sys.argv[1]),'rt')]
i=0
while i+1<len(r):
    в,о=r[i],r[i+1]; i+=2
    т=json.dumps(в,ensure_ascii=False)
    P=cProfile.Profile() if prof and в.get('дія')=='відповідь' and о['с']>3 else None
    t=time.time(); P and P.enable(); рез=п.виклик(т); P and P.disable(); s=time.time()-t
    print(в.get('дія'),в.get('ключ'),'браузер',о['с'],'тут',round(s,2),'тотожно' if рез==о['вих'] else 'ІНАКШЕ %d/%d'%(len(рез),len(о['вих'])),flush=True)
    if P: pstats.Stats(P).sort_stats('cumulative').print_stats(45)
