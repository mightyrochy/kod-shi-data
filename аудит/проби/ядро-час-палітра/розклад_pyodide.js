/* Pyodide 0.26.4 під Node для `розклад.py` (наряд Ядро-час-палітра): тіло сторінки — в /показ, далі той самий файл.
   node розклад_pyodide.js <index.html> <тека pyodide> <входи.jsonl> <н> <вихід.json> */
const fs = require('fs'), path = require('path');
const [СТОРІНКА, ТЕКА_PYODIDE, ВХОДИ, Н, ВИХІД] = process.argv.slice(2);
const ПРИЛАДИ = path.resolve(__dirname, '..', '..', '..', 'джерела', 'прилади');
(async () => {
  const { loadPyodide } = require(path.resolve(ТЕКА_PYODIDE, 'pyodide.js'));
  const м = fs.readFileSync(СТОРІНКА, 'utf8').match(/МОДУЛІ_ПОКАЗУ\s*=\s*"([A-Za-z0-9+/=]+)"/);
  if (!м) throw new Error('у ' + СТОРІНКА + ' нема МОДУЛІ_ПОКАЗУ');
  const бін = Buffer.from(м[1], 'base64');
  const пд = await loadPyodide({ indexURL: path.resolve(ТЕКА_PYODIDE) + '/' });
  пд.unpackArchive(бін.buffer.slice(бін.byteOffset, бін.byteOffset + бін.byteLength), 'zip', { extractDir: '/показ' });
  for (const ф of ['знімок_мосту.py', 'сторож_таблиці.py', 'знімок_математика.py']) пд.FS.writeFile('/tmp/' + ф, fs.readFileSync(path.join(ПРИЛАДИ, ф)));
  пд.FS.writeFile('/tmp/розклад.py', fs.readFileSync(path.join(__dirname, 'розклад.py')));
  пд.FS.writeFile('/tmp/входи.jsonl', fs.readFileSync(ВХОДИ));
  const вих = await пд.runPythonAsync(
    'import sys, json\nsys.path.insert(0, "/tmp")\nimport знімок_мосту as З\nimport розклад as Р\nЗ.підготувати("/показ", None)\n' +
    'рядок, текст, основи = await Р.прогін(open("/tmp/входи.jsonl", encoding="utf-8").read(), ' + Number(Н) + ')\n' +
    'json.dumps([рядок, текст, Р.канон(основи)], ensure_ascii=False)\n');
  const [рядок, текст, основи] = JSON.parse(вих);
  fs.writeFileSync(ВИХІД, JSON.stringify(рядок, null, 1));
  fs.writeFileSync(ВИХІД + '.вихід.json', текст);
  fs.writeFileSync(ВИХІД + '.основи.json', основи);
  console.log(JSON.stringify(рядок));
})().catch(е => { console.error(е); process.exit(2); });
