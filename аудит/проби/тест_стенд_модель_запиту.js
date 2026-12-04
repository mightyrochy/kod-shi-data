/* Тест головного правила наряду «Стенд-розмова-модель-запиту» (рядок дошки 17632):
   виклик моделі на стенді (`аудит/проби/рв6_стенд.js`) йде до тієї моделі, яку назвав запит продукту (`тіло.model`);
   стенд моделі за видом підказки не вгадує. `MODEL_MOVA` лишається лише для запитів, які продукт сам адресує їй.

   Запускає справжній `рв6_стенд.js` з підробним `playwright` (без браузера й Pyodide) та місцевим HTTP-сервером
   замість LM Studio. На `main` без правки падає: запит розмови ядра з `model=qwen/qwen3.5-9b` стенд шле на MamayLM.
   Запуск із кореня репозиторію: `node аудит/проби/тест_стенд_модель_запиту.js`. */
const assert = require('node:assert/strict');
const {spawn} = require('child_process');
const fs = require('fs');
const http = require('http');
const os = require('os');
const path = require('path');

const СТЕНД = path.join(__dirname, 'рв6_стенд.js');
const QWEN = 'qwen/qwen3.5-9b';
const MAMAY = 'mamaylm-gemma-3-12b-it-v2.0';

/* Запит розмови ядра (формат `джерела/ядро/запит.py`: `task.answer_schema` має `need`, тож `типПромпту` зве його
   «мовний шар: хід розмови»), але продукт у `тіло.model` називає основну модель. */
function запитРозмовиЯдра(модель) {
  const промпт = JSON.stringify({
    task: {
      role: 'You are the stylist of the app talking with a woman about the day she is dressing for.',
      rules: ['Return raw JSON matching answer_schema.'],
      answer_schema: {reply: 'string', need: 'case', facts: {}},
    },
    situation_so_far: {},
    still_unknown: ['occasion'],
    conversation: [{who: 'her', text: 'робочий день в офісі'}],
  });
  return {
    model: модель,
    max_tokens: 4000,
    temperature: 1,
    messages: [{role: 'user', content: [{type: 'text', text: промпт}]}],
  };
}

/* Запит мовного шару перекладу (`Ти — перекладачка в застосунку-стилістці…`), який продукт сам адресує `MODEL_MOVA`. */
function запитМовногоШару(модель) {
  return {
    model: модель,
    max_tokens: 4000,
    temperature: 0,
    messages: [{role: 'user', content: [{type: 'text', text: 'Ти — перекладачка в застосунку-стилістці.\nТЕКСТИ:\n{"k":"hello"}'}]}],
  };
}

/* Запит стилістки (складання образів), який продукт адресує основній моделі. */
function запитСтилістки(модель) {
  const промпт = JSON.stringify({
    task: {role: 'You are a stylist.', answer_schema: {outfits: []}},
    pool: ['1|dress|black'],
  });
  return {
    model: модель,
    max_tokens: 4000,
    temperature: 1,
    messages: [{role: 'user', content: [{type: 'text', text: промпт}]}],
  };
}

async function прогнатиСтенд(змінні, запити) {
  const тека = fs.mkdtempSync(path.join(os.tmpdir(), 'test-stend-model-'));
  const прийняті = [];
  const сервер = http.createServer((req, res) => {
    let сире = '';
    req.on('data', d => { сире += d; });
    req.on('end', () => {
      if (req.url === '/api/v0/models') {
        res.writeHead(200, {'content-type': 'application/json'});
        return res.end(JSON.stringify({data: []}));
      }
      if (req.url === '/v1/chat/completions') {
        const тіло = JSON.parse(сире);
        прийняті.push({model: тіло.model, seed: тіло.seed, temperature: тіло.temperature});
        if (тіло.model === 'fail-model') {
          res.writeHead(500, {'content-type': 'application/json'});
          return res.end(JSON.stringify({error: {message: 'підробний збій 500'}}));
        }
        res.writeHead(200, {'content-type': 'application/json'});
        return res.end(JSON.stringify({
          choices: [{message: {content: '{"reply":"ок","need":"case"}'}, finish_reason: 'stop'}],
          usage: {prompt_tokens: 10, completion_tokens: 5},
        }));
      }
      res.writeHead(404);
      res.end('not found');
    });
  });

  try {
    await new Promise(r => сервер.listen(0, '127.0.0.1', r));
    const порт = сервер.address().port;
    const файлВходу = path.join(тека, 'вхід.json');
    const файлВиходу = path.join(тека, 'вихід.json');
    fs.writeFileSync(файлВходу, JSON.stringify(запити), 'utf8');

    const pwТека = path.join(тека, 'node_modules', 'playwright');
    fs.mkdirSync(pwТека, {recursive: true});
    fs.writeFileSync(path.join(pwТека, 'index.js'), `
const fs = require('fs');
const ВХІД = JSON.parse(fs.readFileSync(${JSON.stringify(файлВходу)}, 'utf8'));
const ВИХІД = ${JSON.stringify(файлВиходу)};
exports.chromium = {
  async launch() {
    let обробникМосту = null;
    const стор = {
      async addInitScript() {},
      async evaluate() { return null; },
      async waitForFunction() {},
      async click() {},
      async fill() {},
      async screenshot() {},
      async setViewportSize() {},
      setDefaultTimeout() {},
      on() {},
      async route(умова, обробник) {
        if (typeof умова === 'function' && умова(new URL('http://127.0.0.1:8765/міст')))
          обробникМосту = обробник;
      },
      async goto(url) {
        const відповіді = [];
        for (const запит of ВХІД) {
          let відп = null;
          const req = {url: () => 'http://127.0.0.1:8765/міст', postDataJSON: () => запит};
          await обробникМосту({
            request: () => req,
            async fulfill(р) { відп = {status: р.status, headers: р.headers || {}}; },
            async abort() { відп = {aborted: true}; },
          });
          відповіді.push(відп);
        }
        fs.writeFileSync(ВИХІД, JSON.stringify({url, відповіді}), 'utf8');
        process.exit(0);
      },
    };
    return {async newContext() { return {async newPage() { return стор; }}; }, async close() {}};
  },
};
`, 'utf8');

    const env = {...process.env, ...змінні,
      NODE_PATH: path.join(тека, 'node_modules'),
      MODEL_URL: `http://127.0.0.1:${порт}/v1`};
    for (const к of ['MODEL', 'MODEL_MOVA', 'ZHYVA', 'MIST', 'REPLAY_EXCHANGE', 'REPLAY_RECORDINGS', 'ZNIMKY', 'VIDPOVIDI'])
      if (!(к in змінні)) delete env[к];

    const запуск = await new Promise((ok, no) => {
      const дитя = spawn(process.execPath, [СТЕНД, 'http://127.0.0.1:8765', тека, тека, '3'],
        {env, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe']});
      let stdout = '', stderr = '';
      const таймер = setTimeout(() => { дитя.kill(); no(new Error('Тайм-аут запуску стенда')); }, 30000);
      дитя.stdout.on('data', d => { stdout += d; });
      дитя.stderr.on('data', d => { stderr += d; });
      дитя.on('error', e => { clearTimeout(таймер); no(e); });
      дитя.on('close', status => { clearTimeout(таймер); ok({status, stdout, stderr}); });
    });
    if (запуск.status !== 0 || !fs.existsSync(файлВиходу))
      throw new Error(`Стенд не дійшов до перевірки (rc=${запуск.status}): ${(запуск.stderr || запуск.stdout).slice(0, 500)}`);
    const підсумок = JSON.parse(fs.readFileSync(файлВиходу, 'utf8'));
    return {прийняті, відповіді: підсумок.відповіді, url: підсумок.url};
  } finally {
    сервер.closeAllConnections?.();
    await new Promise(r => сервер.close(r));
    fs.rmSync(тека, {recursive: true, force: true});
  }
}

(async () => {
  /* 1. Обидві моделі задані (режим ноутбука): запит розмови ядра з model=qwen іде на Qwen,
        запит мовного шару з model=mamaylm іде на MamayLM, запит стилістки з model=qwen іде на Qwen. */
  const об1 = await прогнатиСтенд(
    {MODEL: QWEN, MODEL_MOVA: MAMAY},
    [запитРозмовиЯдра(QWEN), запитМовногоШару(MAMAY), запитСтилістки(QWEN)],
  );
  assert.equal(об1.прийняті.length, 3, 'усі три виклики мали дійти до сервера моделі');
  assert.equal(об1.прийняті[0].model, QWEN,
    `запит розмови ядра з model=${QWEN} пішов на ${об1.прийняті[0].model} замість ${QWEN}`);
  assert.equal(об1.відповіді[0].headers['x-model'], QWEN,
    `заголовок x-model розмови ядра = ${об1.відповіді[0].headers['x-model']} замість ${QWEN}`);
  assert.equal(об1.прийняті[0].seed, undefined, 'на запит основної моделі стенд не підмішує seed мовної');
  assert.equal(об1.прийняті[1].model, MAMAY,
    `запит мовного шару з model=${MAMAY} пішов на ${об1.прийняті[1].model} замість ${MAMAY}`);
  assert.equal(об1.відповіді[1].headers['x-model'], MAMAY);
  assert.equal(об1.прийняті[1].seed, 3, 'на запит MODEL_MOVA стенд передає сід');
  assert.equal(об1.прийняті[2].model, QWEN);
  assert.equal(об1.відповіді[2].headers['x-model'], QWEN);
  console.log('✔ MODEL+MODEL_MOVA: розмова ядра (qwen) → Qwen, мовний шар (mamaylm) → MamayLM, стилістка (qwen) → Qwen');

  /* 2. Без MODEL, лише MODEL_MOVA: у LM Studio йде лише запит, який продукт адресує MODEL_MOVA;
        запит розмови ядра з іншою моделлю (claude-sonnet-5-5) лишається в заглушці, а не їде на MamayLM. */
  const об2 = await прогнатиСтенд(
    {MODEL_MOVA: MAMAY},
    [запитРозмовиЯдра('claude-sonnet-5-5'), запитМовногоШару(MAMAY)],
  );
  assert.equal(об2.прийняті.length, 1,
    `без MODEL на сервер моделі мав піти лише запит MODEL_MOVA, а пішло ${об2.прийняті.length}`);
  assert.equal(об2.відповіді[0].headers['x-model'], 'stub-rv6',
    `без MODEL розмова ядра з model=claude-sonnet-5-5 мала йти в заглушку, а x-model=${об2.відповіді[0].headers['x-model']}`);
  assert.equal(об2.прийняті[0].model, MAMAY);
  assert.equal(об2.відповіді[1].headers['x-model'], MAMAY);
  console.log('✔ лише MODEL_MOVA: розмова ядра (claude-sonnet-5-5) → заглушка, мовний шар (mamaylm) → MamayLM');

  /* 3. MODEL_MOVA=нема: запит із тілом qwen іде на основну модель, не на вимкнений шар. */
  const об3 = await прогнатиСтенд(
    {MODEL: QWEN, MODEL_MOVA: 'нема'},
    [запитРозмовиЯдра(QWEN)],
  );
  assert.equal(об3.прийняті.length, 1);
  assert.equal(об3.прийняті[0].model, QWEN);
  assert.equal(об3.відповіді[0].headers['x-model'], QWEN);
  console.log('✔ MODEL_MOVA=нема: розмова ядра (qwen) → Qwen');

  /* 4. Інша модель, названа продуктом у `тіло.model`, і заголовок `x-model` при HTTP 500:
        стенд передає саме `тіло.model` і повертає його в `x-model`, навіть на збої 500. */
  const об4 = await прогнатиСтенд(
    {MODEL: QWEN, MODEL_MOVA: MAMAY},
    [запитРозмовиЯдра('lapa-v0.1.3-instruct'), запитРозмовиЯдра('fail-model')],
  );
  assert.equal(об4.прийняті.length, 2);
  assert.equal(об4.прийняті[0].model, 'lapa-v0.1.3-instruct');
  assert.equal(об4.відповіді[0].headers['x-model'], 'lapa-v0.1.3-instruct');
  assert.equal(об4.прийняті[1].model, 'fail-model');
  assert.equal(об4.відповіді[1].status, 500);
  assert.equal(об4.відповіді[1].headers['x-model'], 'fail-model');
  console.log('✔ інша модель продукту й HTTP 500: береться тіло.model без вгадування');
})().catch(e => {
  console.error('✗', e.message || e);
  process.exitCode = 1;
});
