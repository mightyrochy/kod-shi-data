/* Спільне для проходу «Розмова-перелік-1» (взято з `інтерфейс-перелік-1/спільне.js`; додано повний запис обміну в `обміни/`): Chromium на зібраному index.html з кореня main,
   Pyodide з диска, зовнішня мережа глушиться, міст — або порожній (без моделі), або `claude -p` (ZHYVA=sonnet). */
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const КОРІНЬ = process.env.KORIN || path.resolve(__dirname, '../../../../..');
const PYODIDE = process.env.PYODIDE || '/tmp/pyodide';
const БАЗА = 'http://127.0.0.1:8765';
const ТЕКА_ЗНІМКІВ = path.join(__dirname, 'знімки');
const РОЗМІРИ = {
  телефон: {viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true, deviceScaleFactor: 1},
  к1280: {viewport: {width: 1280, height: 800}, deviceScaleFactor: 1},
  к1440: {viewport: {width: 1440, height: 900}, deviceScaleFactor: 1},
};
const КЛОД = process.env.ZHYVA || '';
const КЛОД_БІН = process.env.ZHYVA_BIN || '/opt/node22/bin/claude';
const СИСТЕМНИЙ = 'You are the model behind a mobile styling app. The user message is the application prompt, verbatim. Do exactly what it asks and output only the answer it asks for: raw JSON with no code fence when it asks for JSON, plain prose when it asks for prose. No preamble, no commentary, no tools, no questions back.';
const ЖУРНАЛ_МОДЕЛІ = [];
const ЛІЧ = {н: 0};
const ПСУВАЧ = {ф: null, зіпсовано: []};
const ТЕКА_КЛОДА = fs.mkdtempSync(path.join(require('os').tmpdir(), 'zhyva-'));


/* Запит розмови ~50 тис. знаків, з них сталі правила (`task`, `formality_ladder`, опис інструментів) — однакові в кожному
   ході: у запис ідуть лише імена інструментів і все, що міняється від ходу до ходу (Ситуація, розмова, переліки екрана).
   Інший запит — перші 4000 знаків. */
function стиснутиЗапит(т){
  try{
    const о = JSON.parse(т);
    if (о && typeof о === 'object' && о.task){
      const к = Object.assign({}, о);
      к.task = {role: String((о.task || {}).role || '').slice(0, 300), '…': 'правила й схема відповіді — сталі, не записано'};
      if (к.formality_ladder) к.formality_ladder = '… сталі, не записано';
      if (Array.isArray(к.tools)) к.tools = к.tools.map(і => typeof і === 'string' ? і.split(':')[0].replace(/^- /, '') : (і && (і.name || і.tool)) || '?');
      else if (к.tools && typeof к.tools === 'object') к.tools = Object.keys(к.tools);
      return к;
    }
  }catch(_){}
  return т.length > 4000 ? т.slice(0, 4000) + ' …[ще ' + (т.length - 4000) + ' знаків]' : т;
}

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
  /* лише сцена збою (`сцена_5_збій.js`): стенд псує справжню відповідь моделі, щоб пройти шлях відкинутого запису */
  if (статус === 200 && typeof ПСУВАЧ.ф === 'function'){
    const було = текст; текст = ПСУВАЧ.ф(блоки.filter(б => б.type === 'text').map(б => б.text).join('\n'), текст);
    if (текст !== було) ПСУВАЧ.зіпсовано.push({було: було.slice(0, 600), стало: текст.slice(0, 600)});
  }
  const запис = {час: new Date(т0).toISOString(), с: +((Date.now() - т0) / 1000).toFixed(1), статус, помилка, симв_запиту: довжина,
    запит_початок: блоки.filter(б => б.type === 'text').map(б => б.text).join('\n').slice(0, 200), відповідь_початок: текст.slice(0, 200)};
  ЖУРНАЛ_МОДЕЛІ.push(запис);
  /* повний обмін: запит словами (кадри — лише позначкою) і відповідь, файлом `обміни/<сцена>_<NN>.json` */
  const н = String(++ЛІЧ.н).padStart(3, '0');
  запис.обмін = (process.env.СЦЕНА || 'сцена') + '_' + н + '.json';
  fs.writeFileSync(path.join(__dirname, 'обміни', запис.обмін), JSON.stringify({час: запис.час, с: запис.с, статус, помилка,
    кадрів: блоки.filter(б => б.type === 'image').length,
    запит: стиснутиЗапит(блоки.filter(б => б.type === 'text').map(б => б.text).join('\n')), запит_повний: блоки.filter(б => б.type === 'text').map(б => б.text).join('\n'), відповідь: текст}, null, 1));
  fs.appendFileSync(path.join(__dirname, 'журнал_моделі.jsonl'), JSON.stringify(запис) + '\n');
  return {статус, текст, помилка};
}

/* відкриває контекст: розмір, uk-UA, мережа; `стан` — шлях до storageState (профіль із попередньої сцени) */
async function відкрити(розмір, {стан, живий} = {}){
  const браузер = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'});
  const ctx = await браузер.newContext(Object.assign({locale: 'uk-UA', timezoneId: 'Europe/Kyiv', serviceWorkers: 'block'}, РОЗМІРИ[розмір],
    стан ? {storageState: стан} : {}));
  const стор = await ctx.newPage();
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
  await стор.route(u => u.origin !== БАЗА && !/cdn\.jsdelivr\.net\/pyodide/.test(u.href), async r => { зовнішні.push(r.request().url().slice(0, 100)); await r.abort(); });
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
module.exports = {ПСУВАЧ, відкрити, адреса, знімок, ЖУРНАЛ_МОДЕЛІ, БАЗА, ТЕКА_ЗНІМКІВ};
