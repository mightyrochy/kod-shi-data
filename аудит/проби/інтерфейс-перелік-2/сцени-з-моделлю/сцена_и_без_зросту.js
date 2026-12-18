/* Сцена И «Інтерфейс-перелік-2» (рядок 52: профіль БЕЗ фото на повний зріст): розмір — SIZE (телефон; інакше ПК 1280×800), модель — стенд ZHYVA=sonnet (`claude -p`), від порожнього профілю.
   Лише профіль, нагода й збирання образів, потім стан браузера в $STAN — для `проходи-без-моделі/після_живої.js`.
   Запуск: STAN=/tmp/стан_<розмір>.json SCENE=з [SIZE=телефон] NODE_PATH=/opt/node-tools/node_modules ZHYVA=sonnet node сцена_з_стан.js */
const fs = require('fs'), path = require('path');
const {сцена, пауза, кадр, КАДРИ} = require('./спільне_сцени.js');
const рез = {}, тексти = {};
const ТЕЛ = process.env.SIZE === 'телефон';
const S = сцена(ТЕЛ ? 'телефон' : 'к1280', ТЕЛ ? 'тел' : '1280', рез);
const знТ = async ім => { const ф = await S.зн(ім); тексти[ф] = (await S.текст()).slice(0, 3500); return ф; };
(async () => {
  await S.старт(); const {стор} = S;
  const повні = []; стор.on('console', м => { if (/situation|межа/.test(м.text())) повні.push(м.type() + ': ' + м.text().slice(0, 1500)); });
  await S.крок('профіль', async () => { await S.профіль({зріст: false}); await S.рядок('Твої кольори'); await пауза(600); await знТ('02_кольори_аркуш'); await стор.click('#аркуш-готово'); await пауза(500); await стор.click('[data-ux=pair-profile-done]'); await пауза(1500); await знТ('03_головний'); });
  await S.крок('чат_нагода', async () => { const р = await S.чат('Іду завтра ввечері на побачення в ресторан, буде дощ', {ім: '10_чат_нагода'}); тексти['10_чат_нагода'] = р.текстПісля; return {секунд: р.секунд}; });
  await S.крок('чат_образи', async () => { await стор.fill('#чат-поле', 'Тепло, градусів п’ятнадцять. Зібери мені образи'); await пауза(300); await стор.click('#чат-слати');
    const т0 = Date.now(); let ост = '', н = 0;
    for (let i = 0; i < 300; i++){ await пауза(4000); const т = await S.робота(); const ключ = (т.match(/готово \d з 4/) || [''])[0];
      if (н === 0 || ключ !== ост){ ост = ключ; await знТ('11_збираю_' + String(н++).padStart(2, '0')); }
      if (/\d\s*\/\s*4\s*оцінено/.test(т) || /Примірка/.test(т) && /Образ\b/.test(т)) break; if (Date.now() - т0 > 1080000) throw new Error('образи не готові за 18 хв'); }
    await пауза(5000); await знТ('12_образи_готові'); return {секунд: Math.round((Date.now() - т0) / 1000)}; });
  await S.крок('приміряти_без_зросту', async () => { await пауза(4000); await знТ('20_картка_без_зросту');
    await стор.locator('button:visible', {hasText: /Приміряти образ|Повторити примірку/}).first().click(); await пауза(5000); await знТ('21_після_приміряти');
    return {текст: (await S.робота()).slice(0, 700)}; });
  fs.writeFileSync(path.join(__dirname, 'записи', (process.env.SCENE || 'и') + '_тексти_екранів.json'), JSON.stringify(тексти, null, 1));
  рез.консоль_повна = повні;
  await S.закрити();
})().catch(е => { console.error(е); process.exit(1); });