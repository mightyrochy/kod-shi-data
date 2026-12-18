/* Рядок 47 «Інтерфейс-перелік-2»: «Не ця · замінити» на картці образу з моделлю (стенд ZHYVA=sonnet), на стані після збирання.
   Дотик по речі → «Не ця · замінити» → чекаємо кінця «Міняю…» → чи змінилась саме ця річ і чи решта образу лишилась; потім інший образ (›).
   Запуск: ZHYVA=sonnet NODE_PATH=… node заміна_з_моделлю.js <телефон|к1280> <стан.json>. Пише `знімки/з_*_<розмір>.png`, `результати_заміна_<розмір>.json`. */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок} = require('./спільне.js');
const розмір = process.argv[2] || 'телефон', стан = process.argv[3];
const суф = {телефон: 'тел', к1280: '1280'}[розмір];
const пауза = мс => new Promise(р => setTimeout(р, мс));
(async () => {
  const S = await відкрити(розмір, {стан, живий: true}); const {стор} = S; стор.setDefaultTimeout(30000);
  const зн = ім => знімок(стор, 'з_' + ім + '_' + суф + (process.env.КАРТКА ? '_к' + (+process.env.КАРТКА + 1) : ''));
  const роб = () => стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' '));
  const речі = () => стор.evaluate(() => [...document.querySelectorAll('[data-ux=pair-piece]')].filter(е => е.offsetParent).map(е => е.innerText.replace(/\s+/g, ' ').trim()));
  await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
  const рез = {};
  await стор.locator('[data-ux=features]:visible').first().click(); await пауза(500);
  await стор.locator('#mirror-work [data-ux="library"]:visible').first().click(); await пауза(1500);
  await стор.click('#біб-образ-0'); await пауза(2000);
  for (let i = 0; i < +(process.env.КАРТКА || 0); i++){ await стор.click('#пж-далі'); await пауза(1000); }
  рез.картка = +(process.env.КАРТКА || 0) + 1;
  рез.до = await речі(); await зн('01_до');
  await стор.locator('[data-ux=pair-piece]:visible').nth(1).click(); await пауза(1200);
  await стор.locator('#mirror-sheet [data-ux=pair-native-replace]').first().click(); await пауза(1500);
  рез.післяДотику = {речі: await речі(), текст: (await роб()).slice(0, 500)}; await зн('02_після_дотику');
  const т0 = Date.now();
  for (let i = 0; i < 90; i++){ await пауза(4000); if (!/Міняю/.test(await роб()) && Date.now() - т0 > 8000) break; }
  await пауза(4000); await зн('03_після_заміни');
  рез.секунд = Math.round((Date.now() - т0) / 1000);
  рез.після = {речі: await речі(), текст: (await роб()).slice(0, 600), лічильник: (await роб()).match(/\d \/ \d/) || null};
  await стор.click('#пж-далі').catch(() => {}); await пауза(1200); рез.образ2 = await речі(); await зн('04_образ_2');
  fs.writeFileSync(path.join(__dirname, 'результати_заміна_' + суф + (process.env.КАРТКА ? '_к' + (+process.env.КАРТКА + 1) : '') + '.json'), JSON.stringify({розмір, консоль: S.консоль, рез}, null, 1));
  console.log('готово', розмір, JSON.stringify(рез).slice(0, 600));
  await S.браузер.close();
})().catch(е => { console.error(е); process.exit(1); });
