// Жива перевірка #5162: справжній міст, збірка голови. node живо.cjs <тека-виходу>
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const вихід = path.resolve(process.argv[2]); fs.mkdirSync(вихід, { recursive: true });
const STOR = process.env.STOR || '/tmp/стенд', PYODIDE = process.env.PYODIDE || '/tmp/pyodide';
const база = 'https://mightyrochy.github.io', МІСТ = 'https://lyusterko-mist.mighty-rochy.workers.dev/';
const репліки = (process.env.REPLIKY ? JSON.parse(process.env.REPLIKY) : [
  'Хочу тріаду, основа — олива, а гама середня', 'Схему теж обери сама', 'Дякую']);
const обміни = path.join(вихід, 'обміни.jsonl');
let вартість = 0, викликів = 0;
(async () => {
  const б = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1' } : undefined });
  const ctx = await б.newContext({ viewport: { width: 390, height: 844 }, locale: 'uk-UA', timezoneId: 'Europe/Kyiv', ignoreHTTPSErrors: true });
  const с = await ctx.newPage(); с.setDefaultTimeout(30000);
  const помилки = []; с.on('pageerror', e => помилки.push(String(e)));
  await с.route(u => u.origin === база, async r => {
    const ім = decodeURIComponent(new URL(r.request().url()).pathname).replace(/^\/kod-shi-data\//, '').replace(/^\//, '') || 'index.html';
    const ф = path.join(STOR, ім); const є = fs.existsSync(ф);
    await r.fulfill({ status: є ? 200 : 404, contentType: 'text/html; charset=utf-8', body: є ? fs.readFileSync(ф) : 'нема' });
  });
  await с.route('https://cdn.jsdelivr.net/pyodide/**', async r => {
    const ім = new URL(r.request().url()).pathname.split('/').pop(), ф = path.join(PYODIDE, ім);
    const є = fs.existsSync(ф);
    await r.fulfill({ status: є ? 200 : 404, contentType: ім.endsWith('.wasm') ? 'application/wasm' : /\.m?js$/.test(ім) ? 'application/javascript' : ім.endsWith('.json') ? 'application/json' : 'application/octet-stream', body: є ? fs.readFileSync(ф) : '' });
  });
  await с.route(u => u.origin !== база && u.origin + '/' !== МІСТ && !/cdn\.jsdelivr\.net\/pyodide/.test(u.href), r => r.abort());
  await с.route(u => u.origin + '/' === МІСТ, async route => {
    if (route.request().method() !== 'POST') return route.fallback();
    викликів++; const т0 = Date.now(); const тіло = route.request().postData() || '';
    const r = await route.fetch({ timeout: 300000 }); const body = await r.text(); const h = r.headers();
    const c = parseFloat(h['x-cost-usd']); if (!isNaN(c)) вартість += c;
    fs.appendFileSync(обміни, JSON.stringify({ с: (Date.now() - т0) / 1000, статус: r.status(), cost: h['x-cost-usd'], runs: h['x-runs-left'], запит: тіло, відповідь: body }) + '\n');
    await route.fulfill({ response: r, body });
  });
  await с.goto(база + '/kod-shi-data/index.html#міст=' + МІСТ + '&т=tok-stub', { waitUntil: 'load', timeout: 180000 });
  await с.waitForFunction(() => typeof Екран !== 'undefined' && Екран.стан.запущено, null, { timeout: 180000 });
  await с.evaluate(() => {
    режим('сценарій');
    КОЛІР = { шкіра: '#E1AF91', волосся: '#493428', очі: '#676B54' };
    for (const [п, з] of Object.entries({ зріст: 168, плечі: 97, груди: 88, талія: 71, стегна: 96 })) записатиПолеПрофіляП(п, з);
    ВИБІР.смуга = 'середні';
  });
  await с.evaluate(() => оновитиПалітруП());
  const знімок = () => с.evaluate(() => ({ паспорт: ПАСПОРТ_П?.схема ?? null, факт: КАРТКА_ЗАПИТУ_П.схема?.значення ?? null, екран: ВИБІР.схема, кольори: ВИБІР.вибір_кольору, підпис: палітраКоротко(), збій: ЧАТ_П.at(-1)?.мова_шару?.[0]?.причина ?? null, відповідь: ЧАТ_П.at(-1)?.текст ?? null }));
  const ходи = [];
  for (const [i, слова] of репліки.entries()) {
    await с.evaluate(async s => { $('чат-поле').value = s; await слатиЧатП(); await ЧЕРГА_РОЗМОВИ_ЯДРА_П; }, слова);
    if (i === 0 && process.env.SETCOLOUR) await с.evaluate(() => { ВИБІР.вибір_кольору = { база: 'олива·тепла·45·середні', насиченість: 'середні' }; });
    const ст = await знімок(); ходи.push({ слова, ...ст, викликівДоЦьогоЧасу: викликів });
    await с.evaluate(() => режим('палітра')); await с.locator('#пал-схема').evaluate(e => e.scrollIntoView({ block: 'center' }));
    await с.screenshot({ path: path.join(вихід, `хід${i + 1}.png`) });
    await с.evaluate(() => режим('сценарій'));
  }
  fs.writeFileSync(path.join(вихід, 'ходи.json'), JSON.stringify({ ходи, викликів, вартістьUSD: вартість, помилки }, null, 1));
  console.log(JSON.stringify({ ходи, викликів, вартістьUSD: вартість, помилки }, null, 1));
  await с.unrouteAll({ behavior: 'ignoreErrors' }); await б.close();
})().catch(e => { console.error(e); process.exit(1); });
