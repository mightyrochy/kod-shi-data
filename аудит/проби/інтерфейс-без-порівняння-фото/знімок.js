/* Знімки 390×844 вікна «Купити чи ні?» і переліку «У планах» без моделі.
   Запуск: NODE_PATH=<тека з playwright> KORIN=<тека зі зібраним index.html> SHOTS=<тека знімків> SUF=<до|після> node знімок.js */
const {відкрити, адреса, знімок} = require('../інтерфейс-один-шар/спільне.js');
const пауза = мс => new Promise(р => setTimeout(р, мс));
const суф = process.env.SUF || 'після';
(async () => {
  const S = await відкрити('телефон'); const {стор} = S;
  стор.setDefaultTimeout(20000);
  await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await пауза(1500); await стор.click('#mirror-intro button').catch(() => {}); await пауза(600);
  for (const [ключ, ім] of [['buy', 'купити'], ['features', 'у_планах']]){
    await стор.evaluate(() => MirrorRoom.go({mode: 'старт'})); await пауза(500);
    await стор.locator('[data-ux=features]:visible').first().click(); await пауза(500);
    if (ключ === 'buy') await стор.locator('[data-ux="buy"]:visible').first().click();  /* «У планах» — у тому самому меню «Можливості» */
    await пауза(1200);
    const текст = await стор.evaluate(() => document.body.innerText);
    console.log(ім, суф, 'Порівняння двох фото:', /Порівняння двох фото/.test(текст));
    await знімок(стор, ім + '_' + суф, {fullPage: true});
  }
  await S.браузер.close();
})();
