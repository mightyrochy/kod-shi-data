"""Вироки ядра для 60 речей: sud.py do|pislia"""
import sys,os,pickle,json
В=sys.argv[1]; Д=f'/tmp/apd/day2/{В}/джерела'; os.chdir(Д); sys.path[:0]=[Д,'/tmp/apd/day2/scripts']
from ядро import записи_речей, під_день, пул
from ядро.річ import читати
import ядро; assert ядро.__file__.startswith(Д)
from dni import дні
В60=json.load(open('/tmp/apd/day2/вибірка.json')); ids={x['ід']:x['n'] for x in В60}
рядки=[р for р in pickle.load(open('/tmp/apd/day2/dz/рядки.pkl','rb')) if р['id'] in ids]
assert len(рядки)==60
рядки=[dict(р,ціна=1000.0) if ids[р['id']]=='16' else р for р in рядки]   # крамниця віддала ціну 0: вісь «показ» знімає її в кожен день — це не правило дня
СУФ=os.environ.get('SUF','')
Дні=дні(); 0 and print({н:(д.погода,д.опади,д.нагоди,д.нагода,{k:v for k,v in д.частини.items() if v}) for н,д in Дні.items()})
вих={}
for р in записи_речей.вкласти(рядки):
    рч=читати(р); n=ids[р['id']]; вих[n]={'слот':рч.слот,'без_показу':р.get('без_показу'),'збої':[str(z)[:120] for z in рч.збої],'дні':{}}
    for н,д in Дні.items():
        в=під_день.судити(рч,д)
        доп=в.вирок!=під_день.НЕ or bool(в.щаблів); яр=пул._ярус(в) if доп else None
        вих[n]['дні'][н]=dict(вирок=в.вирок,ярус=яр,правило=в.правило,причина=в.причина,м_які=[list(x) for x in в.м_які],щаблів=в.щаблів,осі={k:[v[0],v[1]] for k,v in в.свідчення.items() if v[0]!=під_день.ТАК or v[1]})
json.dump(вих,open(f'/tmp/apd/day2/вироки_{В}{СУФ}.json','w'),ensure_ascii=False,indent=1)
import collections; print(В,collections.Counter('ні' if x['ярус'] is None else x['ярус'] for v in вих.values() for x in v['дні'].values())); print({n:(v['слот'],v['без_показу'],v['збої']) for n,v in вих.items() if v['без_показу'] or v['збої'] or v['слот'] in('інше',None)})
