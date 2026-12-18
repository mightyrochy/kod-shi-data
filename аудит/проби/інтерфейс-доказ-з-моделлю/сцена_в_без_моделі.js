/* Сцена В «Інтерфейс-доказ-з-моделлю»: ТЕЛЕФОН 390×844, БЕЗ моделі (міст відповідає 503): рядки 12, 26, 41, 60, 62, Е5, Е6, Е7 (макіяж — сцена Г).
   Запуск (ПК — SIZE=к1280): NODE_PATH=/opt/node-tools/node_modules SCENE=v node сцена_в_без_моделі.js */
const fs = require('fs'), path = require('path');
const {сцена, пауза, кадр, КАДРИ} = require('./спільне_сцени.js');
const рез = {}, тексти = {};
const ПК = process.env.SIZE === 'к1280';
const S = сцена(ПК ? 'к1280' : 'телефон', ПК ? '1280' : 'тел', рез);
const знТ = async ім => { const ф = await S.зн(ім); тексти[ф] = (await S.текст()).slice(0, 3500); return ф; };
const меню = async (стор, ід) => { await стор.locator('[data-ux=features]:visible').first().click(); await пауза(600); await стор.locator('#mirror-work [data-ux="' + ід + '"]:visible').first().click(); await пауза(1500); };
(async () => {
  await S.старт(); const {стор} = S;
  await S.крок('26_профіль_порожній', async () => { await знТ('01_профіль_порожній'); return {ще_треба: /Ще треба/.test(await S.текст())}; });
  await S.крок('E5_код_доступу', async () => { await стор.locator('[data-ux=access]:visible').first().click(); await пауза(1000); await знТ('20_доступ_вікно'); await стор.locator('dialog[open] input:visible').first().fill('тест-0000'); await стор.locator('dialog[open] button', {hasText: 'Застосувати'}).first().click(); await пауза(4000); await знТ('21_доступ_після_коду'); return {т: (await S.текст()).slice(0, 500)}; });
  await S.скинути();
  await S.крок('12_люди', async () => { await стор.getByText('Люди на цьому телефоні').first().click(); await пауза(1200); await знТ('06_люди_аркуш'); const т = await стор.evaluate(() => (document.querySelector('#аркуш') || document.body).innerText.replace(/\s+/g, ' ')); return {т: т.slice(0, 600)}; });
  await S.крок('12_нова_людина', async () => { await стор.locator('#аркуш').getByText('Новий профіль').first().click(); await пауза(1500); await знТ('07_нова_людина'); const р = {нова: (await S.робота()).slice(0, 200)};
    await стор.click('#mirror-person'); await пауза(1000); await стор.getByText('Люди на цьому телефоні').first().click(); await пауза(1000); await знТ('08_люди_двоє');
    р.аркуш = (await стор.evaluate(() => document.querySelector('#аркуш').innerText.replace(/\s+/g, ' '))).slice(0, 300);
    await стор.locator('#аркуш select').selectOption({label: 'мій профіль'}); await пауза(1500); await знТ('09_перемкнуто_назад'); р.після = (await S.текст()).slice(0, 200); return р; });
  await S.скинути();
  await S.крок('26_головний_порожній_профіль', async () => { await стор.click('#mirror-home'); await пауза(1500); await знТ('02_головний_порожній_профіль'); return {ще_треба: /Ще треба/.test(await S.текст()), до_профілю: await стор.locator('button:visible', {hasText: 'До профілю'}).count()}; });
  await S.крок('62_знак_веде_додому', async () => { await меню(стор, 'closet'); const до = await S.робота(); await знТ('03_мої_речі'); await стор.click('#mirror-home'); await пауза(1500); await знТ('04_після_знака'); return {до: до.slice(0, 120), після: (await S.робота()).slice(0, 200)}; });
  await S.крок('60_своя_річ', async () => { await меню(стор, 'closet'); await стор.locator('button:visible', {hasText: /Додати свою річ/}).first().click(); await пауза(1500); await знТ('05_додати_свою_річ'); return {т: (await S.текст()).slice(0, 600)}; });
  await S.скинути();
  await S.крок('41_чернетка_і_перезавантаження', async () => { await стор.click('#mirror-home').catch(() => {}); await меню(стор, 'pair-occasion'); await знТ('10_нагода_до'); await стор.locator('#mirror-work button, #mirror-work [role=button]', {hasText: /^побачення$/}).first().click(); await пауза(1500); await стор.locator('#mirror-work button', {hasText: 'До умов нагоди'}).first().click().catch(() => {}); await пауза(1200); await знТ('11_нагода_обрана');
    const до = (await S.робота()).slice(0, 300); await стор.reload({waitUntil: 'load'}); await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 120000}); await пауза(3000); await знТ('12_після_перезавантаження'); const після = (await S.робота()).slice(0, 200); await меню(стор, 'pair-occasion').catch(() => {}); await знТ('15_нагода_після_перезавантаження'); await стор.locator('#mirror-work button', {hasText: 'До умов нагоди'}).first().click().catch(() => {}); await пауза(1200); await знТ('16_умови_після_перезавантаження'); return {до, після, нагодаПісля: (await S.робота()).slice(0, 300)}; });
  await S.скинути();
  /* макіяж (34) — окремою сценою `сцена_г_макіяж_тел.js` */
  await S.крок('E6_знайти_річ', async () => { await стор.click('#mirror-home').catch(() => {}); await меню(стор, 'catalog'); await знТ('30_знайти_річ'); await стор.locator('input:visible').first().fill('шарф'); await стор.locator('button:visible', {hasText: 'Знайти'}).first().click(); await пауза(3000); await знТ('31_знайти_шарф'); return {т: (await S.робота()).slice(0, 500)}; });
  for (const [ід, ім] of [['buy', 'Купити чи ні'], ['anchor', 'Під мою річ']]) await S.крок('E6_' + ід, async () => { await S.скинути(); await стор.click('#mirror-home').catch(() => {}); await меню(стор, ід); await знТ('32_' + ід); return {т: (await S.робота()).slice(0, 500)}; });
  await S.крок('E7_чат_без_моделі', async () => { await S.скинути(); await стор.click('#mirror-home').catch(() => {}); await стор.locator('[data-ux=face]:visible').first().click().catch(() => {}); await пауза(700);
    await стор.fill('#чат-поле', 'Що вдягнути в офіс у середу?'); await стор.click('#чат-слати'); const т0 = Date.now(); const кадри = [];
    for (const сек of [8, 25, 50, 80, 120]){ await пауза(Math.max(0, сек * 1000 - (Date.now() - т0))); const т = await S.текст(); кадри.push({сек, текст: т.slice(-300)}); await знТ('40_чат_без_моделі_' + сек + 'с'); }
    return {кадри}; });
  fs.writeFileSync(path.join(__dirname, 'записи', 'v_тексти_екранів_' + (ПК ? '1280' : 'тел') + '.json'), JSON.stringify(тексти, null, 1));
  await S.закрити();
})().catch(е => { console.error(е); process.exit(1); });
