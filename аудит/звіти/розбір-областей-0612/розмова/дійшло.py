"""Що з Ситуації дійшло в запити після розмови: складання (case/day), руки 3–4 (case), картка (facts state=known)."""
import sys, json
sys.path.insert(0, '/tmp/розбір/розмова')
from витяг import сцени, обміни, обʼєкт

def стисло(в):
    if isinstance(в, dict) and 'value' in в:
        return в['value']
    return в

for сц in сцени():
    print('=' * 10, сц)
    бачено = set()
    for н, вид, т, відп in обміни(сц):
        if вид in ('складання', 'рука34', 'вибір', 'ремонт') and вид not in бачено:
            о = обʼєкт(т)
            if not о: continue
            бачено.add(вид)
            case = dict(о.get('case') or {})
            day = о.get('day') or case.pop('day', {})
            відомо = {к: стисло(в) for к, в in {**case, **day}.items() if в not in ('unknown', [], None) and к != 'unknown'}
            print(f'  {вид} {н}:', json.dumps(відомо, ensure_ascii=False)[:1500])
        if вид == 'картка' and 'картка' not in бачено:
            о = обʼєкт(т[т.find('{"task"'):]) if '{"task"' in т else обʼєкт(т)
            if not о or 'facts' not in о: continue
            бачено.add('картка')
            відомі = {ф['field']: ф['value'].get('значення') if isinstance(ф['value'], dict) else ф['value']
                      for ф in о['facts'].values() if ф.get('state') == 'known'}
            print(f'  картка {н}: поля known:', json.dumps(відомі, ensure_ascii=False)[:1500])
            print('    стани фактів картки:', sorted({ф.get('state') for ф in о['facts'].values()}))
