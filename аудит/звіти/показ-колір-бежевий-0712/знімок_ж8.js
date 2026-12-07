// Знімок 390×844 картки руки 1 ж8 прогону пачки 07.12-2 (дошка 17721): картка ядра — з `картка_ж8_0712_2.py`,
// показ — зібраний `index.html`; вид прокручено до речення про шарф у «Як це носити». Мережу закрито: фото крамниць
// не вантажаться, на їхньому місці силует.
// Запуск: node знімок_ж8.js <index.html> <картка.json> <png>
const { chromium } = require('playwright');
const fs = require('fs');
const [,, html, картка_json, png] = process.argv;
const кя = JSON.parse(fs.readFileSync(картка_json, 'utf8'));
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2});
  await p.route(/^https?:/, r => r.abort());
  await p.goto('file://' + html, {waitUntil: 'load', timeout: 600000});
  await p.waitForTimeout(3000);
  const рядки = await p.evaluate(кя => {
    const к = карткаЯдраНаЕкранП(кя, 1);
    if (!П) П = {картки: [], ід: 'знімок'};
    П.картки[0] = к;
    const ел = рендерКартку(0);
    document.body.innerHTML = '';
    const обгортка = document.createElement('div');
    обгортка.style.padding = '12px';
    обгортка.appendChild(ел);
    document.body.appendChild(обгортка);
    const листки = [...ел.querySelectorAll('*')].filter(е => !е.children.length && /шарф/.test(е.textContent));
    const ціль = листки.find(е => /Обмотай/.test(е.textContent)) || листки[0];
    window.scrollTo(0, (ціль.getBoundingClientRect().top + window.scrollY) - 380);
    return листки.map(е => е.textContent);
  }, кя);
  console.log(рядки.join('\n'));
  await p.waitForTimeout(3000);  // поява тексту картки — анімацією
  await p.screenshot({path: png});
  await b.close();
})();
