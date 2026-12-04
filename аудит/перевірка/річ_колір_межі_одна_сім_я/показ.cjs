/* node показ.cjs <корінь коду> <профіль стенда.json> <знімок.png>.
   Справжній Python endpoint палітри → штатна розмітка показу 390×844. */
const path = require('node:path');
const os = require('node:os');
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
  const тека = fs.mkdtempSync(path.join(process.env.PROFILE_DIR_5292 || os.tmpdir(), '5292-browser-'));
  const браузер = await chromium.launchPersistentContext(тека, {headless: true,
    executablePath: process.env.CHROMIUM || '/usr/bin/chromium', args: ['--no-sandbox', '--disable-crashpad-for-testing'],
    ignoreDefaultArgs: ['--disable-dev-shm-usage'],
    viewport: {width: 390, height: 844}, deviceScaleFactor: 1, isMobile: true, hasTouch: true});
  try {
    const стор = браузер.pages()[0];
    const адреса = 'http://127.0.0.1:17529/';
    await стор.route('**/*', route => route.request().url() === адреса
      ? route.fulfill({contentType: 'text/html; charset=utf-8', body: html}) : route.abort());
    стор.on('pageerror', помилка => process.stderr.write(помилка.message + '\n'));
    await стор.goto(адреса);
    await стор.waitForFunction(() => Екран.стан.запущено);
    await стор.getByRole("button", {name: "Пропустити", exact: true}).click();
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
    await стор.screenshot({path: знімок});
    console.log(знімок, await стор.locator('#пал-основа [data-сімя]').count());
  } finally {
    await браузер.close();
    fs.rmSync(тека, {force: true, recursive: true});
  }
})().catch(помилка => {console.error(помилка); process.exitCode = 1;});
