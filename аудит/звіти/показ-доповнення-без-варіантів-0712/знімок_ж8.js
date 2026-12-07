// Знімок 390×844 картки руки 1 ж8 з доповненням без варіантів каталогу (дошка 17717): картка ядра — з `картка_ж8.py`,
// показ — зібраний `index.html`. Мережу закрито: фото крамниць не вантажаться, на їхньому місці силует.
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
  const рядок = await p.evaluate(кя => {
    const к = карткаЯдраНаЕкранП(кя, 3);
    if (!П) П = {картки: [], ід: 'знімок'};
    П.картки[0] = к;
    const ел = рендерКартку(0);
    document.body.innerHTML = '';
    const обгортка = document.createElement('div');
    обгортка.style.padding = '12px';
    обгортка.appendChild(ел);
    document.body.appendChild(обгортка);
    const р = [...ел.querySelectorAll('.список .річ')].find(е => е.textContent.includes('колготи'));
    window.scrollTo(0, (р.getBoundingClientRect().top + window.scrollY) - 420);
    return р.textContent + ' | разом: ' + (ел.querySelector('.разом')?.textContent || '—');
  }, кя);
  console.log(рядок);
  await p.screenshot({path: png});
  await b.close();
})();
