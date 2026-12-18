/* Знімки «чат без моделі» (#6510): міст відповідає 503 на кожен виклик; жінка пише в чат — що вона бачить за N секунд.
   Запуск:  NODE_PATH=<тека з playwright> KORIN=<тека з index.html> PYODIDE=/tmp/pyodide SIZE=телефон|к1280 TAG=до|після \
            SECS=6,20,45,100 node знімки.js
   Сторінка — збудована з джерел (`build_артефакт.py … показ`); мережа глушиться, Pyodide — з диска; міст — відповідь 503. */
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const КОРІНЬ = process.env.KORIN, PYODIDE = process.env.PYODIDE || '/tmp/pyodide', БАЗА = 'http://127.0.0.1:8765';
const РОЗМІРИ = {телефон: {viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true, deviceScaleFactor: 1},
                 к1280: {viewport: {width: 1280, height: 800}, deviceScaleFactor: 1}};
const РОЗМІР = process.env.SIZE || 'телефон', ТЕГ = process.env.TAG || 'після';
const СЕКУНДИ = (process.env.SECS || '6,20,45,100').split(',').map(Number);
const пауза = мс => new Promise(р => setTimeout(р, мс));
(async () => {
  const браузер = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'});
  const ctx = await браузер.newContext(Object.assign({locale: 'uk-UA', timezoneId: 'Europe/Kyiv', serviceWorkers: 'block'}, РОЗМІРИ[РОЗМІР]));
  const стор = await ctx.newPage(), консоль = [], виклики = [];
  стор.on('console', м => { if (/model · retry/.test(м.text())) консоль.push(м.text().slice(0, 140)); });
  const цеМіст = u => decodeURIComponent(u.pathname).endsWith('/міст');
  await стор.route(u => u.origin === БАЗА && !цеМіст(u), r => r.fulfill({status: 200, contentType: 'text/html; charset=utf-8',
    body: fs.readFileSync(path.join(КОРІНЬ, 'index.html'))}));
  await стор.route('https://cdn.jsdelivr.net/pyodide/**', r => {
    const ім = new URL(r.request().url()).pathname.split('/').pop(), ф = path.join(PYODIDE, ім);
    if (!fs.existsSync(ф)) return r.fulfill({status: 404, body: 'нема'});
    r.fulfill({status: 200, contentType: ім.endsWith('.wasm') ? 'application/wasm' : /\.m?js$/.test(ім) ? 'application/javascript' : ім.endsWith('.json') ? 'application/json' : 'application/octet-stream', body: fs.readFileSync(ф)});
  });
  await стор.route(u => u.origin !== БАЗА && !/cdn\.jsdelivr\.net\/pyodide/.test(u.href), r => r.abort());
  await стор.route(u => цеМіст(u), r => { виклики.push(Math.round((Date.now() - т0) / 1000));
    r.fulfill({status: 503, contentType: 'application/json', body: JSON.stringify({error: {type: 'стенд', message: 'моделі нема'}})}); });
  let т0 = Date.now();
  await стор.goto(БАЗА + '/index.html#міст=' + БАЗА + '/міст&т=tok-6510', {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
  await стор.click('#mirror-home').catch(() => {});
  await стор.locator('[data-ux=face]:visible').first().click().catch(() => {}); await пауза(700);
  await стор.fill('#чат-поле', 'Що вдягнути в офіс у середу?');
  await стор.click('#чат-слати'); т0 = Date.now();
  const кадри = [];
  for (const сек of СЕКУНДИ){
    await пауза(Math.max(0, сек * 1000 - (Date.now() - т0)));
    const текст = await стор.evaluate(() => document.querySelector('#чат-стрічка')?.innerText.replace(/\s+/g, ' ') || '');
    const ім = `40_чат_без_моделі_${ТЕГ}_${РОЗМІР}_${String(сек).padStart(3, '0')}с.png`;
    await стор.screenshot({path: path.join(__dirname, 'знімки', ім)});
    кадри.push({сек, текст: текст.slice(-220), знімок: ім});
  }
  const вихід = {розмір: РОЗМІР, тег: ТЕГ, викликів_моста: виклики.length, секунди_викликів: виклики, повторів_у_консолі: консоль.length, кадри};
  fs.writeFileSync(path.join(__dirname, 'знімки', `результат_${ТЕГ}_${РОЗМІР}.json`), JSON.stringify(вихід, null, 1));
  console.log(JSON.stringify(вихід, null, 1));
  await браузер.close();
})().catch(е => { console.error(е); process.exit(1); });
