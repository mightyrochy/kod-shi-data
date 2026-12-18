/* Сцена Г «Інтерфейс-доказ-з-моделлю»: ТЕЛЕФОН 390×844, без моделі: макіяж — рівні й колір губ (рядок 34).
   Запуск: NODE_PATH=/opt/node-tools/node_modules SCENE=g node сцена_г_макіяж_тел.js */
const fs = require('fs'), path = require('path');
const {сцена, пауза} = require('./спільне_сцени.js');
const рез = {}, тексти = {};
const S = сцена('телефон', 'тел', рез);
const знТ = async ім => { const ф = await S.зн(ім); тексти[ф] = (await S.текст()).slice(0, 3500); return ф; };
(async () => {
  await S.старт(); const {стор} = S;
  await S.крок('34_макіяж', async () => {
    await стор.locator('[data-ux=features]:visible').first().click(); await пауза(600); await стор.locator('#mirror-work [data-ux="pair-occasion"]:visible').first().click(); await пауза(1500);
    await стор.locator('#mirror-work button, #mirror-work [role=button]', {hasText: /^побачення$/}).first().click(); await пауза(1500); await стор.locator('#mirror-work button', {hasText: 'До умов нагоди'}).first().click(); await пауза(1500); await знТ('13_умови_нагоди');
    await стор.getByText('Уточнити умови').first().click(); await пауза(1000); await знТ('14_умови_розгорнуто');
    await стор.locator('[data-ux=pair-edit][data-value=макіяж]:visible').first().click(); await пауза(1500); await знТ('15_макіяж_рівні');
    await стор.locator('#аркуш button, #аркуш [role=button]', {hasText: /^Яскравий/}).first().click(); for (let i = 0; i < 30; i++){ await пауза(3000); if (!/рахуються/.test(await стор.evaluate(() => document.querySelector('#аркуш').innerText))) break; } await знТ('16_макіяж_відтінки');
    const т = await стор.evaluate(() => document.querySelector('#аркуш').innerText.replace(/\s+/g, ' ')); return {т: т.slice(0, 700), відтінків_i: await стор.evaluate(() => document.querySelectorAll('#аркуш i').length)}; });
  fs.writeFileSync(path.join(__dirname, 'записи', 'g_тексти_екранів_тел.json'), JSON.stringify(тексти, null, 1));
  await S.закрити();
})().catch(е => { console.error(е); process.exit(1); });
