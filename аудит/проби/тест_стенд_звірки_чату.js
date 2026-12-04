/* Стенд-звірки-чинного-шляху: відтворюємо весь обмін #5239 з його власною збіркою.
   На вході саме профіль і слова жінки з README запису. Стенд не кличе модель. */
const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const path = require('node:path');

const [показ, pyodide] = process.argv.slice(2);
assert(показ && pyodide, 'Потрібні теки збірки #5239 і Pyodide');
const обміни = path.join(__dirname, 'міст-розмова-ядро-0312', 'VIDPOVIDI', 'обмін');
const прогін = spawnSync(process.execPath, [path.join(__dirname, 'рв6_стенд.js'),
  'http://127.0.0.1:8767', показ, pyodide, '3'], {
  env: {...process.env, MIST: 'spravzhnij', YADRO: '1', OTSINKA: '0', FOTO: '0', DO: 'kartky', SEED: '3',
    SCENA: 'ж3_мороз_зміна_з_чату', ZHINKA: path.join(__dirname, 'жінки', 'ж3.json'),
    CHAT_TEXT: 'на роботу в офіс, йду пішки 20 хвилин, надворі мінус вісім і сніг',
    REPLAY_EXCHANGE: обміни, REPLAY_DATE: '2026-12-03T16:10:00Z'},
  encoding: 'utf8', timeout: 240000,
});
process.stdout.write(прогін.stdout || '');
process.stderr.write(прогін.stderr || '');
if (прогін.error) throw прогін.error;
assert.equal(прогін.status, 0, 'Записаний прохід має завершитися без червоних звірок');
assert.match(прогін.stdout, /^ВІДТВОРЕННЯ: \{"взято":16,"записів":16\}$/m);
assert.match(прогін.stdout, /^  ✔ чат ядра: межа про підбори відповідає її словам$/m);
assert.match(прогін.stdout, /^  ✔ чат ядра: записана нагода показує уривок її слів$/m);
assert.match(прогін.stdout, /^  ✔ чат ядра: у прийнятій репліці стилістки не більше одного питання$/m);
assert.match(прогін.stdout, /^  ✔ збирання ядра: у запиті моделі та сама межа про підбори$/m);
const рядок = прогін.stdout.split('\n').find(р => р.startsWith('   ЧАТ ЯДРА · '));
assert(рядок, 'Є дані прийнятої репліки');
const чат = JSON.parse(рядок.slice('   ЧАТ ЯДРА · '.length));
assert.equal(чат.межа, null);
assert.equal(чат.нагода?.значення, 'work');
assert.equal(чат.нагода?.уривок, 'на роботу в офіс');
assert.equal(чат.потреба, 'case');
assert.equal(чат.питань, 0);
console.log('Стенд-звірки-чинного-шляху: 16 з 16 обмінів #5239, нагода й репліка прийняті');
