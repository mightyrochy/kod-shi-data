// Знімок 390×844 шапки образів ж3 (дошка 17718): Ситуація — картка сценарію з `картка_сценарію_ж3.py`, збір —
// `зібратиОбразиЯдромП` зібраного показу з мостом, що образів не дає (шапку складає сам показ). Мережу закрито.
// Запуск: node знімок_шапки.js <index.html> <картка_сценарію.json> <png>
const { chromium } = require('playwright');
const fs = require('fs');
const [,, html, картка_json, png] = process.argv;
const картка = JSON.parse(fs.readFileSync(картка_json, 'utf8'));
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2});
  await p.route(/^https?:/, r => r.abort());
  await p.goto('file://' + html + '#ядро=1', {waitUntil: 'load', timeout: 600000});
  await p.waitForTimeout(3000);
  const шапка = await p.evaluate(async картка => {
    модельЯдраП = () => ({});
    містП = async (_, дані) => {
      if (дані.дія === 'почати') return {кінець: true, картки: [], відмови: [{рука: 1, позиція: 0, рядок: 'Цей образ не вийшов.'}]};
      throw new Error(дані.дія);
    };
    СИТУАЦІЯ_ЯДРА_П = {розмова: розмоваЯдраП(), ситуація: {версія: картка.версія}, картка};
    await зібратиОбразиЯдромП();
    window.scrollTo(0, 0);
    return document.getElementById('обр-випадок').textContent;
  }, картка);
  console.log(шапка);
  await p.screenshot({path: png});
  await b.close();
})();
