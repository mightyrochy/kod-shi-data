/* Друга (остання) жива сцена проби: «Оцінити вбрання» з фото на комп'ютерному розмірі 1280×800. Модель — лише стенд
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
  await стор.click('[data-ux=pair-profile-done]'); /* «Зберегти й продовжити» дочитує кольори з портрета й лише тоді веде на головний: ждемо його, інакше він пізніше витягне зі сторінки оцінки */ await стор.waitForFunction(() => /Зібрати образ/.test(document.querySelector('#mirror-work').innerText), null, {timeout: 60000}); await пауза(800);
  /* «Оцінити вбрання» */
  await стор.locator('[data-ux=assess]:visible').first().click(); await пауза(1200); await зн('01_оцінити_порожньо');
  const до = await стор.evaluate(() => ({кнопкаВимкнена: document.getElementById('оц-оцінити').disabled}));
  await стор.setInputFiles('#оц-файл', {name: 'vbrannia.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(ВБРАННЯ)}); await пауза(2500); await зн('02_фото_додано');
  if (!process.env.БЕЗ_ПИТАННЯ) await стор.fill('#оц-питання', 'Що скажеш про це вбрання?');
  const після = await стор.evaluate(() => ({кнопкаВимкнена: document.getElementById('оц-оцінити').disabled}));
  рез.підготовка = {до, після, текстДо: (await текст()).slice(0, 300)};
  const подіїСторінки = []; стор.on('framenavigated', ф => { if (ф === стор.mainFrame()) подіїСторінки.push(Math.round((Date.now() - t0) / 1000) + ' с: навігація ' + ф.url().slice(-50)); }); стор.on('console', м => подіїСторінки.push(Math.round((Date.now() - t0) / 1000) + ' с: ' + м.text().slice(0, 120)));
  const t0 = Date.now(); await стор.click('#оц-оцінити');
  const кадри = []; let ост = '';
  for (let i = 0; i < +(process.env.КРОКІВ || 40); i++) { await пауза(10000); const т = await текст(); if (т !== ост) { кадри.push({с: Math.round((Date.now() - t0) / 1000), т: т.slice(0, 700)}); ост = т; await зн('03_хід_' + String(кадри.length).padStart(2, '0')); }
    if (/Підтверд|вірно розпізнала|Оціни|перелік/i.test(т) && i > 2 && !/Люстерко думає|Дивлюсь|Читаю|Розпізнаю/i.test(т) && (Date.now() - t0) > 60000) break; }
  рез.події = подіїСторінки.filter(х => !/ядро · каталог/.test(х)); рез.подійКаталогу = подіїСторінки.length - рез.події.length; рез.хід = кадри; рез.секунд = Math.round((Date.now() - t0) / 1000);
  await зн('04_кінець'); рез.кінцевийТекст = (await текст()).slice(0, 1500);
  рез.кнопки = await стор.evaluate(() => [...document.querySelectorAll('#mirror-work button')].filter(б => б.offsetParent).map(б => (б.id || б.dataset.ux || '') + '|' + б.innerText.replace(/\s+/g, ' ').slice(0, 50)));
  рез.здоровя = await стор.evaluate(здоровя);
  fs.writeFileSync(path.join(__dirname, 'результати_оцінка_' + РЕЖИМ + '_' + СУФ + '.json'), JSON.stringify({консоль: S.консоль, рез}, null, 1));
  console.log('готово'); await S.браузер.close();
})().catch(е => { console.error(е); process.exit(1); });
