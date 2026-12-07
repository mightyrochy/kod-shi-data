// Знімок 390×844 картки руки 1 ж3 прогону пачки 07.12-2 без речення моделі про її день (дошка 17722): картка ядра — з
// `картка_ж3_без_дня.py`, показ — зібраний `index.html` з `main`; вид прокручено до рядка «Цей образ — під твій день».
// Мережу закрито: фото крамниць не вантажаться, на їхньому місці силует.
// Запуск: node знімок_ж3.js <index.html> <картка.json> <png>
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
        return [...ел.querySelectorAll('*')].filter(е => !е.children.length && е.textContent.trim().length > 40)
      .map(е => е.textContent.trim());
  }, кя);
  console.log(рядки.join('\n'));
  await p.waitForTimeout(3000);  // поява тексту картки — анімацією
  // кадр 390×844 сторінки, у якому видимий рядок дня стоїть на 640 px від верху кадру
  const верх = await p.evaluate(() => {
    // речення «Чому цей образ» — рядки одного текстового вузла: місце рядка дня дає діапазон у вузлі, а не елемент
    const обхід = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let вузол;
    while ((вузол = обхід.nextNode()) && !(вузол.parentElement.offsetParent !== null
      && вузол.textContent.includes('Цей образ — під твій день'))) { /* далі */ }
    const діапазон = document.createRange();
    const від = вузол.textContent.indexOf('Цей образ — під твій день');
    діапазон.setStart(вузол, від);
    діапазон.setEnd(вузол, від + 'Цей образ — під твій день'.length);
    return діапазон.getBoundingClientRect().top + window.scrollY;
  });
  console.log('рядок дня: ' + Math.round(верх) + ' px від верху сторінки');
  await p.screenshot({path: png, fullPage: true, clip: {x: 0, y: Math.max(0, верх - 640), width: 390, height: 844}});
  await b.close();
})();
