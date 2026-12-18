#!/usr/bin/env python3
"""Таблиця обмінів проходу: читає запис/обміни.jsonl і запис-2/обміни.jsonl, друкує рядок на обмін (без оцінок)."""
import json, sys, os
корінь = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def тексти(q):
    r = []
    for m in q.get('messages', []):
        c = m['content']
        if isinstance(c, str): r.append(c)
        else:
            for b in c:
                if b.get('type') == 'text': r.append(b['text'])
    return '\n'.join(r)
def роль(т):
    try:
        i = т.index('{'); о = json.loads(т[i:]) if т.strip().endswith('}') else None
    except Exception: о = None
    if о and isinstance(о, dict):
        t = о.get('task', {})
        if isinstance(t, dict) and t.get('role'): return t['role']
    return т[:100].replace('\n', ' ')
def відп_текст(в):
    try: о = json.loads(в)
    except Exception: return в
    return ''.join(b.get('text', '') for b in о.get('content', []) if b.get('type') == 'text') if isinstance(о, dict) and 'content' in о else json.dumps(о, ensure_ascii=False)
рядки = []
for ч, тека in ((1, 'запис'), (2, 'запис-2')):
    for л in open(os.path.join(корінь, тека, 'обміни.jsonl'), encoding='utf8'):
        d = json.loads(л); q = json.loads(d['запит'])
        u = {}
        if d.get('відповідь'):
            try: u = json.loads(d['відповідь']).get('usage', {})
            except Exception: pass
        рядки.append((d['номер'], ч, d['крок_черги'], d['час'][11:19], d.get('с'), d.get('статус') or ('заглушка' if d.get('заглушка') else d.get('помилка')),
          q.get('model'), роль(тексти(q))[:110], u.get('input_tokens'), u.get('cache_read_input_tokens'), u.get('output_tokens'), d.get('заголовки', {}).get('x-cost-usd')))
рядки.sort()
if len(sys.argv) > 1 and sys.argv[1] == 'md':
    print('| № | частина | крок черги | час UTC | с | статус | модель | що просить | вхід ток. | кеш | вихід ток. | $ |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
    for r in рядки: print('| ' + ' | '.join('' if x is None else str(x).replace('|', '/') for x in r) + ' |')
else:
    for r in рядки: print(*r, sep=' | ')
