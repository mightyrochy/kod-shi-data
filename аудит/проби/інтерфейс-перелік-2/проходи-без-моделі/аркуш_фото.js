/* Аркуш «Фото» з порожнього профілю на трьох розмірах: кнопка «Портрет» у профілі відкриває аркуш зі слотами «Додати портрет»
   і «На повний зріст». Запуск: NODE_PATH=<теку з playwright> node аркуш_фото.js. Пише `знімки/аркуш_фото_<розмір>.png`. */
const {відкрити, адреса, знімок} = require('./спільне.js');
const пауза = мс => new Promise(р => setTimeout(р, мс));
(async () => {
  for (const [розмір, суф] of [['телефон', 'тел'], ['к1280', '1280'], ['к1440', '1440']]) {
    const S = await відкрити(розмір); const {стор} = S;
    await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
    await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
    await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
    await стор.click('[data-ux=pair-photos]'); await пауза(1200);
    const о = await стор.evaluate(() => { const р = [...document.querySelectorAll('#ф-блок *')].filter(е => е.offsetParent && /слот|ф-/.test(е.id + е.className)).map(е => { const б = е.getBoundingClientRect(); return {id: е.id, x: Math.round(б.x), y: Math.round(б.y), w: Math.round(б.width), h: Math.round(б.height)}; }); return {аркуш: !!Екран.стан.аркуш, р: р.slice(0, 8)}; });
    console.log(суф, JSON.stringify(о)); await знімок(стор, 'аркуш_фото_' + суф); await S.браузер.close();
  }
})();
