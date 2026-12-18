const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок} = require('./спільне.js');
const пауза = мс => new Promise(р => setTimeout(р, мс));
const ТЕКА = process.env.ПЕРЕЛІК || '/tmp/перелік';
const ЯК = process.env.JAK || 'після';
const ДНІ = [
  ['с1_побачення', ['Завтра ввечері йду на побачення в ресторан. Обіцяють дощ і плюс вісім, поїду на таксі. Буду у своїх чорних джинсах, хочу до них гарну блузу, але тільки не червону.'], ['с1_003']],
  ['с1_побачення_дві_репліки', ['Завтра ввечері йду на побачення в ресторан. Обіцяють дощ і плюс вісім, поїду на таксі. Буду у своїх чорних джинсах, хочу до них гарну блузу, але тільки не червону.', 'Ресторан грузинський, у центрі. Я там уперше.'], ['с1_003', 'с1_004']],
  ['с2_офіс', ['Завтра звичайний робочий день в офісі, буде прохолодно.'], ['с2_003']],
  ['с4_весілля', ['У суботу вдень весілля подруги, буде тепло, градусів двадцять три. Довго стоятиму на церемонії'], ['с4_003']],
];
const рядкиДня = f => { const д = JSON.parse(fs.readFileSync(path.join(ТЕКА, 'обміни', f + '.json'), 'utf8')); return д; };
(async () => {
  for (const [ім, текст0, файли] of ДНІ){
    const обмін = файли.map(рядкиДня);
    global.ВІДПОВІДІ = обмін.map(о => о.відповідь);
    const S = await відкрити('телефон', {живий: true});
    const {стор} = S; стор.setDefaultTimeout(60000);
    await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
    await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
    await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
    if (await стор.evaluate(() => document.documentElement.dataset.drawer) !== 'open' && await стор.locator('#pair-handle').isVisible()) { await стор.click('#pair-handle'); await пауза(500); }
    for (const текст of текст0){
      const було = await стор.evaluate(() => ЧАТ_П.length);
      await стор.fill('#чат-поле', текст); await стор.click('#чат-слати');
      await стор.waitForFunction(н => ЧАТ_П.length > н + 1 && !Екран.стан.розмова?.зайнято, було, {timeout: 90000, polling: 500}).catch(е => console.log('⏱', ім));
      await пауза(2500);
    }
    if (await стор.locator('#pair-handle').isVisible()) { await стор.click('#pair-handle').catch(() => {}); await пауза(500); }
    await стор.click('#mirror-home').catch(() => {}); await пауза(600);
    await стор.locator('[data-ux=pair-summary]:visible, [data-ux=pair-occasion]:visible').first().click().catch(е => console.log('нема кнопки', ім)); await пауза(1500);
    await стор.evaluate(() => { const в = document.querySelector('#mirror-work'); if (в) в.style.maxHeight = 'none'; });
    const ел = стор.locator('.pair-understanding').first();
    await ел.screenshot({path: path.join(__dirname, 'знімки', ім + '_' + ЯК + '.png')});
    const рядки = await стор.evaluate(() => [...document.querySelectorAll('#mirror-work .pair-fact')].map(р => р.innerText.replace(/\s+/g, ' ')));
    fs.writeFileSync(path.join(__dirname, 'знімки', ім + '_' + ЯК + '.json'), JSON.stringify({рядки, консоль: S.консоль.slice(0, 10)}, null, 1));
    console.log(ім, рядки.length, 'рядків');
    await S.браузер.close();
  }
})();
