/* Аркуш «Фото» (рядок 4) і головний з неповним профілем (рядок 26) на трьох розмірах, без моделі.
   Запуск: KORIN=<тека збірки> SHOTS=<тека знімків> NODE_PATH=<playwright> node аркуш_фото.js <телефон|к1280|к1440>
   Пише `ж_аркуш_фото_*_<розмір>.png`, `ж_26_головний_неповний_<розмір>.png`, `результати_аркуш_фото_<розмір>.json`. */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок} = require('./спільне.js');
const розмір = process.argv[2] || 'телефон', суф = {телефон: 'тел', к1280: '1280', к1440: '1440'}[розмір];
const пауза = мс => new Promise(р => setTimeout(р, мс));
const рамки = () => document.querySelector('#ф-блок') && ['ф-портрет', 'ф-зріст'].map(id => { const е = document.getElementById(id), б = е.getBoundingClientRect(); return {id, x: Math.round(б.x), y: Math.round(б.y), w: Math.round(б.width), h: Math.round(б.height)}; });
const накладаються = р => { const [a, b] = р; return !(a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y); };
(async () => {
  const S = await відкрити(розмір); const {стор} = S, о = {розмір};
  await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await пауза(2000); await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
  /* 26: головний (знак «Люстерко»), профіль порожній */
  await стор.click('#mirror-home'); await пауза(1200);
  await стор.evaluate(() => { const е = document.getElementById('сц-увага'); if (е) е.scrollIntoView({block: 'center'}); }); await пауза(500);
  о.головний = await стор.evaluate(() => { const е = document.getElementById('сц-увага'); const б = е && e_(е); function e_(х){ return {видно: !!х.offsetParent, текст: х.innerText.replace(/\s+/g, ' ')}; } return б || 'вузла нема'; });
  await знімок(стор, 'ж_26_головний_неповний_' + суф);
  /* 4: аркуш «Фото», порожній */
  await стор.evaluate(() => scrollTo(0, 0)); await стор.click('#mirror-person'); await пауза(1000); await стор.click('[data-ux=pair-photos]'); await пауза(1200);
  о.аркуш = await стор.evaluate(() => !!Екран.стан.аркуш || !!document.querySelector('#аркуш[open], #аркуш.відкрито, #аркуш:not([hidden])'));
  о.порожній = await стор.evaluate(рамки); о.порожній_накладаються = о.порожній ? накладаються(о.порожній) : null;
  await знімок(стор, 'ж_аркуш_фото_порожній_' + суф);
  /* обидва фото */
  /* фото кладемо викликом логіки (вибір файла в прихованому полі автоматика не доносить до дії): та сама `зберегтиФотоП`, що й під полем */
  await стор.evaluate(async () => { for (const [в, ф] of [['портрет', 'образ-1.png'], ['зріст', 'образ-2.png']]) { const б = await (await fetch('/фікстура/' + ф)).blob(); await зберегтиФотоП(в, new File([б], ф, {type: 'image/png'})); } });
  await пауза(1500);
  о.обидва = await стор.evaluate(рамки); о.обидва_накладаються = о.обидва ? накладаються(о.обидва) : null;
  о.зображень = await стор.evaluate(() => document.querySelectorAll('#ф-блок img').length);
  await знімок(стор, 'ж_аркуш_фото_обидва_' + суф);
  fs.writeFileSync(path.join(process.env.SHOTS, 'результати_аркуш_фото_' + суф + '.json'), JSON.stringify(о, null, 1));
  console.log(суф, JSON.stringify(о)); await S.браузер.close();
})();
