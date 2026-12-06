/* Pyodide 0.26.4 під Node: час `фід_каталог.база_прогону` на тілі сторінки і купа wasm (крок області каталогу, #5364).
   node база_pyodide.js <index.html> <тека pyodide>
   Тіло сторінки — в /показ, як `розклад_pyodide.js`; виклик — той самий, що `ядро/протокол._каталог`.
   Без tracemalloc: він сам подвоює і час, і купу. */
const fs = require('fs'), path = require('path');
const [СТОРІНКА, ТЕКА_PYODIDE] = process.argv.slice(2);
const ПРИЛАДИ = path.resolve(__dirname, '..', '..', '..', 'джерела', 'прилади');
(async () => {
  const { loadPyodide } = require(path.resolve(ТЕКА_PYODIDE, 'pyodide.js'));
  const м = fs.readFileSync(СТОРІНКА, 'utf8').match(/МОДУЛІ_ПОКАЗУ\s*=\s*"([A-Za-z0-9+/=]+)"/);
  if (!м) throw new Error('у ' + СТОРІНКА + ' нема МОДУЛІ_ПОКАЗУ');
  const бін = Buffer.from(м[1], 'base64');
  const пд = await loadPyodide({ indexURL: path.resolve(ТЕКА_PYODIDE) + '/' });
  пд.unpackArchive(бін.buffer.slice(бін.byteOffset, бін.byteOffset + бін.byteLength), 'zip', { extractDir: '/показ' });
  for (const ф of ['знімок_мосту.py', 'сторож_таблиці.py', 'знімок_математика.py']) пд.FS.writeFile('/tmp/' + ф, fs.readFileSync(path.join(ПРИЛАДИ, ф)));
  const купа0 = пд._module.HEAP8.length;
  const вих = await пд.runPythonAsync(`
import sys, json, time
sys.path.insert(0, "/tmp")
import знімок_мосту as З
З.підготувати("/показ", None)
import фід_каталог as Ф
t0 = time.perf_counter()
б = Ф.база_прогону("каталог_brief.xml", ліміт_фото=0, кеш="кеш.json")
t1 = time.perf_counter()
Ф.база_прогону("каталог_brief.xml", ліміт_фото=0, кеш="кеш.json")
t2 = time.perf_counter()
json.dumps({"рядків": len(б["каталог"]), "перший_с": round(t1 - t0, 2), "другий_с": round(t2 - t1, 3),
            "збагачення_розібрано": "фід_збагачення" in sys.modules and bool(sys.modules["фід_збагачення"].ЗБАГАЧЕННЯ_КЕШ)})
`);
  const р = JSON.parse(вих);
  р.купа_мб = [Math.round(купа0 / 2 ** 20), Math.round(пд._module.HEAP8.length / 2 ** 20)];
  console.log(JSON.stringify(р));
})().catch(е => { console.error(е); process.exit(2); });
