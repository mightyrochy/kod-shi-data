const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs'), os = require('node:os'), path = require('node:path');
const {ЧергаЗапису, ЗаписанийОбмін} = require('./записаний_обмін.js');

const запит = text => ({messages: [{role: 'user', content: [{type: 'text', text}]}]});
const відповідь = text => ({status: 200, body: JSON.stringify(text)});
function запис(t) {
  const тека = fs.mkdtempSync(path.join(os.tmpdir(), 'черга-'));
  t.after(() => fs.rmSync(тека, {recursive: true, force: true}));
  const черга = new ЧергаЗапису();
  const почати = слово => черга.почати(тека, запит(слово));
  почати('Збери образ')(відповідь('Збираю'));
  const рука = почати('Перший збір');
  const розмова = почати('А взуття без підборів');
  розмова(відповідь('Міняю'));
  const інша = почати('Другий збір');
  рука({обрив: true});
  інша(відповідь('Готово'));
  return тека;
}

test('Розмова спиняє перший збір до відповіді руки. Повтор тричі, у тому числі повільна доставка', async t => {
  const тека = запис(t);
  for (let і = 0; і < 3; і++) {
    const обмін = new ЗаписанийОбмін(тека), події = [];
    const дати = слово => обмін.віддати(запит(слово), async в => {
      await new Promise(так => setImmediate(так));
      події.push(в.обрив ? 'Обрив' : JSON.parse(в.body));
    });
    await дати('Збери образ');
    const перша = дати('Перший збір');
    await new Promise(так => setImmediate(так));
    assert.deepEqual(події, ['Збираю']);
    await дати('А взуття без підборів');
    assert.deepEqual(події, ['Збираю', 'Міняю']);
    await Promise.all([перша, дати('Другий збір')]);
    assert.deepEqual(події, ['Збираю', 'Міняю', 'Обрив', 'Готово']);
    assert.deepEqual(обмін.завершити(), {взято: 4, записів: 4});
  }
});

test('Чужий зміст, загублена подія й незавершений запит дають збій', async t => {
  const тека = запис(t), обмін = new ЗаписанийОбмін(тека);
  const дати = слово => обмін.віддати(запит(слово), () => {});
  await дати('Збери образ');
  const очікує = дати('Перший збір');
  assert.throws(() => дати('Чужий збір'), {code: 'REPLAY_STALE'});
  await assert.rejects(очікує, {code: 'REPLAY_STALE'});
  assert.throws(() => обмін.завершити(), /Неповне відтворення/);
  const файл = path.join(тека, '00002.json'), рядок = JSON.parse(fs.readFileSync(файл));
  рядок.порядок.кінець = 1;
  fs.writeFileSync(файл, JSON.stringify(рядок));
  assert.throws(() => new ЗаписанийОбмін(тека), /Порушено порядок/);
});

test('Два однакові пакети повертаються в послідовності відповідей, не стартів', async t => {
  const тека = fs.mkdtempSync(path.join(os.tmpdir(), 'пакети-'));
  t.after(() => fs.rmSync(тека, {recursive: true, force: true}));
  const черга = new ЧергаЗапису(), тіло = запит('Збір');
  const а = черга.почати(тека, тіло), б = черга.почати(тека, тіло);
  б(відповідь(2)); а(відповідь(1));
  const обмін = new ЗаписанийОбмін(тека), слід = [];
  await Promise.all([1, 2].map(н => обмін.віддати(тіло, async в => {
    if (н === 2) await new Promise(так => setImmediate(так));
    слід.push([н, JSON.parse(в.body)]);
  })));
  assert.deepEqual(слід, [[2, 2], [1, 1]]);
  обмін.завершити();
});

test('Чотири місця: рука випереджає репліку, яка прийде тільки після першої відповіді', async t => {
  const тека = fs.mkdtempSync(path.join(os.tmpdir(), 'місця-'));
  t.after(() => fs.rmSync(тека, {recursive: true, force: true}));
  const черга = new ЧергаЗапису();
  const почати = слово => черга.почати(тека, запит(слово));
  const а = почати('1'), б = почати('2'), в = почати('3'), репліка = почати('Без підборів');
  а(відповідь('А'));
  const рука = почати('4');
  репліка(відповідь('Зміна')); б(відповідь('Б')); рука(відповідь('Г')); в(відповідь('В'));
  for (let і = 0; і < 3; і++) {
    const обмін = new ЗаписанийОбмін(тека), слід = [];
    t.after(() => обмін.зупинити(new Error('Кінець проби')));
    const дати = слово => обмін.віддати(запит(слово), р => слід.push([слово, JSON.parse(р.body)]));
    const перша = дати('1'), решта = ['2', '3', '4'].map(дати);
    await new Promise(так => setImmediate(так));
    assert.deepEqual(слід, [['1', 'А']]);
    await перша;
    await Promise.all([...решта, дати('Без підборів')]);
    assert.deepEqual(слід, [['1', 'А'], ['Без підборів', 'Зміна'], ['2', 'Б'], ['4', 'Г'], ['3', 'В']]);
    обмін.завершити();
  }
});

test('Є досить запитів, але немає запиту наступної відповіді', async t => {
  const обмін = new ЗаписанийОбмін(запис(t)), слід = [];
  const дати = слово => обмін.віддати(запит(слово), р => слід.push(р.body));
  await дати('Збери образ');
  const чекають = [дати('Перший збір'), дати('Другий збір')];
  assert.equal(слід.length, 1);
  assert.throws(() => обмін.завершити(), /Неповне відтворення/);
  await Promise.all(чекають.map(п => assert.rejects(п, /Не всі відповіді/)));
});
