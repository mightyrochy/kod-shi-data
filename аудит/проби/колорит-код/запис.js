/* ОДИН ЗАПИС моделі продукту: кожен портрет набору × 2 проходи через міст (Sonnet 5.5, #5040).
   Хмара до моста не дістається (POST 403) — запускає ноутбук. Те саме, що робить сторінка:
   `модельРукиП(промпт, фото)` — картинка + текст промпта. Виход — `записи.json`: сирі відповіді, нічого не розбирається.
   Запуск (корінь репозиторію, після `git pull`):
     STOR=<корінь з index.html> PYODIDE=/tmp/pyodide node аудит/проби/колорит-код/запис.js [ЖІНКИ=ж1,ж2,...] */
const fs = require('fs'), path = require('path');
const {chromium} = require('playwright');
const ТЕКА = __dirname, НАБІР = path.join(ТЕКА, '..', 'набір-фото-жінок');
const МІСТ = 'https://lyusterko-mist.mighty-rochy.workers.dev/', база = 'https://mightyrochy.github.io';
const ЖІНКИ = (process.env.ЖІНКИ || Object.keys(JSON.parse(fs.readFileSync(path.join(ТЕКА, 'задум.json'))))
  .filter(к => !к.startsWith('_')).join(',')).split(',');
const ПРОМПТ = fs.readFileSync(path.join(ТЕКА, 'промпт.txt'), 'utf8');
(async () => {
  const б = await chromium.launch({headless:true, proxy: process.env.HTTPS_PROXY ? {server:process.env.HTTPS_PROXY, bypass:'localhost,127.0.0.1'} : undefined});
  const ctx = await б.newContext({viewport:{width:390,height:844}, ignoreHTTPSErrors:true, locale:'uk-UA'});
  const стор = await ctx.newPage(); стор.setDefaultTimeout(0);
  await стор.route(u => u.origin === база, async r => {
    const ім = decodeURIComponent(new URL(r.request().url()).pathname).replace(/^\/kod-shi-data\//,'').replace(/^\//,'') || 'index.html';
    const ф = path.join(process.env.STOR, ім);
    await r.fulfill({status: fs.existsSync(ф)?200:404, contentType:'text/html; charset=utf-8', body: fs.existsSync(ф)?fs.readFileSync(ф):'нема'});
  });
  await стор.route('https://cdn.jsdelivr.net/pyodide/**', async r => {
    const ім = new URL(r.request().url()).pathname.split('/').pop(), ф = path.join(process.env.PYODIDE, ім);
    await r.fulfill({status: fs.existsSync(ф)?200:404, contentType: ім.endsWith('.wasm')?'application/wasm':/\.m?js$/.test(ім)?'application/javascript':ім.endsWith('.json')?'application/json':'application/octet-stream', body: fs.existsSync(ф)?fs.readFileSync(ф):''});
  });
  await стор.route(u => u.origin !== база && u.origin+'/' !== МІСТ && !/cdn\.jsdelivr\.net\/pyodide/.test(u.href), async r => r.abort().catch(()=>{}));
  await стор.goto(база + '/kod-shi-data/index.html#міст=' + МІСТ + '&т=' + (process.env.ТОКЕН || 'tok-stub'), {waitUntil:'load', timeout:180000});
  await стор.waitForTimeout(8000);
  const вихід = {модель: null, промпт_байтів: ПРОМПТ.length, записи: {}};
  for (const ж of ЖІНКИ) {
    const фото = fs.readFileSync(path.join(НАБІР, ж + '-портрет.jpg')).toString('base64');
    вихід.записи[ж] = [];
    for (let прохід = 1; прохід <= 2; прохід++) {
      const р = await стор.evaluate(async ({фото, промпт}) => {
        try { const в = await модельРукиП(промпт, {дані: фото, тип: 'image/jpeg'}); return {модель: МОДЕЛЬ_П, відповідь: в}; }
        catch (e) { return {помилка: String(e)}; }
      }, {фото, промпт: ПРОМПТ});
      вихід.модель = р.модель || вихід.модель;
      вихід.записи[ж].push(р);
      console.log(ж, прохід, р.помилка || 'ок');
    }
  }
  fs.writeFileSync(path.join(ТЕКА, 'записи.json'), JSON.stringify(вихід, null, 1));
  await б.close();
})().catch(e => { console.error(e); process.exit(1); });
