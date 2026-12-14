#!/usr/bin/env python3
"""Лічильник повтору: python3 -I порахувати.py → друкує підсумок викликів (JSON) і таблицю для ЗВІТ.md."""
import json, glob, os, re, sys
K = os.path.dirname(os.path.abspath(__file__))
СЦЕНИ = ['ж7_звичайний_день_кеди', 'ж2_похорон_срібло', 'ж1_робота_дощ_замша']
ПРИКРАСИ = {'earrings', 'necklace', 'bracelet', 'ring', 'brooch'}
def вид(q):
    m = {}
    c = q['pool']['cols']; i = c.index('n'); k = c.index('kind')
    for r in q['pool']['rows']: m[r[i]] = r[k]
    for h in q.get('her_items') or []:
        kk = h['record']['kind']; m[h['n']] = kk[0] if isinstance(kk, list) else kk
    return m
def розбір(текст):
    t = текст.strip()
    t = re.sub(r'^```(?:json)?\s*|\s*```$', '', t)
    return json.loads(t)
ВАР = ('стар', 'нов', 'рішення')
рез = {}
for с in СЦЕНИ:
    q = json.load(open(f'{K}/запити/{с}__стар.json', encoding='utf-8'))
    м = вид(q)
    for в in ВАР:
        for н in range(1, 5):
            д = json.load(open(f'{K}/відповіді/{с}__{в}__{н}.json', encoding='utf-8'))
            if д.get('is_error') or д.get('subtype') != 'success':
                рез[(с, в, н)] = {'збій': str(д.get('result'))[:200]}; continue
            два = False
            try: о = розбір(д['result'])['outfits']
            except Exception as e:
                # відповідь із двома JSON-документами: беремо останній (після «replaces the above»), позначаємо зірочкою
                t = д['result']; i = t.rfind('{"version"')
                try: о = json.loads(t[i:])['outfits']; два = True
                except Exception:
                    рез[(с, в, н)] = {'збій': f'не JSON: {e}'}; continue
            рядки = []
            for ob in о:
                види = [м.get(x, '?') for x in ob['items']]
                дод = [a.get('kind', '?') for a in ob.get('additions') or []]
                рядки.append({'id': ob.get('id'), 'речей': len(ob['items']), 'види': види, 'дод': дод,
                              'нев': [x for x in ob['items'] if x not in м], 'пропущено': ob.get('left_out')})
            рез[(с, в, н)] = {'два_документи': два, 'образів': рядки, 'usd': д.get('total_cost_usd'), 'с': round((д.get('duration_ms') or 0) / 1000, 1)}
json.dump({f'{a}|{b}|{c}': v for (a, b, c), v in рез.items()}, open(f'{K}/підсумок_викликів.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
def тест(o, ks): return any(v in ks for v in o['види'])
def ак(o, ks): return any(v in ks for v in o['види']) or any(v in ks for v in o['дод'])
НАЗВИ = [('торба', {'bag'}), ('убір', {'headwear'}), ('шарф', {'scarf'}), ('рукавички', {'gloves'}), ('прикраси', ПРИКРАСИ)]
дл = lambda ks, O: sum(тест(o, ks) for o in O)
вив = []
вив.append('### Виклики: кожен виклик окремо\n')
вив.append('| сцена | варіант | виклик | образів | речей у середньому | з торбою | з убором | з шарфом | з рукавичками | з прикрасами | additions (шт) | n поза запитом | образів із left_out (непорожній / порожній / нема ключа) |')
вив.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for с in СЦЕНИ:
    for в in ВАР:
        for н in range(1, 5):
            r = рез[(с, в, н)]
            if 'збій' in r: вив.append(f'| {с} | {в} | {н} | збій: {r["збій"]} |'); continue
            O = r['образів']; n = len(O)
            вив.append(f'| {с} | {в} | {н}{"*" if r["два_документи"] else ""} | {n} | {sum(o["речей"] for o in O)/n:.1f} | ' + ' | '.join(str(дл(ks, O)) for _, ks in НАЗВИ) + f' | {sum(len(o["дод"]) for o in O)} | {sum(len(o["нев"]) for o in O)} | {sum(bool(o["пропущено"]) for o in O)} / {sum(o["пропущено"] == [] for o in O)} / {sum(o["пропущено"] is None for o in O)} |')
вив.append('\n\\* Відповідь — два JSON-документи підряд (перший обірваний, далі «Correction — the final outfit list below replaces the above in full.» і другий). Як один JSON вона не розбирається; числа тут — з другого, останнього документа.')
вив.append('\n### Сцена × варіант: чотири виклики разом\n')
вив.append('Колонки аксесуарів: образів з 10 у кожному з 4 викликів (через «/»), далі сума з 40.\n')
вив.append('| сцена | варіант | речей у середньому (4 виклики) | по викликах | торба | убір | шарф | рукавички | прикраси |')
вив.append('|---|---|---|---|---|---|---|---|---|')
рухи = []
for с in СЦЕНИ:
    for в in ВАР:
        Os = [рез[(с, в, н)]['образів'] for н in range(1, 5)]
        сер = [sum(o['речей'] for o in O)/len(O) for O in Os]
        кл = []
        for назва, ks in НАЗВИ:
            ч = [дл(ks, O) for O in Os]; кл.append('/'.join(map(str, ч)) + f' = {sum(ч)}')
            рухи.append((с, в, назва, ч))
        вив.append(f'| {с} | {в} | {sum(сер)/4:.1f} | ' + '/'.join(f'{x:.1f}' for x in сер) + ' | ' + ' | '.join(кл) + ' |')
вив.append('\n### Чи розходяться виклики «усе або нічого»\n')
вив.append('Для кожного аксесуара в кожній комірці: скільки викликів із 0 образів, скільки з 10 із 10, скільки проміжних (1–9).\n')
вив.append('| сцена | варіант | аксесуар | викликів з 0 | викликів з 10 із 10 | проміжних | по викликах |')
вив.append('|---|---|---|---|---|---|---|')
for с, в, назва, ч in рухи:
    if назва == 'рукавички' and not any(ч): continue
    вив.append(f'| {с} | {в} | {назва} | {sum(x == 0 for x in ч)} | {sum(x == 10 for x in ч)} | {sum(0 < x < 10 for x in ч)} | {"/".join(map(str, ч))} |')
вив.append('\n### left_out (варіант «рішення»)\n')
from collections import Counter
уся = Counter(); всього = 0
for с in СЦЕНИ:
    for н in range(1, 5):
        for o in рез[(с, 'рішення', н)]['образів']:
            всього += 1
            for e in o['пропущено'] or []: уся[str(e.get('what')).strip().lower()] += 1
вив.append(f'Образів у 12 викликах: {всього}. Найчастіші `what` (дослівно, нижній регістр): ' + '; '.join(f'«{k}» ×{v}' for k, v in уся.most_common(15)) + '.\n')
вив.append('Приклади `left_out` дослівно (перший образ кожного виклику, де він непорожній):\n')
for с in СЦЕНИ:
    for н in range(1, 5):
        for o in рез[(с, 'рішення', н)]['образів']:
            if o['пропущено']:
                вив.append(f'- {с}, виклик {н}, образ {o["id"]}: ' + json.dumps(o['пропущено'], ensure_ascii=False)); break
вив.append(f'\nОблікова вартість усіх викликів за виводом `claude -p` (`total_cost_usd`): {sum(v["usd"] for v in рез.values()):.2f} $; виклики йшли за підпискою сесії, грошей не витрачено.')
print('\n'.join(вив))
