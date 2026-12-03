'use strict';

const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const {міткиВБраузері} = require('./мітки_карток.js');

async function перевірити() {
  const браузер = await chromium.launch({executablePath: process.env.CHROMIUM || undefined});
  try {
    const стор = await браузер.newPage();
    const мітки = [];
    const помилки = [];
    стор.on('pageerror', помилка => помилки.push(помилка.message));
    await стор.exposeFunction('міткаКартки17600', мітка => { if (мітка) мітки.push(мітка); });
    const фікстура = async () => {
      мітки.length = 0;
      await стор.goto('about:blank');
      await стор.setContent(`<div id="mirror-work"><button data-ux="pair-build">Зібрати</button></div>
        <button id="зб-зібрати" hidden>Зібрати</button>
        <div id="mirror-look-sides"><button data-ux="pair-piece">Річ</button></div>
        <div id="картки"><article id="к-0" class="картка"><div class="список"><p class="річ">Річ</p></div></article></div>
        <script>
          let П = {прогін: 'старий', картки: [{рука: '4', речі: [{}]}]};
          let ЗБ = {почато: Date.now(), картки: П.картки, готово: true};
          const панель = document.getElementById('mirror-look-sides');
          панель._card = П.картки[0];
          function зрізЗбиранняП() { return {статус: {код: ''}}; }
          document.querySelector('[data-ux="pair-build"]').onclick = () => document.getElementById('зб-зібрати').click();
          document.getElementById('зб-зібрати').onclick = () => {
            ЗБ = {почато: Date.now(), картки: [null, null, null, null], готово: false};
          };
        </script>`);
      await стор.evaluate(міткиВБраузері);
    };
    const дочекатисяКадру = () => стор.evaluate(async () => {
      await new Promise(так => requestAnimationFrame(() => requestAnimationFrame(так)));
      await window.міткаКартки17600(null);
    });
    const дотик = () => стор.locator('[data-ux="pair-build"]').click();

    await фікстура();
    await дотик();
    await стор.evaluate(() => {
      ЗБ.картки[0] = {рука: '1', збій: {вид: 'схема', частина: 'розбір'}, речі: []};
      ЗБ.картки[1] = {рука: '2', речі: []};
      ЗБ.картки[2] = {рука: '3', речі: [{}]};
      П = {прогін: 'новий', картки: [ЗБ.картки[2]]};
      document.getElementById('картки').hidden = true;
      панель._card = ЗБ.картки[2];
      панель.style.visibility = 'hidden';
    });
    await дочекатисяКадру();
    assert.equal(мітки.filter(м => м.подія === 'перша_видима_картка').length, 0);
    await стор.evaluate(() => { панель.style.visibility = 'visible'; });
    await дочекатисяКадру();
    assert.equal(мітки.find(м => м.подія === 'перша_видима_картка')?.рука, '3');
    await стор.evaluate(() => {
      ЗБ.картки[3] = {рука: '4', речі: [{}, {}]};
      ЗБ.успіх = true;
      ЗБ.готово = true;
    });
    await дочекатисяКадру();
    assert.deepEqual(мітки.filter(м => м.подія === 'кінцевий_стан_руки').map(м => м.стан), ['відмова', 'без_речей', 'готова', 'готова']);
    assert.equal(мітки.filter(м => м.подія === 'дотик').length, 1);
    assert.equal(мітки.at(-1).наявних_рук, 4);
    assert.equal(мітки.at(-1).рук_з_речами, 2);
    assert.ok(мітки.at(-1).мс_від_дотику > мітки.find(м => м.подія === 'перша_видима_картка').мс_від_дотику);
    assert.ok(мітки.every((м, і) => м.мс_від_дотику >= (мітки[і - 1]?.мс_від_дотику ?? 0)));

    await фікстура();
    await дотик();
    await стор.evaluate(() => { ЗБ.готово = true; });
    await дочекатисяКадру();
    assert.deepEqual(мітки.map(м => м.подія), ['дотик', 'початок_збирання', 'збирання_завершено']);
    assert.equal(мітки.at(-1).наявних_рук, 0);

    await фікстура();
    await дотик();
    await стор.evaluate(() => {
      ЗБ.картки[3] = {рука: '4', речі: [{}]};
      П = {прогін: 'звичайний', картки: [ЗБ.картки[3]]};
    });
    await дочекатисяКадру();
    assert.equal(мітки.find(м => м.подія === 'перша_видима_картка')?.рука, '4');
    assert.deepEqual(помилки, []);
    console.log('Мітки карток: 3 траси Chromium пройшли');
  } finally {
    await браузер.close();
  }
}

перевірити().catch(помилка => { console.error(помилка); process.exitCode = 1; });
