'use strict';
/* Свій сценарій прогону #6989: зібрана сторінка (/tmp/стенд/index.html) у Chromium 390×844, Pyodide з диска,
   а на шві моста — `claude -p --model sonnet` за підпискою, як `ZHYVA=sonnet` у `рв6_стенд.js`. Коду стенда й
   продукту не міняє. Модель картинок не кличеться: виклик рахується й дістає 501. Запит і відповідь кожного
   виклику — файлами в `<тека сцени>/VIDPOVIDI/`. */
const fs = require('fs'), path = require('path'), os = require('os');
const {spawn} = require('child_process');
const {chromium} = require('playwright');

const КОРІНЬ_СТОРІНКИ = '/tmp/стенд', ТЕКА_PYODIDE = '/tmp/pyodide', БАЗА = 'http://127.0.0.1:8765';
const СІД = 3, МОДЕЛЬ = 'sonnet';
const МОДЕЛЬ_КАРТИНКИ = /^(gpt-image|.*-image)/;
/* Дослівно з `рв6_стенд.js` (КЛОД_СИСТЕМНИЙ). */
const СИСТЕМНИЙ = 'You are the model behind a mobile styling app. The user message is the '
  + 'application prompt, verbatim. Do exactly what it asks and output only the answer it asks for: '
  + 'raw JSON with no code fence when it asks for JSON, plain prose when it asks for prose. '
  + 'No preamble, no commentary, no tools, no questions back.';

/* Кольори жінки з файлу стенда → відповідь ручного шляху (копія `колоритЗГекса` стенда). */
function колоритЗГекса(ж){
  const лаб = hx => { const c = [1, 3, 5].map(i => parseInt(hx.slice(i, i + 2), 16) / 255).map(v => v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
    const y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; return y > 0.008856 ? 116 * Math.cbrt(y) - 16 : 903.3 * y; };
  const щабель = (L, м) => { let к = 0; for (const x of м) if (L < x) к++; return к; };
  const ГЛИБ = ['very_light', 'light', 'mid_light', 'mid_deep', 'deep', 'very_deep'];
  const Lш = лаб(ж.skin[0]), Lв = лаб(ж.hair[0]), Lо = лаб(ж.eyes);
  const [r, g, b] = [1, 3, 5].map(i => parseInt(ж.eyes.slice(i, i + 2), 16));
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), нас = mx ? (mx - mn) / mx : 0;
  let відт = 0;
  if (mx !== mn) відт = (mx === r ? ((g - b) / (mx - mn)) % 6 : mx === g ? (b - r) / (mx - mn) + 2 : (r - g) / (mx - mn) + 4) * 60;
  відт = (відт + 360) % 360;
  const сім_я = нас < 0.1 ? 'grey' : (відт < 50 || відт >= 340) ? 'brown' : відт < 90 ? 'olive' : відт < 170 ? 'green' : відт < 200 ? 'turquoise' : відт < 260 ? 'blue' : 'purple';
  return {skin_depth: ГЛИБ[щабель(Lш, [88, 78, 68, 55, 40])], skin_undertone: 'neutral',
    hair_depth: ГЛИБ[щабель(Lв, [85, 70, 50, 30, 15])], hair_tone: 'neutral', hair_grey: 'none',
    eye_family: сім_я, eye_depth: Lо > 60 ? 'light' : Lо > 35 ? 'mid_lightness' : 'deep', clarity: 'mid_chroma'};
}

function назваВиклику(текст, модель){
  if (МОДЕЛЬ_КАРТИНКИ.test(модель || '') || /TRY_ON_IMAGE/.test(текст)) return 'примірка';
  let об = null;
  try { об = JSON.parse(текст.slice(текст.indexOf('{'), текст.lastIndexOf('}') + 1)); } catch (_) {}
  const відп = об?.task?.answer || об?.завдання?.відповідь || об?.answer || (об?.answer_schema && 'answer_schema');
  if (відп) return String(відп).replace(/[^\p{L}\p{N}_-]+/gu, '_').slice(0, 40);
  return 'промпт';
}

async function кадрБазою(url){
  try {
    const в = await fetch(url, {redirect: 'follow', signal: AbortSignal.timeout(15000)});
    if (!в.ok) return null;
    const б = Buffer.from(await в.arrayBuffer());
    if (!б.length || б.length > 3.5 * 1024 * 1024) return null;
    return {type: 'image', source: {type: 'base64', media_type: (в.headers.get('content-type') || 'image/jpeg').split(';')[0], data: б.toString('base64')}};
  } catch (_) { return null; }
}

const ТЕКА_CLI = fs.mkdtempSync(path.join(os.tmpdir(), 'zhyva-'));
function клод(блоки){
  const знаків = блоки.reduce((н, б) => н + (б.type === 'text' ? String(б.text || '').length : 0), 0);
  const стеля = знаків > 50000 ? 600000 : 300000;
  const рядок = JSON.stringify({type: 'user', message: {role: 'user', content: блоки}}) + '\n';
  return new Promise(рез => {
    const дитя = spawn('/opt/node22/bin/claude', ['-p', '--model', МОДЕЛЬ, '--tools', '', '--strict-mcp-config',
      '--no-session-persistence', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose',
      '--system-prompt', СИСТЕМНИЙ], {cwd: ТЕКА_CLI, stdio: ['pipe', 'pipe', 'pipe'],
      env: {...process.env, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: '1'}});
    let вивід = '', помилки = '', убито = false;
    const таймер = setTimeout(() => { убито = true; дитя.kill('SIGKILL'); }, стеля);
    дитя.stdout.on('data', д => { вивід += д; });
    дитя.stderr.on('data', д => { помилки += д; });
    дитя.stdin.on('error', () => {});
    дитя.on('close', код => {
      clearTimeout(таймер);
      let п = null;
      for (const л of вивід.split('\n')) { try { const о = JSON.parse(л); if (о.type === 'result') п = о; } catch (_) {} }
      if (убито || !п) return рез({статус: 599, текст: '', помилка: убито ? 'таймаут' : ('rc ' + код + ' ' + помилки.slice(0, 300)), вхід: 0, вихід: 0, стоп: 'end_turn'});
      if (п.is_error || п.subtype !== 'success') return рез({статус: /limit|429|quota/i.test(String(п.result)) ? 429 : 599,
        текст: '', помилка: String(п.result || п.subtype).slice(0, 400), вхід: 0, вихід: 0, стоп: 'end_turn'});
      const u = п.usage || {};
      рез({статус: 200, текст: String(п.result ?? ''), помилка: null,
        вхід: (u.input_tokens || 0) + (u.cache_read_input_tokens || 0) + (u.cache_creation_input_tokens || 0),
        вихід: u.output_tokens || 0, стоп: п.stop_reason === 'max_tokens' ? 'max_tokens' : 'end_turn'});
    });
    дитя.stdin.end(рядок, 'utf8');
  });
}

async function відкрити(тека){
  fs.mkdirSync(path.join(тека, 'VIDPOVIDI'), {recursive: true});
  fs.mkdirSync(path.join(тека, 'знімки'), {recursive: true});
  const журнал = [];   // {n, назва, статус, с, знаків, фото, вхід, вихід}
  let номер = 0;
  const браузер = await chromium.launch({headless: true, executablePath: '/opt/pw-browsers/chromium',
    proxy: process.env.HTTPS_PROXY ? {server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1'} : undefined});
  const контекст = await браузер.newContext({ignoreHTTPSErrors: true, viewport: {width: 390, height: 844}, deviceScaleFactor: 2,
    isMobile: true, hasTouch: false, locale: 'uk-UA'});
  const стор = await контекст.newPage();
  стор.setDefaultTimeout(60000);
  const консоль = [];
  стор.on('console', m => { const т = m.text(); if (/^воркер · /.test(т) || m.type() === 'error' || m.type() === 'warning') консоль.push(new Date().toISOString().slice(11, 19) + ' ' + m.type() + ': ' + т.slice(0, 400)); });
  стор.on('pageerror', e => консоль.push('pageerror: ' + String(e).slice(0, 400)));
  await стор.addInitScript(сід => {
    const ключ = 'стенд:ід-профілю:' + сід;
    window.ДЖЕРЕЛО_ІД_ПРОФІЛЮ_П = () => { const н = Number(sessionStorage.getItem(ключ) || 0) + 1;
      sessionStorage.setItem(ключ, String(н)); return 'пф-' + сід.toString(36) + '-' + н.toString(36); };
  }, СІД);

  const походження = new URL(БАЗА).origin;
  const цеМіст = u => decodeURIComponent(u.pathname).endsWith('/міст');
  await стор.route(u => u.origin === походження && !цеМіст(u), async r => {
    const ім = decodeURIComponent(new URL(r.request().url()).pathname).replace(/^\//, '') || 'index.html';
    const ф = path.join(КОРІНЬ_СТОРІНКИ, ім);
    if (!fs.existsSync(ф)) return r.fulfill({status: 404, body: 'нема ' + ім});
    await r.fulfill({status: 200, contentType: ім.endsWith('.html') ? 'text/html; charset=utf-8' : 'text/plain; charset=utf-8', body: fs.readFileSync(ф)});
  });
  await стор.route('https://cdn.jsdelivr.net/pyodide/**', async r => {
    const ім = new URL(r.request().url()).pathname.split('/').pop(), ф = path.join(ТЕКА_PYODIDE, ім);
    if (!fs.existsSync(ф)) return r.fulfill({status: 404, body: 'нема ' + ім});
    await r.fulfill({status: 200, contentType: ім.endsWith('.wasm') ? 'application/wasm' : /\.m?js$/.test(ім) ? 'application/javascript' : ім.endsWith('.json') ? 'application/json' : 'application/octet-stream', body: fs.readFileSync(ф)});
  });
  /* Фото крамниць — із мережі (як FOTO=1 стенда), решта зовнішнього глушиться. */
  await стор.route(u => u.origin !== походження && !/cdn\.jsdelivr\.net\/pyodide/.test(u.href), async r => {
    if (r.request().resourceType() !== 'image') return r.abort();
    try { await r.fulfill({response: await r.fetch({timeout: 12000})}); } catch (_) { await r.abort().catch(() => {}); }
  });
  await стор.route(цеМіст, async r => {
    const тіло = r.request().postDataJSON() || {};
    const н = ++номер, почато = Date.now();
    const блоки = [], записЗапиту = [];
    let фото = 0;
    for (const м of тіло.messages || []) {
      const зміст = Array.isArray(м.content) ? м.content : [{type: 'text', text: String(м.content ?? '')}];
      if ((тіло.messages || []).length > 1) блоки.push({type: 'text', text: '[' + (м.role === 'assistant' ? 'assistant' : 'user') + ']'});
      for (const б of зміст) {
        if (б.type !== 'image') { блоки.push({type: 'text', text: б.text || ''}); записЗапиту.push(б.text || ''); continue; }
        фото++;
        const дж = б.source || {};
        записЗапиту.push('[ФОТО ' + (дж.type === 'base64' ? 'base64 ' + String(дж.data || '').length + ' симв.' : дж.url) + ']');
        if (дж.type === 'base64') { блоки.push({type: 'image', source: {type: 'base64', media_type: дж.media_type || 'image/jpeg', data: дж.data}}); continue; }
        блоки.push(await кадрБазою(дж.url || '') || {type: 'text', text: '(image not delivered)'});
      }
    }
    const текст = записЗапиту.filter(т => !т.startsWith('[ФОТО ')).join('\n');
    const назва = назваВиклику(текст, тіло.model);
    const знаків = текст.length, разом = JSON.stringify(тіло.messages || []).length;
    const запис = {n: н, назва, модель_сторінки: тіло.model, знаків, разом, фото, стеля: тіло.max_tokens, час: new Date(почато).toISOString().slice(11, 19)};
    журнал.push(запис);
    const файл = path.join(тека, 'VIDPOVIDI', String(н).padStart(2, '0') + '_' + назва + '.txt');
    const писати = хвіст => fs.writeFileSync(файл, '── ЗАПИТ (' + тіло.model + ', ' + знаків + ' симв., фото ' + фото + ') ──\n' + записЗапиту.join('\n') + '\n' + хвіст);
    console.log('→ #' + н + ' ' + назва + ' ' + знаків + ' симв' + (фото ? ' фото ' + фото : ''));
    if (назва === 'примірка') {
      запис.статус = 501; писати('── ВІДПОВІДЬ (HTTP 501) ──\nкартинок не замовляємо (наряд #6989)\n');
      return r.fulfill({status: 501, contentType: 'application/json', body: JSON.stringify({error: {message: 'картинок у прогоні не замовляємо'}})});
    }
    писати('(чекає)\n');
    const р = await клод(блоки);
    Object.assign(запис, {статус: р.статус, с: +((Date.now() - почато) / 1000).toFixed(1), вхід: р.вхід, вихід: р.вихід, стоп: р.стоп, помилка: р.помилка});
    писати('── ВІДПОВІДЬ (HTTP ' + р.статус + ', ' + запис.с + ' с, вхід ' + р.вхід + ' т., вихід ' + р.вихід + ' т.) ──\n' + (р.текст || р.помилка || '') + '\n');
    console.log('← #' + н + ' HTTP ' + р.статус + ' ' + запис.с + ' с ' + (р.текст || '').length + ' симв' + (р.помилка ? ' ' + р.помилка : ''));
    const заг = {'x-model': МОДЕЛЬ, ...(фото ? {'x-images-dropped': '0'} : {})};
    if (р.статус !== 200) return r.fulfill({status: р.статус, contentType: 'application/json', headers: заг, body: JSON.stringify({error: {message: р.помилка}})}).catch(() => {});
    await r.fulfill({status: 200, contentType: 'application/json', headers: заг,
      body: JSON.stringify({content: [{type: 'text', text: р.текст}], usage: {input_tokens: р.вхід, output_tokens: р.вихід}, stop_reason: р.стоп})}).catch(() => {});
  });

  await стор.goto(БАЗА + '/index.html#міст=' + БАЗА + '/міст&т=tok-rv6', {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.режим && Екран.стан.вхід > 0 && !!Екран.стан.запущено && !!document.getElementById('н-далі'), null, {timeout: 180000});
  await стор.evaluate(з => { Math.random = () => з / 1e6; }, СІД);

  const зняти = async (ім, вибір) => {
    const шлях = path.join(тека, 'знімки', ім + '.jpg');
    const опції = {path: шлях, type: 'jpeg', quality: 60};
    if (вибір) await стор.locator(вибір).first().screenshot(опції); else await стор.screenshot(опції);
    return шлях;
  };
  const записатиЖурнал = () => fs.writeFileSync(path.join(тека, 'виклики.json'), JSON.stringify(журнал, null, 1) + '\n');
  return {браузер, стор, журнал, консоль, зняти, записатиЖурнал, тека};
}

/* Знайомство тим самим шляхом, що й стенд (ПАРА): кольори ручним аркушем, згода, мірки, «Готово». */
async function познайомити(с, ж, жінкаФайл){
  const стор = с.стор;
  const згорнути = async () => { const {згорнутиРозмовуПари} = require('../потік_стенда.js'); await згорнутиРозмовуПари(стор); };
  const розділ = async ід => {
    await згорнути();
    if (await стор.locator('#аркуш-готово').isVisible()) await стор.click('#аркуш-готово');
    await стор.click('#mirror-person');
    const к = ід === 'проф-блок' ? '[data-ux=pair-name]' : ід === 'ф-блок' ? '[data-ux=pair-photos]' : '[data-аркуш="' + ід + '"]';
    await стор.locator(к + ':visible').click();
  };
  const чекатиКолір = () => стор.waitForFunction(() => typeof СТАН_КОЛЬОРУ_П !== 'undefined' && СТАН_КОЛЬОРУ_П && СТАН_КОЛЬОРУ_П.стан === 'готово', null, {timeout: 120000});
  await розділ('кол-блок');
  await стор.click('#кол-блок details.розкривач > summary');
  await стор.fill('#кол-відповідь', JSON.stringify({photo: 'usable', ...колоритЗГекса(ж), unknown: {}}));
  await стор.click('#кол-читати');
  await чекатиКолір();
  await розділ('проф-блок');
  await стор.fill('[id="пр-імʼя"]', 'Проба 6989');
  await стор.check('#пр-згода');
  await розділ('мір-блок');
  const м = ж.мірки || {};
  for (const [і, v] of [['мр-плечі', м.плечі ?? 98], ['мр-груди', м.груди ?? 92], ['мр-талія', м.талія ?? 74], ['мр-стегна', м.стегна ?? 99], ['мр-зріст', м.зріст ?? 168]])
    await стор.fill('#' + і, String(v));
  await стор.click('#аркуш-готово');
  await стор.click('#mirror-home');
  await стор.waitForFunction(() => Екран.стан.режим === 'сценарій', null, {timeout: 60000});
}

module.exports = {відкрити, познайомити, колоритЗГекса, БАЗА};
