/* Сцена Е «Інтерфейс-доказ-з-моделлю»: ТЕЛЕФОН 390×844, без моделі: рядок 60 — «Мої речі» → «Додати свою річ» → річ у гардеробі.
   Запуск (ПК — SIZE=к1280): NODE_PATH=/opt/node-tools/node_modules SCENE=e node сцена_е_своя_річ_тел.js */
const fs = require('fs'), path = require('path');
const {сцена, пауза, кадр, КАДРИ} = require('./спільне_сцени.js');
const рез = {}, тексти = {};
const ПК = process.env.SIZE === 'к1280';
const S = сцена(ПК ? 'к1280' : 'телефон', ПК ? '1280' : 'тел', рез);
const знТ = async ім => { const ф = await S.зн(ім); тексти[ф] = (await S.текст()).slice(0, 3500); return ф; };
(async () => {
  await S.старт(); const {стор} = S;
  await S.крок('60_додати_свою_річ', async () => {
    await стор.locator('[data-ux=features]:visible').first().click(); await пауза(600); await стор.locator('#mirror-work [data-ux="closet"]:visible').first().click(); await пауза(1200);
    await стор.locator('button:visible', {hasText: /Додати свою річ/}).first().click(); await пауза(1200); await знТ('60_форма_своєї_речі');
    await стор.setInputFiles('dialog[open] input[type=file]', кадр(КАДРИ.вбрання)); await пауза(800);
    await стор.locator('dialog[open] input:not([type=file]):not([type=color])').first().fill('Бежевий топ'); await пауза(500); await знТ('61_форма_заповнена');
    await стор.locator('dialog[open] button', {hasText: /^Додати$/}).first().click(); await пауза(2500); await знТ('62_річ_у_гардеробі');
    return {т: (await S.робота()).slice(0, 500)}; });
  fs.writeFileSync(path.join(__dirname, 'записи', 'e_тексти_екранів_' + (ПК ? '1280' : 'тел') + '.json'), JSON.stringify(тексти, null, 1));
  await S.закрити();
})().catch(е => { console.error(е); process.exit(1); });
