// Знімок 390×844 верху картки руки 1 ж1_робота_блуза_фото прогону пачки 07.12-3 (дошка 17731): картка ядра — з
// `картка_ж1_рука1.py`, показ — зібраний `index.html` з `main` (показу правка не міняє). Перший рядок складу — її річ.
// Мережу закрито: фото крамниць не вантажаться, на їхньому місці силует.
// Запуск: node знімок_ж1.js <index.html> <картка.json> <png>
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
    const к = карткаЯдраНаЕкранП(кя, 1);
    if (!П) П = {картки: [], ід: 'знімок'};
    П.картки[0] = к;
    const ел = рендерКартку(0);
    document.body.innerHTML = '';
    const обгортка = document.createElement('div');
    обгортка.style.padding = '12px';
    обгортка.appendChild(ел);
    document.body.appendChild(обгортка);
    const назва = ел.querySelector('.назва');
    return назва ? назва.textContent.trim() + ' | ' + (назва.parentElement.textContent.trim().slice(0, 120)) : '(нема .назва)';
  }, кя);
  console.log('перший рядок складу: ' + рядок);
  await p.waitForTimeout(3000);
  await p.screenshot({path: png, clip: {x: 0, y: 0, width: 390, height: 844}});
  await b.close();
})();
