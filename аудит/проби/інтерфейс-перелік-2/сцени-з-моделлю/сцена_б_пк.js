/* Сцена Б «Інтерфейс-доказ-з-моделлю»: ПК 1280×800, модель — стенд ZHYVA=sonnet (`claude -p`), від порожнього профілю.
   Жива розмова (20), образи з розмови (25, 42, 43), фото плиток (55), примірка (53), вердикт (49), ручне складання (48),
   оцінка з фото на ПК (57–59, 51), макіяж (34), мікрофон (21).
   Запуск (телефон — SIZE=телефон): NODE_PATH=/opt/node-tools/node_modules SCENE=b ZHYVA=sonnet node сцена_б_пк.js */
const fs = require('fs'), path = require('path');
const {сцена, пауза, кадр, КАДРИ} = require('./спільне_сцени.js');
const рез = {}, тексти = {};
const ТЕЛ = process.env.SIZE === 'телефон';
const S = сцена(ТЕЛ ? 'телефон' : 'к1280', ТЕЛ ? 'тел' : '1280', рез);
const знТ = async ім => { const ф = await S.зн(ім); тексти[ф] = (await S.текст()).slice(0, 3500); return ф; };
(async () => {
  await S.старт(); const {стор} = S;
  const повні = []; стор.on('console', м => { if (/situation|межа/.test(м.text())) повні.push(м.type() + ': ' + м.text().slice(0, 1500)); });
  await S.крок('профіль', async () => { await S.профіль(); await S.рядок('Твої кольори'); await пауза(600); await знТ('02_кольори_аркуш'); await стор.click('#аркуш-готово'); await пауза(500); await стор.click('[data-ux=pair-profile-done]'); await пауза(1500); await знТ('03_головний'); });
  await S.крок('чат_нагода', async () => { const р = await S.чат('Іду завтра ввечері на побачення в ресторан, буде дощ', {ім: '10_чат_нагода'}); тексти['10_чат_нагода'] = р.текстПісля; return {секунд: р.секунд}; });
  await S.крок('чат_образи', async () => { await стор.fill('#чат-поле', 'Тепло, градусів п’ятнадцять. Зібери мені образи'); await пауза(300); await стор.click('#чат-слати');
    const т0 = Date.now(); let ост = '', н = 0;
    for (let i = 0; i < 300; i++){ await пауза(4000); const т = await S.робота(); const ключ = (т.match(/готово \d з 4/) || [''])[0];
      if (н === 0 || ключ !== ост){ ост = ключ; await знТ('11_збираю_' + String(н++).padStart(2, '0')); }
      if (/\d\s*\/\s*4\s*оцінено/.test(т) || /Примірка/.test(т) && /Образ\b/.test(т)) break; if (Date.now() - т0 > 1080000) throw new Error('образи не готові за 18 хв'); }
    await пауза(5000); await знТ('12_образи_готові'); return {секунд: Math.round((Date.now() - т0) / 1000)}; });
  await S.крок('картка_і_плитки', async () => { await пауза(4000); await знТ('13_картка_спереду'); const р = {картки: []};
    await стор.locator('button:visible', {hasText: 'Зворот'}).first().click().catch(() => {});
    for (let к = 0; к < 4; к++){
      for (let i = 0; i < 10; i++){ await пауза(3000); if (await стор.evaluate(() => [...document.querySelectorAll('#mirror-work img')].some(i => /^http/.test(i.src) && i.offsetWidth > 0 && i.naturalWidth > 0))) break; } await пауза(1500);
      await знТ('14_плитки_картка_' + (к + 1));
      р.картки.push(await стор.evaluate(() => ({з_фото: [...document.querySelectorAll('#mirror-work img')].filter(i => /^http/.test(i.src) && i.offsetWidth > 0 && i.naturalWidth > 0).length, плиток: document.querySelectorAll('#mirror-work [class*=плитк], #mirror-work .тайл').length})));
      if (к < 3){ await стор.locator('button:visible', {hasText: '›'}).last().click(); await пауза(1500); } }
    for (let к = 0; к < 3; к++){ await стор.locator('button:visible', {hasText: '‹'}).first().click().catch(() => {}); await пауза(800); } return р; });
  await S.крок('вердикт', async () => { await стор.locator('button:visible', {hasText: /Лицьова|Спереду|До образу/}).first().click().catch(() => {}); await пауза(800);
    await стор.locator('span:visible', {hasText: /^вдягну як є$/}).first().click(); await стор.locator('span:visible', {hasText: /^саме моє$/}).first().click(); await стор.locator('#mirror-work textarea:visible').last().fill('Сукня гарна, пальто підходить під дощ.'); await пауза(300); await знТ('15_вердикт_заповнено');
    await стор.locator('button:visible', {hasText: 'Записати вердикт'}).first().click(); await пауза(2500); await знТ('16_вердикт_записано'); return {текст: (await S.робота()).slice(-300)}; });
  await S.крок('примірка', async () => { await стор.locator('button:visible', {hasText: /Приміряти образ|Повторити примірку/}).first().click(); const т0 = Date.now(); let т = '';
    for (let i = 0; i < 60; i++){ await пауза(4000); т = await S.робота(); if (!/Примірка триває|Приміряю|Готуємо примірку|Малюю/.test(т) && Date.now() - т0 > 12000) break; }
    await пауза(2000); await знТ('17_примірка'); return {секунд: Math.round((Date.now() - т0) / 1000), початок: т.slice(0, 300)}; });
  await S.крок('ручне_складання', async () => { await S.скинути(); await стор.locator('[data-ux=features]:visible').first().click(); await пауза(600); await стор.locator('#mirror-work [data-ux="compose"]:visible').first().click(); await пауза(1500); await знТ('20_мій_комплект');
    const додати = async () => { await стор.locator('[data-ux=rack-set-store]:visible', {hasText: 'З каталогу'}).first().click(); await пауза(2500); await стор.locator('[data-ux=rack-item]:visible').first().click(); await пауза(1500); await стор.locator('button:visible', {hasText: 'Додати до образу'}).first().click(); await пауза(2000); };
    await стор.locator('[data-ux=rack-add-side]:visible').first().click(); await пауза(1200); await додати(); await знТ('21_додано_у_варіант_1');
    await стор.locator('[data-ux=rack-edit]:visible').first().click(); await пауза(1200); await стор.locator('[data-ux=rack-replace]:visible').first().click(); await пауза(1200); await додати().catch(async () => {}); await пауза(1500); await знТ('22_заміна_запропонована');
    await стор.getByRole('button', {name: /Взяти цю/}).click().catch(() => {}); await пауза(1500); await знТ('23_замінено'); return {текст: (await S.робота()).slice(0, 500)}; });
  await S.крок('оцінка_пк', async () => { await S.скинути(); await стор.locator('[data-ux=features]:visible').first().click().catch(() => {}); await пауза(500); await стор.locator('#mirror-work [data-ux="assess"]:visible').first().click(); await пауза(1200);
    await стор.setInputFiles('#оц-файл', кадр(КАДРИ.вбрання)); await пауза(2500); await стор.fill('#оц-питання', 'Що скажеш про це вбрання? Піду так на каву з подругою.'); await знТ('30_оцінка_пк_готова');
    await стор.click('#оц-оцінити'); await стор.locator('#оц-так').waitFor({timeout: 180000}); await пауза(2500); await знТ('31_перелік_на_фото'); const перелік = await S.робота();
    await стор.locator('#mirror-work button', {hasText: '✕'}).nth(2).click(); await пауза(2000); await знТ('32_взуття_прибрано');
    await стор.locator('#оц-плюс-річ').click(); await пауза(600); await стор.locator('#mirror-work span.чип', {hasText: /^Сумка$/}).first().click(); await пауза(900); await стор.locator('button.оц-коло[title="чорний"]').first().click(); await пауза(900); await знТ('33_сумка_колір_кружечком');
    await стор.locator('#оц-так').click(); await пауза(4000); let т = ''; const t = Date.now();
    for (let i = 0; i < 30; i++){ т = await S.робота(); if (/Твій образ/.test(т) || Date.now() - t > 120000) break; await пауза(4000); }
    await знТ('34_оцінка_готова'); const розкр = {};
    try { await стор.locator('button, summary, [role=button]', {hasText: 'Чого я не знаю'}).first().click(); await пауза(800); await знТ('35_чого_не_знаю'); розкр.ок = true; } catch (е) { розкр.помилка = String(е).slice(0, 200); }
    return {перелік: перелік.slice(0, 600), розкр, кінець: (await S.робота()).slice(0, 1800)}; });
  await S.крок('макіяж', async () => { await S.скинути(); await стор.locator('button:visible', {hasText: 'Нагода'}).first().click(); await пауза(1200); await стор.locator('#mirror-work button, #mirror-work [role=button]', {hasText: /^побачення$/}).first().click(); await пауза(1500); await стор.locator('#mirror-work button', {hasText: 'До умов нагоди'}).first().click().catch(() => {}); await пауза(1200); await знТ('40_умови');
    await стор.getByText('Уточнити умови').first().click(); await пауза(1000); await стор.locator('[data-ux=pair-edit][data-value=макіяж]:visible').first().click(); await пауза(1500); await знТ('41_макіяж_рівні');
    await стор.locator('#аркуш button, #аркуш [role=button]', {hasText: /^Яскравий/}).first().click(); await пауза(2500); await знТ('42_макіяж_відтінки'); return {т: (await стор.evaluate(() => document.querySelector('#аркуш').innerText.replace(/\s+/g, ' '))).slice(0, 700)}; });
  await S.крок('мікрофон', async () => { await S.скинути(); await стор.fill('#чат-поле', ''); await стор.click('#чат-мікрофон'); await пауза(2500); await знТ('50_мікрофон');
    return {т: (await S.текст()).slice(0, 500)}; });
  fs.writeFileSync(path.join(__dirname, 'записи', ТЕЛ ? 'b_тексти_екранів_тел.json' : 'b_тексти_екранів.json'), JSON.stringify(тексти, null, 1));
  рез.консоль_повна = повні;
  await S.закрити();
})().catch(е => { console.error(е); process.exit(1); });
