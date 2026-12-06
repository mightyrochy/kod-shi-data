"""Прогін пачки 06.12: правила × результат на всіх суджених образах; хід руки 1 від складання до вибору; ремонт."""
import sys,json,re; sys.path.insert(0,'/tmp/розбір/суд')
from спільне import *
from collections import Counter, defaultdict
ПРАВИЛА=json.load(open('/home/user/kod-shi-data/джерела/ядро/дані/правила.json'))
ЧЕК=json.load(open('/home/user/kod-shi-data/джерела/ядро/дані/чеклісти.json'))
# правило -> пункти чекліста, що несуть його стан у запиті
ПУНКТИ=defaultdict(list)
for г,пп in ЧЕК.items():
    for н,п in пп.items():
        for к in п.get('правила',()): ПУНКТИ[к].append(f'{г}.{н}')
РУКА1={'ж1_робота_блуза_фото':(148,'#4·01'),'ж1_робота_дощ_замша':(145,'#4·01'),'ж2_йога_зранку':(147,'#87·01'),
       'ж2_похорон_срібло':(148,'#240·01'),'ж7_звичайний_день_кеди':(151,'#201·01'),'ж7_мороз_без_відкритого':(149,'#76·01'),
       'ж8_зима':(145,'#59·01')}
def стан_правила(код, чл):
    п=ПРАВИЛА[код]
    if 'не_передавати' in п: return ('не_передається',None)
    if код in чл: s=чл[код]; return (s['стан'], s.get('поле'))
    if 'спільна_перевірка' in п:
        s=чл.get(п['спільна_перевірка']); 
        return (s['стан'],s.get('поле')) if s else ('нема_в_запиті',None)
    for ключ in ПУНКТИ.get(код,()):
        s=чл.get(ключ)
        if s: return (s['стан'],s.get('поле'))
    return ('нема_в_запиті',None)
образи={}   # ключ -> дані
хід=defaultdict(lambda: defaultdict(list))
for sc in СЦЕНИ:
    руки_ід={1:set(),2:set()}
    for f,вид,q,a,d in обміни(sc):
        if вид=='інше': continue
        if вид=='складання':
            pool=q['pool']; sig=(len(pool['rows']),pool['rows'][0][0])
            рука=1 if РУКА1.get(sc)==sig else 2
            outs=(a or {}).get('outfits') or []
            руки_ід[рука]|={o.get('id') for o in outs}
            види={r[0]:r[2] for r in pool['rows']}
            хід[sc][рука].append(dict(f=f,вид=вид,retry=q.get('retry'),outs=[(o.get('id'),o.get('items',[])) for o in outs],
                                      види=види,required=q.get('required_kinds'),warm={r[0]:r[4] for r in pool['rows']}))
            continue
        vs=q['verdict']; ids={v['id'] for v in vs}
        рука=1 if ids & руки_ід[1] else 2
        rows={r[0]:r for r in q['candidates']['rows']}; cols=q['candidates']['cols']
        хід[sc][рука].append(dict(f=f,вид=вид,retry=q.get('retry'),verdicts=vs,ans=a,rows=rows,cols=cols,case=q.get('case'),day=q.get('day'),required=q.get('required_kinds')))
        спільний=(q.get('set') or {}).get('shared_checklist') or {}
        for v in vs:
            v=dict(v, checklist={**спільний, **v['checklist']})
            ключ=(sc,рука,v['id'],tuple(v['items']))
            образи[ключ]=v
json.dump({'образів':len(образи)},open('/tmp/розбір/суд/прогін_лічба.json','w'))
# ── правила × результат
def таблиця(фільтр):
    т=defaultdict(Counter); поля=defaultdict(Counter); n=0
    for ключ,v in образи.items():
        if not фільтр(ключ): continue
        n+=1
        чл=v['checklist']; зн=v.get('findings',[])
        for код in ПРАВИЛА:
            стан,поле=стан_правила(код,чл)
            мої=[x for x in зн if x['rule']==код]
            сказано=[x for x in мої if x['register']!='утримано']
            утр=[x for x in мої if x['register']=='утримано']
            if сказано: рез='заява' if стан=='суджено' else f'заява_при_{стан}'
            elif утр: рез='лише_утримано'
            elif стан=='суджено': рез='дотримано'
            else: рез=стан
            т[код][рез]+=1
            if стан=='немає_входу' and not сказано: поля[код][поле]+=1
    return n,т,поля
вих={}
for назва,ф in (('рука1',lambda k:k[1]==1),('усі',lambda k:True)):
    n,т,поля=таблиця(ф)
    вих[назва]={'образів':n,'таблиця':{к:dict(в) for к,в in т.items()},'поля':{к:dict(в) for к,в in поля.items()}}
json.dump(вих,open('/tmp/розбір/суд/правила_наживо.json','w'),ensure_ascii=False,indent=1)
json.dump({sc:{str(р):[{k:(v if k not in('verdicts','rows','види','warm') else None) for k,v in e.items()} for e in ee] for р,ee in рр.items()} for sc,рр in хід.items()},
          open('/tmp/розбір/суд/хід_рук.json','w'),ensure_ascii=False,indent=1,default=str)
import pickle; pickle.dump((dict(образи),{sc:dict(рр) for sc,рр in хід.items()}),open('/tmp/розбір/суд/прогін.pkl','wb'))
for назва in вих: print(назва, вих[назва]['образів'])
