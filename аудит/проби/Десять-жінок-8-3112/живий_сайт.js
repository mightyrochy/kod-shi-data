/* Живий сайт (#7724): сторінка, каталог, картинки, переходи, консоль. Міст і моделі заблоковані. node живий_сайт.js <тека знімків> */
const { chromium } = require('playwright'); const fs = require('fs');
const А = 'https://mightyrochy.github.io/kod-shi-data/', Т = process.argv[2]; fs.mkdirSync(Т, {recursive: true});
(async () => {
  const б = await chromium.launch(); const к = await б.newContext({viewport: {width: 390, height: 844}, deviceScaleFactor: 1, isMobile: true, hasTouch: true});
  const с = await к.newPage(), консоль = [], погані = [], не_вийшло = [], міст = [];
  с.on('console', м => { if (м.type() === 'error') консоль.push(м.text().slice(0, 200)); });
  с.on('pageerror', е => консоль.push('ВИНЯТОК ' + String(е).slice(0, 200)));
  с.on('response', в => { if (в.status() >= 400) погані.push(в.status() + ' ' + в.url().slice(0, 120)); });
  с.on('requestfailed', з => не_вийшло.push((з.failure()?.errorText || '') + ' ' + з.url().slice(0, 120)));
  await к.route(u => /workers\.dev|anthropic|openai|generativelanguage/.test(u.host), р => { міст.push(р.request().url().slice(0, 100)); р.abort(); });
  console.log('build.txt', await (await fetch(А + 'build.txt')).text());
  const т0 = Date.now(); const в = await с.goto(А + 'index.html', {waitUntil: 'load', timeout: 120000}); console.log('сторінка', в.status(), Date.now() - т0, 'мс');
  await с.waitForFunction(() => window.MirrorRoom && typeof режим === 'function', null, {timeout: 120000});
  await с.waitForTimeout(5000); await с.screenshot({path: Т + '/0-початок.png'});
  const меню = await с.evaluate(() => [...new Set([...document.querySelectorAll('[data-ux]')].map(е => е.dataset.ux + '|' + (е.textContent || '').trim().slice(0, 30)))]);
  console.log('дії на сторінці', JSON.stringify(меню));
  const стан = () => с.evaluate(() => ({режим: Екран.стан.режим, текст: (document.getElementById('mirror-work')?.innerText || document.body.innerText).replace(/\s+/g, ' ').slice(0, 160)}));
  for (const р of ['профіль', 'сценарій', 'палітра', 'оцінка', 'бібліотека']) {
    try { await с.evaluate(р => window.MirrorRoom.route(р), р); await с.waitForTimeout(2500); console.log('екран', р, JSON.stringify(await стан())); await с.screenshot({path: Т + '/екран-' + р + '.png'}); }
    catch (е) { console.log('екран', р, 'НЕ ВИЙШОВ', String(е).slice(0, 160)); } }
  const відкрити = async () => { await с.evaluate(() => { document.getElementById('mirror-sheet')?.close?.(); }); };
  for (const назва of (process.argv[3] || '').split(',').filter(Boolean)) {
    try { await відкрити(); await с.evaluate(ux => { const е = document.querySelector('[data-ux="' + ux + '"]'); if (!е) throw new Error('нема'); е.click(); }, назва); await с.waitForTimeout(6000);
      const ф = await с.evaluate(() => { const і = [...document.images].filter(е => е.getClientRects().length); return {фото: і.length, завантажено: і.filter(е => е.complete && е.naturalWidth).length}; });
      console.log('дія', назва, JSON.stringify(await стан()), JSON.stringify(ф)); await с.screenshot({path: Т + '/дія-' + назва + '.png'}); }
    catch (е) { console.log('дія', назва, 'НЕ ВИЙШЛА', String(е).slice(0, 160)); } }
  console.log('консоль', JSON.stringify(консоль)); console.log('4xx/5xx', JSON.stringify(погані)); console.log('не дійшло', JSON.stringify(не_вийшло.slice(0, 30)), не_вийшло.length); console.log('міст/модель', JSON.stringify(міст));
  await б.close();
})();
