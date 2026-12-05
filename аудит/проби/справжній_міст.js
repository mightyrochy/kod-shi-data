/* MIST=spravzhnij — виклик СПРАВЖНЬОГО моста з хмарної сесії (наряд Н6, прохід 29.11). Стенд доти відповідав на шві моста
   заглушкою, `MODEL` (LM Studio) чи `ZHYVA` (`claude -p`); тут тіло, яке шле сторінка, іде на `lyusterko-mist` без змін
   і відповідь повертається сторінці як є (з картинками приміряння й заголовками `x-*`). Мережа — через проксі середовища,
   що сам підставляє токен моста; тому транспорт — `curl` (Node без `HTTPS_PROXY` напряму не ходить). Походження
   мосту — `https://mightyrochy.github.io` (без нього міст відмовляє 403 «походження не в списку»): стенд віддає зібрану сторінку з диска
   за походженням продукту, а міст чекає запит з цього походження. Повтору при помилці нема: статус і тіло йдуть сторінці й у журнал. */
const {spawn} = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path');
const ТИПОВА_АДРЕСА_МОСТА = 'https://lyusterko-mist.mighty-rochy.workers.dev/';
const АДРЕСА = process.env.MIST_URL || ТИПОВА_АДРЕСА_МОСТА;
const ПОХОДЖЕННЯ_ПРОДУКТУ = 'https://mightyrochy.github.io';
function черезСправжнійМіст(тіло, держак){
  return new Promise(рез => {
    const тека = fs.mkdtempSync(path.join(os.tmpdir(), 'міст-')), заг = path.join(тека, 'h'), відп = path.join(тека, 'b');
    const т0 = Date.now(), дані = Buffer.from(JSON.stringify(тіло), 'utf8');
    const п = spawn('curl', ['-sS', '-m', '900', '-X', 'POST', АДРЕСА, '-H', 'content-type: application/json',
      '-H', 'Origin: ' + ПОХОДЖЕННЯ_ПРОДУКТУ, '--data-binary', '@-', '-D', заг, '-o', відп, '-w', '%{http_code}'],
      {stdio: ['pipe', 'pipe', 'pipe']});
    let код = '', помилка = '';
    п.stdout.on('data', д => { код += д; });
    п.stderr.on('data', д => { помилка += д; });
    п.stdin.on('error', () => {});
    if (держак) держак.скасувати = () => { держак.обірвано_о = Date.now(); п.kill(); };
    п.on('close', вихід => {
      const читати = ф => { try { return fs.readFileSync(ф); } catch (_) { return Buffer.alloc(0); } };
      const тексти = читати(заг).toString('utf8').split(/\r?\n\r?\n/).filter(Boolean);
      const заголовки = {};
      for (const рядок of (тексти.at(-1) || '').split(/\r?\n/).slice(1)){
        const м = рядок.indexOf(':'); if (м > 0) заголовки[рядок.slice(0, м).trim().toLowerCase()] = рядок.slice(м + 1).trim();
      }
      /* curl завершився з помилкою (обрив тіла — 18, таймаут — 28, …): відповідь часткова, а `-w` усе одно друкує 200;
         такий виклик — 599 з кодом curl, а не успіх (зауваження Codex на #5072) */
      const збій = вихід !== 0, статус = збій ? 599 : (Number(код) || 599), сире = читати(відп).toString('utf8');
      fs.rmSync(тека, {recursive: true, force: true});
      рез({статус, сире: статус === 599 ? JSON.stringify({error: {message: 'curl, код ' + вихід + (збій && Number(код) ? ', HTTP ' + код + ' (відповідь часткова)' : '') + ': ' + помилка.trim().slice(0, 300)}}) : сире,
        заголовки, с: (Date.now() - т0) / 1000});
    });
    п.stdin.end(дані);
  });
}
module.exports = {ПОХОДЖЕННЯ_ПРОДУКТУ, ТИПОВА_АДРЕСА_МОСТА, черезСправжнійМіст};
