/* Сцена Д «Інтерфейс-доказ-з-моделлю»: ТЕЛЕФОН 390×844, модель — стенд ZHYVA=sonnet. Рядок 58: колір дописаної речі ДОТИКОМ по фото
   (а не кружечком): прибрати взуття ✕, дописати «Взуття» і торкнутись його на фото.
   Запуск (ПК — SIZE=к1280): NODE_PATH=/opt/node-tools/node_modules SCENE=d ZHYVA=sonnet node сцена_д_дотик_тел.js */
const fs = require('fs'), path = require('path');
const {сцена, пауза, кадр, КАДРИ} = require('./спільне_сцени.js');
const рез = {}, тексти = {};
const ПК = process.env.SIZE === 'к1280';
const S = сцена(ПК ? 'к1280' : 'телефон', ПК ? '1280' : 'тел', рез);
const знТ = async ім => { const ф = await S.зн(ім); тексти[ф] = (await S.текст()).slice(0, 3500); return ф; };
(async () => {
  await S.старт(); const {стор} = S;
  await S.крок('профіль', async () => { await S.профіль(); await стор.click('[data-ux=pair-profile-done]'); await пауза(1500); });
  await S.крок('58_дотик_по_фото', async () => {
    await стор.locator('[data-ux=features]:visible').first().click(); await пауза(500); await стор.locator('#mirror-work [data-ux="assess"]:visible').first().click(); await пауза(1200);
    await стор.setInputFiles('#оц-файл', кадр(КАДРИ.вбрання)); await пауза(2500); await стор.fill('#оц-питання', 'Що скажеш про це вбрання? Піду так на каву з подругою.');
    await стор.click('#оц-оцінити'); await стор.locator('#оц-так').waitFor({timeout: 120000}).catch(async е => { await знТ('49_не_дійшло'); throw е; }); await пауза(2500); await знТ('50_перелік');
    await стор.locator('#mirror-work button', {hasText: '✕'}).nth(2).click(); await пауза(2000); await знТ('51_взуття_прибрано');
    await стор.locator('#оц-плюс-річ').click(); await пауза(600); await стор.locator('#mirror-work span.чип', {hasText: /^Взуття$/}).first().click(); await пауза(900); await знТ('52_взуття_дописано_чекає_дотику');
    const ф = стор.locator('.оц-ред .оц-дотик img:visible').first(); await ф.scrollIntoViewIfNeeded(); const б = await ф.boundingBox();
    await стор.mouse.click(б.x + б.width * 0.5, б.y + б.height * 0.93); await пауза(1500); await знТ('53_після_дотику_по_взуттю'); await стор.locator('.оц-ред .оц-дотик img:visible').first().scrollIntoViewIfNeeded().catch(() => {}); await пауза(500); await знТ('54_взуття_після_дотику_кадр_редактора');
    return {тексти: (await S.робота()).slice(0, 700)}; });
  fs.writeFileSync(path.join(__dirname, 'записи', 'd_тексти_екранів_' + (ПК ? '1280' : 'тел') + '.json'), JSON.stringify(тексти, null, 1));
  await S.закрити();
})().catch(е => { console.error(е); process.exit(1); });
