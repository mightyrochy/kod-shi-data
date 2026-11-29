"""Скільки нових речей ремонт бере з вітрини (showcase) і з якого місця черги свого виду — по всіх записаних обмінах.

Запуск з кореня: `python3 аудит/проби/ядро-запит-обсяг/ремонт_вітрина.py аудит/проби` (крок 3 наряду Ядро-запит-складання-обсяг:
чи потрібна ремонтові вся вітрина, чи досить речей образу й кількох замін виду)."""
import json, glob, sys, collections
підсумок = collections.Counter(); місця = []
for f in sorted(glob.glob(sys.argv[1] + '/**/обміни.jsonl', recursive=True)):
    for i, l in enumerate(open(f, encoding='utf-8'), 1):
        try:
            r = json.loads(l); з = r['запит']['messages'][0]['content']
            t = з[-1]['text'] if isinstance(з, list) else з
            b = json.loads(t)
        except Exception:
            continue
        if not isinstance(b, dict) or 'showcase' not in b or 'candidates' not in b:
            continue
        try:
            a = json.loads(''.join(c['text'] for c in json.loads(r['відповідь'])['content'] if c['type'] == 'text'))
        except Exception:
            підсумок['відповідь_не_json'] += 1; continue
        cols = b['candidates']['cols']; ki = cols.index('kind')
        kind = {x[0]: x[ki] for x in b['candidates']['rows']}
        черга = collections.defaultdict(list)
        for x in b['candidates']['rows']:
            if x[0] in b['showcase']:
                черга[x[ki]].append(x[0])
        поз = {н: і + 1 for в in черга.values() for і, н in enumerate(в)}
        старі = {}
        for о in b['verdict']:
            старі[о['id']] = {(it['n'] if isinstance(it, dict) else it) for it in о['items']}
        склад_усіх = set().union(*старі.values()) if старі else set()
        підсумок['ремонтів'] += 1
        for о in a.get('outfits', []):
            for н in о.get('items', ()):
                if н in старі.get(о['id'], set()):
                    continue
                if н in склад_усіх:
                    підсумок['з_інших_образів'] += 1
                elif н in поз:
                    підсумок['з_вітрини'] += 1; місця.append((kind.get(н), поз[н], f.split('/')[-3:-1], i))
                else:
                    підсумок['поза_запитом'] += 1
print(dict(підсумок))
print(sorted(місця, key=lambda м: -м[1])[:40])
print('місце в черзі виду: макс', max((м[1] for м in місця), default=None), 'розподіл', collections.Counter(min(м[1], 20) for м in місця))
