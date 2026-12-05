/* Перевіряє відмови replay на зайвому, пропущеному та зміненому виклику моделі. */
const assert = require('node:assert/strict');
const fs = require('fs'), os = require('os'), path = require('path');
const {ЗаписанийОбмін, ТекстовіВідповіді, записатиОбмін, секундиВідповіді} = require('./записаний_обмін.js');
const тека = fs.mkdtempSync(path.join(os.tmpdir(), 'replay-'));
try {
  const запит = {model: 'запис', messages: [{role: 'user', content: [{type: 'text', text: 'слова'}]}]};
  const відповідь = {status: 200, contentType: 'application/json', headers: {'x-model': 'жива'},
    body: JSON.stringify({content: [{type: 'text', text: 'відповідь'}], stop_reason: 'max_tokens'})};
  записатиОбмін(тека, 1, запит, відповідь);
  let replay = new ЗаписанийОбмін(тека);
  assert.throws(() => replay.завершити(), /Неповне відтворення/);
  replay = new ЗаписанийОбмін(тека);
  assert.deepEqual(replay.взяти({...запит, model: 'запис'}), відповідь);
  assert.deepEqual(replay.завершити(), {взято: 1, записів: 1});
  assert.throws(() => replay.взяти(запит), /Нема невзятої відповіді/);
  assert.throws(() => replay.завершити(), /Неповне відтворення/);
  replay = new ЗаписанийОбмін(тека);
  assert.throws(() => replay.взяти({...запит, messages: []}), /Нема невзятої відповіді/);
  assert.throws(() => записатиОбмін(тека, 1, запит, відповідь), /EEXIST/);
  const плитки = path.join(тека, 'плитки');
  const старий = 'пр-mx7idsn50005', поточний = 'пр-mx6sho2k0005', інший = 'пр-mx6shlt10005';
  const хід = (ід, слова, позиція = 1, назва = 'Офіс') => ({...запит, messages: [{role: 'user', content: [{type: 'text', text: JSON.stringify({
    her_new_message: слова, saved_looks: [{id: ід + '#0', title: назва}, {id: ід + '#' + позиція, title: 'Дощ'}],
  })}]}]});
  const відкриття = {...відповідь, body: JSON.stringify({tool: {name: 'looks', args: {id: старий + '#0'}}}), секунд: 2};
  записатиОбмін(плитки, 1, хід(старий, 'Відкрий'), відкриття);
  записатиОбмін(плитки, 2, хід(старий, 'Закрий'), відповідь);
  replay = new ЗаписанийОбмін(плитки);
  const відкрило = replay.взяти(хід(поточний, 'Відкрий'));
  assert.equal(JSON.parse(відкрило.body).tool.args.id, поточний + '#0');
  assert.equal(секундиВідповіді(відкрило), 2);
  assert.deepEqual(replay.взяти(хід(поточний, 'Закрий')), відповідь);
  assert.deepEqual(replay.завершити(), {взято: 2, записів: 2});
  for (const змінений of [хід(поточний, 'Інакше'), хід(поточний, 'Відкрий', 2), хід(поточний, 'Відкрий', 1, 'Театр')])
    assert.throws(() => new ЗаписанийОбмін(плитки).взяти(змінений), {code: 'REPLAY_STALE'});
  replay = new ЗаписанийОбмін(плитки);
  replay.взяти(хід(поточний, 'Відкрий'));
  assert.throws(() => replay.взяти(хід(інший, 'Закрий')), {code: 'REPLAY_STALE'});
  const архів = path.join(тека, 'архів'), тексти = path.join(архів, 'VIDPOVIDI');
  fs.mkdirSync(тексти, {recursive: true});
  fs.writeFileSync(path.join(архів, 'лог.txt'), '');
  fs.writeFileSync(path.join(тексти, 'seed3_01_архів.txt'),
    '── ПРОМПТ (5 симв.) ──\nархів\n\n── ВІДПОВІДЬ (5 симв., 0 с, HTTP 200) ──\nархів\n');
  записатиОбмін(path.join(архів, 'доповнення'), 1, запит, відповідь);
  let доповнений = new ТекстовіВідповіді(тексти);
  assert.throws(() => доповнений.завершити(), /Неповне відтворення/);
  assert.deepEqual(доповнений.взяти(запит, 'новий промпт', 'новий тип'), відповідь);
  assert.equal(доповнений.завершити().взято, 0, 'доповнення не видається за старий запис');
  assert.throws(() => доповнений.взяти(запит, 'новий промпт', 'новий тип'), /Нема невзятої відповіді/);
  доповнений = new ТекстовіВідповіді(тексти);
  assert.throws(() => доповнений.взяти({...запит, messages: []}, 'новий промпт', 'новий тип'), /Нема невзятої текстової відповіді/);
  console.log('✔ точний обмін; обрізання; пропущений, зайвий і змінений виклик; захист запису');
  console.log('✔ ід плитки збереженого образу: відповідь відкриває поточну плитку, змінений зміст не підмінено');
  console.log('✔ живе доповнення: точний запит, окремий облік, відмова на невикористаному та зміненому обміні');
} finally {
  assert.equal(path.dirname(path.resolve(тека)), path.resolve(os.tmpdir()));
  fs.rmSync(тека, {recursive: true, force: true});
}
