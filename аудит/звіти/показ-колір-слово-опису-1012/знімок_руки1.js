// Знімок 390×844 картки руки 1 ж2 прогону пачки 10.12 (дошка 17721): картка ядра — з `картка_руки1.py`, показ —
// зібраний `index.html`; вид прокручено до цільового речення про річ. Мережу закрито: фото крамниць не вантажаться, на
// їхньому місці силует. Той самий скрипт, що `показ-колір-бежевий-0712/знімок_ж8.js` (#5645), зі словом речі й
// початком цільового речення в аргументах.
// Запуск: node знімок_руки1.js <index.html> <картка.json> <png> сукн Надінь
const { chromium } = require('playwright');
const fs = require('fs');
const [,, html, картка_json, png, слово, початок] = process.argv;
const кя = JSON.parse(fs.readFileSync(картка_json, 'utf8'));
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2});
  await p.route(/^https?:/, r => r.abort());
  await p.goto('file://' + html, {waitUntil: 'load', timeout: 600000});
  await p.waitForTimeout(3000);
  const рядки = await p.evaluate(([кя, слово, початок]) => {
    const к = карткаЯдраНаЕкранП(кя, 1);
    if (!П) П = {картки: [], ід: 'знімок'};
    П.картки[0] = к;
    const ел = рендерКартку(0);
    document.body.innerHTML = '';
    const обгортка = document.createElement('div');
    обгортка.style.padding = '12px';
    обгортка.appendChild(ел);
    document.body.appendChild(обгортка);
    const листки = [...ел.querySelectorAll('*')].filter(е => !е.children.length && new RegExp(слово).test(е.textContent));
    const ціль = листки.find(е => е.textContent.startsWith(початок)) || листки[0];
    window.scrollTo(0, (ціль.getBoundingClientRect().top + window.scrollY) - 380);
    return листки.map(е => е.textContent);
  }, [кя, слово, початок]);
  console.log(рядки.join('\n'));
  await p.waitForTimeout(3000);  // поява тексту картки — анімацією
  await p.screenshot({path: png});
  await b.close();
})();
