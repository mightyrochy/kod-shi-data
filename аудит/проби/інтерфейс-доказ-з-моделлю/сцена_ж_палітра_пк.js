/* Сцена Ж «Інтерфейс-доказ-з-моделлю»: ПК 1280×800, модель — стенд ZHYVA=sonnet: рядок 36 — палітра «Твої барви» після кольорів з портрета.
   Запуск: NODE_PATH=/opt/node-tools/node_modules SCENE=zh ZHYVA=sonnet node сцена_ж_палітра_пк.js */
const fs = require('fs'), path = require('path');
const {сцена, пауза} = require('./спільне_сцени.js');
const рез = {}, тексти = {};
const S = сцена('к1280', '1280', рез);
const знТ = async ім => { const ф = await S.зн(ім); тексти[ф] = (await S.текст()).slice(0, 3500); return ф; };
(async () => {
  await S.старт(); const {стор} = S;
  await S.крок('профіль', async () => { await S.профіль(); await стор.click('[data-ux=pair-profile-done]'); await пауза(1500); });
  await S.крок('36_палітра', async () => { await стор.locator('[data-ux=features]:visible').first().click(); await пауза(600); await стор.locator('#mirror-work [data-ux="pair-palette"]:visible').first().click(); await пауза(2500); for (let i = 0; i < 20 && /Готуємо палітру/.test(await S.текст()); i++) await пауза(3000); await пауза(1000);
    for (let i = 0; i < 4; i++){ await знТ('60_палітра_' + i); await стор.mouse.move(800, 500); await стор.mouse.wheel(0, 500); await пауза(500); } });
  fs.writeFileSync(path.join(__dirname, 'записи', 'zh_тексти_екранів.json'), JSON.stringify(тексти, null, 1));
  await S.закрити();
})().catch(е => { console.error(е); process.exit(1); });
