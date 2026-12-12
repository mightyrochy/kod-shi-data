/* Екран «Палітра» через справжній міст до ядра (`джерела/bridge.py`), модель замінено записом ж4 (палітра_5914_ж4.json).
   Запуск із кореня: node аудит/проби/палітра_5914_міст.cjs <тека знімків> [тека джерел]. Моделі не кличе. */
const {spawn, execFileSync} = require('node:child_process');
const {mkdtempSync} = require('node:fs');
const os = require('node:os');
const {mkdirSync, readFileSync} = require('node:fs');
const path = require('node:path');
const {createInterface} = require('node:readline');
const запис = require('./палітра_5914_ж4.json');
const барви = require('./жінки/ж4.json');

const текаЗнімків = process.argv[2];
const джерела = path.resolve(process.argv[3] || path.join(__dirname, '../../джерела'));
const {chromium} = require(require.resolve('playwright', {paths: [джерела, ...(process.env.NODE_PATH || '').split(':').filter(Boolean)]}));
const {підставитиШаблон, прочитатиДовідникJSON} = require(path.join(джерела, 'показ_шаблон.js'));
const адреса = 'https://mightyrochy.github.io/kod-shi-data/показ.html';

async function відтворити(){
  const html = підставитиШаблон(path.join(джерела, 'показ.html'), {
    __МОДУЛІ_ПОКАЗУ__: 'ЗАГЛУШКА', __ЗБІРКА_ПОКАЗУ__: 'тест', __ВІДБИТОК__: 'abc', __ФІД_ПОКАЗУ__: 'каталог_brief.xml',
    __КАТАЛОГ_ПОКАЗУ__: 'каталог_стенд.xml · 639 речей', __ДОВІДНИК_ПОКАЗУ__: прочитатиДовідникJSON(джерела),
  }).replaceAll('__РЕЗЕРВ_КАНАЛУ__', () => readFileSync(path.join(джерела, 'резерв_каналу.json'), 'utf8'))
    .replace(/<script [^>]*src="https:\/\/cdn\.jsdelivr\.net[^"]*"[^>]*><\/script>/, '<script>window.loadPyodide=null;</script>');
  const браузер = await chromium.launch();
  /* Каталог-фікстура розпаковується в тимчасову теку, у репозиторій нічого не пишеться. */
  const каталог = mkdtempSync(path.join(os.tmpdir(), 'палітра-'));
  const середовище = {...process.env, PYTHONPATH: джерела};
  execFileSync('sh', ['-c', 'gzip -dc "$1" > каталог_brief.xml', 'sh', path.join(джерела, 'каталог_brief.xml.gz')], {cwd: каталог});
  const ядро = spawn('python3', ['-u', '-c',
    'import json, sys, bridge\nfor рядок in sys.stdin:\n    д = json.loads(рядок)\n    print(json.dumps(json.loads(bridge.виклик(д["ім"], д["вхід"])), ensure_ascii=False), flush=True)'],
    {cwd: каталог, env: середовище, stdio: ['pipe', 'pipe', 'inherit']});
  try {
    const відповіді = createInterface({input: ядро.stdout})[Symbol.asyncIterator]();
    const сторінка = await браузер.newPage({viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true});
    const помилки = [], виклики = [];
    сторінка.on('pageerror', е => помилки.push(е.message));
    await сторінка.route('**/*', м => decodeURI(м.request().url()).split('#')[0] === адреса
      ? м.fulfill({body: html, contentType: 'text/html; charset=utf-8'}) : м.abort());
    await сторінка.exposeFunction('ядроПроби', async (ім, вхід) => {
      ядро.stdin.write(JSON.stringify({ім, вхід: JSON.parse(вхід)}) + '\n');
      const {done, value} = await відповіді.next();
      if (done) throw new Error('Ядро завершилося до відповіді');
      return JSON.parse(value);
    });
    await сторінка.exposeFunction('записМоделі', (вид, ключ, текст) => { виклики.push({вид, ключ, початок: String(текст).slice(0, 80)}); return JSON.stringify(
      /palette|палітр/i.test(ключ || '') || /scheme/.test(текст) && /base/.test(текст) && вид !== 'розмова' ? запис.вибір : запис.розмова); });
    /* Мовний шар: записане пояснення ж4 лише на заяви `why_first_advice`, решті тексту не вигадуємо. */
    await сторінка.exposeFunction('мовнаПроби', промпт => {
      const тіло = промпт.slice(промпт.lastIndexOf('ПОВІДОМЛЕННЯ:') + 'ПОВІДОМЛЕННЯ:'.length);
      let заяви = [];
      try { заяви = JSON.parse(тіло.slice(тіло.indexOf('['), тіло.lastIndexOf(']') + 1)); } catch { /* форма не та — порожня відповідь */ }
      return JSON.stringify(Object.fromEntries(заяви.filter(з => з.code === 'why_first_advice').map(з => [з.key, запис.пояснення])));
    });
    await сторінка.goto(адреса + '#ядро=1');
    await сторінка.waitForFunction(() => typeof Екран !== 'undefined' && Екран.стан.запущено === true);
    await сторінка.waitForFunction(() => !document.getElementById('mirror-intro')?.open);
    await сторінка.evaluate(async ({барви}) => {
      ПРОФІЛЬ_СТВОРЕНО = true;
      Object.assign(КОЛІР, {шкіра: барви.skin[0], волосся: барви.hair[0], очі: барви.eyes, точки: {шкіра: барви.skin, волосся: барви.hair}});
      МІСТ_П.токен = 'tok-a1';
      транспортМостуП = (ім, вхід) => window.ядроПроби(ім, вхід);
      відповідьМоделіЯдруП = async з => ({текст: await window.записМоделі(з.вид || '', з.ключ || '', ((з.модель || {}).messages || [{}])[0].content || '')});
      модельМовиП = async промпт => window.мовнаПроби(промпт);
      режим('сценарій');
    }, {барви});
    await сторінка.fill('#чат-поле', 'Срібні сережки до сірого костюма на роботу, хочу акцент у прикрасах.');
    await сторінка.evaluate(async () => { await слатиЧатП(); await ЧЕРГА_РОЗМОВИ_ЯДРА_П; });
    await сторінка.evaluate(() => { if (document.documentElement.dataset.drawer === 'open') document.getElementById('pair-curtain').click(); });
    mkdirSync(текаЗнімків, {recursive: true});
    await сторінка.evaluate(() => режим('палітра'));
    await сторінка.waitForFunction(() => ['сказано', 'збій'].includes(Екран.стан.стан_палітри?.код) && (typeof стилісткаПалітриП !== 'function' || ['обрала', 'нічого', 'помилка'].includes(стилісткаПалітриП().стан)), null, {timeout: 120000}).catch(() => {});
    await сторінка.waitForTimeout(1500);
    const стан = await сторінка.evaluate(() => ({режим: Екран.стан.режим, стан: Екран.стан.стан_палітри,
      підпис: document.querySelector('#пал-стрічка .стрічка-підпис')?.textContent ?? null,
      нота: document.getElementById('пал-нота')?.textContent ?? null, стилістка: typeof стилісткаПалітриП === 'function' ? стилісткаПалітриП().стан : null}));
    await сторінка.screenshot({path: path.join(текаЗнімків, 'палітра.png')});
    /* Екран «Палітра» прокручується всередині `#mirror-work`: знімаємо вибір стилістки, ряд «Схема» з нотою й підпис стрічки. */
    const до = async (ім, знайти) => {
      const р = await сторінка.evaluate(знайти => { const е = [...document.querySelectorAll('#е-палітра *')].find(х => new Function('х', 'return ' + знайти)(х));
        if (!е) return null; const м = document.getElementById('mirror-work'); м.scrollTop += е.getBoundingClientRect().top - 100; return е.textContent.slice(0, 60); }, знайти);
      await сторінка.waitForTimeout(300);
      await сторінка.screenshot({path: path.join(текаЗнімків, ім + '.png')});
      return р;
    };
    const знайдено = {
      статус: await до('1_вибір_стилістки', "х.id === 'пал-стан'"),
      схема: await до('2_схема_і_нота', "х.className === 'поле-назва' && х.textContent === 'Схема'"),
      підпис: await до('3_підпис_стрічки', "х.className === 'стрічка-підпис'"),
    };
    console.log('знайдено', JSON.stringify(знайдено));
    console.log(JSON.stringify({стан, виклики, помилки}, null, 1));
  } finally { ядро.kill(); await браузер.close(); }
}
відтворити().catch(е => { console.error(е); process.exitCode = 1; });
