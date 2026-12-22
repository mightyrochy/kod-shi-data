/* Усі зареєстровані живі сцени проходять той самий браузерний стенд із відповідями з диска. */
const fs = require('fs'), path = require('path');
const {spawnSync} = require('child_process');
const {знімок, звіритиБазу, порівняти, затягнутиЗелені} = require('./храповик_записів.js');
const {ключЗапиту, різницяЗапитів} = require('./записаний_обмін.js');
const {шляхМодулівСтенда} = require('./шлях_модулів_стенда.js');
const корінь = path.resolve(__dirname, '../..');

function серіяДва() {
  const текст = fs.readFileSync(path.join(__dirname, 'б1_доречність.md'), 'utf8');
  const блок = текст.match(/```\r?\n(б1_[\s\S]*?)\r?\n```/);
  if (!блок) throw new Error('Нема переліку серії 2');
  return блок[1].split(/\r?\n/).map((рядок, і) => {
    const [назва, жінка, запит, змінні] = рядок.split('|');
    if (!назва || !жінка || !запит || змінні) throw new Error('Не прочитано сцену: ' + рядок);
    return {назва: String(і + 1).padStart(2, '0') + '_' + назва,
      записи: path.join(__dirname, 'б1/ДО-2710', String(і + 1).padStart(2, '0') + '_' + назва, 'VIDPOVIDI'),
      змінні: {CHAT_TEXT: запит, ZHINKA: path.join(__dirname, 'жінки', жінка + '.json'),
        MODEL: 'qwen/qwen3.5-9b', MODEL_MOVA: 'mamaylm-gemma-3-12b-it-v2.0', OTSINKA: '0', FOTO: '0'}, сід: 3};
  });
}

function новіЗаписи(тека) {
  if (!fs.existsSync(тека)) return [];
  return fs.readdirSync(тека, {withFileTypes: true}).flatMap(вузол => {
    const файл = path.join(тека, вузол.name);
    if (вузол.isDirectory()) return новіЗаписи(файл);
    if (вузол.name !== 'повтор.json') return [];
    const паспорт = JSON.parse(fs.readFileSync(файл, 'utf8'));
    if (паспорт.версія !== 1 || !паспорт.жінка || !паспорт.змінні || !Number.isInteger(паспорт.сід) ||
        (паспорт.розмова !== undefined && !Array.isArray(паспорт.розмова)))
      throw new Error('Неповний паспорт прогону: ' + файл);
    return [{назва: path.relative(корінь, тека), id: path.basename(тека), тека,
      обмін: path.join(тека, 'VIDPOVIDI/обмін'), ...паспорт}];
  });
}

/* Старий шлях образу (`#ядро=0`) вилучено (#6043): запис, зроблений на ньому, відтворити вже нічим. Такий запис —
   без `YADRO=1` у змінних і з початком до вилучення; записи після вилучення змінної вибору вже не мають. */
const ВИЛУЧЕНО_СТАРИЙ_ШЛЯХ = Date.UTC(2026, 11, 13);
function записЯдра(сцена) {
  if (сцена.змінні.YADRO === '1') return true;
  if (сцена.змінні.YADRO === '0') return false;
  const початок = Date.parse((прочитатиJSON(path.join(сцена.тека, 'результат.json')) || {}).початок || '');
  return Number.isFinite(початок) && початок >= ВИЛУЧЕНО_СТАРИЙ_ШЛЯХ;
}

function свіжіЗаписи(тека) {
  const останні = new Map();
  for (const сцена of новіЗаписи(тека).sort((а, б) => а.тека.localeCompare(б.тека))) {
    if (!записЯдра(сцена)) continue;
    останні.set(сцена.id, сцена);
  }
  return [...останні.values()];
}

/* Вік бази в добах — з дати теки `нічні/<РРРРММДД>[TГГХХ]/<сцена>`: застаріла база видна в кожному рядку приймання. */
function вікДіб(тека, тепер = Date.now()) {
  const м = /(\d{4})(\d{2})(\d{2})(?:T\d{4})?[/\\][^/\\]+[/\\]?$/.exec(тека);
  return м ? Math.floor((тепер - Date.UTC(+м[1], м[2] - 1, +м[3])) / 86400000) : null;
}

function перелік(архів = false) {
  const сцени = архів ? серіяДва() : свіжіЗаписи(path.join(__dirname, 'нічні'));
  if (!сцени.length) throw new Error('Порожній набір записів');
  for (const сцена of сцени) if (!fs.existsSync(сцена.записи || сцена.обмін))
    throw new Error('Нема записів сцени: ' + сцена.назва);
  return сцени;
}

function прочитатиJSON(файл) {
  return fs.existsSync(файл) ? JSON.parse(fs.readFileSync(файл, 'utf8')) : null;
}

/* Цивільний час запису в UTC-контексті: його календарний день не залежить від поясу машини повтору. */
function датаЗапису(результат) {
  const час = результат?.місцевий_початок || результат?.початок || результат?.початок_utc ||
    результат?.кінець || результат?.кінець_utc;
  if (!час) return null;
  const дата = new Date(час.replace(/(?:Z|[+-]\d{2}:\d{2})?$/, 'Z'));
  if (!Number.isFinite(дата.getTime())) throw new Error('Некоректна дата запису: ' + час);
  return дата;
}

function результатСтенда(тека, rc) {
  const помилка = прочитатиJSON(path.join(тека, 'знімки/помилка_відтворення.json'));
  const застарілий = rc === 3 && помилка?.код === 'REPLAY_STALE' && Number.isInteger(помилка.виклик)
    ? {виклик: помилка.виклик, причина: помилка.причина,
      ...(помилка.запит ? {вхід: ключЗапиту(помилка.запит)} : {})} : null;
  return знімок(fs.readFileSync(path.join(тека, 'лог.txt'), 'utf8'),
    прочитатиJSON(path.join(тека, 'знімки/доказ.json')), rc, застарілий);
}

/** Бере фактичний запит main або відповідний запис, якщо main використав його. */
function різницяНаВиклику(сцена, тека, вимірБази, виклик) {
  const файл = 'знімки/помилка_відтворення.json';
  const після = прочитатиJSON(path.join(тека, файл))?.запит;
  const помилкаБази = прочитатиJSON(path.join(тека, 'main', файл));
  const до = помилкаБази?.виклик === виклик ? помилкаБази.запит
    : вимірБази?.завершено || помилкаБази?.виклик > виклик
      ? прочитатиJSON(path.join(сцена.обмін, String(виклик).padStart(5, '0') + '.json'))?.запит : null;
  return до && після ? різницяЗапитів(до, після) : [];
}

function записатиБазу(тека, номери) {
  const результат = прочитатиJSON(path.join(тека, 'результат.json'));
  if (!результат || !/^[0-9a-f]{40}$/.test(результат.sha)) throw new Error('Нема SHA живого запису');
  const база = результатСтенда(тека, результат.rc);
  const червоні = база.звірки.filter(з => !з.зелена);
  // Номери — переліком у порядку звірок (рука) чи за ід звірки з попередньої бази (`нова_база.js`).
  if (Array.isArray(номери) && червоні.length !== номери.length)
    throw new Error('Кожній червоній звірці потрібний окремий номер дошки');
  червоні.forEach((з, і) => {
    const н = Array.isArray(номери) ? номери[і] : номери.get(з.ід);
    if (н === undefined) throw new Error('Червона звірка без номера дошки: ' + з.назва);
    з.вада = Number(н);
  });
  звіритиБазу(база);
  база.sha = результат.sha;
  fs.writeFileSync(path.join(тека, 'база.json'), JSON.stringify(база, null, 1) + '\n', {flag: 'wx'});
  console.log('База: ' + база.звірки.length + ' звірок, відомих червоних ' + червоні.length);
}

/* Давній паспорт містить абсолютний ROZMOVA. Для запису з одного дерева шлях відновлюємо з команди стенда,
   а вміст беремо з точного коміту запису. За відсутності цих даних сам стенд пояснить, якого файла бракує. */
function розмоваЗДереваЗапису(ім, результат, стенд) {
  if (typeof ім !== 'string' || !ім || fs.existsSync(ім) || результат?.стенд_з_архіву !== false ||
      !/^[0-9a-f]{40}$/.test(результат.дерево)) return;
  const формат = path.win32.isAbsolute(ім) && !path.posix.isAbsolute(ім) ? path.win32 : path.posix;
  const команда = результат.команда?.[1];
  const суфікс = формат.sep + формат.join('аудит', 'проби', 'рв6_стенд.js');
  if (typeof команда !== 'string' || !формат.isAbsolute(команда) || !команда.endsWith(суфікс) || !формат.isAbsolute(ім)) return;
  const відносний = формат.relative(команда.slice(0, -суфікс.length), ім);
  if (!відносний || відносний === '..' || відносний.startsWith('..' + формат.sep) || формат.isAbsolute(відносний)) return;
  const файл = відносний.split(формат.sep).join('/');
  const р = spawnSync('git', ['show', результат.дерево + ':' + файл], {cwd: path.resolve(path.dirname(стенд), '../..'),
    encoding: 'utf8', env: {...process.env, GIT_NO_LAZY_FETCH: '1'}, windowsHide: true});
  if (р.status === 0) return JSON.parse(р.stdout);
}

/* Середовище стенда для сцени: режими батьківського живого прогону не змінюють записаний сценарій, а відповіді моделі
   йдуть із запису (`REPLAY_EXCHANGE`/`REPLAY_RECORDINGS`). Одне визначення для приймання й для сторожа `нова_база.js`. */
function середовищеСцени(сцена, тека, стенд = path.join(__dirname, 'рв6_стенд.js')) {
  const середовище = {...process.env};
  const код = fs.readFileSync(стенд, 'utf8');
  for (const м of код.matchAll(/process\.env\.([\p{Lu}_][\p{Lu}\d_]*)/gu))
    if (!['CHROMIUM', 'NODE_PATH', 'HTTPS_PROXY'].includes(м[1])) delete середовище[м[1]];
  Object.assign(середовище, сцена.змінні, {ZNIMKY: path.join(тека, 'знімки'),
    NODE_PATH: шляхМодулівСтенда(корінь, середовище.NODE_PATH)});
  const результат = сцена.тека && прочитатиJSON(path.join(сцена.тека, 'результат.json'));
  const розмова = сцена.розмова ?? розмоваЗДереваЗапису(середовище.ROZMOVA, результат, стенд);
  for (const [змінна, ім, вміст] of [['ZHINKA', 'жінка.json', сцена.жінка], ['ROZMOVA', 'розмова.json', розмова]]) {
    if (вміст == null) continue;
    fs.mkdirSync(тека, {recursive: true});
    const файл = path.resolve(тека, ім);
    fs.writeFileSync(файл, JSON.stringify(вміст));
    середовище[змінна] = файл;
  }
  середовище[сцена.обмін ? 'REPLAY_EXCHANGE' : 'REPLAY_RECORDINGS'] = сцена.обмін || сцена.записи;
  delete середовище.REPLAY_DATE;
  const дата = датаЗапису(результат);
  if (дата) середовище.REPLAY_DATE = дата.toISOString();
  return середовище;
}

/* Запускає стенд на записаних відповідях; знімки йдуть за ZNIMKY, лог можна зберегти окремо від них. */
function запуститиСтенд(збірка, кеш, сід, середовище, тека, {
  стенд = path.join(__dirname, 'рв6_стенд.js'), файлЛогу = path.join(тека, 'лог.txt')} = {}) {
  fs.mkdirSync(тека, {recursive: true});
  const лог = fs.openSync(файлЛогу, 'w');
  try {
    return spawnSync(process.execPath, [стенд,
      'http://127.0.0.1:8765', path.resolve(збірка), path.resolve(кеш), String(сід)],
    {cwd: корінь, env: середовище, stdio: ['ignore', лог, лог], timeout: 600000, windowsHide: true});
  } finally { fs.closeSync(лог); }
}

/* Стенд для виміру бази `main`: його ж — з дерева `main` (`REPLAY_BASE_ROOT`), а не стенд гілки. Коли гілка міняє умову
   старту стенда (перепис екрана чекає свого прапорця), стенд гілки на показі `main` кінчається таймаутом, і запис,
   застарілий уже в `main`, читався зміною гілки (15263). Нема дерева `main` чи його стенда — стенд гілки. */
function стендБази(коріньБази = process.env.REPLAY_BASE_ROOT) {
  const власний = path.join(__dirname, 'рв6_стенд.js');
  if (!коріньБази) return власний;
  const стенд = path.join(коріньБази, 'аудит/проби/рв6_стенд.js');
  return fs.existsSync(стенд) ? path.resolve(стенд) : власний;
}

function виконати() {
  if (process.argv[2] === '--записати-базу') {
    записатиБазу(path.resolve(process.argv[3]), process.argv.slice(4)); return;
  }
  const [збірка, кеш, вихід, частина = '0', частин = '1'] = process.argv.slice(2);
  const архів = process.env.REPLAY_ARCHIVE === '1';
  const лишеЗаписи = process.env.REPLAY_PRODUCT === 'false';
  const всі = перелік(архів);
  const записиБази = new Map();
  // Незмінені записи попереднього main теж перевіряються, коли PR приносить нову ніч.
  if (!архів && process.env.REPLAY_BASE_ROOT) {
    const коріньБази = process.env.REPLAY_BASE_ROOT;
    const попередні = свіжіЗаписи(path.join(коріньБази, 'аудит/проби/нічні'));
    const записиГолови = лишеЗаписи ? new Map(новіЗаписи(path.join(__dirname, 'нічні')).map(с => [с.назва, с])) : null;
    for (const сцена of попередні) {
      сцена.назва = path.relative(коріньБази, сцена.тека);
      записиБази.set(сцена.назва, сцена);
      // Продукт порівнюється на недоторканих записах main. Окрема правка записів перевіряє їхню нову версію.
      const запис = лишеЗаписи ? записиГолови.get(сцена.назва) : сцена;
      if (!запис) throw new Error('PR без зміни продукту втратив запис сцени: ' + сцена.назва);
      const і = всі.findIndex(с => с.назва === сцена.назва);
      if (і >= 0) всі[і] = запис; else всі.push(запис);
    }
  }
  if (збірка === '--перелік') { console.log(JSON.stringify(всі, null, 1)); return; }
  if (!збірка || !кеш || !вихід || !Number.isInteger(+частин) || +частин < 1 ||
      !Number.isInteger(+частина) || +частина < 0 || +частина >= +частин)
    throw new Error('Вжиток: node приймання_записів.js <збірка> <кеш Pyodide> <вихід> [частина=0] [частин=1]');
  const сцени = всі.filter((_, і) => і % +частин === +частина);
  fs.mkdirSync(вихід, {recursive: true});
  const підсумок = [];
  for (const сцена of сцени) {
    if (!архів) {
      const база = прочитатиJSON(path.join(сцена.тека, 'база.json'));
      if (!база) throw new Error('Нема бази живого запису: ' + сцена.назва);
      звіритиБазу(база);
    }
    const тека = path.join(вихід, сцена.назва.replace(/[/\\:]/g, '_'));
    // Старий доказ чи помилка не можуть стати результатом нового запуску.
    fs.mkdirSync(тека, {recursive: false});
    const середовище = середовищеСцени(сцена, тека);
    const початок = Date.now();
    const результат = запуститиСтенд(збірка, кеш, сцена.сід, середовище, тека);
    const rc = результат.status === null ? 2 : результат.status;
    const після = результатСтенда(тека, rc);
    let звіт;
    if (архів) звіт = {стан: 'архів', регресії: []};
    else {
      const записБази = записиБази.get(сцена.назва);
      const базоваСцена = записБази || сцена;
      let база = прочитатиJSON(path.join(базоваСцена.тека, 'база.json'));
      if (!база) throw new Error('Нема бази живого запису: ' + сцена.назва);
      звіритиБазу(база);
      let вимірБази = null;
      // Новий запис відсутній у main, тому його застарілість не можна успадкувати.
      if (process.env.REPLAY_BASE_BUILD && (записБази || !process.env.REPLAY_BASE_ROOT)) {
        const текаБази = path.join(тека, 'main');
        const стенд = стендБази();
        const до = запуститиСтенд(process.env.REPLAY_BASE_BUILD, кеш, сцена.сід,
          середовищеСцени(базоваСцена, текаБази, стенд), текаБази, {стенд});
        вимірБази = результатСтенда(текаБази, до.status === null ? 2 : до.status);
        fs.writeFileSync(path.join(тека, 'вимір-бази.json'), JSON.stringify(вимірБази, null, 1) + '\n');
        if (вимірБази.застарілий) console.log('База main: ' + вимірБази.застарілий.причина);
        else база = затягнутиЗелені(база, вимірБази);
      }
      звіт = порівняти(база, після, вимірБази);
      if (звіт.стан === 'запис застарів')
        звіт.різниця_запиту = різницяНаВиклику(базоваСцена, тека, вимірБази, звіт.виклик);
      fs.writeFileSync(path.join(тека, 'база-порівняння.json'), JSON.stringify(база, null, 1) + '\n');
    }
    const вік = архів ? null : вікДіб(сцена.тека);
    підсумок.push({сцена: сцена.назва, rc, секунд: (Date.now() - початок) / 1000, вік_бази_діб: вік,
      помилка: результат.error ? результат.error.message : null, ...звіт});
    fs.writeFileSync(path.join(тека, 'звірки.json'), JSON.stringify(після, null, 1) + '\n');
    fs.writeFileSync(path.join(вихід, 'підсумок.json'), JSON.stringify(підсумок, null, 1) + '\n');
    const рядок = сцена.назва + ': ' + звіт.стан + (після.застарілий ? ' на виклику ' + після.застарілий.виклик : '') +
      '; rc стенда=' + rc + '; регресій=' + звіт.регресії.length + (вік === null ? '' : '; вік бази ' + вік + ' діб');
    console.log(рядок);
    const потрібенЖивий = звіт.стан === 'запис застарів' && !лишеЗаписи;
    const рядокПрогону = потрібенЖивий
      ? 'ПРОГІН ПАЧКИ: ' + сцена.id + ' — перезаписати змінений вхід моделі'
      : звіт.стан === 'застарів у main'
        ? 'СПІЛЬНИЙ ПРОГІН: ' + сцена.id + ' — перезаписати застарілий у main вхід моделі' : '';
    if (рядокПрогону) console.log(рядокПрогону);
    if (після.застарілий && process.env.GITHUB_ACTIONS)
      console.log('::warning::' + рядок);
    if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY,
      '- ' + рядок + (рядокПрогону ? '\n  ' + рядокПрогону : '') + '\n');
  }
  if (підсумок.some(р => р.стан === 'регрес')) process.exitCode = 1;
  if (!сцени.length) {
    console.log('Частина без сцен: ' + частина + '/' + частин);
    fs.writeFileSync(path.join(вихід, 'підсумок.json'), '[]\n');
  }
  if (process.env.REPLAY_MATRIX_SUMMARY)
    fs.writeFileSync(process.env.REPLAY_MATRIX_SUMMARY, JSON.stringify(підсумок) + '\n');
}

if (require.main === module) {
  try { виконати(); } catch (помилка) { console.error(помилка); process.exitCode = 2; }
}
module.exports = {перелік, серіяДва, свіжіЗаписи, новіЗаписи, результатСтенда, записатиБазу, датаЗапису,
  вікДіб, середовищеСцени, запуститиСтенд, стендБази};
