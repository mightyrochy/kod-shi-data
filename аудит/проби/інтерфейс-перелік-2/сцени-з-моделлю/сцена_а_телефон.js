/* Сцена А «Інтерфейс-доказ-з-моделлю»: ТЕЛЕФОН 390×844, модель — стенд ZHYVA=sonnet (`claude -p`), від порожнього профілю.
   Кольори з портрета (5), палітра (36), макіяж (34), керування з розмови (25), оцінка з фото до кінця (57–59, 51), слова екрана (68).
   Запуск (ПК 1280×800 — SIZE=к1280): NODE_PATH=/opt/node-tools/node_modules SCENE=a ZHYVA=sonnet node сцена_а_телефон.js */
const fs = require('fs'), path = require('path');
const {сцена, пауза, кадр, КАДРИ} = require('./спільне_сцени.js');
const рез = {}, тексти = {};
const ПК = process.env.SIZE === 'к1280';
const S = сцена(ПК ? 'к1280' : 'телефон', ПК ? '1280' : 'тел', рез);
const знТ = async ім => { const ф = await S.зн(ім); тексти[ф] = (await S.текст()).slice(0, 3000); return ф; };
const розмова = () => S.стор.evaluate(() => { const е = document.querySelector('#mirror-letter'); return e_ ? '' : ''; function e_(){return 0;} });
(async () => {
  await S.старт(); const {стор} = S;
  const повні = []; стор.on('console', м => { if (/situation|помилк|межа/.test(м.text())) повні.push(м.type() + ': ' + м.text().slice(0, 1500)); });
  await S.крок('профіль_кольори', async () => { await S.профіль();
    await S.рядок('Твої кольори'); await пауза(600); const к = await стор.evaluate(() => document.querySelector('#аркуш').innerText.replace(/\s+/g, ' ')); await знТ('02_кольори_аркуш'); await стор.click('#аркуш-готово'); await пауза(500);
    return {кольориАркуш: к.slice(0, 700)}; });
  await S.крок('зберегти_і_продовжити', async () => { await стор.click('[data-ux=pair-profile-done]'); await пауза(1500); await знТ('03_головний'); });
  await S.крок('палітра', async () => { await стор.locator('[data-ux=features]:visible').first().click(); await пауза(600); await стор.locator('#mirror-work [data-ux="pair-palette"]:visible').first().click(); await пауза(2500);
    for (let i = 0; i < 4; i++){ await знТ('04_палітра_' + i); await стор.mouse.move(200, 400); await стор.mouse.wheel(0, 600); await пауза(500); } await S.скинути(); });
  /* макіяж (34) — окремою сценою `сцена_г_макіяж_тел.js`: на телефоні рядок «Макіяж» з'являється, лише коли нагоду обрано й розгорнуто «Уточнити умови» */
  await S.скинути();
  /* керування з розмови (25) */
  for (const [н, слова] of [['а', 'Покажи мій профіль'], ['б', 'Відкрий екран оцінки вбрання'], ['в', 'Відкрий мої речі'], ['г', 'Додай мою річ у гардероб'], ['д', 'Знайди мені шарф у крамницях']])
    await S.крок('чат_' + н, async () => { await S.скинути(); await стор.locator('[data-ux=face]:visible').first().click().catch(() => {}); await пауза(700);
      const р = await S.чат(слова, {ім: '10_чат_' + н}); const зн = await стор.evaluate(() => ({екран: (document.querySelector('#mirror-heading') || {}).innerText || '', розмова: ((document.querySelector('#mirror-letter') || {}).innerText || '')})); тексти['10_чат_' + н] = (await S.текст()).slice(0, 3000);
      return {слова, секунд: р.секунд, заголовокЕкрана: зн.екран.replace(/\s+/g, ' ').slice(0, 80), розмова: зн.розмова.replace(/\s+/g, ' ').slice(-400)}; });
  /* оцінка з фото в чаті (через кнопку фото біля поля) */
  await S.крок('чат_фото_оцінка', async () => { await S.скинути(); await стор.locator('[data-ux=face]:visible').first().click().catch(() => {}); await пауза(700);
    await стор.setInputFiles('#чат-фото-вхід', кадр(КАДРИ.вбрання)); await пауза(2500); await знТ('11_чат_фото_додано');
    const р = await S.чат('Оціни це вбрання: іду в ньому на каву з подругою', {ім: '12_чат_фото_відповідь', макс: 180}); тексти['12_чат_фото_відповідь'] = (await S.текст()).slice(0, 3000);
    const зн = await стор.evaluate(() => ({екран: (document.querySelector('#mirror-heading') || {}).innerText || '', розмова: ((document.querySelector('#mirror-letter') || {}).innerText || '')}));
    return {секунд: р.секунд, екран: зн.екран.replace(/\s+/g, ' ').slice(0, 80), розмова: зн.розмова.replace(/\s+/g, ' ').slice(-700)}; });
  /* оцінка на екрані «Оцінити вбрання»: перелік → правка → «Так, оцінюй» (57–59, 51) */
  await S.крок('оцінка', async () => { await S.скинути();
    await стор.locator('[data-ux=features]:visible').first().click().catch(() => {}); await пауза(500); await стор.locator('#mirror-work [data-ux="assess"]:visible').first().click(); await пауза(1200);
    await стор.setInputFiles('#оц-файл', кадр(КАДРИ.вбрання)); await пауза(2500); await стор.fill('#оц-питання', 'Що скажеш про це вбрання? Піду так на каву з подругою.'); await знТ('20_оцінка_готова_до_запуску');
    await стор.click('#оц-оцінити'); await стор.locator('#оц-так').waitFor({timeout: 120000}); await пауза(2500); await знТ('21_перелік_речей_на_фото'); const перелік = await S.робота();
    await стор.locator('#mirror-work button', {hasText: '✕'}).nth(2).click(); await пауза(2000); await знТ('22_взуття_прибрано');
    await стор.locator('#оц-плюс-річ').click(); await пауза(600); await стор.locator('#mirror-work span.чип', {hasText: /^Сумка$/}).first().click(); await пауза(900);
    await стор.locator('button.оц-коло[title="чорний"]').first().click(); await пауза(900); await знТ('23_сумка_дописана_колір_кружечком');
    /* колір дотиком по фото — окремою сценою `сцена_д_дотик_тел.js` */
    await стор.locator('#оц-так').click(); await пауза(4000); let т = ''; const t = Date.now();
    for (let i = 0; i < 30; i++){ т = await S.робота(); if (/Твій образ/.test(т) || Date.now() - t > 100000) break; await пауза(4000); }
    await знТ('25_оцінка_готова'); const розкр = {};
    try { await стор.locator('button, summary, [role=button]', {hasText: 'Чого я не знаю'}).first().click(); await пауза(800); await знТ('26_чого_не_знаю_розкрито'); розкр.ок = true; } catch (е) { розкр.помилка = String(е).slice(0, 200); }
    return {перелік: перелік.slice(0, 700), розкр, кінець: (await S.робота()).slice(0, 1800)}; });
  fs.writeFileSync(path.join(__dirname, 'записи', ПК ? 'a_тексти_екранів_1280.json' : 'a_тексти_екранів.json'), JSON.stringify(тексти, null, 1));
  рез.консоль_повна = повні;
  await S.закрити();
})().catch(е => { console.error(е); process.exit(1); });
