/* node показ.cjs <корінь коду> <профіль стенда.json> <знімок.png>.
   Записаний профіль → справжній ендпойнт палітри → штатна розмітка показу 390×844. */
const path = require('node:path');
const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const {chromium} = require('playwright');
const [корінь, профіль, знімок] = process.argv.slice(2).map(ім => path.resolve(ім));
const дж = path.join(корінь, 'джерела');
const {прочитатиДовідникJSON, підставитиШаблон, зібратиШаблонПоказу} = require(path.join(дж, 'показ_шаблон.js'));
const html = підставитиШаблон(зібратиШаблонПоказу(path.join(дж, 'показ.html')), {
  __МОДУЛІ_ПОКАЗУ__: '', __ЗБІРКА_ПОКАЗУ__: 'Палітра', __ВІДБИТОК__: '',
  __ФІД_ПОКАЗУ__: 'каталог_brief.xml', __КАТАЛОГ_ПОКАЗУ__: 'Каталог',
  __ДОВІДНИК_ПОКАЗУ__: прочитатиДовідникJSON(дж), __ПРОМПТ_КОЛІР_ПОКАЗУ__: '', __ВИБІРКА_ПОКАЗУ__: '[]',
}).replaceAll('__РЕЗЕРВ_КАНАЛУ__', () => fs.readFileSync(path.join(дж, 'резерв_каналу.json'), 'utf8'))
  .replace(/<script [^>]*src="https:\/\/cdn\.jsdelivr\.net[^"]*"[^>]*><\/script>/, '');
const запис = JSON.parse(fs.readFileSync(профіль, 'utf8'));
const {зріст, ...обхвати} = запис.мірки || {};
const вхід = {шкіра: запис.skin, волосся: запис.hair, очі: запис.eyes, очі_кільце: запис.ring,
  зріст, обхвати, без_фото: 1};
const палітра = JSON.parse(execFileSync('python3', ['-c',
  'import sys; from міст_основи import палітри; print(палітри(sys.stdin.read()))'],
  {cwd: дж, input: JSON.stringify(вхід), encoding: 'utf8'}).trim().split('\n').pop());
if (палітра.помилка) throw new Error(палітра.помилка);

(async () => {
  const браузер = await chromium.launch({headless: true, executablePath: process.env.CHROMIUM || '/usr/bin/chromium',
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--disable-crashpad-for-testing']});
  try {
    const стор = await браузер.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 1,
      isMobile: true, hasTouch: true});
    стор.setDefaultTimeout(12000);
    стор.on('pageerror', помилка => process.stderr.write(помилка.message + '\n'));
    await стор.route('**/*', маршрут => маршрут.abort());
    /* Кадр лише палітри. Профіль відновлюється з запису в пам’яті сторінки. */
    await стор.setContent(html, {waitUntil: 'domcontentloaded'});
    const пропустити = стор.getByRole("button", {name: "Пропустити", exact: true});
    if (await пропустити.isVisible()) await пропустити.click();
    await стор.evaluate(({р, дані}) => {
      Object.assign(КОЛІР, {шкіра: дані.skin[0], волосся: дані.hair[0], очі: дані.eyes, кільце: дані.ring});
      ПАЛІТРА = р;
      ВИБІР.смуга = р.гама_екрана || 'середні';
      режим('палітра');
      показатиПалітру();
      показатиСтанПалітри('сказано');
    }, {р: палітра, дані: запис});
    await стор.locator('#пал-основа [data-сімя]').first().waitFor();
    await стор.locator('#пал-основа').evaluate(ел => ел.closest('.розділ').scrollIntoView({block: 'start'}));
    const перша = стор.locator('#пал-основа [data-сімя]').first();
    const ділянка = await перша.boundingBox();
    if (!ділянка || ділянка.y < 0 || ділянка.y + ділянка.height > 844) {
      throw new Error('Перший чип поза кадром: ' + JSON.stringify(ділянка));
    }
    await стор.screenshot({path: знімок});
    console.log(знімок, await стор.locator('#пал-основа [data-сімя]').count(), ділянка.y);
  } finally {
    await браузер.close();
  }
})().catch(помилка => {console.error(помилка); process.exitCode = 1;});
