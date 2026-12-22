import json,проба
assert 'two-faced' in проба.рамено('G')
о=проба.описи(); р=json.load(open('/tmp/w/сторінка/речі.json'))
проба.прогін('G','стор',1,{x['ід']:x['опис'] for x in р})
проба.прогін('G','d1',1,о['d1']);проба.прогін('G','d1',2,о['d1']);проба.прогін('G','d2',1,о['d2'])
проба.прогін('G','прав',1,{x['ід']:x['опис'] for x in json.load(open('правда.json'))})
for н in('E_стор_1','G_стор_1','E_d1_1','F_d1_1','G_d1_1'):
    в=json.load(open(f'в/{н}.json'))['в']; print(н,'unknown',sum(not isinstance(v,list) or not v or v[0].get('name')=='unknown' for v in в.values()),'з',len(в))
в=json.load(open('в/G_стор_1.json'))['в']
for n,x in enumerate(р,1):
    if n in(2,3,8,12,13,23,26,28,34,40): print(n,[(c.get('name'),c.get('depth'),c.get('clarity'),c.get('share')) for c in в[x['ід']]] if isinstance(в[x['ід']],list) else в[x['ід']])
