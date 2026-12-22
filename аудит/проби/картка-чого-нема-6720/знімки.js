/* #6720: рядок «Чого тут нема й чому» на картці — до (main) і після, згорнуто й розгорнуто, 390×844 і 1280×800.
   Картка — рука 1 запису `Прогін-пачки-1219-хмара/ж7_мороз_без_відкритого__ПІСЛЯ`; `left_out` складання — звідти ж,
   а українські речення про нього написано для знімка: живої моделі тут нема. Фото речей — фікстура стенда.
   Запуск: node знімки.js <index.html main> <index.html гілки> */
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const фото = н => 'data:image/png;base64,' + fs.readFileSync(path.join(__dirname, `../інтерфейс-один-шар/фікстура/річ-${н}.png`)).toString('base64');
const РЕЧІ = [['верх', 'сірий пуловер'], ['низ', 'чорні штани'], ['верхній_шар', 'чорне пальто'], ['взуття', 'чорні чоботи'], ['сумка', 'чорна сумка']];
const ЯДРО = {рука: 1, версія_ситуації: 1, невідоме: [],
  речі: РЕЧІ.map(([слот, назва], і) => ({ід: `р-${і}@example.com`, слот, назва, крамниця: 'theoriginals', ціна: 1000, фото: [фото(і + 1)]})),
  речення: {
    text: [{says: 'Ти йдеш пішки в офіс на роботу, надворі мінус п’ятнадцять і сніг, тож я зібрала образ саме під цей день.'},
           {says: 'Я обрала нейтральну палітру з одним акцентом, бо вона пасує до погоди і до рівня офісу.'}],
    advice: [{says: 'Застебни пальто перед виходом.'}],
    left_out: [{says: 'Шарфа не додала: комір пальта вже закриває шию.'}, {says: 'Прикрас не додала: під шарами їх не видно.'}]}};
(async () => {
  const б = await chromium.launch();
  for (const [коли, файл] of [['до', process.argv[2]], ['після', process.argv[3]]])
    for (const [розмір, viewport] of [['390x844', {width: 390, height: 844}], ['1280x800', {width: 1280, height: 800}]]) {
      const с = await б.newPage({viewport, deviceScaleFactor: 2});
      await с.route(/^https?:/, р => р.abort());
      await с.goto('file://' + path.resolve(файл));
      await с.waitForFunction(() => typeof карткаЯдраНаЕкранП === 'function' && typeof рендер === 'function' && typeof MirrorRoom === 'object');
      await с.getByRole('button', {name: 'Пропустити'}).click();
      await с.waitForTimeout(1500);
      await с.evaluate(ядро => {
        П = {в: 'ПОКАЗ-V1', прогін: 'знімок-6720', картки: [карткаЯдраНаЕкранП(ядро, 1)]};
        рендер(); Екран.змінити({образ: {поз: 0}}); MirrorRoom.route('образи');
      }, ЯДРО);
      const показати = async ім => {
        await с.evaluate(() => {
          const h = [...document.querySelectorAll('#к-0 h3')].find(е => е.textContent === 'Чому цей образ');
          let е = h.parentElement;
          while (е && !(е.scrollHeight > е.clientHeight + 40 && /auto|scroll/.test(getComputedStyle(е).overflowY))) е = е.parentElement;
          е = е || document.scrollingElement;
          е.scrollTop += h.getBoundingClientRect().top - 200;
        });
        await с.waitForTimeout(400);
        await с.screenshot({path: path.join(__dirname, `${ім}_${розмір}.png`)});
      };
      const рядок = с.locator('#к-0 details.розкривач > summary', {hasText: 'Чого тут нема й чому'});
      console.log(коли, розмір, 'рядків:', await рядок.count());
      await показати(коли + (коли === 'після' ? '_згорнуто' : ''));
      if (await рядок.count()) {
        await рядок.click();
        await показати('після_розгорнуто');
        console.log('  ширше за екран:', await с.evaluate(() => document.documentElement.scrollWidth > innerWidth));
      }
      await с.close();
    }
  await б.close();
})();
