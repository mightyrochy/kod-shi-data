// Сцена ж1_палітра_й_образи_з_розмови для #4991 (режим «функція»): основа й схема в Кахлі — керамічні рамки, глазуровані патчики, вибір і перемикання тем.
const { chromium } = require('playwright');
const fs = require('node:fs'), http = require('node:http'), path = require('node:path');
const dir = path.resolve(process.argv[2]), shots = path.resolve(process.argv[3]);
const server = http.createServer((q, r) => { r.setHeader('Content-Type', 'text/html; charset=utf-8'); fs.createReadStream(path.join(dir, 'index.html')).pipe(r); });
const widths = [320, 390, 768];
const measure = (page) => page.evaluate(() => {
  const chip = document.querySelector('#пал-основа .чип:has(.зразки)'), chip2 = document.querySelector('#пал-схема .чип:has(.зразки)');
  const info = c => { const cs = getComputedStyle(c), i = c.querySelector('.зразки i'), ics = getComputedStyle(i);
    return { frameRadius: cs.borderRadius, frameClip: cs.clipPath, frameBorder: cs.borderTopWidth + ' ' + cs.borderTopStyle,
      patchRadius: ics.borderRadius, patchClip: ics.clipPath, patchBorder: ics.borderTopWidth + ' ' + ics.borderTopStyle, patchShadow: ics.boxShadow,
      patchColors: [...c.querySelectorAll('.зразки i')].map(x => getComputedStyle(x).backgroundColor + ' ' + getComputedStyle(x).backgroundImage).join('|') }; };
  return { основа: info(chip), схема: info(chip2) };
});
(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium', args: ['--no-sandbox'] });
  const out = [];
  try {
    for (const width of widths) {
      const ctx = await browser.newContext({ viewport: { width, height: 844 }, deviceScaleFactor: 1, isMobile: width < 700, hasTouch: width < 700, locale: 'uk-UA' });
      await ctx.addInitScript(() => localStorage.setItem('liusterko-material', 'kahlia'));
      const page = await ctx.newPage(); const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.goto('http://127.0.0.1:' + server.address().port + '/');
      await page.locator('#mirror-intro[open]').waitFor(); await page.locator('#mirror-intro button').click();
      await page.waitForFunction(() => document.documentElement.dataset.pairPage === 'профіль');
      await page.evaluate(() => { КОЛІР = { шкіра: '#f2d6c4', волосся: '#4a4644', очі: '#6b8cae', джерело: 'чат' }; режим('палітра'); });
      await page.waitForFunction(() => document.querySelectorAll('#пал-основа .чип:has(.зразки)').length > 0 && document.querySelectorAll('#пал-схема .чип:has(.зразки)').length > 0, null, { timeout: 90000 });
      await page.waitForTimeout(500);
      const res = { width, errors: [] };
      const kahlia = await measure(page);
      await page.screenshot({ path: path.join(shots, `4991-кахля-${width}-палітра.png`), fullPage: false });
      // вибір основи й схеми
      const pick = async (sel) => {
        const chips = page.locator(sel + ' .чип:has(.зразки)'); const n = await chips.count();
        const before = await page.evaluate(s => [...document.querySelectorAll(s + ' .чип')].map(c => c.className + '|' + c.getAttribute('aria-pressed')).join(';'), sel);
        let idx = 0; for (let i = 0; i < n; i++) { if (await chips.nth(i).evaluate(c => !c.classList.contains('вибр') && c.getAttribute('aria-pressed') !== 'true')) { idx = i; break; } }
        const target = chips.nth(idx); const key = await target.evaluate(c => c.dataset.ключ); await target.scrollIntoViewIfNeeded(); await target.click();
        await page.waitForFunction(k => [...document.querySelectorAll('.чип.вибр')].some(c => c.dataset.ключ === k), key, { timeout: 20000 }).catch(() => {}); await page.waitForTimeout(500);
        const after = await page.evaluate(s => [...document.querySelectorAll(s + ' .чип')].map(c => c.className + '|' + c.getAttribute('aria-pressed')).join(';'), sel);
        const selected = await page.evaluate(s => document.querySelectorAll(s + ' .чип.вибр, ' + s + ' .чип[aria-pressed=true]').length, sel);
        return { changed: before !== after, selected };
      };
      res.вибірОснови = await pick('#пал-основа'); res.вибірСхеми = await pick('#пал-схема');
      const afterPick = await measure(page);
      await page.screenshot({ path: path.join(shots, `4991-кахля-${width}-після-вибору.png`) });
      // перемикання тем, кольори патчиків — ті самі
      const byTheme = { kahlia: afterPick };
      for (const t of ['vytynanka', 'klyny', 'kahlia']) {
        await page.locator('#mirror-style').click(); await page.locator('button[data-swatch=' + t + ']').click();
        await page.waitForFunction(x => document.documentElement.dataset.hand === x, t);
        if (await page.evaluate(() => document.querySelector('#mirror-intro')?.open)) await page.locator('#mirror-intro button').click();
        await page.waitForFunction(() => !document.querySelector('#mirror-intro')?.open);
        await page.waitForTimeout(400);
        byTheme[t + (t === 'kahlia' ? '_знову' : '')] = await measure(page);
        await page.screenshot({ path: path.join(shots, `4991-${t}-${width}-палітра.png`) });
      }
      const k = afterPick, kk = byTheme.kahlia_знову;
      const same = (a, b) => a.основа.patchColors === b.основа.patchColors && a.схема.patchColors === b.схема.patchColors;
      res.checks = {
        рамка_округла_не_скошена: [k.основа, k.схема].every(m => m.frameClip === 'none' && /px/.test(m.frameRadius) && m.frameRadius !== '0px'),
        патчики_нерівні: [k.основа, k.схема].every(m => m.patchRadius.includes('%') && new Set(m.patchRadius.split(' ')).size > 1),
        патчики_з_обводкою: [k.основа, k.схема].every(m => /^[1-9][0-9.]*px solid/.test(m.patchBorder) /* у CSS 1.5px, Chromium при DSF 1 округлює обчислену до 1px */),
        патчики_глазуровані_тінь: [k.основа, k.схема].every(m => m.patchShadow.includes('inset')),
        патчики_без_скосу: [k.основа, k.схема].every(m => m.patchClip === 'none'),
        вибір_основи_працює: res.вибірОснови.changed && res.вибірОснови.selected >= 1,
        вибір_схеми_працює: res.вибірСхеми.changed && res.вибірСхеми.selected >= 1,
        теми_перемикаються_форма_змінюється: byTheme.vytynanka.основа.patchClip !== 'none' && byTheme.klyny.основа.patchClip !== 'none' && byTheme.vytynanka.основа.patchClip !== byTheme.klyny.основа.patchClip,
        кольори_незмінні_між_темами: same(byTheme.vytynanka, k) && same(byTheme.klyny, k) && same(kk, k),
        Кахля_після_кола_та_сама: JSON.stringify(kk.основа.patchRadius) === JSON.stringify(k.основа.patchRadius) && kk.основа.frameRadius === k.основа.frameRadius,
        без_помилок_сторінки: errors.length === 0,
      };
      Object.assign(res, { kahlia, afterPick, byTheme, errors });
      console.log(width + 'px', JSON.stringify(res.checks)); out.push(res);
      await ctx.close();
    }
    const всі = out.flatMap(r => Object.values(r.checks)); console.log(`ПЕРЕВІРОК ${всі.filter(Boolean).length}/${всі.length}`);
    fs.writeFileSync(path.join(dir, '..', 'вимір_4991.json'), JSON.stringify(out, null, 2) + '\n');
  } finally { await browser.close(); server.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; server.close(); });
