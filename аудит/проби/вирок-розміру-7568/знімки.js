/* #7568: що картка каже про розмір — до й після, 390×844. Людина — зріст 193, груди 92, талія 78, стегна 96; речі —
   чоловічий каталог, рядки пораховані кодом: «до» — гілка archive/вирок-розміру-2812, «після» — ця гілка. Набір складено
   для знімка, щоб показати обидва рядки: добір розпроданої сорочки не дасть, поки на її місце є придатна наявна.
   Фото речей — фікстура стенда. Запуск: node знімки.js <index.html main> <index.html гілки> <тека для знімків> */
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const фото = н => 'data:image/png;base64,' + fs.readFileSync(path.join(__dirname, `../інтерфейс-один-шар/фікстура/річ-${н}.png`)).toString('base64');
const РЕЧІ = [['верх', 'Сорочка чоловіча сіра однотонна', 'legendaclass', 1200], ['низ', 'Штани вільного крою із защипами сірі', 'begentle', 4290],
  ['верхній_шар', 'Пальто Slavni Regent Сірий', 'pobedov', 2950]];
const РЯДКИ = {
  до: {файл: process.argv[2], нема: null, звір: null},
  після: {файл: process.argv[3], нема: 'S', звір: 'Звір розмір перед купівлею: штани — твоя талія 78; пальто — твій зріст 193.'}};
const ядро = ({нема, звір}) => ({рука: 1, версія_ситуації: 1, невідоме: [], звір_розмір: звір,
  речі: РЕЧІ.map(([слот, назва, крамниця, ціна], і) => ({ід: `р-${і}@example.com`, слот, назва, крамниця, ціна,
    ...(і === 0 && нема ? {примірка: `Твого ${нема} зараз нема.`, розмір_нема: нема} : {}), фото: [фото(і + 1)]})),
  речення: {text: [{says: 'Сіре пальто, сірі штани й сорочка в тон — спокійний образ на роботу в холодний день.'}], advice: []}});
(async () => {
  const б = await chromium.launch();
  await Promise.all(Object.entries(РЯДКИ).map(async ([коли, рядки]) => {
    const с = await б.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2});
    await с.route(/^https?:/, р => р.abort());
    await с.goto('file://' + path.resolve(рядки.файл));
    await с.waitForFunction(() => typeof карткаЯдраНаЕкранП === 'function' && typeof рендер === 'function' && typeof MirrorRoom === 'object');
    await с.getByRole('button', {name: 'Пропустити'}).click();
    await с.waitForTimeout(1500);
    await с.evaluate(я => {
      П = {в: 'ПОКАЗ-V1', прогін: 'знімок-7568', картки: [карткаЯдраНаЕкранП(я, 1)]};
      рендер(); Екран.змінити({образ: {поз: 0}}); MirrorRoom.route('образи');
    }, ядро(рядки));
    await с.waitForTimeout(600);
    console.log(коли, JSON.stringify(await с.evaluate(() => [...document.querySelectorAll('[data-ux=pair-piece]')].map(п => п.innerText))));
    await с.screenshot({path: path.join(process.argv[4], `${коли}_390x844.png`)});
    await с.close();
  }));
  await б.close();
})();
