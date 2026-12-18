/* Рядки 4 і 10 на ПК: висота вікна-аркуша «Фото» й «Розширені виміри» проти висоти вмісту, прокрутка. Без моделі.
   Запуск: NODE_PATH=… KORIN=/tmp/korin node розмір_аркуша.js → друкує JSON для телефона і ПК. */
const {відкрити, адреса, знімок} = require('./спільне.js');
const пауза = мс => new Promise(р => setTimeout(р, мс));
(async () => {
  for (const [розмір, суф] of [['телефон', 'тел'], ['к1280', '1280']]) {
    const S = await відкрити(розмір); const {стор} = S;
    await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
    await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
    await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
    const вим = () => стор.evaluate(() => { const а = document.querySelector('#аркуш'); const r = а.getBoundingClientRect(); const с = getComputedStyle(а);
      return {вікно: [Math.round(r.top), Math.round(r.bottom), Math.round(r.height)], прокрутка: [а.scrollHeight, а.clientHeight], overflowY: с.overflowY, maxHeight: с.maxHeight, height: с.height, видно_готово: (() => { const б = document.querySelector('#аркуш-готово'); if (!б) return null; const q = б.getBoundingClientRect(); return q.bottom <= r.bottom + 1 && q.top >= r.top - 1; })()}; });
    await стор.click('[data-ux=pair-photos]'); await пауза(1200); const ф = await вим();
    await стор.evaluate(() => { закритиАркуш(); }); await пауза(500);
    await стор.locator('#mirror-work button', {hasText: 'Розширені виміри'}).first().click(); await пауза(1200); const р = await вим(); await знімок(стор, 'розмір_аркуша_розширені_' + суф);
    console.log(розмір, JSON.stringify({фото: ф, розширені: р}));
    await S.браузер.close();
  }
})().catch(е => { console.error(е); process.exit(1); });
