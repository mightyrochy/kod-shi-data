// Сцена ж1_перший_запуск_люстерка для #4987 (режим «функція»): зміна теми — заставка, збережена сторінка, фото cover, «Запитай», привітання.
const { chromium } = require('playwright');
const fs = require('node:fs'), http = require('node:http'), path = require('node:path');
const dir = path.resolve(process.argv[2]);           // тека з index.html
const shots = path.resolve(process.argv[3]);          // тека знімків
const html = path.join(dir, 'index.html');
const server = http.createServer((req, res) => {
  if (req.url !== '/index.html') return res.writeHead(404).end();
  res.setHeader('Content-Type', 'text/html; charset=utf-8'); fs.createReadStream(html).pipe(res);
});
const themes = ['kahlia', 'vytynanka', 'klyny'];
const widths = [320, 390, 768];
// Широке фото 3:1 (300×100), щоб contain лишив би поля, а cover — ні.
const WIDE = 'data:image/svg+xml;utf8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="100"><rect width="300" height="100" fill="#c33"/><rect x="100" width="100" height="100" fill="#39c"/></svg>');
async function one(browser, start, target, width) {
  const ctx = await browser.newContext({ viewport: { width, height: 844 }, deviceScaleFactor: 1, isMobile: width < 700, hasTouch: width < 700, locale: 'uk-UA' });
  await ctx.route('**/*', r => r.request().url().startsWith('http://127.0.0.1:') ? r.continue() : r.abort());
  await ctx.addInitScript(t => localStorage.setItem('liusterko-material', t), start);
  const page = await ctx.newPage(); const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto('http://127.0.0.1:' + server.address().port + '/index.html');
  await page.locator('#mirror-intro[open]').waitFor();
  await page.locator('#mirror-intro button').click();
  await page.waitForFunction(() => document.documentElement.dataset.pairPage === 'профіль');
  // фото портрета — у тому місці, звідки екран профілю його бере (#ф-портрет img)
  await page.evaluate(src => { const h = document.getElementById('ф-портрет'); const i = document.createElement('img'); i.src = src; h.append(i); }, WIDE);
  await page.evaluate(() => document.getElementById('mirror-person').click());
  await page.waitForSelector('.pair-profile .pair-image img');
  await page.waitForFunction(() => { const i = document.querySelector('.pair-profile .pair-image img'); return i && i.complete && i.naturalWidth > 0; });
  const photo = await page.evaluate(() => {
    const img = document.querySelector('.pair-profile .pair-image img'), box = img.parentElement;
    const a = img.getBoundingClientRect(), b = box.getBoundingClientRect();
    return { objectFit: getComputedStyle(img).objectFit, objectPosition: getComputedStyle(img).objectPosition,
      img: [Math.round(a.width), Math.round(a.height)], box: [Math.round(b.width), Math.round(b.height)],
      fillsBox: Math.abs(a.width - b.width) < 1.5 && Math.abs(a.height - b.height) < 1.5 };
  });
  const latest = await page.locator('#pair-latest').textContent();
  const greeting = await page.evaluate(() => document.getElementById('pair-chat-welcome').textContent);
  const pageBefore = await page.evaluate(() => document.documentElement.dataset.pairPage);
  await page.screenshot({ path: path.join(shots, `4987-${start}-${width}-до.png`) });
  await page.locator('#mirror-style').click();
  await page.locator('button[data-swatch=' + target + ']').click();
  await page.waitForFunction(t => document.documentElement.dataset.hand === t, target);
  await page.waitForFunction(() => document.querySelector('#mirror-intro')?.open, null, { timeout: 3000 }).catch(() => {});
  const intro = await page.evaluate(() => {
    const d = document.querySelector('#mirror-intro');
    if (!d) return { open: false };
    const r = d.getBoundingClientRect(), cs = getComputedStyle(d);
    return { open: d.open, rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)], viewport: [innerWidth, innerHeight],
      fullscreen: d.open && Math.round(r.width) === innerWidth && Math.round(r.height) === innerHeight && cs.position === 'fixed',
      artHand: d.querySelector('.pair-intro-art [data-hand]')?.dataset.hand || null,
      animations: d.getAnimations({ subtree: true }).length };
  });
  await page.screenshot({ path: path.join(shots, `4987-${start}→${target}-${width}-заставка.png`) });
  await page.waitForFunction(() => !document.querySelector('#mirror-intro')?.open, null, { timeout: 5000 }).catch(() => {});
  const pageAfter = await page.evaluate(() => document.documentElement.dataset.pairPage);
  const latestAfter = await page.locator('#pair-latest').textContent();
  const checks = {
    заставка_відкрита: intro.open === true,
    заставка_на_весь_екран: intro.fullscreen === true,
    заставка_нової_теми: intro.artHand === target || intro.artHand === null && intro.open,
    є_анімація: intro.animations > 0,
    сторінка_збережена: pageBefore === 'профіль' && pageAfter === 'профіль',
    фото_cover: photo.objectFit === 'cover',
    фото_без_полів: photo.fillsBox === true,
    підпис_Запитай: latest === 'Запитай' && latestAfter === 'Запитай',
    привітання_Люстерка: /я Люстерко/.test(greeting),
    без_помилок_сторінки: errors.length === 0,
  };
  await ctx.close();
  return { start, target, width, checks, intro, photo, latest, latestAfter, greeting, pageBefore, pageAfter, errors };
}
(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium', args: ['--no-sandbox'] });
  const out = [];
  try {
    for (const [i, t] of themes.entries()) for (const w of widths) {
      const r = await one(browser, t, themes[(i + 1) % 3], w); out.push(r);
      console.log(`${t}→${r.target} ${w}px`, JSON.stringify(r.checks));
    }
    const всього = out.flatMap(r => Object.values(r.checks)), ok = всього.filter(Boolean).length;
    console.log(`ПЕРЕВІРОК ${ok}/${всього.length}; комбінацій з усіма «так»: ${out.filter(r => Object.values(r.checks).every(Boolean)).length}/${out.length}`);
    console.log(`анімація (заставка з анімаціями): ${themes.map((t, i) => t + ' ' + out.filter(r => r.start === t && r.checks.заставка_відкрита && r.checks.є_анімація).length + '/' + widths.length).join(', ')}`);
    fs.writeFileSync(path.join(dir, '..', 'вимір_4987.json'), JSON.stringify(out, null, 2) + '\n');
  } finally { await browser.close(); server.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; server.close(); });
