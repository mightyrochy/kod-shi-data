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
ВАР = ('стар', 'нов', 'рішення', 'рішення_погода')
ВАР_LO = ('рішення', 'рішення_погода')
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
ШАБЛОНИ = {
    'торба': r'bag|сумк|торб|рюкзак',
    'убір': r'hat|headwear|шапк|капелюх|убір|убор',
    'шарф': r'scarf|шарф|хустк|снуд',
    'рукавички': r'gloves|рукавичк',
    'прикраси': r'jewel|прикрас|намист|сережк|каблучк|браслет|necklace|earring|\bring|bracelet',
}
def мовчить(o, назва, ks):
    # речі виду нема в items, а left_out про неї мовчить
    if тест(o, ks): return False
    return not any(re.search(ШАБЛОНИ[назва], str(e.get('what', '')), re.I) for e in o['пропущено'] or [])
НАЗВИ = [('торба', {'bag'}), ('убір', {'headwear'}), ('шарф', {'scarf'}), ('рукавички', {'gloves'}), ('прикраси', ПРИКРАСИ)]
дл = lambda ks, O: sum(тест(o, ks) for o in O)
вив = []
вив.append('### Виклики: кожен виклик окремо\n')
вив.append('| сцена | варіант | виклик | образів | речей у середньому | з торбою | з убором | з шарфом | з рукавичками | з прикрасами | additions (шт) | n поза запитом | образів із left_out (непорожній / порожній / нема ключа) | відсутня й left_out мовчить: торба/убір/шарф/рукавички/прикраси |')
вив.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for с in СЦЕНИ:
    for в in ВАР:
        for н in range(1, 5):
            r = рез[(с, в, н)]
            if 'збій' in r: вив.append(f'| {с} | {в} | {н} | збій: {r["збій"]} |'); continue
            O = r['образів']; n = len(O)
            вив.append(f'| {с} | {в} | {н}{"*" if r["два_документи"] else ""} | {n} | {sum(o["речей"] for o in O)/n:.1f} | ' + ' | '.join(str(дл(ks, O)) for _, ks in НАЗВИ) + f' | {sum(len(o["дод"]) for o in O)} | {sum(len(o["нев"]) for o in O)} | {sum(bool(o["пропущено"]) for o in O)} / {sum(o["пропущено"] == [] for o in O)} / {sum(o["пропущено"] is None for o in O)} | ' + ('—' if в in ('стар', 'нов') else '/'.join(str(sum(мовчить(o, a, ks) for o in O)) for a, ks in НАЗВИ)) + ' |')
вив.append('\n\\* Відповідь — два JSON-документи підряд (перший обірваний, далі «Correction — the final outfit list below replaces the above in full.» і другий). Як один JSON вона не розбирається; числа тут — з другого, останнього документа.')
вив.append('\n### Сцена × варіант: чотири виклики разом\n')
вив.append('Колонки аксесуарів: образів з 10 у кожному з 4 викликів (через «/»), далі сума з 40.\n')
вив.append('| сцена | варіант | речей у середньому (4 виклики) | по викликах | торба | убір | шарф | рукавички | прикраси | відсутня й left_out мовчить (торба/убір/шарф/рукавички/прикраси, з 40) |')
вив.append('|---|---|---|---|---|---|---|---|---|---|')
рухи = []
for с in СЦЕНИ:
    for в in ВАР:
        Os = [рез[(с, в, н)]['образів'] for н in range(1, 5)]
        сер = [sum(o['речей'] for o in O)/len(O) for O in Os]
        кл = []
        for назва, ks in НАЗВИ:
            ч = [дл(ks, O) for O in Os]; кл.append('/'.join(map(str, ч)) + f' = {sum(ч)}')
            рухи.append((с, в, назва, ч))
        вив.append(f'| {с} | {в} | {sum(сер)/4:.1f} | ' + '/'.join(f'{x:.1f}' for x in сер) + ' | ' + ' | '.join(кл) + ' | ' + ('—' if в in ('стар', 'нов') else '/'.join(str(sum(мовчить(o, a, ks) for O in Os for o in O)) for a, ks in НАЗВИ)) + ' |')
вив.append('\n### Чи розходяться виклики «усе або нічого»\n')
вив.append('Для кожного аксесуара в кожній комірці: скільки викликів із 0 образів, скільки з 10 із 10, скільки проміжних (1–9).\n')
вив.append('| сцена | варіант | аксесуар | викликів з 0 | викликів з 10 із 10 | проміжних | по викликах |')
вив.append('|---|---|---|---|---|---|---|')
for с, в, назва, ч in рухи:
    if назва == 'рукавички' and not any(ч): continue
    вив.append(f'| {с} | {в} | {назва} | {sum(x == 0 for x in ч)} | {sum(x == 10 for x in ч)} | {sum(0 < x < 10 for x in ч)} | {"/".join(map(str, ч))} |')
from collections import Counter
for в in ВАР_LO:
    вив.append(f'\n### left_out (варіант «{в}»)\n')
    уся = Counter(); всього = 0
    for с in СЦЕНИ:
        for н in range(1, 5):
            for o in рез[(с, в, н)]['образів']:
                всього += 1
                for e in o['пропущено'] or []: уся[str(e.get('what')).strip().lower()] += 1
    вив.append(f'Образів у 12 викликах: {всього}. Найчастіші `what` (дослівно, нижній регістр): ' + '; '.join(f'«{k}» ×{v}' for k, v in уся.most_common(15)) + '.\n')
    вив.append('Приклади `left_out` дослівно (перший образ кожного виклику, де він непорожній):\n')
    for с in СЦЕНИ:
        for н in range(1, 5):
            for o in рез[(с, в, н)]['образів']:
                if o['пропущено']:
                    вив.append(f'- {с}, виклик {н}, образ {o["id"]}: ' + json.dumps(o['пропущено'], ensure_ascii=False)); break
ПОГ = r'погод|weather|cold|frost|мороз|холод|temperature|температур|°|below|degrees|wind|вітер|вітр'
вив.append('\n### Рядки `why` про погоду (варіант «рішення_погода»)\n')
вив.append('Кількість записів `left_out` (з усіх 120 образів), де `why` містить слово про погоду (' + ПОГ + ') — по сценах: ' + '; '.join(
    f'{с}: ' + str(sum(bool(re.search(ПОГ, str(e.get("why", "")), re.I)) for н in range(1, 5) for o in рез[(с, "рішення_погода", н)]["образів"] for e in o["пропущено"] or [])) + ' із ' + str(sum(len(o["пропущено"] or []) for н in range(1, 5) for o in рез[(с, "рішення_погода", н)]["образів"])) for с in СЦЕНИ) + '.\n')
вив.append('Приклади дослівно (`what` → `why`; по одному з виклику, по колу сцен):\n')
знайд = {с: [] for с in СЦЕНИ}
for с in СЦЕНИ:
    for н in range(1, 5):
        for o in рез[(с, 'рішення_погода', н)]['образів']:
            є = [e for e in o['пропущено'] or [] if re.search(ПОГ, str(e.get('why', '')), re.I)]
            if є: знайд[с].append((н, o['id'], є[0])); break
пр = []
for к in range(4):
    for с in СЦЕНИ:
        if len(пр) < 5 and к < len(знайд[с]): пр.append((с,) + знайд[с][к])
for с, н, ід, e in пр:
    вив.append(f'- {с}, виклик {н}, образ {ід}: «{e.get("what")}» → «{e.get("why")}»')
вив.append(f'\nОблікова вартість усіх викликів за виводом `claude -p` (`total_cost_usd`): {sum(v["usd"] for v in рез.values()):.2f} $; виклики йшли за підпискою сесії, грошей не витрачено.')
print('\n'.join(вив))
