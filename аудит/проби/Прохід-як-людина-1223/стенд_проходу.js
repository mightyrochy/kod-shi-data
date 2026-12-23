'use strict';
/* Стенд суцільного проходу (#7015): одна зібрана сторінка в Chromium 390×844 з дотиком, яку ведуть крок за кроком
   ззовні, — чого `рв6_стенд.js` не вміє: там сцени й дотики записані наперед. Браузер зі сталим профілем на диску, тож
   «завтра» — той самий браузер після закриття, з годинником на добу вперед. Продукту не міняє й у стан сторінки не
   пише: лише дотики, текст, файли й знімки.
   Шов моделі — як ZHYVA=sonnet, ZHYVA_EFFORT=low, FOTO=1 у `рв6_стенд.js`; примірка не замовляється (HTTP 501).

   node стенд_проходу.js <тека жінки> <порт> <тека профілю браузера> <день> <годинник ISO>
   Команда — POST із тілом JS; у ньому є: стор, т (дотик за текстом), пиши, фото, з (знімок), екран, гортай, чекай. */
const http = require('http'), fs = require('fs'), path = require('path'), os = require('os');
const {spawn} = require('child_process');
const {chromium} = require('playwright');
const [, , ТЕКА, ПОРТ, ПРОФІЛЬ, ДЕНЬ, ГОДИННИК] = process.argv;
const КОРІНЬ_СТОРІНКИ = process.env.STEND_KORIN || '/tmp/стенд', ТЕКА_PYODIDE = '/tmp/pyodide', БАЗА = 'http://127.0.0.1:8765';
const МОДЕЛЬ = process.env.ZHYVA || 'sonnet', ЗУСИЛЛЯ = process.env.ZHYVA_EFFORT || 'low';
/* Дослівно КЛОД_СИСТЕМНИЙ з `рв6_стенд.js`. */
const СИСТЕМНИЙ = 'You are the model behind a mobile styling app. The user message is the '
  + 'application prompt, verbatim. Do exactly what it asks and output only the answer it asks for: '
  + 'raw JSON with no code fence when it asks for JSON, plain prose when it asks for prose. '
  + 'No preamble, no commentary, no tools, no questions back.';
for (const п of ['VIDPOVIDI', 'знімки']) fs.mkdirSync(path.join(ТЕКА, п), {recursive: true});
const ф = ім => path.join(ТЕКА, ім);
const зараз = () => new Date().toISOString().slice(11, 19);
const журнал = о => fs.appendFileSync(ф('хід.jsonl'), JSON.stringify({utc: зараз(), день: +ДЕНЬ, ...о}) + '\n');
const останній = д => Math.max(0, ...fs.readdirSync(ф(д)).map(і => parseInt(і, 10) || 0));
let номер = останній('VIDPOVIDI'), кадр = останній('знімки'), уПольоті = 0;

/* Годинник сторінки й воркера ядра (той самий прийом, що `календарПовтору` у `рв6_стенд.js`). */
function календар({зсув, код}){
  const Д = globalThis.Date, тепер = Д.now.bind(Д), мить = () => тепер() + зсув;
  globalThis.Date = new Proxy(Д, {apply: () => new Д(мить()).toString(),
    construct: (тип, а, новий) => Reflect.construct(тип, а.length ? а : [мить()], новий),
    get: (тип, к, х) => к === 'now' ? мить : Reflect.get(тип, к, х)});
  if (!код) return;
  const В = globalThis.Worker;
  globalThis.Worker = new Proxy(В, {construct(тип, [адреса, опції], новий){
    if (!String(адреса).startsWith('blob:') || опції?.type === 'module') return Reflect.construct(тип, [адреса, опції], новий);
    const обгортка = URL.createObjectURL(new Blob([`(${код})({зсув:${зсув}}); importScripts(${JSON.stringify(String(адреса))});`], {type: 'text/javascript'}));
    return Reflect.construct(тип, [обгортка, опції], новий);
  }});
}

const ТЕКА_CLI = fs.mkdtempSync(path.join(os.tmpdir(), 'zhyva-'));
function клод(блоки){
  const великий = блоки.reduce((н, б) => н + (б.type === 'text' ? String(б.text || '').length : 0), 0) > 50000;
  return new Promise(рез => {
    const дитя = spawn('/opt/node22/bin/claude', ['-p', '--model', МОДЕЛЬ, '--effort', ЗУСИЛЛЯ, '--tools', '', '--strict-mcp-config',
      '--no-session-persistence', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose',
      '--system-prompt', СИСТЕМНИЙ], {cwd: ТЕКА_CLI, stdio: ['pipe', 'pipe', 'pipe'],
      env: {...process.env, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: '1'}});
    let вивід = '', помилки = '', убито = false;
    const таймер = setTimeout(() => { убито = true; дитя.kill('SIGKILL'); }, великий ? 600000 : 300000);
    дитя.stdout.on('data', д => { вивід += д; });
    дитя.stderr.on('data', д => { помилки += д; });
    дитя.stdin.on('error', () => {});
    дитя.on('close', код => {
      clearTimeout(таймер);
      let п = null;
      for (const л of вивід.split('\n')) { try { const о = JSON.parse(л); if (о.type === 'result') п = о; } catch (_) {} }
      if (убито || !п) return рез({статус: 599, помилка: убито ? 'таймаут' : 'rc ' + код + ' ' + помилки.slice(0, 300)});
      if (п.is_error || п.subtype !== 'success') return рез({статус: /limit|429|quota/i.test(String(п.result)) ? 429 : 599, помилка: String(п.result || п.subtype).slice(0, 400), п});
      рез({статус: 200, текст: String(п.result ?? ''), п});
    });
    дитя.stdin.end(JSON.stringify({type: 'user', message: {role: 'user', content: блоки}}) + '\n', 'utf8');
  });
}
async function кадрБазою(url){
  try {
    const в = await fetch(url, {redirect: 'follow', signal: AbortSignal.timeout(20000)});
    const тип = (в.headers.get('content-type') || '').split(';')[0], б = Buffer.from(await в.arrayBuffer());
    if (!в.ok || !/^image\/(jpeg|png|webp|gif)$/.test(тип) || !б.length || б.length > 5 * 1024 * 1024) return null;
    return {type: 'image', source: {type: 'base64', media_type: тип, data: б.toString('base64')}};
  } catch (_) { return null; }
}
async function міст(r){
  const тіло = r.request().postDataJSON() || {}, н = String(++номер).padStart(3, '0'), т0 = Date.now(), почато = зараз();
  const блоки = [], записано = [], всі = тіло.messages || [];
  let фото = 0, нема = 0;
  for (const м of всі) {
    if (всі.length > 1) { блоки.push({type: 'text', text: '[' + (м.role === 'assistant' ? 'assistant' : 'user') + ']'}); записано.push('[' + м.role + ']'); }
    for (const б of Array.isArray(м.content) ? м.content : [{type: 'text', text: String(м.content ?? '')}]) {
      if (б.type !== 'image') { блоки.push({type: 'text', text: б.text || ''}); записано.push(б.text || ''); continue; }
      const дж = б.source || {}; фото++;
      записано.push('[ФОТО ' + (дж.type === 'base64' ? 'base64, ' + String(дж.data || '').length + ' симв.' : дж.url) + ']');
      const к = дж.type === 'base64' ? {type: 'image', source: {type: 'base64', media_type: дж.media_type || 'image/jpeg', data: дж.data}} : await кадрБазою(дж.url || '');
      if (!к) нема++;
      блоки.push(к || {type: 'text', text: '(image not delivered)'});
    }
  }
  const запит = записано.join('\n'), файл = ф('VIDPOVIDI/' + н + '.txt');
  const картинка = /image/.test(тіло.model || '') || /TRY_ON_IMAGE/.test(запит);
  const пиши = хвіст => fs.writeFileSync(файл, '── ЗАПИТ (' + запит.length + ' симв., фото ' + фото + (нема ? ', не дійшло ' + нема : '') + ') ──\n' + запит + '\n' + хвіст);
  const рядок = {n: +н, день: +ДЕНЬ, початок: почато, знаків: запит.length, фото, нема};
  const кінець = р => fs.appendFileSync(ф('ціна.jsonl'), JSON.stringify({...рядок, с: +((Date.now() - т0) / 1000).toFixed(1), статус: р.статус, помилка: р.помилка, usd: р.п?.total_cost_usd, usage: р.п && (({input_tokens, output_tokens, cache_read_input_tokens, cache_creation_input_tokens, cache_creation}) => ({input_tokens, output_tokens, cache_read_input_tokens, cache_creation_input_tokens, cache_creation}))(р.п.usage || {})}) + '\n');
  if (картинка) { пиши('── ПРИМІРКА: не замовляємо (HTTP 501) ──\n'); кінець({статус: 501}); return r.fulfill({status: 501, contentType: 'application/json', body: '{"error":{"message":"картинок у прогоні не замовляємо"}}'}); }
  пиши('(чекає)\n'); уПольоті++;
  const р = await клод(блоки); уПольоті--;
  пиши('── ВІДПОВІДЬ (HTTP ' + р.статус + ', ' + ((Date.now() - т0) / 1000).toFixed(1) + ' с) ──\n' + (р.текст || р.помилка || '') + '\n');
  кінець(р);
  const u = р.п?.usage || {}, заг = {'x-model': МОДЕЛЬ, ...(фото ? {'x-images-dropped': String(нема)} : {})};
  await r.fulfill({status: р.статус, contentType: 'application/json', headers: заг, body: JSON.stringify(р.статус === 200
    ? {content: [{type: 'text', text: р.текст}], usage: {input_tokens: (u.input_tokens || 0) + (u.cache_read_input_tokens || 0) + (u.cache_creation_input_tokens || 0), output_tokens: u.output_tokens || 0}, stop_reason: р.п.stop_reason === 'max_tokens' ? 'max_tokens' : 'end_turn'}
    : {error: {message: р.помилка}})}).catch(() => {});
}

(async () => {
  const контекст = await chromium.launchPersistentContext(ПРОФІЛЬ, {headless: true, executablePath: '/opt/pw-browsers/chromium', args: ['--disable-breakpad'],
    proxy: process.env.HTTPS_PROXY ? {server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1'} : undefined,
    ignoreHTTPSErrors: true, viewport: {width: 390, height: 844}, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    locale: 'uk-UA', timezoneId: 'Europe/Kyiv', acceptDownloads: true});
  await контекст.addInitScript(календар, {зсув: Date.parse(ГОДИННИК) - Date.now(), код: календар.toString()});
  const стор = контекст.pages()[0] || await контекст.newPage();
  стор.setDefaultTimeout(8000);
  const мережа = о => fs.appendFileSync(ф('мережа.txt'), зараз() + ' ' + о + '\n');
  стор.on('console', м => { if (/^воркер · /.test(м.text()) || м.type() === 'error') мережа(м.type() + ': ' + м.text().slice(0, 300)); });
  стор.on('pageerror', e => мережа('pageerror: ' + String(e).slice(0, 300)));
  стор.on('requestfailed', q => { if (q.resourceType() === 'image') мережа('ФОТО НЕ ПРИЙШЛО ' + (q.failure() || {}).errorText + ' ' + q.url().slice(0, 200)); });
  стор.on('response', в => { if (в.request().resourceType() === 'image' && !в.url().startsWith(БАЗА) && (в.status() >= 400 || !/^image/.test(в.headers()['content-type'] || ''))) мережа('ФОТО ВІДМОВА ' + в.status() + ' ' + в.url().slice(0, 200)); });
  контекст.on('page', п => { журнал({відкрилось: п.url()}); });
  const цеМіст = u => u.origin === БАЗА && decodeURIComponent(u.pathname).endsWith('/міст');
  await контекст.route(u => u.origin === БАЗА && !цеМіст(u), r => {
    const ім = decodeURIComponent(new URL(r.request().url()).pathname).replace(/^\//, '') || 'index.html', ш = path.join(КОРІНЬ_СТОРІНКИ, ім);
    return fs.existsSync(ш) ? r.fulfill({status: 200, contentType: ім.endsWith('.html') ? 'text/html; charset=utf-8' : 'text/plain; charset=utf-8', body: fs.readFileSync(ш)}) : r.fulfill({status: 404, body: ''});
  });
  await контекст.route('https://cdn.jsdelivr.net/pyodide/**', r => {
    const ім = new URL(r.request().url()).pathname.split('/').pop(), ш = path.join(ТЕКА_PYODIDE, ім);
    return fs.existsSync(ш) ? r.fulfill({status: 200, contentType: ім.endsWith('.wasm') ? 'application/wasm' : /\.m?js$/.test(ім) ? 'application/javascript' : ім.endsWith('.json') ? 'application/json' : 'application/octet-stream', body: fs.readFileSync(ш)}) : r.fulfill({status: 404, body: ''});
  });
  await контекст.route(цеМіст, міст);

  const спати = мс => new Promise(р => setTimeout(р, мс));
  const з = async назва => {
    const ім = String(++кадр).padStart(3, '0') + '_' + назва.replace(/[^\p{L}\p{N}]+/gu, '_') + '.jpg';
    await стор.screenshot({path: ф('знімки/' + ім), type: 'jpeg', quality: 55});
    журнал({знімок: ім}); return ф('знімки/' + ім);
  };
  /* Те, що видно на екрані саме зараз: текст і що можна торкнути. */
  const екран = () => стор.evaluate(() => {
    const рядки = [], бачу = е => { const к = е.getBoundingClientRect(); if (!к.width || !к.height || к.bottom <= 0 || к.top >= innerHeight || к.right <= 0 || к.left >= innerWidth) return false;
      const в = document.elementFromPoint(Math.min(innerWidth - 1, Math.max(0, к.left + к.width / 2)), Math.min(innerHeight - 1, Math.max(0, к.top + к.height / 2))); return !!в && (е.contains(в) || в.contains(е)); };
    for (const е of document.querySelectorAll('button,a,summary,input,textarea,select,[role=button],label'))
      if (бачу(е)) { const к = е.getBoundingClientRect(); рядки.push('[' + е.tagName.toLowerCase() + ' ' + Math.round(к.left + к.width / 2) + ',' + Math.round(к.top + к.height / 2) + (е.disabled ? ' вимкнено' : '') + '] ' + (е.innerText || е.value || е.placeholder || е.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 90)); }
    return рядки.join('\n');
  });
  const чекай = async (умова, с = 60) => { const т0 = Date.now(); while (Date.now() - т0 < с * 1000) { if (await умова().catch(() => false)) return +((Date.now() - т0) / 1000).toFixed(1); await спати(500); } return 'не дочекалась ' + с + ' с'; };
  const т = async (текст, н = 0) => { журнал({торкнула: текст}); const л = стор.getByText(текст, {exact: false}).filter({visible: true}).nth(н); await л.scrollIntoViewIfNeeded(); await л.tap(); await спати(700); };
  const xy = async (x, y, що) => { журнал({торкнула: що || [x, y]}); await стор.touchscreen.tap(x, y); await спати(700); };
  const пиши = async (вибір, текст) => { журнал({написала: текст}); const л = (typeof вибір === 'string' ? стор.locator(вибір) : вибір).filter({visible: true}).first(); await л.tap(); await л.fill(текст); await спати(300); };
  const фото = async (вибір, файл) => { журнал({фото: Array.isArray(файл) ? файл.map(х => path.basename(х)) : path.basename(файл)}); await стор.locator(вибір).first().setInputFiles(файл); await спати(700); };
  /* Гортання пальцем — справжні дотики через CDP: гортається той блок, що під пальцем (synthesizeScrollGesture тут мовчить). */
  const cdp = await контекст.newCDPSession(стор);
  const гортай = async (dy, x = 195, y = dy > 0 ? 600 : 250, dx = 0) => {
    for (let лишилось = Math.max(Math.abs(dy), Math.abs(dx)), знак = Math.sign(dy || dx); лишилось > 0;) {
      const хід = Math.min(лишилось, 340); лишилось -= хід;
      await cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{x, y}]});
      for (let к = 20; к <= хід; к += 20) { await cdp.send('Input.dispatchTouchEvent', {type: 'touchMove', touchPoints: [dx ? {x: x - знак * к, y} : {x, y: y - знак * к}]}); await спати(16); }
      await спати(120); await cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []}); await спати(450);
    }
  };
  const ходи = {стор, т, xy, пиши, фото, з, екран, гортай, чекай, спати, журнал, уПольоті: () => уПольоті, контекст};
  const т0 = Date.now();
  журнал({відкрила: 'застосунок', годинник: ГОДИННИК});
  await стор.goto(БАЗА + '/index.html#міст=' + БАЗА + '/міст&т=tok-rv6', {waitUntil: 'commit', timeout: 180000});
  console.log('відкрито', Date.now() - т0);
  const F = Object.getPrototypeOf(async function(){}).constructor;
  http.createServer((q, r) => { let б = ''; q.on('data', д => { б += д; }); q.on('end', async () => {
    let в; try { в = await new F(...Object.keys(ходи), б)(...Object.values(ходи)); } catch (e) { в = 'ПОМИЛКА ' + String(e.message || e).slice(0, 900); }
    r.end((typeof в === 'string' ? в : JSON.stringify(в, null, 1) ?? '') + '\n');
    if (/^\/кінець/.test(decodeURIComponent(q.url))) { await контекст.close(); process.exit(0); }
  }); }).listen(+ПОРТ, '127.0.0.1');
})().catch(e => { console.error(e); process.exit(1); });
