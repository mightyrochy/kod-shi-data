/* Наряд #6470: зламана форма відповіді моделі про факти за описом (`записЗаОписомП`, показ/мовний_шар.js) повертається
   тій самій моделі на один повтор із причиною — а не кінчається «не вдалося прочитати».
   Міст — справжній `міст_річ.річ_з_фото` (Python, по виклику на запит), модель — записані відповіді. Перевіряє: скільки
   разів кликнули модель, що вона побачила на повторі (той самий запит + рядок про форму), що вийшло, і що третьої
   спроби нема. Запуск (з кореня): node джерела/проби/запис_повтор_форми.js; код 1 — розбіжність.
   ДО правки: без повтору перший зламаний запис = збій `item_record_missing`, модель клікали раз. */
const fs = require('fs'), path = require('path'), vm = require('vm'), cp = require('child_process');
const src = path.resolve(__dirname, '..');
const c = vm.createContext({console, Date, МОДЕЛЬ_МОВИ_П: 'запис', ПАСПОРТ_П: null, ЧАТ_П: []});
vm.runInContext(fs.readFileSync(path.join(src, 'показ/мовний_шар.js'), 'utf8'), c);

const мостPython = (вхід) => {
  const р = cp.spawnSync('python3', ['-I', '-c',
    'import sys, json; sys.path.insert(0, "."); import міст_річ; print(міст_річ.річ_з_фото(json.loads(sys.stdin.read())))'],
    {cwd: src, input: JSON.stringify(вхід), encoding: 'utf8'});
  if (р.status) throw new Error(р.stderr);
  return JSON.parse(р.stdout);
};
const ОПИС = 'A plain black cotton shirt with long sleeves and a buttoned front.';
const ЦІЛА = JSON.stringify({code: {kind: 'shirt', sleeve_length: 'wrist', colour: [{shade: 'black'}], print: 'none',
                                   warmth: 'light'}, estimates: {warmth: 'light'}});
const ОБІРВАНА = ЦІЛА.slice(0, -2);
const ДРУГА = JSON.stringify({code: {print: 'none', shine: 'matte', surface: 'smooth', material: 'textile',
                                    construction: 'woven', details: 'none', fabric_type: 'plain', length: 'hip',
                                    metal_tone: 'none', thickness: 'thin', front_closure: 'single_breasted',
                                    colour_name: 'black'}});

async function прогін(відповіді){
  const виклики = [], запити = [];
  c.містП = async (_, вхід) => { запити.push(вхід); return мостPython(вхід); };
  c.модельМовиП = async (промпт) => { виклики.push(промпт); return відповіді.shift(); };
  const запис = {};
  let результат, збій = null;
  try{ результат = await c.записЗаОписомП(ОПИС, запис, 'top', undefined, undefined); }
  catch(е){ збій = String(е.message); }
  return {виклики, запити, запис, результат, збій};
}
const перевірки = [];
const ок = (назва, умова, деталь) => { перевірки.push([назва, !!умова, деталь]); };

(async () => {
  let р = await прогін([ЦІЛА, ДРУГА]);
  ок('ціла форма: перший виклик, повтору нема', р.запис.повтор_форми === undefined && р.виклики.length === 2 && !р.збій,
     [р.виклики.length, р.збій]);          // другий — дочитування полів, його ніхто не просив повторити

  р = await прогін([ОБІРВАНА, ЦІЛА, ДРУГА]);
  ок('обірвана відповідь: той самий запит ще раз із причиною', !р.збій && р.виклики.length === 3
     && р.виклики[1] === р.виклики[0] + '\nYour previous answer could not be read: ' + р.запис.повтор_форми[0].причина
        + '. Answer again with the same facts as one complete raw JSON object in the same form. Change no fact and add none.',
     [р.виклики.length, р.збій, р.запис.повтор_форми]);
  ок('повтор лагодить: запис має факти з повтору', р.результат && р.результат.code.kind === 'shirt', р.результат && р.результат.code.kind);

  р = await прогін([ОБІРВАНА, ОБІРВАНА, ЦІЛА]);
  ок('двічі зламана: два виклики, третього нема, збій названо', р.виклики.length === 2 && /^item_record_form: not JSON/.test(р.збій),
     [р.виклики.length, р.збій]);
  ок('двічі зламана: журнал має обидві спроби', (р.запис.повтор_форми || []).length === 2, р.запис.повтор_форми);

  р = await прогін(['вибачте, не можу', ЦІЛА, ДРУГА]);
  ок('проза без обʼєкта теж повертається', !р.збій && р.виклики.length === 3, [р.виклики.length, р.збій]);

  р = await прогін([ЦІЛА, ОБІРВАНА.slice(0, 20), ДРУГА]);
  const повторДочитування = (р.запис.дочитано || {}).повтор_форми || [];
  ок('дочитування: зламана форма — той самий запит за тими самими полями ще раз із причиною',
     !р.збій && р.виклики.length === 3 && повторДочитування.length === 1
     && р.виклики[2] === р.виклики[1] + '\nYour previous answer could not be read: ' + повторДочитування[0].причина
        + '. Answer again with the same facts as one complete raw JSON object in the same form. Change no fact and add none.'
     && р.виклики[1].includes('Answer only these fields'),
     [р.виклики.length, р.збій, повторДочитування]);
  ок('дочитування: повтор дописав поле', р.результат && р.результат.code.shine === 'matte', р.результат && р.результат.code.shine);

  р = await прогін([ЦІЛА, 'ні', 'ні']);
  ок('дочитування двічі зламане: перший запис лишається, причина в звіті, 3 виклики',
     !р.збій && р.виклики.length === 3 && /^item_record_form/.test((р.запис.дочитано || {}).причина || ''),
     [р.виклики.length, р.збій, р.запис.дочитано]);

  let поганих = 0;
  for (const [назва, добре, деталь] of перевірки){
    if (!добре) поганих++;
    console.log((добре ? 'ок   ' : 'ПОМИЛКА ') + назва + (добре ? '' : ' · ' + JSON.stringify(деталь)));
  }
  console.log('перевірок:', перевірки.length, '· розбіжностей:', поганих);
  process.exitCode = поганих ? 1 : 0;
})();
