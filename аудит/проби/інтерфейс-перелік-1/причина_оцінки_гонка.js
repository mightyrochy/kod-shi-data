/* Діагностика: чи повертає на головний, якщо онбординг профілю закінчується ПІЗНІШЕ, ніж жінка перейшла до «Оцінити вбрання» (без моделі; затримку онбордингу на 6 с вмикає сам скрипт): «Оцінити вбрання» з фото на комп'ютерному розмірі 1280×800. Модель — лише стенд
   `ZHYVA=sonnet` (`claude -p`), міст не кличемо. Профіль заповнюється тим самим способом, що в `прохід.js`.
   Запуск: ZHYVA=sonnet NODE_PATH=<теку з playwright> node жива_сцена_2.js
   Пише знімки `знімки/ж2_<режим>_*_<розмір>.png` і `результати_оцінка_<режим>_<розмір>.json`. Змінні: РОЗМІР, БЕЗ_ПИТАННЯ, КРОКІВ. Коду продукту не міняє. */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок} = require('./спільне.js');
const здоровя = require('./здоровя.js');
const ФОТО = path.resolve(__dirname, '../../../джерела/аудит/фото_v2');
const ВБРАННЯ = path.join(ФОТО, 'ж-02675@sunwin-store.com.jpg'), ПОРТРЕТ = path.join(ФОТО, 'ж-07560@natalibolgar.com.jpg');
const пауза = мс => new Promise(р => setTimeout(р, мс));
const рез = {};
const РОЗ = process.env.РОЗМІР || 'к1280', СУФ = ({телефон: 'тел', к1280: '1280', к1440: '1440'})[РОЗ], РЕЖИМ = process.env.ZHYVA ? 'жива' : 'без_моделі';

(async () => {
  const S = await відкрити(РОЗ, {живий: true});
  const {стор} = S; стор.setDefaultTimeout(30000);
  const зн = ім => знімок(стор, 'ж2_' + РЕЖИМ + '_' + ім + '_' + СУФ);
  const текст = () => стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' '));
  const скинути = async () => { await стор.evaluate(() => { if (Екран.стан.аркуш) закритиАркуш(); document.querySelectorAll('dialog[open]').forEach(д => д.close()); }); await пауза(300); };
  const рядок = async р => { await стор.locator('#mirror-work button', {hasText: р}).first().click(); await пауза(700); };
  await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
  /* профіль: ім'я, кольори, обхвати, портрет */
  await стор.setInputFiles('#ф-портрет input[type=file]', {name: 'portret.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(ПОРТРЕТ)}); await пауза(+(process.env.ЧЕКАТИ_ПОРТРЕТ || 15000)); await скинути();
  await рядок('Твої кольори'); for (let i = 0; i < 3; i++) await стор.locator('#аркуш select').nth(i).selectOption({index: 3}); await стор.click('#аркуш-готово'); await пауза(500);
  await рядок('Обхвати'); { const в = [168, 38, 92, 72, 98]; for (let i = 0; i < 5; i++) await стор.locator('#аркуш input').nth(i).fill(String(в[i])); await стор.click('#аркуш-готово'); await пауза(500); }
  await стор.evaluate(() => { const о = window.завершитиОнбординг; window.__онбординг = typeof о; window.завершитиОнбординг = async (...а) => { await new Promise(р => setTimeout(р, 6000)); return о(...а); }; });
  await стор.click('[data-ux=pair-profile-done]'); await пауза(500);
  /* «Оцінити вбрання» */
  await стор.locator('[data-ux=assess]:visible').first().click(); await пауза(1200); await зн('01_оцінити_порожньо');
  const до = await стор.evaluate(() => ({кнопкаВимкнена: document.getElementById('оц-оцінити').disabled}));
  await стор.setInputFiles('#оц-файл', {name: 'vbrannia.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(ВБРАННЯ)}); await пауза(2500); await зн('02_фото_додано');
  if (!process.env.БЕЗ_ПИТАННЯ) await стор.fill('#оц-питання', 'Що скажеш про це вбрання?');
  const після = await стор.evaluate(() => ({кнопкаВимкнена: document.getElementById('оц-оцінити').disabled}));
  рез.підготовка = {до, після, текстДо: (await текст()).slice(0, 300)};
  const t0 = Date.now();
  await стор.evaluate(() => { window.__зміни = []; const о = Екран.змінити; Екран.змінити = function(...а){ const до = Екран.стан.режим; const р = о.apply(this, а); const після = Екран.стан.режим; if (до !== після) window.__зміни.push({до, після, стек: new Error().stack.split('\\n').slice(2, 9).map(x => x.trim().slice(0, 140))}); return р; }; });
  await стор.click('#оц-оцінити'); for (let i = 0; i < 8; i++) { await пауза(2000); if (await стор.evaluate(() => window.__зміни.length)) { console.log('зміна через ~' + (i + 1) * 2 + ' с'); break; } }
  const зміни = await стор.evaluate(() => window.__зміни);
  console.log(JSON.stringify({типОнбордингу: await стор.evaluate(() => window.__онбординг), зміни, режим: await стор.evaluate(() => Екран.стан.режим), текст: (await текст()).slice(0, 200)}, null, 1));
  await S.браузер.close();
})().catch(е => { console.error(е); process.exit(1); });
