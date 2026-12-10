// Знімок 390×844 поради «З прикрас…» картки руки 2 ж2_похорон_срібло прогону пачки 07.12-3 (дошка 17733): картка ядра —
// з `картка_ж2_рука2.py`, показ — зібраний `index.html` з `main` (показу правка не міняє). Знімок — екран, де порада.
// Мережу закрито: фото крамниць не вантажаться, на їхньому місці силует.
// Запуск: node знімок_ж2.js <index.html> <картка.json> <png>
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
    const к = карткаЯдраНаЕкранП(кя, 2);
    if (!П) П = {картки: [], ід: 'знімок'};
    П.картки[0] = к;
    const ел = рендерКартку(0);
    document.body.innerHTML = '';
    const обгортка = document.createElement('div');
    обгортка.style.padding = '12px';
    обгортка.appendChild(ел);
    document.body.appendChild(обгортка);
    const всі = [...ел.querySelectorAll('*')].filter(е => е.children.length === 0 && /З прикрас/.test(е.textContent));
    if (!всі.length) return '(поради «З прикрас» на екрані нема)';
    всі[0].scrollIntoView({block: 'center'});
    return всі[0].textContent.trim();
  }, кя);
  console.log('порада: ' + рядок);
  await p.waitForTimeout(2000);
  await p.screenshot({path: png});
  await b.close();
})();
