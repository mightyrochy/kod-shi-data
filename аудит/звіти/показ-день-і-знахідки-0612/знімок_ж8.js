// Знімок 390×844 картки руки 1 ж8_зима: речення ядра — з виходу читача (`ж8_текст.py`), речі — з картки прогону.
const { chromium } = require('playwright');
const fs = require('fs');
const [,, html, речення_json, вихід] = process.argv;
const р = JSON.parse(fs.readFileSync(речення_json, 'utf8'));
const назви = ['Пальто класика чорне', 'Черевики замшеві шоколадні XENA на хутрі', 'Пляжна спідниця жіноча',
  'Чорний костюм у паєтки з биркою', 'В’язана троянда-брошка темно-синя'];
const дані = {рука: 1, версія_ситуації: 1, невідоме: [],
  речі: назви.map((назва, і) => ({ід: 'ж8-' + і, слот: ['верхній_шар', 'взуття', 'низ', 'комплект', 'прикраса'][і], назва})),
  речення: {text: р.text, advice: р.advice, fallback: р.fallback}};
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2});
  await p.goto('file://' + html, {waitUntil: 'load', timeout: 600000});
  await p.waitForTimeout(3000);
  await p.evaluate(д => {
    const к = карткаЯдраНаЕкранП(д, 1);
    if (!П) П = {картки: [], ід: 'знімок'};
    П.картки[0] = к;
    const ел = рендерКартку(0);
    document.body.innerHTML = '';
    const обгортка = document.createElement('div');
    обгортка.style.padding = '12px';
    обгортка.appendChild(ел);
    document.body.appendChild(обгортка);
    (ел.querySelector('.текст-образу') || ел).scrollIntoView({block: 'start'});
  }, дані);
  await p.screenshot({path: вихід});
  await b.close();
})();
