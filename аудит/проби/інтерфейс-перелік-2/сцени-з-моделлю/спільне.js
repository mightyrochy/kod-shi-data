/* Спільне для проходу «Інтерфейс-перелік-1»: Chromium на зібраному index.html з кореня main,
   Pyodide з диска, зовнішня мережа глушиться, міст — або порожній (без моделі), або `claude -p` (ZHYVA=sonnet). */
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const КОРІНЬ = process.env.KORIN || path.resolve(__dirname, '../../../..');
const PYODIDE = process.env.PYODIDE || '/tmp/pyodide';
const БАЗА = 'http://127.0.0.1:8765';
const ТЕКА_ЗНІМКІВ = path.join(__dirname, 'знімки');
const ТЕКА_ЗАПИСІВ = path.join(__dirname, 'записи');
let ЛІЧБА = 0;
const ЦЯ_СЦЕНА = process.env.SCENE || 'сцена';
const РОЗМІРИ = {
  телефон: {viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true, deviceScaleFactor: 1},
  к1280: {viewport: {width: 1280, height: 800}, deviceScaleFactor: 1},
  к1440: {viewport: {width: 1440, height: 900}, deviceScaleFactor: 1},
};
const КЛОД = process.env.ZHYVA || '';
const КЛОД_БІН = process.env.ZHYVA_BIN || '/opt/node22/bin/claude';
const СИСТЕМНИЙ = 'You are the model behind a mobile styling app. The user message is the application prompt, verbatim. Do exactly what it asks and output only the answer it asks for: raw JSON with no code fence when it asks for JSON, plain prose when it asks for prose. No preamble, no commentary, no tools, no questions back.';
const ЖУРНАЛ_МОДЕЛІ = [];
const ТЕКА_КЛОДА = fs.mkdtempSync(path.join(require('os').tmpdir(), 'zhyva-'));

async function клодом(тіло){
  const блоки = [];
  const пов = тіло.messages || [];
  for (const м of пов){
    if (пов.length > 1) блоки.push({type: 'text', text: '[' + (м.role === 'assistant' ? 'assistant' : 'user') + ']'});
    if (!Array.isArray(м.content)){ блоки.push({type: 'text', text: String(м.content == null ? '' : м.content)}); continue; }
    for (const б of м.content){
      if (б.type === 'image' && (б.source || {}).type === 'base64') блоки.push({type: 'image', source: б.source});
      else if (б.type === 'image') блоки.push({type: 'text', text: '(image not delivered)'});
      else блоки.push({type: 'text', text: б.text || ''});
    }
  }
  const рядок = JSON.stringify({type: 'user', message: {role: 'user', content: блоки}}) + '\n';
  const довжина = блоки.reduce((н, б) => н + (б.type === 'text' ? (б.text || '').length : 0), 0);
  const стеля = довжина > 50000 ? 600000 : 300000;
  const т0 = Date.now();
  const п = await new Promise(рез => {
    const д = require('child_process').spawn(КЛОД_БІН, ['-p', '--model', КЛОД, '--tools', '', '--strict-mcp-config', '--no-session-persistence',
      '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose', '--system-prompt', СИСТЕМНИЙ],
      {cwd: ТЕКА_КЛОДА, stdio: ['pipe', 'pipe', 'pipe'], env: Object.assign({}, process.env, {CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: '1'})});
    let вив = '', пом = '', убито = false;
    const т = setTimeout(() => { убито = true; try { д.kill('SIGKILL'); } catch (_) {} }, стеля);
    д.stdout.on('data', x => { вив += x; }); д.stderr.on('data', x => { пом += x; });
    д.on('error', e => { clearTimeout(т); рез({код: -1, вив: '', пом: String(e)}); });
    д.on('close', код => { clearTimeout(т); рез({код, вив, пом, убито}); });
    д.stdin.on('error', () => {}); д.stdin.end(рядок, 'utf8');
  });
  let підсумок = null;
  for (const л of п.вив.split('\n')){ try { const о = JSON.parse(л); if (о.type === 'result') підсумок = о; } catch (_) {} }
  let статус = 200, текст = '', помилка = null;
  if (п.убито){ статус = 599; помилка = 'claude -p не вклався у ' + стеля / 1000 + ' с'; }
  else if (!підсумок){ статус = 599; помилка = 'claude -p без result rc ' + п.код + ': ' + (п.пом || п.вив).slice(0, 300); }
  else if (підсумок.is_error || підсумок.subtype !== 'success'){ статус = 599; помилка = String(підсумок.result || '').slice(0, 300); }
  else текст = String(підсумок.result == null ? '' : підсумок.result);
  const запис = {час: new Date(т0).toISOString(), с: +((Date.now() - т0) / 1000).toFixed(1), статус, помилка, симв_запиту: довжина,
    запит_початок: блоки.filter(б => б.type === 'text').map(б => б.text).join('\n').slice(0, 200), відповідь_початок: текст.slice(0, 200)};
  const н = String(++ЛІЧБА).padStart(3, '0');
  запис.файл = ЦЯ_СЦЕНА + '_' + н + '.json';
  try { fs.mkdirSync(ТЕКА_ЗАПИСІВ, {recursive: true}); fs.writeFileSync(path.join(ТЕКА_ЗАПИСІВ, запис.файл), JSON.stringify({час: запис.час, секунд: запис.с, статус, помилка, запит: блоки.map(б => б.type === 'image' ? {type: 'image', media_type: (б.source || {}).media_type, base64_симв: ((б.source || {}).data || '').length} : б), відповідь: текст}, null, 1)); } catch (_) {}
  ЖУРНАЛ_МОДЕЛІ.push(запис);
  fs.appendFileSync(path.join(__dirname, 'записи', ЦЯ_СЦЕНА + '_журнал.jsonl'), JSON.stringify(запис) + '\n');
  return {статус, текст, помилка};
}

/* відкриває контекст: розмір, uk-UA, мережа; `стан` — шлях до storageState (профіль із попередньої сцени) */
async function відкрити(розмір, {стан, живий} = {}){
  const параметри = Object.assign({locale: 'uk-UA', timezoneId: 'Europe/Kyiv', serviceWorkers: 'block'}, РОЗМІРИ[розмір], стан ? {storageState: стан} : {});
  let браузер, ctx;
  if (process.env.USERDIR){ /* лише для розробки сцени: тека профілю Chromium лишає фото між запусками; у залікових прогонах її нема */
    ctx = await chromium.launchPersistentContext(process.env.USERDIR, Object.assign({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}, параметри));
    браузер = {close: () => ctx.close()};
  } else {
    браузер = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'});
    ctx = await браузер.newContext(параметри);
  }
  const стор = ctx.pages()[0] || await ctx.newPage();
  const консоль = [], зовнішні = [], міст = [];
  стор.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') консоль.push(m.type() + ': ' + m.text().slice(0, 300)); });
  стор.on('pageerror', e => консоль.push('pageerror: ' + String(e).slice(0, 300)));
  const цеМіст = u => decodeURIComponent(u.pathname).endsWith('/міст');
  await стор.route(u => u.origin === БАЗА && !цеМіст(u), async r => {
    const ім = decodeURIComponent(new URL(r.request().url()).pathname).replace(/^\//, '') || 'index.html';
    const ф = path.join(КОРІНЬ, ім);
    if (!fs.existsSync(ф)) return r.fulfill({status: 404, body: 'нема ' + ім});
    await r.fulfill({status: 200, contentType: ім.endsWith('.html') ? 'text/html; charset=utf-8' : 'text/plain; charset=utf-8', body: fs.readFileSync(ф)});
  });
  await стор.route('https://cdn.jsdelivr.net/pyodide/**', async r => {
    const ім = new URL(r.request().url()).pathname.split('/').pop();
    const ф = path.join(PYODIDE, ім);
    if (!fs.existsSync(ф)) return r.fulfill({status: 404, body: 'нема'});
    const тип = ім.endsWith('.wasm') ? 'application/wasm' : /\.m?js$/.test(ім) ? 'application/javascript' : ім.endsWith('.json') ? 'application/json' : 'application/octet-stream';
    await r.fulfill({status: 200, contentType: тип, body: fs.readFileSync(ф)});
  });
  const КАРТИНКИ = {}; /* фото речей з крамниць: лише картинки йдуть крізь curl (проксі середовища), решта зовнішнього глушиться */
  await стор.route(u => u.origin !== БАЗА && !/cdn\.jsdelivr\.net\/pyodide/.test(u.href), async r => {
    const url = r.request().url();
    if (process.env.КАРТИНКИ !== '0' && r.request().resourceType() === 'image'){
      try { if (!КАРТИНКИ[url]) КАРТИНКИ[url] = await new Promise((ок, ні) => require('child_process').execFile('curl', ['-sL', '-m', '25', '--max-filesize', '9000000', '-w', '\n%{content_type}', url], {encoding: 'buffer', maxBuffer: 12e6}, (е, вих) => { if (е) return ні(е); const i = вих.lastIndexOf(10); const тип = вих.slice(i + 1).toString().split(';')[0].trim(); ок({тип, тіло: вих.slice(0, i)}); }));
        const к = КАРТИНКИ[url]; if (/^image\//.test(к.тип) && к.тіло.length > 200) return await r.fulfill({status: 200, contentType: к.тип, body: к.тіло}); } catch (_) {}
    }
    зовнішні.push(url.slice(0, 100)); await r.abort(); });
  await стор.route(u => цеМіст(u), async r => {
    const тіло = r.request().postDataJSON() || {};
    if (!живий || !КЛОД){
      міст.push('без моделі: запит ' + JSON.stringify(тіло).length + ' симв');
      return r.fulfill({status: 503, contentType: 'application/json', body: JSON.stringify({error: {type: 'стенд', message: 'моделі нема'}})});
    }
    const р = await клодом(тіло);
    if (р.статус !== 200) return r.fulfill({status: р.статус, contentType: 'application/json', body: JSON.stringify({error: {type: 'стенд', message: р.помилка}})});
    await r.fulfill({status: 200, contentType: 'application/json', body: JSON.stringify({content: [{type: 'text', text: р.текст}], usage: {input_tokens: 0, output_tokens: 0}, stop_reason: 'end_turn'})});
  });
  return {браузер, ctx, стор, консоль, зовнішні, міст};
}
const адреса = (хеш = '') => БАЗА + '/index.html#міст=' + БАЗА + '/міст&т=tok-pereliik' + хеш;
const знімок = async (стор, ім, опції = {}) => { const ф = path.join(ТЕКА_ЗНІМКІВ, ім + '.png'); await стор.screenshot(Object.assign({path: ф}, опції)); return ім + '.png'; };
module.exports = {відкрити, адреса, знімок, ЖУРНАЛ_МОДЕЛІ, БАЗА, ТЕКА_ЗНІМКІВ};
