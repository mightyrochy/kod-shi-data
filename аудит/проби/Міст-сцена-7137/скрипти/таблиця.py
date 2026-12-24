#!/usr/bin/env python3
"""Обміни проходу через міст із запису `обміни.jsonl`: статуси, x-model, зусилля, токени й ціна за прайсом Sonnet
($ за мільйон: вхід 2, вихід 10, запис кешу 2,50 на 5 хв і 4 на годину, читання кешу 0,10; міст `x-cost-usd` для
Claude не шле). Запуск: python3 таблиця.py <тека запису> [<тека запису> …]"""
import json, sys
from collections import Counter
from datetime import datetime
from pathlib import Path


def ціна(u):
    кеш = u.get('cache_creation') or {}
    година = кеш.get('ephemeral_1h_input_tokens', 0)
    пять = u.get('cache_creation_input_tokens', 0) - година
    return (u.get('input_tokens', 0) * 2 + u.get('output_tokens', 0) * 10 + пять * 2.5 + година * 4
            + u.get('cache_read_input_tokens', 0) * 0.10) / 1e6


def обміни(тека):
    for л in (Path(тека) / 'обміни.jsonl').read_text(encoding='utf-8').splitlines():
        д = json.loads(л)
        try: в = json.loads(д.get('відповідь') or '{}')
        except ValueError: в = {}
        yield д, json.loads(д['запит']), в


def час(т): return datetime.fromisoformat(т.replace('Z', '+00:00'))


for тека in sys.argv[1:]:
    ряд = list(обміни(тека))
    заглушки = [x for x in ряд if x[0].get('заглушка')]
    справжні = [x for x in ряд if not x[0].get('заглушка') and str(x[1].get('model', '')).startswith('claude-')]
    print('==', тека)
    print('звернень до Claude', len(справжні), '· статуси', dict(Counter(x[0].get('статус') for x in справжні)),
          '· до моста не пущено (примірка)', len(заглушки))
    print('модель запиту', dict(Counter(x[1]['model'] for x in справжні)),
          '· x-model', dict(Counter(x[0]['заголовки'].get('x-model') for x in справжні)))
    print('x-thinking', dict(Counter(x[0]['заголовки'].get('x-thinking') for x in справжні)),
          '· x-attempts', dict(Counter(x[0]['заголовки'].get('x-attempts') for x in справжні)),
          '· temperature', dict(Counter(x[0]['заголовки'].get('x-temperature') for x in справжні)))
    print('stop_reason', dict(Counter(x[2].get('stop_reason') for x in справжні)))
    with_ = lambda к: sum((x[2].get('usage') or {}).get(к, 0) for x in справжні)
    думки = sum(((x[2].get('usage') or {}).get('output_tokens_details') or {}).get('thinking_tokens', 0) for x in справжні)
    print('вхід', with_('input_tokens'), '· вихід', with_('output_tokens'), '(думки %d)' % думки,
          '· запис кешу', with_('cache_creation_input_tokens'), '· читання кешу', with_('cache_read_input_tokens'),
          '· секунд моста %.1f' % sum(x[0].get('с') or 0 for x in справжні))
    print('ціна Claude $%.4f' % sum(ціна(x[2].get('usage') or {}) for x in справжні))
    for д, з, в in справжні:
        c = з['messages'][-1]['content']
        т = c if isinstance(c, str) else ' '.join(b.get('text', '') for b in c if b.get('type') == 'text')
        u = в.get('usage') or {}
        print('  %2d крок %3s %s %6.1f с %s вх %6d вих %5d кеш %d/%d $%.4f | %s' % (
            д['номер'], д['крок_черги'], д['час'][11:19], д.get('с') or 0, д.get('статус'), u.get('input_tokens', 0),
            u.get('output_tokens', 0), u.get('cache_creation_input_tokens', 0), u.get('cache_read_input_tokens', 0), ціна(u),
            т[:90].replace('\n', ' ')))
