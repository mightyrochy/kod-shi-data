/* node засіяти.js <дерево з накладеним стенд.patch> <тека сцени> <збірка> <кеш pyodide> <вихід> <стан.json>
   Збірка складає образи на записаних відповідях моделі, зберігає їх і сценарій; сховище браузера — у <стан.json>. */
const fs = require('fs'), path = require('path');
const [,, дерево, сцена, збірка, кеш, вихід, стан] = process.argv.map((а, і) => і < 2 ? а : path.resolve(а));
const п = require(path.join(дерево, 'аудит/проби/приймання_записів.js'));
fs.mkdirSync(path.join(вихід, 'знімки'), {recursive: true});
const с = {тека: сцена, обмін: path.join(сцена, 'VIDPOVIDI/обмін'), ...JSON.parse(fs.readFileSync(path.join(сцена, 'повтор.json')))};
for (const к of ['ZHYVA', 'ZHYVA_BIN', 'ZHYVA_EFFORT']) delete с.змінні[к];
Object.assign(с.змінні, {FOTO: '0', FOTO_RECHI: path.join(дерево, 'аудит/проби/фото_сцен/bluza.jpg')});
const середовище = {...п.середовищеСцени(с, вихід), STAN: стан, LOOSE: path.join(вихід, 'відповіді.txt'),
  ZAPYS: path.join(__dirname, 'запис_блузи.txt')};
process.exit(п.запуститиСтенд(збірка, кеш, с.сід, середовище, вихід).status ?? 1);
