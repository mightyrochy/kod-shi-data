/* Проба #6458: що жінка бачить на плитці речі, поки кадр не з'явився. Справжній Chromium на зібраному index.html,
   справжні `підставитиКадр` і стилі `.pair-outfit-grid` (плитки «Зворот» у дзеркалі). Розмітка плитки — та сама,
   що в `pair.js` (`<button data-ux="pair-piece"><img alt=назва></button>`).
   Запуск: NODE_PATH=<playwright> node плитка_без_кадру.js <тека зі зібраним index.html> <тека pyodide> <тека знімків>
   Чотири плитки: 1 — усі кадри «зависли» (хост мовчить), 2 — живий кадр, 3 — кадр 200, але прозорий 1×1, 4 — 404. */
const {chromium} = require('playwright'); const fs = require('fs'), path = require('path');
const [КОРІНЬ, PYODIDE, ТЕКА] = process.argv.slice(2); const БАЗА = 'http://127.0.0.1:8765';
const ЖИВИЙ = 'https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000031008_black_1_a1e75a46-3b34-4e03-bcfc-b5939326bdc6.jpg?v=1785782373';
const ЗАВИС = ['https://hang.example/a1.jpg', 'https://hang.example/a2.jpg'];
const ПРОЗОРИЙ = 'https://blank.example/t.png', НЕМА = ['https://gone.example/x.jpg'];
const PNG1 = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=', 'base64');
const пауза = мс => new Promise(р => setTimeout(р, мс));
(async () => {
  const б = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'});
  const ctx = await б.newContext({locale: 'uk-UA', viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true, deviceScaleFactor: 1, serviceWorkers: 'block'});
  const стор = await ctx.newPage();
  await стор.route(u => u.origin === БАЗА, r => r.fulfill({status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(path.join(КОРІНЬ, 'index.html'))}));
  await стор.route('https://cdn.jsdelivr.net/pyodide/**', async r => { const ім = new URL(r.request().url()).pathname.split('/').pop(), ф = path.join(PYODIDE, ім);
    r.fulfill({status: fs.existsSync(ф) ? 200 : 404, contentType: ім.endsWith('.wasm') ? 'application/wasm' : /js$/.test(ім) ? 'application/javascript' : 'application/octet-stream', body: fs.existsSync(ф) ? fs.readFileSync(ф) : 'x'}); });
  await стор.route(/hang\.example/, () => {});                       // не відповідає ніколи
  await стор.route(/blank\.example/, r => r.fulfill({status: 200, contentType: 'image/png', body: PNG1}));
  await стор.route(/gone\.example/, r => r.fulfill({status: 404, body: 'нема'}));
  await стор.goto(БАЗА + '/index.html', {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof підставитиКадр === 'function' && typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await стор.click('#mirror-intro button').catch(() => {});
  await стор.evaluate(([жив, завис, проз, нема]) => {
    window.__ЧАС = 12000;
    const речі = [{назва: 'Біла футболка (зависла)', фото: завис[0], фото_усі: завис}, {назва: 'Чорна сумка (жива)', фото: жив, фото_усі: [жив]},
      {назва: 'Шорти (прозорий кадр)', фото: проз, фото_усі: [проз]}, {назва: 'Туфлі (404)', фото: нема[0], фото_усі: нема}];
    const к = document.createElement('div'); к.className = 'pair-app'; к.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#faf5e8;padding:16px';
    к.innerHTML = '<div class="pair-outfit-grid pair-reverse-pieces">' + речі.map((p, j) => '<button type="button" data-ux="pair-piece"><img class="" data-j="' + j + '" alt="' + p.назва + '"></button>').join('') + '</div>';
    document.getElementById('mirror-work').appendChild(к);
    к.querySelectorAll('img').forEach(img => { const p = речі[img.dataset.j];
      /* після правки плитку веде `підставитиКадрПлитки`; до неї — як було в `bindPiecePhotos`: назва лише по вичерпанню ряду */
      if (typeof підставитиКадрПлитки === 'function') return підставитиКадрПлитки(img, p);
      підставитиКадр(img, p, () => { const t = document.createElement('span'); t.textContent = p.назва; img.replaceWith(t); }); });
    window.__т0 = performance.now();
  }, [ЖИВИЙ, ЗАВИС, ПРОЗОРИЙ, НЕМА]);
  const стан = () => стор.evaluate(() => [...document.querySelectorAll('[data-ux=pair-piece]')].map(б => { const i = б.querySelector('img'); return i ? {img: true, complete: i.complete, w: i.naturalWidth, текст: б.innerText.trim()} : {img: false, текст: б.innerText.trim()}; }));
  fs.mkdirSync(ТЕКА, {recursive: true});
  const вимір = [];
  for (const с of (process.env.ЧАСИ || '2,8,14,30,60').split(',').map(Number)) { await пауза((с - (вимір.length ? вимір[вимір.length - 1].с : 0)) * 1000);
    const знімок = path.join(ТЕКА, 'плитка_' + String(с).padStart(2, '0') + 'с.png'); await стор.screenshot({path: знімок, clip: {x: 0, y: 0, width: 390, height: 260}});
    вимір.push({с, плитки: await стан()}); console.log(с + ' с', JSON.stringify((вимір.at(-1)).плитки)); }
  console.log('збірка з підставитиКадрПлитки:', await стор.evaluate(() => typeof підставитиКадрПлитки === 'function'));
  await б.close();
})();
