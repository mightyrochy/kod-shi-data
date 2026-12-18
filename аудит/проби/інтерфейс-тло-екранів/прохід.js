/* Проба «Інтерфейс-тло-екранів» БЕЗ моделі: кожен екран жінки на 390, 1280 і 1440 у трьох «руках» оформлення; на кожному екрані міряє
   тло: чи не ділить смуга тло навпіл там, де вміст стоїть в одну колонку.
   Запуск: NODE_PATH=<тека з playwright> SHOTS=<тека знімків> node прохід.js <телефон|к1280|к1440> [KORIN=<тека збірки>]
   Пише знімки в SHOTS і `результати_<розмір>.json`. Коду продукту не міняє. Міст — заглушка з тестів показу; моделі нема. */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок} = require('../інтерфейс-один-шар/спільне.js');
const розмір = process.argv[2] || 'телефон';
const суф = {телефон: 'тел', к1280: '1280', к1440: '1440'}[розмір];
const пауза = мс => new Promise(р => setTimeout(р, мс));
const РУКИ = (process.env.HANDS || 'default,vytynanka,klyny').split(',');
const ЕКРАНИ = [
  ['mirror', {mode: 'старт'}], ['occasion', {mode: 'сценарій', page: 'occasion'}], ['understood', {mode: 'сценарій', page: 'understood'}],
  ['профіль', {mode: 'профіль'}], ['палітра', {mode: 'палітра'}], ['сценарії', {mode: 'сценарії'}], ['бібліотека', {mode: 'бібліотека'}],
  ['оцінка', {mode: 'оцінка'}], ['оцінка_речі', {mode: 'оцінка', речі: true}], ['образи', {mode: 'образи'}],
  /* додаткові екрани — з меню «Можливості»; ті, що без моделі порожні, теж міряються */
  ['каталог', {меню: 'catalog'}], ['купити', {меню: 'buy'}], ['мої_речі', {меню: 'closet'}], ['скласти', {меню: 'compose'}],
];

/* `pair-understanding` не міряється: його колонки — це два боки кожного рядка `.pair-fact`, а не сам вузол.
   вимір у сторінці: усі видимі вузли з розділеним тлом (градієнт у два тони) і скільки колонок їхній вміст має насправді */
const ВИМІР = () => {
  const ф = [];
  for (const е of document.querySelectorAll('body *')){
    if (!е.offsetParent && getComputedStyle(е).position !== 'fixed') continue;
    const с = getComputedStyle(е), г = с.backgroundImage;
    if (!/linear-gradient/.test(г)) continue;
    const б = е.getBoundingClientRect(); if (б.width < 40 || б.height < 10) continue;
    const кол = с.display === 'grid' ? с.gridTemplateColumns.split(' ').filter(Boolean).length : 1;
    const діти = [...е.children].filter(д => д.offsetParent && getComputedStyle(д).position !== 'absolute' && д.getBoundingClientRect().height > 0);
    const серед = б.left + б.width / 2;
    const черезВісь = діти.filter(д => { const к = д.getBoundingClientRect(); return к.left < серед - 12 && к.right > серед + 12; }).length;
    const лівіші = new Set(діти.map(д => Math.round(д.getBoundingClientRect().left / 8)));
    ф.push({вузол: е.tagName.toLowerCase() + (е.id ? '#' + е.id : '') + '.' + [...е.classList].join('.'), w: Math.round(б.width), h: Math.round(б.height),
      колонок: кол, лівихКраїв: лівіші.size, черезВісь, тло: г.slice(0, 120), колір: с.backgroundColor});
  }
  return ф;
};
/* перелік «Що я бачу на фото» без моделі: справжнього ходу оцінки без моста не пройти (вона вимагає профіль і міст), тому стенд кладе
   у `#оц-речі` рядки тієї самої розмітки, що малює `намалюватиРечіОцінки`; міряється лише розкладка й тло, текст неважливий */
const РЕЧІ = () => { const к = document.getElementById('оц-речі'); к.hidden = false;
  к.innerHTML = '<h3>Що я бачу на фото</h3>' + ['хакі жакет', 'вершкові ботильйони'].map(н => '<div class="оц-річ"><span class="оц-слот">річ</span><span class="оц-назва">' + н + '</span></div>').join('')
    + '<button type="button" class="studio-primary оц-так">Так, оцінюй</button>'; };

(async () => {
  const S = await відкрити(розмір); const {стор} = S, рез = {};
  стор.setDefaultTimeout(20000);
  await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await пауза(1500); await стор.click('#mirror-intro button').catch(() => {}); await пауза(600);
  for (const рука of РУКИ){
    await стор.evaluate(р => { if (р === 'default') delete document.documentElement.dataset.hand; else document.documentElement.dataset.hand = р; }, рука);
    for (const [ім, вхід] of ЕКРАНИ){
      const ключ = рука + '/' + ім;
      try {
        await стор.evaluate(() => { if (document.querySelector('#mirror-sheet[open]')) document.querySelector('#mirror-sheet').close();
          const к = document.getElementById('оц-речі'); if (к){ к.hidden = true; к.innerHTML = ''; } });
        if (вхід.речі){
          await стор.evaluate(в => { MirrorRoom.go(в); }, {mode: 'оцінка'}); await пауза(500);
          await стор.evaluate(РЕЧІ); await пауза(300);
        } else if (вхід.меню){
          await стор.evaluate(() => MirrorRoom.go({mode: 'старт'})); await пауза(500);
          await стор.locator('[data-ux=features]:visible').first().click(); await пауза(500);
          await стор.locator('#mirror-work [data-ux="' + вхід.меню + '"]:visible').first().click(); await пауза(1200);
        } else await стор.evaluate(в => { MirrorRoom.go(в); }, вхід);
        await пауза(900);
        const ф = await стор.evaluate(ВИМІР);
        const екран = await стор.evaluate(() => typeof екранЖінки === 'function' ? екранЖінки() : '?');
        рез[ключ] = {екран, смуги: ф, ціла: ф.filter(х => !/select|pair-understanding/.test(х.вузол) && (х.колонок < 2 || х.черезВісь > 0 || х.лівихКраїв < 2))};
        await знімок(стор, ім + '_' + рука + '_' + суф, {fullPage: false});
      } catch (е) { рез[ключ] = {помилка: String(е).slice(0, 300)}; }
    }
  }
  fs.writeFileSync(path.join(process.env.SHOTS || __dirname, 'результати_' + розмір + '.json'), JSON.stringify(рез, null, 1));
  let поділених = 0;
  for (const [к, в] of Object.entries(рез)){
    console.log(к, в.помилка || (в.екран + ' · тло з розділом ' + в.смуги.length + ' · з них у одну колонку ' + в.ціла.length));
    for (const х of (в.ціла || [])){ поділених++; console.log('  ПОДІЛЕНЕ ТЛО У ОДНІЙ КОЛОНЦІ:', х.вузол, х.w + '×' + х.h, 'колонок', х.колонок, '| фон:', х.колір, х.тло.slice(0, 70)); }
  }
  console.log(розмір + ': екранів ' + Object.keys(рез).length + ', помилок ' + Object.values(рез).filter(в => в.помилка).length + ', поділене тло в одній колонці: ' + поділених);
  await S.браузер.close();
  process.exit(поділених || Object.values(рез).some(в => в.помилка) ? 1 : 0);
})();
