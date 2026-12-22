/* Стенд знімає вікно, а не елемент і не сторінку (6861): макет показу з власною областю гортання й панеллю внизу. */
const assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path');
const {chromium} = require('playwright');
const {знятиВікнами} = require('./знімок_вікнами.js');

(async () => {
  const браузер = await chromium.launch(process.env.CHROMIUM ? {executablePath: process.env.CHROMIUM} : {});
  const тека = fs.mkdtempSync(path.join(os.tmpdir(), 'вікна-'));
  try {
    const стор = await браузер.newPage({viewport: {width: 390, height: 844}});
    await стор.setContent('<style>body{margin:0}.оболонка{height:100vh;overflow:hidden}header{height:80px}' +
      'main{height:764px;overflow-y:auto}.панель{position:fixed;bottom:0;height:120px;width:100%;background:#000}' +
      '.мітка{height:100px}main>div:last-child{padding-bottom:120px}</style><div class="оболонка"><header>шапка</header>' +
      '<main><div id="картка">' + Array.from({length: 30}, (_, і) => '<div class="мітка" id="м' + і + '">' + і + '</div>').join('') +
      '</div></main></div><div class="панель"></div>');
    /* на кожному кадрі — які мітки видно цілком, і чи стоїть на місці оболонка */
    const видно = [];
    const кому = {evaluate: (...а) => стор.evaluate(...а), screenshot: async () => {
      видно.push(...await стор.evaluate(() => [...document.querySelectorAll('.мітка')].filter(м => {
        const р = м.getBoundingClientRect(); return р.top >= 79 && р.bottom <= 725; }).map(м => м.id)));
      assert.strictEqual(await стор.evaluate(() => document.querySelector('.оболонка').scrollTop), 0);
      return стор.screenshot();
    }};
    await стор.evaluate(() => { document.querySelector('main').scrollTop = 333; });
    const кадри = await знятиВікнами(кому, path.join(тека, 'картка'), {сел: '#картка'});
    assert.strictEqual(new Set(видно).size, 30, 'кожну мітку видно цілком хоч на одному кадрі');
    assert.deepStrictEqual(кадри.map(ш => path.basename(ш)), кадри.map((_, і) => 'картка_' + (і + 1) + '.png'));
    assert.ok(кадри.length > 4 && кадри.length < 9, 'кадрів рівно до кінця: ' + кадри.length);
    for (const ш of кадри) {
      const б = fs.readFileSync(ш);
      assert.deepStrictEqual([б.readUInt32BE(16), б.readUInt32BE(20)], [390, 844], 'кадр — саме вікно');
    }
    assert.strictEqual(await стор.evaluate(() => document.querySelector('main').scrollTop), 333, 'гортання вернулось');
    assert.strictEqual((await знятиВікнами(стор, path.join(тека, 'картка'), {тут: true})).length, 1);
    assert.deepStrictEqual(fs.readdirSync(тека), ['картка_1.png'], 'старі кадри прибрано');
    console.log('✔ знімок вікнами: ' + кадри.length + ' кадрів');
  } finally { await браузер.close(); fs.rmSync(тека, {recursive: true, force: true}); }
})().catch(e => { console.error(e); process.exitCode = 1; });
