/* Записує і віддає обмін на межі моделі, без заглушки та повторного використання відповіді. */
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const {spawnSync} = require('child_process');

function канон(значення) {
  if (Array.isArray(значення)) return значення.map(канон);
  if (значення && typeof значення === 'object') return Object.fromEntries(
    Object.keys(значення).sort().map(ключ => [ключ, канон(значення[ключ])]));
  return значення;
}

function ключЗапиту(тіло) {
  return crypto.createHash('sha256').update(JSON.stringify(канон(тіло))).digest('hex');
}

const ІД_ПЛИТКИ_ПРОГОНУ = /^(пр-[0-9a-z]{8,12})(#\d+)$/;

/* Годинник надає прогону новий ід. У переліку ходу лишаємо його зв'язок із картками та всі поля карток. */
function відбитокОбміну(тіло) {
  const прогони = [];
  if (!Array.isArray(тіло.messages)) return {ключ: ключЗапиту(тіло), прогони};
  const повідомлення = тіло.messages.map(р => !Array.isArray(р?.content) ? р : {...р, content: р.content.map(б => {
    if (typeof б?.text !== 'string' || !б.text.includes('"saved_looks"')) return б;
    let хід;
    try { хід = JSON.parse(б.text); } catch (_) { return б; }
    if (!Array.isArray(хід?.saved_looks)) return б;
    const картки = хід.saved_looks.map(к => {
      const м = typeof к?.id === 'string' && ІД_ПЛИТКИ_ПРОГОНУ.exec(к.id);
      if (!м) return к;
      let н = прогони.indexOf(м[1]);
      if (н < 0) н = прогони.push(м[1]) - 1;
      return {...к, id: `прогін:${н}${м[2]}`};
    });
    if (!картки.some((к, н) => к !== хід.saved_looks[н])) return б;
    return {...б, text: JSON.stringify({...хід, saved_looks: картки})};
  })});
  return {ключ: ключЗапиту({...тіло, messages: повідомлення}), прогони};
}

/** Повертає обмежений список змінених полів і перших змінених рядків. */
function різницяЗапитів(до, після) {
  const зміни = [];
  /** Збирає різницю за шляхом до поля запиту. */
  function зіставити(було, стало, шлях) {
    if (зміни.length >= 8 || було === стало) return;
    if (було && стало && typeof було === 'object' && typeof стало === 'object' &&
        Array.isArray(було) === Array.isArray(стало)) {
      for (const ключ of new Set([...Object.keys(було), ...Object.keys(стало)]))
        зіставити(Object.hasOwn(було, ключ) ? було[ключ] : undefined,
          Object.hasOwn(стало, ключ) ? стало[ключ] : undefined, шлях ? `${шлях}.${ключ}` : ключ);
      return;
    }
    const старий = typeof було === 'string' ? було : JSON.stringify(було) ?? '∅';
    const новий = typeof стало === 'string' ? стало : JSON.stringify(стало) ?? '∅';
    const рядкиДо = старий.split(/\r?\n/), рядкиПісля = новий.split(/\r?\n/);
    let рядок = 0;
    while (рядок < рядкиДо.length && рядок < рядкиПісля.length && рядкиДо[рядок] === рядкиПісля[рядок]) рядок++;
    const з = рядкиДо[рядок] ?? '∅', на = рядкиПісля[рядок] ?? '∅';
    let символ = 0;
    while (символ < з.length && символ < на.length && з[символ] === на[символ]) символ++;
    const початок = Math.max(0, символ - 48);
    /** Обрізає довгий рядок довкола зміни та прибирає керівні символи. */
    function уривок(текст) {
      if (/^[A-Za-z0-9+/=]{256,}$|^data:/i.test(текст)) return '[дані]';
      return (початок ? '…' : '') + текст.slice(початок, початок + 144).replace(/\p{Cc}/gu, ' ') +
        (текст.length > початок + 144 ? '…' : '');
    }
    зміни.push({поле: шлях.slice(0, 144).replace(/\p{Cc}/gu, ' '), до: уривок(з), після: уривок(на)});
  }
  зіставити(до, після, '');
  return зміни;
}

function імТипу(тип) {
  return тип.replace(/[^\p{L}\d]+/gu, '_').slice(0, 40);
}

/* Скільки секунд міст відповідав у записі (необов'язкове поле `секунд`): `REPLAY_DELAY` у стенді тримає відповідь стільки ж,
   щоб паралельні кроки сторінки (тап схеми, збір, мовний шар) йшли в тому самому порядку, що в записаному проході. */
const СЕКУНДИ_ВІДПОВІДІ = new WeakMap();
function секундиВідповіді(відповідь) { return СЕКУНДИ_ВІДПОВІДІ.get(відповідь) || 0; }

// Номери подій спільні для запитів, відповідей і скасувань. Секунди тут нічого не вирішують.
class ЧергаЗапису {
  подія = 0;
  запитів = 0;

  почати(тека, тіло) {
    const номер = ++this.запитів, початок = ++this.подія, час = Date.now();
    return відповідь => записатиОбмін(тека, номер, тіло, відповідь,
      {початок, кінець: ++this.подія}, (Date.now() - час) / 1000);
  }
}

class ЗаписанийОбмін {
  constructor(тека) {
    this.тека = тека;
    this.взято = new Set();
    this.помилки = [];
    this.викликів = 0;
    this.доПісля = new Map();
    this.післяДо = new Map();
    this.записи = fs.readdirSync(тека).filter(ім => /^\d+\.json$/.test(ім)).sort().map(ім => {
      const запис = JSON.parse(fs.readFileSync(path.join(тека, ім), 'utf8'));
      if (запис.версія !== 1 || !запис.запит || !запис.відповідь ||
          (!(запис.порядок && запис.відповідь.обрив === true) &&
           (!Number.isInteger(запис.відповідь.status) || typeof запис.відповідь.body !== 'string')))
        throw new Error('Неповний запис обміну: ' + ім);
      return {...запис, ім, ...відбитокОбміну(запис.запит)};
    });
    if (!this.записи.length) throw new Error('Нема записів обміну: ' + тека);
    if (this.записи.some(з => з.порядок)) {
      const події = this.записи.flatMap(з => [з.порядок?.початок, з.порядок?.кінець]).sort((а, б) => а - б);
      if (події.some((п, і) => п !== і + 1) || this.записи.some(({порядок: п}, і, всі) =>
          п.початок >= п.кінець || (і && п.початок <= всі[і-1].порядок.початок)))
        throw new Error('Порушено порядок подій обміну');
      this.черга = [...this.записи].sort((а, б) => а.порядок.кінець - б.порядок.кінець);
      this.чекають = new Map();
    }
  }

  // Зберігаємо кількість стартів перед відповіддю. Паралельні запити можуть помінятися місцями.
  // Поки сторінка приймає її, нові запити можуть приходити без очікування кінця збору.
  віддати(тіло, надіслати) {
    if (this.помилки.length) throw new Error(this.помилки[0]);
    let запис;
    try { запис = this.взятиЗапис(тіло); }
    catch (збій) { this.зупинити(збій); throw збій; }
    return new Promise((так, ні) => {
      this.чекають.set(запис, {надіслати, так, ні});
      void this.віддавати();
    });
  }

  зупинити(збій) {
    clearTimeout(this.таймер);
    if (!this.помилки.includes(збій.message)) this.помилки.push(збій.message);
    for (const {ні} of this.чекають.values()) ні(збій);
    this.чекають.clear();
  }

  async віддавати() {
    if (this.віддаю) return;
    this.віддаю = true;
    clearTimeout(this.таймер);
    try {
      while (this.чекають.size) {
        const запис = this.черга[0];
        // До цієї події вже сталося стільки стартів, скільки подій мінус попередні відповіді.
        const віддано = this.записи.length - this.черга.length;
        const потрібно = запис.порядок.кінець - 1 - віддано;
        if (this.взято.size < потрібно || !this.чекають.has(запис)) {
          const бракує = this.чекають.has(запис) ? this.записи.find(з => !this.взято.has(з.ім)) : запис;
          this.таймер = setTimeout(() => this.зупинити(new Error('Не надійшов запит ' + бракує.ім)), 120000);
          return;
        }
        const {надіслати, так} = this.чекають.get(запис);
        await надіслати(this.відповідь(запис));
        this.черга.shift();
        this.чекають.delete(запис);
        так();
      }
    } catch (збій) { this.зупинити(збій); }
    finally { this.віддаю = false; }
  }

  взяти(тіло) {
    return this.відповідь(this.взятиЗапис(тіло));
  }

  взятиЗапис(тіло) {
    this.викликів++;
    const {ключ, прогони} = відбитокОбміну(тіло);
    const запис = this.записи.find(з => з.ключ === ключ && !this.взято.has(з.ім)
      && з.прогони.length === прогони.length && з.прогони.every((до, н) => {
        const після = прогони[н];
        return (this.доПісля.get(до) ?? після) === після && (this.післяДо.get(після) ?? до) === до;
      }));
    if (!запис) {
      const причина = 'запис застарів на виклику ' + this.викликів +
        ': Нема невзятої відповіді для запиту sha256=' + ключ;
      this.помилки.push(причина);
      throw Object.assign(new Error(причина), {code: 'REPLAY_STALE', виклик: this.викликів});
    }
    this.взято.add(запис.ім);
    for (const [н, до] of запис.прогони.entries()) {
      this.доПісля.set(до, прогони[н]);
      this.післяДо.set(прогони[н], до);
    }
    return запис;
  }

  відповідь(запис) {
    if (запис.відповідь.обрив) return запис.відповідь;
    // Інструмент `looks` використовує ід із відповіді, щоб відкрити плитку в поточній бібліотеці.
    const сире = запис.відповідь.body.replace(/(?<![\p{L}\p{N}_-])пр-[0-9a-z]{8,12}(?=#\d+(?![\p{L}\p{N}_-]))/gu,
      до => this.доПісля.get(до) ?? до);
    const відповідь = сире === запис.відповідь.body ? запис.відповідь : {...запис.відповідь, body: сире};
    const секунд = запис.секунд ?? відповідь.секунд;
    if (Number.isFinite(секунд) && секунд > 0) СЕКУНДИ_ВІДПОВІДІ.set(відповідь, секунд);
    return відповідь;
  }

  завершити() {
    if (this.чекають?.size) this.зупинити(new Error('Не всі відповіді дійшли до сторінки'));
    const лишилось = this.записи.filter(з => !this.взято.has(з.ім)).map(з => з.ім);
    if (лишилось.length || this.помилки.length) throw new Error(
      'Неповне відтворення: взято ' + this.взято.size + '/' + this.записи.length +
      '; невзято: ' + лишилось.join(', ') + '; помилки: ' + this.помилки.join('; '));
    return {взято: this.взято.size, записів: this.записи.length};
  }
}

class ТекстовіВідповіді {
  constructor(тека) {
    this.взято = new Set();
    this.помилки = [];
    const доповнення = path.join(тека, '..', 'доповнення');
    this.доповнення = fs.existsSync(доповнення) ? new ЗаписанийОбмін(доповнення) : null;
    this.точніПовтори = new Map();
    this.повторів = 0;
    const підготовка = spawnSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
      [path.join(__dirname, 'сумісність_записів.py'), path.join(тека, '..', 'вердикти.txt')],
      {encoding: 'utf8', windowsHide: true, timeout: 60000, maxBuffer: 32 * 1024 * 1024,
        env: {...process.env, PYTHONIOENCODING: 'utf-8'}});
    if (підготовка.status !== 0) throw new Error('Не підготовлено старий протокол: ' + (підготовка.stderr || підготовка.error));
    const сумісні = JSON.parse(підготовка.stdout);
    const лог = fs.readFileSync(path.join(тека, '..', 'лог.txt'), 'utf8');
    const стеля = new Set([...лог.matchAll(/↔ модель #(\d+) [^\n]*УПЕРЛОСЬ У СТЕЛЮ ВИВОДУ/g)].map(м => Number(м[1])));
    this.записи = fs.readdirSync(тека).filter(ім => /^seed\d+_\d+_.*\.txt$/.test(ім)).sort().map(ім => {
      const текст = fs.readFileSync(path.join(тека, ім), 'utf8').replace(/\r\n/g, '\n');
      const м = /^── ПРОМПТ \(\d+ симв\.\) ──\n([\s\S]*)\n\n── ВІДПОВІДЬ \([^\n]*HTTP (\d+)[^\n]*\) ──\n([\s\S]*)\n$/.exec(текст);
      if (!м) throw new Error('Не прочитано старий запис: ' + ім);
      const номер = Number(/^seed\d+_(\d+)_/.exec(ім)[1]);
      const статус = Number(м[2]);
      const ід = crypto.createHash('sha256').update(м[3]).digest('hex');
      const варіанти = сумісні[ід] || [];
      if (варіанти.length > 1) throw new Error('Неоднозначна архівна розмітка: ' + ім);
      const сумісний = варіанти[0];
      return {ім, тип: /^seed\d+_\d+_(.*)\.txt$/.exec(ім)[1],
        промпт: сумісний ? сумісний.промпт : м[1], перенумеровано: !!сумісний,
        сирий_промпт: м[1], сирий_текст: м[3],
        відповідь: {status: статус, contentType: 'application/json',
        body: JSON.stringify(статус === 200 ? {content: [{type: 'text', text: сумісний ? сумісний.відповідь : м[3]}],
          usage: {input_tokens: 0, output_tokens: 0}, stop_reason: стеля.has(номер) ? 'max_tokens' : 'end_turn'}
          : {error: {message: м[3]}})}};
    });
    if (!this.записи.length) throw new Error('Нема текстових відповідей: ' + тека);
  }

  взяти(тіло, промпт, тип) {
    const ключТіла = ключЗапиту(тіло);
    if (this.доповнення && this.доповнення.записи.some(з => з.ключ === ключТіла)) {
      console.log('   точний живий запис доповнення · sha256=' + ключТіла);
      return this.доповнення.взяти(тіло);
    }
    const ключ = ключЗапиту(промпт);
    if (this.точніПовтори.has(ключ)) {
      this.повторів++;
      console.log('   точний повтор того самого промпту · sha256=' + ключ);
      return this.точніПовтори.get(ключ);
    }
    const кандидати = this.записи.filter(з => з.тип === імТипу(тип) && !this.взято.has(з.ім));
    const зіставлення = spawnSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
      [path.join(__dirname, 'схожість_промптів.py')], {encoding: 'utf8', windowsHide: true, timeout: 30000,
        env: {...process.env, PYTHONIOENCODING: 'utf-8'},
        input: JSON.stringify({промпт, кандидати: кандидати.map(з => з.промпт)})});
    if (зіставлення.status !== 0) throw new Error('Не зіставлено промпти: ' + (зіставлення.stderr || зіставлення.error));
    const оцінки = JSON.parse(зіставлення.stdout);
    const запис = кандидати.map((з, і) => ({...з, схожість: оцінки[і]}))
      .sort((а, б) => б.схожість - а.схожість)[0];
    if (!запис) {
      const причина = 'Нема невзятої текстової відповіді; тип=' + тип + '; sha256=' + ключЗапиту(промпт);
      this.помилки.push(причина);
      throw new Error(причина);
    }
    this.взято.add(запис.ім);
    const перейменування = spawnSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
      [path.join(__dirname, 'сумісність_записів.py'), '--виклик'], {encoding: 'utf8', windowsHide: true, timeout: 60000,
        env: {...process.env, PYTHONIOENCODING: 'utf-8'}, maxBuffer: 32 * 1024 * 1024,
        input: JSON.stringify({було: запис.сирий_промпт, тепер: промпт, відповідь: запис.сирий_текст})});
    if (перейменування.status !== 0) throw new Error('Не зіставлено ключі: ' + (перейменування.stderr || перейменування.error));
    const відповідь = {...запис.відповідь};
    const тілоВідповіді = JSON.parse(відповідь.body);
    if (відповідь.status === 200) {
      тілоВідповіді.content[0].text = JSON.parse(перейменування.stdout);
      відповідь.body = JSON.stringify(тілоВідповіді);
    }
    this.точніПовтори.set(ключ, відповідь);
    console.log('   запис ' + запис.ім + ' · схожість промпту ' + запис.схожість.toFixed(4)
      + (запис.перенумеровано ? ' · нумерація з продукту, тексти незмінні' : ''));
    return відповідь;
  }

  завершити() {
    if (this.помилки.length) throw new Error(this.помилки.join('; '));
    const доповнення = this.доповнення && this.доповнення.завершити();
    return {взято: this.взято.size, записів: this.записи.length,
      ...(доповнення ? {доповнення} : {}),
      точних_повторів: this.повторів,
      невикористано: this.записи.filter(з => !this.взято.has(з.ім)).map(з => з.ім)};
  }
}

function записатиОбмін(тека, номер, запит, відповідь, порядок, секунд) {
  fs.mkdirSync(тека, {recursive: true});
  const файл = path.join(тека, String(номер).padStart(5, '0') + '.json');
  fs.writeFileSync(файл, JSON.stringify({версія: 1, запит, відповідь, порядок, секунд}, null, 1) + '\n', {flag: 'wx'});
}

module.exports = {ЧергаЗапису, секундиВідповіді, ЗаписанийОбмін, ТекстовіВідповіді, записатиОбмін, ключЗапиту, різницяЗапитів, імТипу};
