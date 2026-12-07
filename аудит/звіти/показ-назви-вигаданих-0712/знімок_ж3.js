// Знімки 390×844 картки руки 4 ж3 до й після заміни взуття: картки ядра — з `картки_ж3.py`, показ — зібраний
// `index.html` тієї самої версії. Запуск: node знімок_ж3.js <index.html> <картки.json> <тека виходу>
const { chromium } = require('playwright');
const fs = require('fs');
const [,, html, картки_json, тека] = process.argv;
const картки = JSON.parse(fs.readFileSync(картки_json, 'utf8'));
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2});
  await p.goto('file://' + html, {waitUntil: 'load', timeout: 600000});
  await p.waitForTimeout(3000);
  for (const [і, імʼя] of [[0, 'рука4-збір.png'], [1, 'рука4-після-заміни-взуття.png']]){
    const назви = await p.evaluate(кя => {
      const к = карткаЯдраНаЕкранП(кя, 3);
      if (!П) П = {картки: [], ід: 'знімок'};
      П.картки[0] = к;
      const ел = рендерКартку(0);
      document.body.innerHTML = '';
      const обгортка = document.createElement('div');
      обгортка.style.padding = '12px';
      обгортка.appendChild(ел);
      document.body.appendChild(обгортка);
      window.scrollTo(0, 0);
      return к.речі.map(р => р.назва);
    }, картки[і]);
    console.log(імʼя, JSON.stringify(назви));
    await p.screenshot({path: тека + '/' + імʼя});
  }
  await b.close();
})();
