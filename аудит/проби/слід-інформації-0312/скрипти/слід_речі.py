import sys, pickle, re, html, json, collections
sys.path.insert(0, '/tmp/слід/копія/джерела')
from ядро import записи_речей, річ as Р, запит as Q
from ядро.поняття import НЕВІДОМО
б = pickle.load(open('/tmp/слід/база.pkl', 'rb')); кат = {р['id']: р for р in записи_речей.вкласти(б['каталог'])}
s = open('/tmp/слід/копія/джерела/каталог_brief.xml', encoding='utf-8').read()
режим = sys.argv[1]
if режим == 'шукати':
    # кандидати: слот, слово в назві, обов'язкові param-ключі
    слот, слово = sys.argv[2], sys.argv[3]; ключі = sys.argv[4:]
    n = 0
    for р in кат.values():
        if р['слот'] != слот or not re.search(слово, р['назва'].lower()): continue
        ід, маг = р['id'].split('@')
        m = re.search(r'<offer id="%s"[^>]*>(.*?)</offer>' % re.escape(ід), s, re.S)
        if not m or any(('name="%s"' % к) not in m.group(1) for к in ключі): continue
        print(р['id'], р['назва'][:70], 'запис' if 'мітки_речі' in р and р['мітки_речі'].get('код') else '', len(р.get('фото') or []))
        n += 1
        if n > 12: break
else:
    for повний in sys.argv[2:]:
        р = кат[повний]; ід = повний.split('@')[0]
        m = re.search(r'<offer id="%s"[^>]*>(.*?)</offer>' % re.escape(ід), s, re.S).group(1)
        print('=' * 30, повний)
        print('НАЗВА:', html.unescape(re.search(r'<name>(.*?)</name>', m, re.S).group(1)))
        d = re.search(r'<description>(.*?)</description>', m, re.S)
        print('ОПИС:', html.unescape(d.group(1))[:600] if d else None)
        print('КАДРІВ у фіді:', m.count('<picture>'), [x[-50:] for x in re.findall(r'<picture>(.*?)</picture>', m)][:8])
        for к, в in re.findall(r'<param name="([^"]+)">(.*?)</param>', m, re.S):
            print('  param', к, '=', html.unescape(в)[:160])
        print('--- РЯДОК КАТАЛОГУ (база браузера):')
        for к, в in р.items():
            if в in (None, '', [], {}, 'невідомо'): continue
            if к in ('фото',): print('  фото', len(в), [x[-45:] for x in в]); continue
            print('  ', к, '=', json.dumps(в, ensure_ascii=False, default=str)[:220])
        r = Р.читати(р, нові_записи=True)
        print('--- РІЧ ЯДРА: слот', r.слот, 'джерело_слота', r.джерело_слота, 'опис', r.опис[:200] if isinstance(r.опис, str) else r.опис)
        for п, ф in r.поля.items():
            if ф.значення not in (НЕВІДОМО,):
                print('   ', п, '=', json.dumps(ф.значення, ensure_ascii=False, default=str)[:150], '|', ф.джерело, '| межі', json.dumps(ф.межі, ensure_ascii=False, default=str)[:100] if ф.межі else '')
        print('   невідомо:', [п for п, ф in r.поля.items() if ф.значення == НЕВІДОМО])
        try:
            рядок = Q._рядок('#1·01', r, {'за': None, 'факти_рангу': {}})
            print('--- РЯДОК СТИЛІСТЦІ:', json.dumps({к: в for к, в in рядок.items() if в not in ('unknown',)}, ensure_ascii=False, default=str)[:1500])
        except Exception as e:
            print('рядок стилістці: збій', type(e).__name__, e)
