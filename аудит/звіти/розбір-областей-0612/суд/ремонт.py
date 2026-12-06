"""Ремонт: склад і заяви до (промпт ремонту) й після (промпт вибору, образи після ремонту) — усі руки."""
import pickle,json
from collections import Counter
образи,хід=pickle.load(open('/tmp/розбір/суд/прогін.pkl','rb'))
def міра(v):
    fs=[x for x in v['findings'] if x['register']!='утримано']
    return len(fs), sum(1 for x in fs if x.get('strength') in('strong','hard') or x['register'] in('strong','hard')), Counter(x['register'] for x in fs)
підсумок=Counter(); рядки=[]
for sc,рр in хід.items():
    for р,ee in рр.items():
        for i,e in enumerate(ee):
            if e['вид']!='ремонт': continue
            до={v['id']:v for v in e['verdicts']}
            # нуль кандидатів на ремонт: які образи мали ремонтні заяви
            з_ремонтом=[v['id'] for v in e['verdicts'] if any(x.get('repair') for x in v['findings'] if x['register']!='утримано')]
            відп=[(o.get('id'),tuple(o.get('items') or ())) for o in ((e['ans'] or {}).get('outfits') or [])]
            наступ=next((x for x in ee[i+1:] if x['вид'] in('вибір','ремонт')),None)
            if наступ and наступ['вид']=='ремонт': 
                рядки.append(f"{sc} р{р} {e['f']}: повторений ремонт (відповідь {len(відп)} образів)"); підсумок['ремонт_повторено']+=1; continue
            після={v['id']:v for v in (наступ['verdicts'] if наступ else [])}
            рядки.append(f"{sc} р{р} {e['f']}: до вибору {len(до)} образів, з ремонтними заявами {len(з_ремонтом)}, модель повернула {len(відп)}; у вибір пішло {len(після)}")
            for ід,items in відп:
                пі=next((v for k,v in після.items() if k.split(':')[0]==ід and tuple(v['items'])==items),None)
                д=до.get(ід)
                if д is None: рядки.append(f"   {ід}: нового id"); continue
                if пі is None:
                    рядки.append(f"   {ід}: ремонтований склад {items} не дійшов до вибору (читач відкинув)"); підсумок['відкинуто_читачем']+=1; continue
                a,b=міра(д),міра(пі)
                змін=set(д['items'])^set(пі['items'])
                вердикт='без_змін_складу' if not змін else ('краще' if b[0]<a[0] else 'гірше' if b[0]>a[0] else 'стільки_ж')
                підсумок[вердикт]+=1
                рядки.append(f"   {ід}: {д['items']} -> {пі['items']}; заяв {a[0]}->{b[0]}; {dict(a[2])}->{dict(b[2])} => {вердикт}")
            # образи, що мали ремонтні заяви, але випали з вибору
            випали=[k for k in до if not any(k2.split(':')[0]==k for k2 in після)]
            рядки.append(f"   випали з вибору після ремонту: {len(випали)} {випали}"); підсумок['випало_образів']+=len(випали)
print('\n'.join(рядки)); print(dict(підсумок))
