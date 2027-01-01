/* #7811 має шлях від знайомства до збереженого образу. Той самий набір входів для запису й точного повтору. */
const fs = require('node:fs');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const {середовищеСцени, запуститиСтенд} = require('../приймання_записів.js');

function json(файл){ return JSON.parse(fs.readFileSync(файл, 'utf8')); }

function вхід(тека, особа){
  const день = json(path.join(тека, особа.ід, 'день.json'));
  const змінні = {
    ZHINKA: path.join(тека, особа.ід, день.знайомство), CHAT_TEXT: день.розмова[0],
    DEN_7813: path.join(тека, особа.ід),
    OTSINKA_FOTO: особа.оцінити.map(ф => path.join(тека, ф)).join(','), OTSINKA_PYTANNIA: день.оцінка,
    ROZMOVA_HODY: JSON.stringify([...день.розмова.slice(1), день.кольори.слова ?? день.кольори]), ZAMINA_RUK: '1', OTSINKA: '0'
  };
  if (особа.портрет) змінні.PORTRET = path.join(__dirname, особа.портрет);
  if (особа.повний_зріст) змінні.FOTO_ZRIST_PROFIL = path.join(__dirname, особа.повний_зріст);
  return змінні;
}

function вибрати(усі, група){
  if (!група) return усі;
  const пара = усі.filter(о => о.пара);
  if (пара.length !== 2) throw Error('Підготуй план із парою заново');
  if (група === '--пара') return пара;
  if (група === '--решта' && усі.length === 24) return усі.filter(о => !о.пара);
  throw Error('Потрібна --пара або --решта повної хвилі');
}

function прогін(режим, група, тека, збірка, кеш, вихід, записи, ...зайве){
  if (!['запис', 'повтор'].includes(режим) || !вихід || (режим === 'повтор') !== !!записи || зайве.length)
    throw Error('прогін.js запис|повтор [--пара|--решта] <підготовлені дні> <сайт> <Pyodide> <нова тека результату> [тека запису]');
  const усі = json(path.join(тека, 'план.json'));
  const план = вибрати(усі, група);
  if (режим === 'запис' && група === '--решта'){
    for (const о of вибрати(усі, '--пара')){
      const початок = json(path.join(вихід, о.ід, 'початок.json'));
      if (початок.сід !== о.сід || !fs.readdirSync(path.join(вихід, о.ід, 'VIDPOVIDI', 'обмін')).length)
        throw Error('Немає запису пари цієї хвилі');
    }
    if (план.some(о => fs.existsSync(path.join(вихід, о.ід)))) throw Error('Решту вже почали записувати');
  } else if (fs.existsSync(вихід)) throw Error('Тека результату вже існує');
  if (!fs.existsSync(path.join(збірка, 'index.html')) || !fs.statSync(кеш).isDirectory())
    throw Error('Перевір збірку і теку Pyodide');
  // До першого виклику перевірити всю вибрану групу, навіть коли бракує тільки останньої фотографії.
  for (const особа of план){
    const дані = вхід(тека, особа);
    json(дані.ZHINKA);
    for (const файл of [дані.PORTRET, дані.FOTO_ZRIST_PROFIL]) if (файл) fs.accessSync(файл, fs.constants.R_OK);
    const шафа = json(path.join(тека, особа.ід, 'шафа.json'));
    const фото = new Set();
    for (const р of шафа.closet){
      const файл = path.join(тека, р.фото);
      const jpeg = fs.readFileSync(файл);
      if (jpeg[0] !== 255 || jpeg[1] !== 216) throw Error('Потрібне JPEG фото ' + файл);
      фото.add(jpeg.toString('base64'));
    }
    if (фото.size < 2) throw Error('У шафі копії одного фото ' + особа.ід);
    if (!особа.оцінити.length || !особа.оцінити.every(ф => шафа.closet.some(р => р.фото === ф)))
      throw Error('Фотографій образу немає у шафі ' + особа.ід);
  }
  let збоїв = 0;
  for (const особа of план){
    const шлях = path.join(вихід, особа.ід), змінні = вхід(тека, особа);
    const обмін = записи && path.join(записи, особа.ід, 'VIDPOVIDI', 'обмін');
    if (режим === 'повтор' && !fs.existsSync(обмін)){
      console.error(особа.ід, 'немає точного обміну', обмін);
      збоїв++;
      continue;
    }
    fs.mkdirSync(шлях, {recursive: true});
    const env = середовищеСцени({змінні, обмін}, шлях);
    let результат;
    if (режим === 'повтор'){
      const початок = json(path.join(записи, особа.ід, 'початок.json'));
      if (початок.сід != null && початок.сід !== особа.сід) throw Error('Запис з іншої хвилі ' + особа.ід);
      env.REPLAY_DATE = початок.дата;
      результат = запуститиСтенд(збірка, кеш, особа.сід, env, шлях);
    } else {
      delete env.REPLAY_RECORDINGS;
      Object.assign(env, {ZHYVA: 'sonnet', ZHYVA_EFFORT: 'low', VIDPOVIDI: path.join(шлях, 'VIDPOVIDI')});
      fs.writeFileSync(path.join(шлях, 'початок.json'),
        JSON.stringify({сід: особа.сід, дата: new Date().toISOString()}), {flag:'wx'});
      const лог = fs.openSync(path.join(шлях, 'лог.txt'), 'wx');
      try {
        результат = spawnSync(process.execPath, ['аудит/проби/рв6_стенд.js', 'http://127.0.0.1:8765',
          збірка, кеш, String(особа.сід)], {cwd: path.resolve(__dirname, '../../..'), env,
          stdio: ['ignore', лог, лог], timeout: 3600000});
      } finally { fs.closeSync(лог); }
    }
    if (результат.status !== 0) збоїв++;
    console.log(особа.ід, 'день до збереженого образу', результат.error?.message || результат.status);
  }
  return збоїв ? 1 : 0;
}

if (require.main === module){
  const [режим, ...шляхи] = process.argv.slice(2);
  const група = шляхи[0]?.startsWith('--') ? шляхи.shift() : null;
  process.exitCode = прогін(режим, група, ...шляхи.map(п => path.resolve(п)));
}
module.exports = {вхід, вибрати};
