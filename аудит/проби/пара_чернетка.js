/* Збережений образ змінюється лише після явного збереження чернетки.
   Запуск: NODE_PATH=джерела/node_modules node аудит/проби/пара_чернетка.js <index.html> */
const assert = require('node:assert/strict'), fs = require('node:fs');
/* Без браузера: уповільнені читання й транзакції на вигаданих профілях.
   Запуск: node аудит/проби/пара_чернетка.js --profile-unit
   Той самий делегат кліку й дві вкладки зі спільним сховищем у JSDOM без мережі:
   NODE_PATH=джерела/node_modules node аудит/проби/пара_чернетка.js --profile-dom */
function стендПрофілів(момент, {наявнаЧернетка = false, зДругоїПлитки = false} = {}) {
  const vm = require('node:vm'), path = require('node:path');
  const код = ['та_сама_річ.js', 'дзеркало/rack.js']
    .map(ім => fs.readFileSync(path.join(__dirname, '../../джерела/показ', ім), 'utf8')).join('\n');
  const річ = профіль => ({id: 'piece', name: 'Річ ' + профіль, color: '#f0ede5', slot: 'top'});
  const новий = профіль => ({version: 1, closet: [], saved: [{id: 'saved', name: 'Комплект ' + профіль, things: [річ(профіль)]}],
    outfit: {name: '', side: 0, sets: [наявнаЧернетка ? [{id: 'draft-' + профіль}] : [],
      зДругоїПлитки ? [річ(профіль)] : []], id: ''}, compare: {}});
  const стани = {A: новий('A'), B: новий('B')}, початковий = structuredClone(стани);
  const черга = {}, записано = [], прочитано = [], екран = [], обробники = {}, події = {};
  const кнопка = (дія, значення) => ({dataset: {ux: дія, value: значення}});
  let профіль = 'A', підтвердження, вмістДіалогу, вмістРозділу;
  let розділ = зДругоїПлитки || наявнаЧернетка ? 'compose' : 'saved';
  const діалог = {open: false, addEventListener() {}};
  const форма = {id: 'rack-save-form', querySelector: () => null};
  const R = {activeProfile: () => профіль, currentExtra: () => розділ,
    register: (дія, fn) => { обробники[дія] = fn; },
    escape: x => String(x).replaceAll('"', '&quot;'), ik: () => '', tone: x => x,
    button: (дія, _, __, значення) => {
      if (дія === 'rack-confirm-edit') підтвердження = значення;
      return '';
    },
    money: String, pair: {occasionLabel: () => ''}, route: () => екран.push('library'),
    showExtra: (назва, _, body) => { розділ = назва; вмістРозділу = body; екран.push('screen'); },
    close: () => екран.push('close'),
    dialog: (title, body) => { вмістДіалогу = body; екран.push(title); }, say: () => екран.push('say')};
  const context = {window: {MirrorRoom: R, MirrorMaterial: {seal: () => ''}, MirrorIndex: {get: async () => null}},
    document: {addEventListener: (тип, fn) => { (події[тип] ||= []).push(fn); },
      getElementById: id => ({'mirror-sheet': діалог, 'rack-save-form': форма}[id] || null)},
    режимЕкрана: () => 'дзеркало',
    FormData: class {get(k) { return {name: 'Оновлений комплект', side: '0'}[k]; }}, URL, localStorage: {getItem: () => null},
    читатиКв: ключ => new Promise(done => {
      const id = ключ.at(-1); прочитано.push(id);
      const release = () => done(structuredClone(стани[id]));
      if (момент === 'читання' && !черга.read) черга.read = release; else release();
    }),
    дб: async () => ({transaction(_store, mode) {
      let aborted = false;
      const tx = {abort: () => { aborted = true; queueMicrotask(() => tx.onabort()); }, objectStore: () => ({
        get(ключ) {
          const id = ключ.at(-1);
          const req = {};
          const release = () => {
            req.result = structuredClone(стани[id]);
            req.onsuccess();
            if (mode === 'readonly' && req.result !== undefined && !aborted) tx.oncomplete();
          };
          if (mode === 'readonly') {
            прочитано.push(id);
            if (момент === 'читання' && !черга.read) черга.read = release; else queueMicrotask(release);
          } else if (момент === 'читання транзакції' && !черга.get) черга.get = release;
          else queueMicrotask(release);
          return req;
        },
        getKey(ключ) {
          const req = {result: Object.hasOwn(стани, ключ.at(-1)) ? ключ : undefined};
          queueMicrotask(() => {
            req.onsuccess();
            if (mode === 'readonly' && !aborted) tx.oncomplete();
          });
          return req;
        },
        put(value, ключ) {
          const id = ключ.at(-1); записано.push(id);
          const commit = () => { стани[id] = structuredClone(value); tx.oncomplete(); };
          if (момент === 'запис' && !черга.write) черга.write = commit; else queueMicrotask(commit);
        }
      })};
      return tx;
    }})};
  vm.runInNewContext(код, context);
  return {стати: id => { профіль = id; }, стани, початковий, черга, записано, прочитано, екран,
    натиснути: (дія, значення) => обробники[дія](значення, кнопка(дія, значення)),
    підтвердження: () => підтвердження,
    вмістДіалогу: () => вмістДіалогу,
    вмістРозділу: () => вмістРозділу,
    перечитати: id => context.читатиКв('дзеркало:речі:1:' + id),
    зберегти: () => {
      for (const fn of події.submit) fn({target: форма, preventDefault() {}});
    }};
}

const наступнийТакт = () => new Promise(resolve => setImmediate(resolve));

async function межаПрофілю() {
  const показ = стендПрофілів('без перемикання', {зДругоїПлитки: true});
  await показ.натиснути('compose', '');
  const плитка = показ.вмістРозділу().match(/data-ux="rack-edit" data-value="([^"]+)"/)[1].replaceAll('&quot;', '"');
  assert.equal(плитка, 'piece:' + JSON.stringify(['A', null, 'draft', 1, 0]));
  for (const [дія, значення] of [['rack-own', плитка], ['rack-anchor', плитка],
    ['rack-add', плитка], ['rack-edit-saved', 'saved']]) {
    for (const момент of ['читання', 'запис', 'без перемикання']) {
      const {стати, початковий, черга, записано, прочитано, екран, натиснути, перечитати, зберегти} =
        стендПрофілів(момент, {зДругоїПлитки: дія !== 'rack-edit-saved'});
      const wait = натиснути(дія, значення);
      if (момент === 'читання') {
        await наступнийТакт();
        assert.equal(typeof черга.read, 'function', дія + ': перше читання вже почалось');
        стати('B'); черга.read();
      }
      if (момент === 'запис') {
        await наступнийТакт();
        assert.equal(typeof черга.write, 'function', дія + ': транзакція вже почалась');
        стати('B'); черга.write();
      }
      await wait;
      assert.deepEqual(прочитано, дія === 'rack-edit-saved' && момент !== 'читання' ? ['A', 'A'] : ['A'],
        дія + ': читає лише початковий профіль');
      const уА = await перечитати('A');
      assert.deepEqual(await перечитати('B'), початковий.B, дія + ': інший профіль не змінено');
      const скасовано = момент === 'читання';
      assert.deepEqual(записано, скасовано ? [] : ['A'], дія + ': запис ізольований');
      assert.equal(екран.length > 0, момент === 'без перемикання', дія + ': екран іншого профілю не оновлено');
      if (скасовано) assert.deepEqual(уА, початковий.A);
      else {
        const запис = дія === 'rack-own' ? уА.closet[0] : уА.outfit.sets[0][0];
        assert.equal(запис.id, 'piece');
        assert.equal(запис.name, 'Річ A');
        const збережені = structuredClone(початковий.A.saved);
        assert.ok(запис.instanceId, дія + ': локальний ключ записано');
        if (дія === 'rack-edit-saved') {
          збережені[0].things[0].instanceId = запис.instanceId;
          assert.equal(уА.outfit.id, 'saved');
          assert.notEqual(уА.outfit.sets[0], уА.saved[0].things);
          assert.notEqual(уА.outfit.sets[0][0], уА.saved[0].things[0]);
          стати('A'); await натиснути('rack-save-outfit', ''); зберегти();
          await наступнийТакт();
          const після = await перечитати('A');
          assert.equal(після.saved.length, 1, 'збереження оновлює той самий запис');
          assert.equal(після.saved[0].id, 'saved');
          assert.equal(після.saved[0].name, 'Оновлений комплект');
          assert.deepEqual(після.saved[0].things, збережені[0].things);
          assert.equal(після.outfit.id, '');
          assert.deepEqual(await перечитати('B'), початковий.B);
          assert.deepEqual(записано, ['A', 'A']);
        }
        assert.deepEqual(уА.saved, збережені, дія + ': до явного збереження решту оригіналу не змінено');
      }
    }
  }
  console.log('Пара: межа профілю — 12/12 перевірок.');

  for (const [момент, крок] of [['читання транзакції', 'get'], ['запис', 'write']]) {
    const явне = стендПрофілів(момент, {наявнаЧернетка: true});
    await явне.натиснути('rack-save-outfit', '');
    явне.зберегти();
    await наступнийТакт();
    assert.equal(typeof явне.черга[крок], 'function', 'явне збереження вже почалося');
    явне.стати('B'); явне.черга[крок]();
    await наступнийТакт();
    const уА = await явне.перечитати('A');
    if (крок === 'get') {
      assert.deepEqual(уА, явне.початковий.A, 'перемикання до запису скасовує транзакцію');
    } else {
      assert.deepEqual(уА.saved[0].things, [{id: 'draft-A'}]);
      assert.equal(уА.saved[0].name, 'Оновлений комплект');
      assert.deepEqual(уА.outfit.sets, [[], []]);
    }
    assert.deepEqual(await явне.перечитати('B'), явне.початковий.B);
    assert.deepEqual(явне.записано, крок === 'get' ? [] : ['A']);
    assert.deepEqual(явне.екран, ['Зберегти образ']);
  }
  console.log('Пара: явне збереження — 2/2 при перемиканні під час транзакції.');

  const доПідтвердження = стендПрофілів('читання', {наявнаЧернетка: true});
  const очікування = доПідтвердження.натиснути('rack-edit-saved', 'saved');
  await наступнийТакт();
  доПідтвердження.стати('B'); доПідтвердження.черга.read();
  await очікування;
  assert.deepEqual(доПідтвердження.екран, [], 'Б не отримує діалог про чернетку А');
  assert.deepEqual(доПідтвердження.записано, []);
  assert.deepEqual(доПідтвердження.стани, доПідтвердження.початковий);

  const післяДіалогу = стендПрофілів('запис', {наявнаЧернетка: true});
  await післяДіалогу.натиснути('rack-edit-saved', 'saved');
  assert.deepEqual(післяДіалогу.екран, ['Замінити чернетку комплекту?']);
  const токен = післяДіалогу.підтвердження();
  assert.ok(токен);
  післяДіалогу.стати('B');
  const чужаЗгода = післяДіалогу.натиснути('rack-confirm-edit', токен);
  await наступнийТакт();
  assert.deepEqual(післяДіалогу.прочитано, ['A']);
  assert.deepEqual(післяДіалогу.записано, []);
  assert.deepEqual(післяДіалогу.стани, післяДіалогу.початковий);
  await чужаЗгода;
  післяДіалогу.стати('A');
  await післяДіалогу.натиснути('rack-edit-saved', 'saved');
  const стараЗгода = післяДіалогу.натиснути('rack-confirm-edit', токен);
  await наступнийТакт();
  assert.deepEqual(післяДіалогу.записано, [], 'діалог приймає лише власний токен');
  await стараЗгода;
  const згода = післяДіалогу.натиснути('rack-confirm-edit', післяДіалогу.підтвердження());
  await наступнийТакт();
  assert.equal(typeof післяДіалогу.черга.write, 'function');
  післяДіалогу.стати('B'); післяДіалогу.черга.write();
  await згода;
  assert.deepEqual(післяДіалогу.записано, ['A']);
  assert.deepEqual(післяДіалогу.екран, ['Замінити чернетку комплекту?', 'Замінити чернетку комплекту?']);
  assert.equal((await післяДіалогу.перечитати('A')).outfit.id, 'saved');
  assert.deepEqual(await післяДіалогу.перечитати('B'), післяДіалогу.початковий.B);

  const паралельнаЧернетка = стендПрофілів('читання');
  const заміна = паралельнаЧернетка.натиснути('rack-edit-saved', 'saved');
  await наступнийТакт();
  паралельнаЧернетка.черга.read();
  паралельнаЧернетка.стани.A.outfit.sets[0].push({id: 'нова-річ'});
  await заміна;
  assert.deepEqual(паралельнаЧернетка.записано, [], 'не замінює чернетку, що виникла після першого читання');
  assert.deepEqual(паралельнаЧернетка.стани.A.outfit.sets[0], [{id: 'нова-річ'}]);
  assert.deepEqual(паралельнаЧернетка.екран, ['Не вдалося виконати дію']);
  assert.match(паралельнаЧернетка.вмістДіалогу(), /Чернетка змінилася.*підтвердити заміну/);

  const післяПеремикання = стендПрофілів('читання транзакції', {наявнаЧернетка: true});
  await післяПеремикання.натиснути('rack-edit-saved', 'saved');
  післяПеремикання.стани.A.outfit.sets[0] = [];
  const застарілаЗгода = післяПеремикання.натиснути('rack-confirm-edit', післяПеремикання.підтвердження());
  await наступнийТакт();
  assert.equal(typeof післяПеремикання.черга.get, 'function');
  післяПеремикання.стати('B'); післяПеремикання.черга.get();
  await застарілаЗгода;
  assert.deepEqual(післяПеремикання.записано, []);
  assert.deepEqual((await післяПеремикання.перечитати('A')).outfit.sets, [[], []]);
  assert.deepEqual(await післяПеремикання.перечитати('B'), післяПеремикання.початковий.B);
  assert.deepEqual(післяПеремикання.екран, ['Замінити чернетку комплекту?'], 'Б не отримує повідомлення про конфлікт А');
  console.log('Пара: підтвердження належить початковому профілю, нова чернетка захищена.');
}

async function клікЗБібліотеки() {
  const path = require('node:path');
  const {JSDOM, VirtualConsole} = require('jsdom'), {IDBFactory, IDBKeyRange} = require('fake-indexeddb');
  const {підставитиШаблон, прочитатиДовідникJSON} = require('../../джерела/показ_шаблон.js');
  const джерела = path.resolve(__dirname, '../../джерела');
  const html = підставитиШаблон(path.join(джерела, 'показ.html'), {
    __МОДУЛІ_ПОКАЗУ__: '', __ЗБІРКА_ПОКАЗУ__: 'проба', __ВІДБИТОК__: 'проба',
    __ФІД_ПОКАЗУ__: '', __КАТАЛОГ_ПОКАЗУ__: '', __ДОВІДНИК_ПОКАЗУ__: прочитатиДовідникJSON(джерела),
    __ПРОМПТ_КОЛІР_ПОКАЗУ__: '', __ВИБІРКА_ПОКАЗУ__: '{}'
  });
  const сховище = new IDBFactory(), запити = [], помилки = [], вікна = [];
  const тихо = new VirtualConsole().on('jsdomError', помилка => помилки.push(помилка));
  const чекати = async (умова, мітка) => {
    const межа = Date.now() + 2000;
    while (Date.now() < межа) {
      const результат = await умова();
      if (результат) return результат;
      await new Promise(resolve => setTimeout(resolve, 10));
    }
    assert.fail(помилки[0]?.message || мітка);
  };
  const відкрити = async () => {
    const {window: w} = new JSDOM(html, {runScripts: 'dangerously', pretendToBeVisual: true,
      url: 'https://wardrobe.invalid/', virtualConsole: тихо,
      beforeParse(w) {
        w.indexedDB = сховище; w.IDBKeyRange = IDBKeyRange;
        w.fetch = async адреса => { запити.push(адреса); throw Error('Мережі у пробі немає.'); };
        w.XMLHttpRequest.prototype.send = () => { запити.push('XHR'); throw Error('Мережі у пробі немає.'); };
        w.scrollTo = () => {};
        w.HTMLElement.prototype.scrollIntoView = () => {};
        w.HTMLDialogElement.prototype.showModal = function () { this.open = true; };
        w.HTMLDialogElement.prototype.close = function () { this.open = false; };
      }});
    вікна.push(w);
    await чекати(() => w.MirrorRoom?.available(), 'показ не запустився');
    return w;
  };
  const ключ = профіль => 'дзеркало:речі:1:' + профіль;
  const кнопка = (w, селектор) => чекати(() => w.document.querySelector(селектор), 'немає ' + селектор);
  const натиснути = async (w, селектор) => (await кнопка(w, селектор)).click();
  const редагуватиЗбережене = async (w, id) => {
    w.MirrorRoom.route('бібліотека');
    await натиснути(w, '.rack-saved-card[data-value="' + id + '"] span');
    await натиснути(w, '[data-ux="rack-edit-saved"][data-value="' + id + '"]');
  };
  const дані = профіль => ({version: 1, closet: [], compare: {}, outfit: {name: '', id: '', side: 0, sets: [[], []]},
    saved: [{id: 'saved', name: 'Комплект ' + профіль, things: [{id: 'piece', name: 'Річ ' + профіль, slot: 'top'}]}]});
  try {
    const початкове = await відкрити();
    await початкове.писатиКв('профілі', [{ід: 'A', назва: 'Профіль А'}, {ід: 'B', назва: 'Профіль Б'}]);
    await початкове.писатиКв('активний', 'A');
    await початкове.писатиКв(ключ('A'), дані('A'));
    await початкове.писатиКв(ключ('B'), дані('B'));

    const w = await відкрити(), {document: d} = w;
    assert.equal(w.MirrorRoom.activeProfile(), 'A');
    w.MirrorRoom.route('бібліотека');
    await натиснути(w, '.rack-saved-card[data-value="saved"] span');
    const редагувати = await чекати(() => d.querySelector('[data-ux="rack-edit-saved"][data-value="saved"]'), 'клік не відкрив збережений образ');
    assert.equal(w.MirrorRoom.currentExtra(), 'saved');
    assert.equal(d.querySelector('#mirror-heading h1').textContent, 'Комплект A');
    редагувати.click();
    await натиснути(w, '[data-ux="rack-save-outfit"]');
    const форма = await чекати(() => d.querySelector('#rack-save-form'), 'немає форми явного збереження');
    const доЗапису = await w.читатиКв(ключ('A'));
    const очікувані = дані('A').saved;
    const ключРечі = доЗапису.saved[0].things[0].instanceId;
    assert.ok(ключРечі, 'стара локальна річ одержала ключ');
    очікувані[0].things[0].instanceId = ключРечі;
    assert.deepEqual(доЗапису.saved, очікувані, 'до збереження змінився лише ключ речі');
    assert.deepEqual(доЗапису, {...дані('A'), revision: доЗапису.revision, saved: очікувані,
      outfit: {id: 'saved', name: 'Комплект A', editSide: 0, side: 0, sets: [очікувані[0].things, []]}});
    assert.deepEqual(await w.читатиКв(ключ('B')), дані('B'));
    assert.equal(доЗапису.outfit.id, 'saved');
    форма.elements.name.value = 'Оновлений комплект А';
    форма.querySelector('button').click();
    await чекати(async () => (await w.читатиКв(ключ('A'))).saved[0].name === 'Оновлений комплект А', 'форма не зберегла образ');

    const після = await відкрити();
    const збережено = await після.читатиКв(ключ('A'));
    assert.equal(збережено.saved.length, 1);
    assert.equal(збережено.saved[0].id, 'saved');
    assert.equal(збережено.saved[0].name, 'Оновлений комплект А');
    assert.deepEqual(збережено.saved[0].things, очікувані[0].things);
    assert.equal(збережено.outfit.id, '');
    assert.deepEqual(await після.читатиКв(ключ('B')), дані('B'));
    await редагуватиЗбережене(після, 'saved');
    await чекати(() => після.MirrorRoom.currentExtra() === 'compose', 'повторне редагування не відкрило чернетку');
    const повторно = await після.читатиКв(ключ('A'));
    assert.deepEqual(повторно.saved, збережено.saved, 'повторне редагування зберігає всі поля і ключ');
    assert.deepEqual(повторно.outfit.sets, [очікувані[0].things, []]);
    assert.deepEqual(await після.читатиКв(ключ('B')), дані('B'));
    console.log('Пара: клік у бібліотеці, явне збереження та повторне відкриття сховища у JSDOM пройшли.');

    const річ = id => ({id, name: 'Річ ' + id, slot: 'top'});
    const синтетика = дані('A');
    синтетика.saved.push({id: 'інший', name: 'Інший образ', things: [річ('one'), річ('two')]});
    синтетика.outfit = {id: 'чернетка', name: 'Початкова чернетка', side: 0, sets: [[річ('one'), річ('two')], []]};
    const підтвердити = '#mirror-sheet[open] [data-ux="rack-confirm-edit"]';
    for (const зміна of ['інша чернетка', 'та сама чернетка', 'порожня чернетка']) {
      await початкове.писатиКв(ключ('A'), синтетика);
      const перша = await відкрити(), друга = await відкрити();
      await редагуватиЗбережене(перша, 'saved');
      const стараЗгода = await кнопка(перша, підтвердити);

      const новийІд = зміна === 'інша чернетка' ? 'інший' : зміна === 'порожня чернетка' ? '' : 'чернетка';
      if (зміна === 'інша чернетка') {
        await редагуватиЗбережене(друга, 'інший');
        await натиснути(друга, підтвердити);
      } else {
        друга.MirrorRoom.route('бібліотека');
        await натиснути(друга, '#mirror-saved-manual [data-ux="compose"]');
      }
      const видалити = async (id, решта) => {
        const плитка = await чекати(() => [...друга.document.querySelectorAll('#mirror-extras [data-ux="rack-edit"]')]
          .find(к => к.closest('section')?.querySelector('h2')?.textContent === 'Варіант 1'
            && к.querySelector('b')?.textContent === 'Річ ' + id), 'немає потрібної речі у варіанті 1');
        плитка.click();
        await натиснути(друга, '#mirror-sheet[open] [data-ux="rack-drop"]');
        await чекати(async () => (await друга.читатиКв(ключ('A'))).outfit.sets[0].length === решта, 'чернетка не змінилася');
      };
      await видалити('two', 1);
      if (зміна === 'порожня чернетка') await видалити('one', 0);
      const змінена = await друга.читатиКв(ключ('A'));
      assert.equal(змінена.outfit.id, новийІд);
      assert.equal(стараЗгода.closest('dialog').open, true);
      стараЗгода.click();
      const повідомлення = () => перша.document.querySelector('#mirror-sheet-title').textContent;
      await чекати(() => повідомлення() === 'Не вдалося виконати дію' || перша.MirrorRoom.currentExtra() === 'compose', 'стара згода не завершилася');
      assert.equal(перша.MirrorRoom.currentExtra(), '', зміна + ' лишається, екран повернувся до бібліотеки');
      assert.equal(перша.eval('режимЕкрана()'), 'бібліотека');
      assert.match(перша.document.querySelector('#mirror-sheet-content').textContent, /Дані змінилися.*Відкрий розділ ще раз/);
      const відновлена = await відкрити();
      assert.deepEqual(await відновлена.читатиКв(ключ('A')), змінена, зміна + ' переживає повторне відкриття');
      assert.deepEqual(await відновлена.читатиКв(ключ('B')), дані('B'));

      await редагуватиЗбережене(перша, 'saved');
      if (зміна !== 'порожня чернетка') await натиснути(перша, підтвердити);
      await чекати(() => перша.MirrorRoom.currentExtra() === 'compose', 'нова спроба не перейшла до редагування');
      const нова = await перша.читатиКв(ключ('A'));
      assert.equal(нова.outfit.id, 'saved');
      const очікуваніЗбережені = structuredClone(змінена.saved);
      const ключОснови = нова.saved[0].things[0].instanceId;
      assert.ok(ключОснови);
      очікуваніЗбережені[0].things[0].instanceId = ключОснови;
      assert.deepEqual(нова.saved, очікуваніЗбережені);
      assert.deepEqual(нова.outfit.sets, [очікуваніЗбережені[0].things, []]);
      assert.deepEqual(await перша.читатиКв(ключ('B')), дані('B'));
    }
    assert.deepEqual(помилки, []);
    assert.deepEqual(запити, []);
    console.log('Пара: дві вкладки — 3/3 застарілих згод відхилено, нове редагування працює.');
  } finally {
    for (const w of вікна) w.close();
  }
}

(async () => {
  if (process.argv[2] === '--profile-unit') return межаПрофілю();
  if (process.argv[2] === '--profile-dom') return клікЗБібліотеки();
  const {chromium} = require('playwright');
  const браузер = await chromium.launch({...(process.env.CHROMIUM ? {executablePath: process.env.CHROMIUM} : {}), args: ['--no-sandbox']});
  try {
    const стор = await браузер.newPage({viewport: {width: 390, height: 844}, reducedMotion: 'reduce'});
    const адреса = 'http://localhost/';
    await стор.route('**/*', р => р.request().url() === адреса
      ? р.fulfill({contentType: 'text/html; charset=utf-8', body: fs.readFileSync(process.argv[2])}) : р.abort());
    const відкрити = async () => { await стор.goto(адреса); await стор.waitForFunction(() => window.MirrorRoom?.available()); };
    const дія = (ключ, значення) => стор.locator('[data-ux="' + ключ + '"]' +
      (значення === undefined ? '' : '[data-value="' + значення + '"]') + ':visible').first().click();
    const дані = () => стор.evaluate(() => читатиКв('дзеркало:речі:1:' + АКТИВНИЙ));
    await відкрити();
    await стор.evaluate(() => {
      КОЛІР = {шкіра: '#f2d6c4', волосся: '#4a4644', очі: '#6b8cae'};
      for (const [поле, значення] of Object.entries({зріст: 167, плечі: 96, груди: 92, талія: 74, стегна: 100})) {
        записатиПолеПрофіляП(поле, значення);
      }
      показатиПрофіль();
    });
    /* зі знайомства — тією самою кнопкою, що й людина: стать названо, а мірки й кольори вже в профілі */
    await стор.evaluate(async () => { await обратиСтатьП('woman'); await записатиЗнайомствоП({тема: 'finish'}); });
    await стор.locator('.знай-відповідь button', {hasText: 'Куди збираюся'}).click();
    await стор.waitForFunction(() => ПРОФІЛЬ_СТВОРЕНО && document.documentElement.dataset.pairPage === 'occasion');
    await стор.click('#mirror-home');
    await стор.waitForFunction(() => document.documentElement.dataset.pairPage === 'mirror');
    await стор.evaluate(async () => {
      const речі = ['a', 'b', 'c'].map((id, i) => ({id, name: ['Сорочка', 'Спідниця', 'Штани'][i],
        color: '#f0ede5', price: null, image: '', url: '', shop: '', slot: i ? 'bottom' : 'top'}));
      await писатиКв('дзеркало:речі:1:' + АКТИВНИЙ, {version: 1, closet: речі,
        saved: [{id: 'saved', name: 'Збережений комплект', things: [речі[0]], worn: false, date: 1}],
        outfit: {name: '', side: 0, sets: [[], []], id: ''}, compare: {left: null, right: null, decision: ''}});
    });
    await відкрити();
    await дія('library'); await дія('rack-saved', 'saved'); await дія('rack-edit-saved', 'saved');
    await дія('rack-add-side', '0'); await дія('rack-set-own');
    await стор.locator('[data-ux="rack-item"]:visible').filter({hasText: 'Спідниця'}).click();
    await стор.locator('#mirror-sheet[open] [data-ux="rack-add"]').click();
    await стор.waitForFunction(async () => (await читатиКв('дзеркало:речі:1:' + АКТИВНИЙ)).outfit.sets[0].length === 2);
    let стан = await дані();
    assert.deepEqual(стан.saved[0].things.map(р => р.id), ['a'], 'додавання до чернетки не змінює збережене');
    await відкрити();
    стан = await дані();
    assert.deepEqual(стан.saved[0].things.map(р => р.id), ['a'], 'початковий образ цілий після перезавантаження');
    assert.deepEqual(стан.outfit.sets[0].map(р => р.id), ['a', 'b'], 'чернетка збережена окремо');
    await дія('compose');
    await стор.locator('[data-ux="rack-edit"]:visible').filter({hasText: 'Сорочка'}).click();
    await стор.locator('#mirror-sheet[open] [data-ux="rack-replace"]').click(); await дія('rack-set-own');
    await стор.locator('[data-ux="rack-item"]:visible').filter({hasText: 'Штани'}).click();
    await стор.locator('#mirror-sheet[open] [data-ux="rack-add"]').click(); await дія('rack-accept-replacement');
    await стор.waitForFunction(async () => (await читатиКв('дзеркало:речі:1:' + АКТИВНИЙ)).outfit.sets[0][0].id === 'c');
    стан = await дані();
    assert.deepEqual(стан.saved[0].things.map(р => р.id), ['a'], 'підтверджена заміна теж лишається в чернетці');
    await дія('rack-save-outfit');
    await стор.locator('#rack-save-form button').click();
    await стор.waitForFunction(async () => (await читатиКв('дзеркало:речі:1:' + АКТИВНИЙ)).outfit.id === '');
    await відкрити();
    стан = await дані();
    assert.equal(стан.saved.length, 1, 'оновлено той самий образ');
    assert.deepEqual(стан.saved[0].things.map(р => р.id), ['c', 'b'], 'лише збереження переносить зміни до образу');
    console.log('Пара: додавання, заміна, перезавантаження та явне збереження — пройдено.');
  } finally { await браузер.close(); }
})().catch(помилка => { console.error(помилка); process.exitCode = 1; });
