import json,collections
Т='/tmp/apd/day2/'; П=json.load(open(Т+'правда.json')); пр,ф=П['правда'],П['на_фото']
В={k:json.load(open(f'{Т}вироки_{k}.json')) for k in('do','pislia')}
Дні=list(next(iter(пр.values())))
def кл(x): return 'ні' if x['ярус'] is None else 'придатна' if x['ярус']==0 else 'нестача'
def таб(в):
    T=collections.defaultdict(collections.Counter)
    for n in пр:
        for д in Дні:
            п=пр[n][д]
            if п=='межа': continue
            к=кл(в[n]['дні'][д]); T[д][п,к]+=1; T['разом'][п,к]+=1
    return T
if __name__=='__main__':
    a,b=таб(В['do']),таб(В['pislia'])
    print('день | судимо | ДО вірно/хибне так/хибне ні(з них нестача) | ПІСЛЯ')
    for д in ['разом',*Дні]:
        r=[]
        for T in(a,b):
            t=T[д]; вір=t['так','придатна']+t['ні','ні']+t['ні','нестача']; r.append((вір,t['ні','придатна'],t['так','нестача']+t['так','ні'],t['так','нестача'],t['ні','нестача']))
        print(д,sum(a[д].values()),*[f'{x[0]} / {x[1]} / {x[2]} (нест {x[3]}) [ні→нест {x[4]}]' for x in r],sep=' | ')
    print('\nЗМІНИ (вирок класу)')
    for n in пр:
        for д in Дні:
            x,y=В['do'][n]['дні'][д],В['pislia'][n]['дні'][д]
            if кл(x)!=кл(y):
                п=пр[n][д]; ок=lambda k:(k=='придатна')==(п=='так')
                s='межа' if п=='межа' else 'виправлено' if not ок(кл(x)) and ок(кл(y)) else 'ЗЛАМАНО' if ок(кл(x)) and not ок(кл(y)) else 'те саме'
                print(s,n,ф[n][:45],'|',д,'| правда',п,'|',кл(x),x['ярус'],x['правило'] or x['м_які'],'→',кл(y),y['ярус'],y['правило'],y['причина'],y['м_які'])
