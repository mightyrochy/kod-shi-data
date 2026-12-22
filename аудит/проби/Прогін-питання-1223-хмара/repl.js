// Одна жива сторінка на сцену: команди (JS з `с`, `стор`, `Ш`) приходять POST-ом; кожна пишеться в хід.js сцени.
const http = require('http'), fs = require('fs'), path = require('path');
const Ш = require('/home/user/kod-shi-data/аудит/проби/Прогін-питання-1223-хмара/шов.js');
const [, , тека, порт, жінка] = process.argv;
(async () => {
  const с = await Ш.відкрити(тека);
  const ж = require('/home/user/kod-shi-data/аудит/проби/жінки/' + жінка + '.json');
  await Ш.познайомити(с, ж);
  console.log('ГОТОВА');
  const стор = с.стор;
  const F = Object.getPrototypeOf(async function(){}).constructor;
  http.createServer((q, r) => {
    let b = ''; q.on('data', d => b += d); q.on('end', async () => {
      let out;
      try {
        if (!q.url.includes('тихо')) fs.appendFileSync(path.join(тека, 'хід.js'), '/* ' + new Date().toISOString().slice(11, 19) + ' */\n' + b.trim() + '\n');
        const v = await new F('с', 'стор', 'Ш', 'fs', 'path', b)(с, стор, Ш, fs, path);
        с.записатиЖурнал();
        fs.writeFileSync(path.join(тека, 'консоль.txt'), с.консоль.join('\n'));
        out = typeof v === 'string' ? v : JSON.stringify(v, null, 1);
      } catch (e) { out = 'ПОМИЛКА: ' + String(e.stack || e).slice(0, 1500); }
      r.end((out ?? 'undefined') + '\n');
    });
  }).listen(+порт);
})().catch(e => { console.error(e); process.exit(1); });
