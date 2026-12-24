#!/usr/bin/env python3
"""Одна сцена через міст (#7137): веде драйвер проходу `Прогін-пачки-1219-хмара/Б-примірка-ПК1280/скрипти/драйвер.js`
по кроках тестувальниці: профіль із фото й вимірами → розмова зі своєю річчю → образи й картки → оцінка фото.
Примірку драйвер до моста не пускає (файла дозволу нема). Відповідь моста не 200 — прохід зупиняється.
Запуск з кореня репозиторію: python3 аудит/проби/Міст-сцена-7137/скрипти/прохід.py <зібраний index.html> <тека> [stub|real]"""
import json, os, subprocess, sys, time
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parents[4]
ДРАЙВЕР = КОРІНЬ / 'аудит/проби/Прогін-пачки-1219-хмара/Б-примірка-ПК1280/скрипти/драйвер.js'
Ф = КОРІНЬ / 'аудит/проби/Прохід-через-міст-2026-11-21/вхід'
ІНДЕКС, ТЕКА, РЕЖИМ = sys.argv[1], Path(sys.argv[2]).resolve(), (sys.argv[3:] or ['stub'])[0]
ПОЧАТО = time.time()


class Прохід:
    def __init__(self):
        ТЕКА.mkdir(parents=True, exist_ok=True); self.n = 0
        env = dict(os.environ, INDEX=ІНДЕКС, MIST=РЕЖИМ, STELYA='60', NODE_PATH='/opt/node-tools/node_modules')
        self.п = subprocess.Popen(['node', str(ДРАЙВЕР), str(ТЕКА), '1280x800'], cwd=КОРІНЬ, env=env,
                                  stdout=open('/tmp/sc/driver.log', 'w'), stderr=subprocess.STDOUT)
        self.чекати_файл(ТЕКА / 'готово.txt', 400)

    def чекати_файл(self, ф, с):
        т0 = time.time()
        while not ф.exists():
            if self.п.poll() is not None: raise SystemExit('драйвер вийшов')
            if time.time() - т0 > с: raise SystemExit('нема ' + str(ф))
            time.sleep(1)

    def крок(self, обов=True, **к):
        ім = '%04d' % self.n; self.n += 1
        т = ТЕКА / 'черга' / (ім + '.tmp'); т.write_text(json.dumps(к, ensure_ascii=False), encoding='utf-8')
        т.rename(ТЕКА / 'черга' / (ім + '.json'))
        в = ТЕКА / 'черга' / (ім + '.відп.json')
        self.чекати_файл(в, 1000); time.sleep(0.5)
        о = json.loads(в.read_text(encoding='utf-8'))
        print(ім, '%4.0f с' % (time.time() - ПОЧАТО), к['дія'], к.get('мітка') or к.get('css') or '', о.get('помилка', ''),
              'викликів', о.get('справжніх'), flush=True)
        if обов and о.get('помилка'):
            raise SystemExit('крок не вдався: ' + о['помилка'])
        return о

    def збої_моста(self):
        ф = ТЕКА / 'обміни.jsonl'
        if РЕЖИМ != 'real' or not ф.exists(): return []
        return [(д['номер'], д.get('статус') or д.get('помилка')) for д in map(json.loads, ф.read_text(encoding='utf-8').splitlines())
                if not д.get('заглушка') and д.get('статус') != 200]

    def тихо(self, є=None, пауза=8000, спроб=40):
        """Чекає, доки виклики не припиняться (і, якщо дано `є`, доки на сторінці не з'явиться очікуване)."""
        було = None
        for _ in range(спроб):
            о = self.крок(дія='чекай', пауза=пауза, межа=900)
            if self.збої_моста(): raise SystemExit('міст відповів не 200: %s' % self.збої_моста())
            готово = є is None or self.js(є)
            if о.get('справжніх') == було and (о.get('чекав_с') or 0) < 4 and готово: return о
            було = о.get('справжніх')
        raise SystemExit('не дочекався')

    def js(self, код):
        return self.крок(дія='js', код=код, чекати=False, пауза=10).get('js')

    def кадр(self, назва, весь=False):
        о = self.крок(дія='кадр', весь=весь)
        print('   ── %s: знімок %04d ·' % (назва, self.n - 1), ' / '.join((о.get('текст') or '').split('\n'))[:1400], flush=True)

    def кінець(self):
        if self.п.poll() is None:
            (ТЕКА / 'черга' / ('%04d.json' % self.n)).write_text('{"дія":"кінець"}', encoding='utf-8')
            try: self.п.wait(timeout=60)
            except subprocess.TimeoutExpired: self.п.kill()


СТАН_IDB = """new Promise(res=>{const r=indexedDB.open("показ");r.onsuccess=()=>{const db=r.result;const names=[...db.objectStoreNames];const out={};const tx=db.transaction(names,"readonly");let left=names.length;names.forEach(n=>{const st=tx.objectStore(n);const q=st.getAll();const qk=st.getAllKeys();q.onsuccess=()=>{qk.onsuccess=()=>{out[n]=qk.result.map((k,i)=>{const v=q.result[i];return [k,(v instanceof Blob)?{__blob:v.type+" "+v.size+" "+(v.name||"")}:v]});if(--left==0)res(out);};};});};})"""

п = Прохід()
try:
    п.крок(дія='тап', мітка='кнопка: Профіль')
    п.крок(дія='тап', мітка='кнопка: Додати портрет', чекати=False)
    п.крок(дія='файл', css='#ф-портрет input', шляхи=[str(Ф / 'portrait.jpg')], пауза=6000); п.тихо(пауза=4000)
    п.крок(дія='файл', css='#ф-зріст input', шляхи=[str(Ф / 'full.jpg')], пауза=4000)
    п.крок(дія='тап', мітка='кнопка: Готово')
    п.крок(дія='тап', мітка='кнопка: Обхвати', чекати=False)
    for поле, число in (('Зріст см', '160'), ('Плечі см', '40'), ('Груди см', '96'), ('Талія см', '78'), ('Стегна см', '104')):
        п.крок(дія='друк', мітка='поле: ' + поле, текст=число, пауза=300, чекати=False)
    п.крок(дія='тап', мітка='кнопка: Готово')
    if 'Ще треба: кольори' in (п.крок(дія='кадр', весь=True).get('текст') or ''):
        # Портрет не прочитано — жінка обирає кольори руками: ті самі коди, що 5.5 прочитала з нього 18.12 і 19.12.
        print('портрет не прочитано: кольори руками', flush=True)
        п.крок(дія='тап', мітка='кнопка: Твої кольори', пауза=1500)
        for i, код in enumerate(('mid_light', 'warm', 'very_deep', 'neutral', 'none', 'brown', 'deep', 'mid_chroma')):
            п.js("(()=>{const x=[...document.querySelectorAll('select')].filter(e=>e.offsetParent)[%d];x.value='%s';"
                 "x.dispatchEvent(new Event('input',{bubbles:true}));x.dispatchEvent(new Event('change',{bubbles:true}));})()" % (i, код))
            time.sleep(1)
        п.крок(дія='тап', мітка='кнопка: Готово')
    п.тихо(пауза=4000)
    п.кадр('профіль', весь=True)
    п.крок(дія='тап', мітка='кнопка: На головне люстерко')
    п.крок(дія='файл', мітка='кнопка: Додати фото речі', шляхи=[str(Ф / 'item.jpg')], пауза=6000); п.тихо(пауза=4000)
    for номер, слова in enumerate(('Хочу вдягти оцю свою синю сукню',
                                   'У суботу ввечері день народження подруги в кафе, +5 і сухо. Збери з нею образ.'), 1):
        п.крок(дія='друк', мітка='поле для тексту', текст=слова, пауза=300, чекати=False)
        п.крок(дія='тап', мітка='кнопка: Надіслати', пауза=6000)
        п.тихо()
        п.кадр('після повідомлення %d' % номер)
    є_картки = "document.querySelectorAll('#картки .картка').length"
    if РЕЖИМ == 'real':
        if not п.js(є_картки):
            п.крок(дія='тап', мітка='кнопка: Зібрати образ', пауза=8000)
        п.тихо(є=є_картки, пауза=12000)
    п.кадр('картки', весь=True)
    print('карток на екрані:', п.js(є_картки))
    стан = п.js(СТАН_IDB)
    (ТЕКА / 'стан_idb_кінець.json').write_text(json.dumps(стан, ensure_ascii=False), encoding='utf-8')
    п.крок(дія='тап', мітка='кнопка: Оцінити вбрання', пауза=3000)
    п.крок(дія='файл', css='#оц-файл', шляхи=[str(Ф / 'full.jpg')], пауза=6000); п.тихо(пауза=4000)
    п.крок(дія='друк', css='#оц-питання', текст='Чи личить мені цей образ?', пауза=300, чекати=False)
    п.крок(дія='тап', css='#оц-оцінити', пауза=8000); п.тихо(пауза=10000)
    п.кадр('оцінка: перелік або відповідь', весь=True)
    if п.js("!!document.getElementById('оц-так')"):
        п.крок(дія='тап', css='#оц-так', пауза=8000); п.тихо(пауза=10000)
    п.кадр('оцінка: відповідь', весь=True)
    print('КІНЕЦЬ СЦЕНИ')
finally:
    try:   # стан — і після збою: щоб продовжити драйвером (RESTORE) без повторних викликів
        (ТЕКА / 'стан_idb_останній.json').write_text(json.dumps(п.js(СТАН_IDB), ensure_ascii=False), encoding='utf-8')
    except (Exception, SystemExit) as е:
        print('стан не знято:', е)
    п.кінець()
