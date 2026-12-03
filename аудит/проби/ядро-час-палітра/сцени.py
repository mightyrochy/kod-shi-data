"""Вміст палітри на дев'яти сценах (наряд Ядро-час-палітра): ті самі записані входи, а в дії `палітра` — дев'ять різних
людей (профілі `аудит/проби/жінки/ж1..ж9.json`: шкіра, волосся, очі) і дев'ять смуг ошатності нагоди. Для кожної сцени —
sha256 виходу дії й основ (id, назва, ранг, лічба одягу — з промпта дії). Той самий файл запускають на теці модулів ДО й ПІСЛЯ правки;
дві `.json` порівнюють `cmp`. Без моделі, без мосту.

  python3.12 сцени.py <тека-з-модулями-сторінки> <входи.jsonl> <н виклику палітри> <вихід.json>"""
import asyncio, hashlib, json, os, sys

ОШАТНІСТЬ = [None, [1, 3], [2, 4], [3, 5], [4, 6], [5, 7], [6, 8], [7, 9], [8, 10]]
ЖІНКИ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'жінки')


def канон(о):
    return json.dumps(о, ensure_ascii=False, sort_keys=True, separators=(',', ':'), default=repr)


async def прогін(входи_текст, н):
    import bridge
    рядки = [json.loads(р) for р in входи_текст.splitlines() if р.strip()]
    основа = json.loads(рядки[н]['вхід'])
    вихід = []
    for і in range(9):
        for в in рядки[:н]:       # кожна сцена — з початку запису: дія `палітра` не повторюється в одній сесії розмови
            вхід = json.loads(в['вхід'])
            await bridge.виклик_а(в['ім'], вхід) if в.get('async') else bridge.виклик(в['ім'], вхід)
        ж = json.load(open(os.path.join(ЖІНКИ, 'ж%d.json' % (і + 1)), encoding='utf-8'))
        в = json.loads(json.dumps(основа))
        в['вхід']['вибір'].update(шкіра=ж['skin'], волосся=ж['hair'], очі=ж['eyes'], очі_кільце=ж.get('ring'))
        в['вхід']['вибір']['паспорт']['ошатність'] = ОШАТНІСТЬ[і]
        р = bridge.виклик('ядро', в)
        текст = р if isinstance(р, str) else канон(р)
        # основи — з промпта дії (`bases`: лічба одягу йде полями clothing / clothing_maybe), а не з пам'яті переліку
        основи = []
        for з in (json.loads(текст).get('запити') or []):
            if з.get('вид') == 'палітра':
                основи = json.loads(з['модель']['messages'][0]['content']).get('bases') or []
        основи = [{'id': о.get('id'), 'colour': о.get('colour'), 'rank': о.get('rank'), 'clothing': о.get('clothing'),
                   'clothing_maybe': о.get('clothing_maybe')} for о in основи]
        вихід.append({'сцена': 'ж%d · ошатність %s' % (і + 1, ОШАТНІСТЬ[і]), 'основ': len(основи),
                      'з_одягом': sum(1 for о in основи if о['clothing'] is not None),
                      'одягу_сума': sum(о['clothing'] or 0 for о in основи),
                      'вихід_sha256': hashlib.sha256(текст.encode('utf-8')).hexdigest(),
                      'основи_sha256': hashlib.sha256(канон(основи).encode('utf-8')).hexdigest()})
    return вихід


if __name__ == '__main__':
    тека, входи, н, вих = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'джерела', 'прилади'))
    import знімок_мосту as З
    З.підготувати(тека)
    р = asyncio.run(прогін(open(входи, encoding='utf-8').read(), н))
    open(вих, 'w', encoding='utf-8').write(json.dumps(р, ensure_ascii=False, indent=1))
    print(len(р), 'сцен →', вих)
