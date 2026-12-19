/* Драйвер проходу «як тестувальниця» (наряд Прохід-через-міст-примірка-1218): похідний від драйвера проходу 21.11,
   але сторінка — ЗІБРАНИЙ index.html з main (з диска, під адресою публікації), запити й відповіді моста пишуться повністю
   (картинки base64 — лише розмір і sha256; картинка примірки — окремим файлом), примірка — не більше одного виклику.
   Запуск з кореня репозиторію (фоном, один процес):
     node аудит/проби/Прохід-через-міст-2026-11-21/скрипти/драйвер.js <тека-виходу> [ширина×висота]
   Сторінка — https://mightyrochy.github.io/kod-shi-data/index.html без підміни (index.html і Pyodide — з мережі).
   MIST=stub (типово) — виклики моста не йдуть далі браузера: відповідь 503 без провайдера (дослідження екранів, $0).
   MIST=real — сторінка кличе справжній міст; токен — заглушка tok-stub, справжній підставляє проксі.
   Команди — файли <тека>/черга/NNNN.json (одна дія): {"дія":"екран"|"тап"|"друк"|"файл"|"гортай"|"чекай"|"кадр"|"ключ"|"кінець", ...};
   відповідь — <тека>/черга/NNNN.відп.json, кадр — <тека>/знімки/NNNN.jpg. Кожен обмін із мостом — <тека>/обміни.jsonl. */
const fs = require('fs'), path = require('path');
const {chromium} = require('playwright');
const джерело = fs.readFileSync(path.resolve('аудит/проби/живий-як-людина-4/стенд/людина.js'), 'utf8');
const екран = eval('(' + джерело.slice(джерело.indexOf('async function екран('), джерело.indexOf('const {знімокРук')).trim() + ')');
const вихід = path.resolve(process.argv[2]); const [ш, в] = (process.argv[3] || '390x844').split(/[x×]/).map(Number);
const МІСТ_РЕЖИМ = process.env.MIST || 'stub';
const СТЕЛЯ = Number(process.env.STELYA || 0);   // >0 — після стількох справжніх викликів міст далі не кличеться (503 сторінці)
const черга = path.join(вихід, 'черга'), знімки = path.join(вихід, 'знімки');
for (const p of [черга, знімки]) fs.mkdirSync(p, {recursive: true});
const сон = n => new Promise(r => setTimeout(r, n));
const МІСТ = 'https://lyusterko-mist.mighty-rochy.workers.dev/';
const СТОРІНКА = 'https://mightyrochy.github.io/kod-shi-data/index.html';
const ЛОКАЛЬНА = path.resolve(process.env.INDEX || 'index.html');
const crypto = require('crypto');
let примірок = 0, спробПримірки = 0, номерОбміну = Number(process.env.START_NUM || 0), кроК = -1;
const ДОЗВІЛ = path.join(path.resolve(process.argv[2]), 'дозвіл_примірки.txt');   // файл кладе виконавець, коли заміну зроблено
let стор, активні = 0, останній = 0, справжніх = 0;
const журнал = т => fs.appendFileSync(path.join(вихід, 'журнал.txt'), new Date().toISOString() + ' ' + т + '\n');
async function спокій(межа_с = 900) {
  const т0 = Date.now();
  while (Date.now() - т0 < межа_с * 1000) {
    const думає = await стор.evaluate(() => {
      const т = document.getElementById('е-очікування'), п = document.getElementById('пал-стан');
      return !!((т && т.getBoundingClientRect().height > 0) ||
        (п && п.getBoundingClientRect().height > 0 && /^(Ще мить…|…)\s*$/.test(п.innerText)) ||
        Array.from(document.querySelectorAll('input,textarea')).some(x => x.disabled && x.getBoundingClientRect().height > 0) ||
        /Думаю…/.test(document.body.innerText));
    }).catch(() => true);
    if (!активні && !думає && Date.now() - останній >= 2500) return (Date.now() - т0) / 1000;
    await сон(1000);
  }
  return -1;
}
function оцінка(рядок, мітка) {
  const a = рядок.replace(/^\[\d+\] /, '').replace(/\s+/g, ' ').trim(), b = мітка.replace(/\s+/g, ' ').trim();
  if (a === b) return 3; if (a.startsWith(b)) return 2; if (a.includes(b)) return 1; return 0;
}
async function знайти(мітка) {
  for (let i = 0; i < 30; i++) {
    const ст = await екран(стор);
    const к = ст.елем.map(s => ({s, о: оцінка(s, мітка)})).filter(x => x.о).sort((a, b) => b.о - a.о);
    if (к.length) { const n = Number(к[0].s.match(/^\[(\d+)\]/)[1]); return {лок: стор.locator(`[data-люд="${n}"]`), мітка: к[0].s}; }
    const ключ = ст.прокрутка; await стор.mouse.move(ш / 2, в / 2); await стор.mouse.wheel(0, i < 15 ? 600 : -600); await сон(250);
    const ст2 = await екран(стор); if (ст2.прокрутка === ключ && i < 15) i = 14;
  }
  return null;
}

/* Картинки base64 у тілі запиту чи відповіді не пишуться: лишається тип, розмір і sha256 (картинку відповіді примірки
   — окремим файлом у теці `картинки/`). Усе інше — слово в слово. */
function сховатиКартинки(текст, номер, відповідь) {
  let о; try { о = JSON.parse(текст); } catch (_) { return текст; }
  let к = 0;
  (function хід(в) {
    if (Array.isArray(в)) return в.forEach(хід);
    if (!в || typeof в !== 'object') return;
    if (в.type === 'base64' && typeof в.data === 'string') {
      const буф = Buffer.from(в.data, 'base64'), хеш = crypto.createHash('sha256').update(буф).digest('hex');
      let файл = null;
      if (відповідь) { const роз = /png/.test(в.media_type || '') ? 'png' : /webp/.test(в.media_type || '') ? 'webp' : 'jpg';
        fs.mkdirSync(path.join(вихід, 'картинки'), {recursive: true}); файл = 'картинки/обмін' + String(номер).padStart(3, '0') + '_' + (++к) + '.' + роз;
        fs.writeFileSync(path.join(вихід, файл), буф); }
      в.data = '<base64 прибрано: ' + буф.length + ' байт, sha256 ' + хеш + (файл ? ', файл ' + файл : '') + '>';
      return;
    }
    Object.values(в).forEach(хід);
  })(о);
  return JSON.stringify(о);
}
async function головна() {
  const браузер = await chromium.launch({headless: true, proxy: process.env.HTTPS_PROXY ? {server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1'} : undefined});
  const телефон = ш < 600;
  const ctx = await браузер.newContext({viewport: {width: ш, height: в}, deviceScaleFactor: 1, isMobile: телефон, hasTouch: телефон, locale: 'uk-UA',
    timezoneId: 'Europe/Kyiv', ignoreHTTPSErrors: true, acceptDownloads: true,
    userAgent: телефон ? 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36' : undefined});
  стор = await ctx.newPage(); стор.setDefaultTimeout(15000);
  стор.on('console', m => { if (true) fs.appendFileSync(path.join(вихід, 'консоль.txt'), new Date().toISOString() + ' [' + m.type() + '] крок=' + кроК + ' ' + m.text().slice(0, 4000) + '\n'); });
  стор.on('pageerror', e => fs.appendFileSync(path.join(вихід, 'консоль.txt'), new Date().toISOString() + ' pageerror ' + String(e) + '\n'));
  стор.on('download', async d => { const ф = path.join(вихід, 'завантаження', d.suggestedFilename()); fs.mkdirSync(path.dirname(ф), {recursive: true}); await d.saveAs(ф); журнал('завантажено ' + ф); });
  стор.on('filechooser', () => {});
  стор.on('response', r => { if (r.request().resourceType() === 'document') журнал('документ ' + r.status() + ' ' + r.url() + ' last-modified=' + (r.headers()['last-modified'] || '')); });
  await стор.route(СТОРІНКА, route => route.fulfill({path: ЛОКАЛЬНА, contentType: 'text/html; charset=utf-8'}));
  await стор.route(u => u.origin + '/' === МІСТ, async route => {
    if (route.request().method() !== 'POST') return route.fallback();
    const тіло = route.request().postData() || '{}', початок = new Date().toISOString(), т0 = Date.now();
    let модельЗапиту = ''; try { модельЗапиту = JSON.parse(тіло).model || ''; } catch (_) {}
    const номер = ++номерОбміну, цеПримірка = /gpt-image|image/i.test(модельЗапиту);
    const запис = {номер, крок_черги: кроК, час: початок, запит: сховатиКартинки(тіло, номер)};
    /* запобіжники: примірка йде лише коли є файл дозволу й жодна ще не дійшла до постачальника зображень (відмова моста до
       постачальника, 422, не рахується: кредити не витрачено); усього справжніх викликів — не більше СТЕЛЯ */
    const бракДозволу = цеПримірка && (!fs.existsSync(ДОЗВІЛ) || примірок >= 1 || спробПримірки >= 14);
    if (МІСТ_РЕЖИМ !== 'real' || (СТЕЛЯ && справжніх >= СТЕЛЯ) || бракДозволу) {
      fs.appendFileSync(path.join(вихід, 'обміни.jsonl'), JSON.stringify({...запис, заглушка: true, причина: бракДозволу ? (примірок >= 1 ? 'друга примірка заборонена' : 'примірка ще не дозволена (заміну речі не зроблено) або перевищено 14 спроб до моста') : 'стеля/заглушка'}) + '\n');
      return route.fulfill({status: 503, contentType: 'application/json', body: JSON.stringify({error: {type: 'заглушка', message: 'stub: міст не кликано'}})});
    }
    активні++; справжніх++; останній = Date.now(); if (цеПримірка) спробПримірки++;
    try {
      const r = await route.fetch({timeout: 960000}); const body = await r.text(); const h = r.headers(), x = {};
      for (const n in h) if (/^x-|^retry-after|^anthropic-ratelimit|^content-type/.test(n)) x[n] = h[n];
      if (цеПримірка && (r.status() === 200 || x['x-cost-usd'])) примірок++;
      fs.appendFileSync(path.join(вихід, 'обміни.jsonl'), JSON.stringify({...запис, кінець: new Date().toISOString(), с: (Date.now() - т0) / 1000, статус: r.status(), заголовки: x, відповідь: сховатиКартинки(body, номер, true)}) + '\n');
      if (x['x-runs-left'] && x['x-runs-left'] !== 'n/a') { журнал('СТОП: x-runs-left=' + x['x-runs-left']); fs.writeFileSync(path.join(вихід, 'СТОП.txt'), 'x-runs-left=' + x['x-runs-left']); }
      await route.fulfill({response: r, body});
    } catch (e) {
      fs.appendFileSync(path.join(вихід, 'обміни.jsonl'), JSON.stringify({...запис, кінець: new Date().toISOString(), с: (Date.now() - т0) / 1000, помилка: String(e)}) + '\n');
      await route.fulfill({status: 502, body: JSON.stringify({error: {message: String(e)}})}).catch(() => {});
    } finally { активні--; останній = Date.now(); }
  });
  const адреса = СТОРІНКА + '#міст=' + МІСТ + '&т=tok-stub' + (process.env.HESH ? "&" + process.env.HESH : '');
  журнал('відкриваю ' + адреса + ' міст=' + МІСТ_РЕЖИМ + ' ' + ш + '×' + в);
  await стор.goto(адреса, {waitUntil: 'load', timeout: 300000}); await сон(5000); await спокій();
  /* RESTORE=<json> — стан IndexedDB «показ» з попереднього запуску ([[ключ, значення]] на сховище; фото — File з RESTORE_PHOTOS
     «префікс=шлях;…»): продовжити прохід з тим самим профілем і образами без повторних викликів моста. */
  if (process.env.RESTORE) {
    const стан = JSON.parse(fs.readFileSync(process.env.RESTORE, 'utf8')), фото = {};
    for (const п of (process.env.RESTORE_PHOTOS || '').split(';').filter(Boolean)) { const [пр, шл] = п.split('='); фото[пр] = {ім: path.basename(шл), b64: fs.readFileSync(шл).toString('base64')}; }
    журнал('відновлюю стан: ' + await стор.evaluate(([стан, фото]) => new Promise((res, rej) => {
      const r = indexedDB.open('показ'); r.onerror = () => rej(r.error);
      r.onsuccess = () => { const db = r.result, tx = db.transaction(Object.keys(стан), 'readwrite'); let n = 0;
        for (const [сх, пари] of Object.entries(стан)) for (const [к, з] of пари) {
          const пр = Object.keys(фото).find(p => String(к) === p);
          const зн = пр ? new File([Uint8Array.from(atob(фото[пр].b64), c => c.charCodeAt(0))], фото[пр].ім, {type: 'image/jpeg'}) : з;
          tx.objectStore(сх).put(зн, к); n++; }
        tx.oncomplete = () => res(n); tx.onerror = () => rej(tx.error); };
    }), [стан, фото]));
    await стор.reload({waitUntil: 'load', timeout: 300000}); await сон(5000); await спокій();
  }
  fs.writeFileSync(path.join(вихід, 'готово.txt'), new Date().toISOString());
  let n = 0;
  while (true) {
    const ім = String(n).padStart(4, '0'), ф = path.join(черга, ім + '.json');
    if (!fs.existsSync(ф)) { await сон(500); continue; }
    let к; try { к = JSON.parse(fs.readFileSync(ф, 'utf8')); } catch (e) { await сон(300); continue; }
    кроК = n; const відп = {n, к, початок: new Date().toISOString()};
    try {
      if (к.дія === 'тап' || к.дія === 'друк' || к.дія === 'файл') {
        const з = к.css ? {лок: стор.locator(к.css).first(), мітка: 'css ' + к.css} : await знайти(к.мітка); if (!з) throw new Error('нема елемента: ' + к.мітка); відп.знайдено = з.мітка;
        if (к.дія === 'тап') await з.лок.click({timeout: 15000});
        if (к.дія === 'друк') await з.лок.fill(к.текст);
        if (к.дія === 'файл') { const тип = await з.лок.evaluate(x => x.tagName + ':' + (x.type || ''));
          відп.тип = тип; if (/INPUT:file/.test(тип)) { await з.лок.setInputFiles(к.шляхи); відп.файлів = await з.лок.evaluate(x => x.files.length).catch(e => String(e)); } else { const [fc] = await Promise.all([стор.waitForEvent('filechooser', {timeout: 8000}), з.лок.click()]); await fc.setFiles(к.шляхи); } }
      } else if (к.дія === 'гортай') { await стор.mouse.move(ш / 2, в / 2); await стор.mouse.wheel(0, к.dy || 600); }
      else if (к.дія === 'ключ') { await стор.keyboard.press(к.ключ); }
      else if (к.дія === 'js') { відп.js = await стор.evaluate(к.код); }
      else if (к.дія === 'кінець') { fs.writeFileSync(path.join(черга, ім + '.відп.json'), JSON.stringify(відп)); break; }
      if (к.дія !== 'кадр' && к.дія !== 'екран') { await сон(к.пауза || 1200); }
      if (к.чекати !== false && к.дія !== 'екран') відп.чекав_с = await спокій(к.межа || 900);
    } catch (e) { відп.помилка = String(e).split('\n')[0]; }
    await стор.screenshot({path: path.join(знімки, ім + '.jpg'), type: 'jpeg', quality: 72, timeout: 0, fullPage: !!к.весь}).catch(() => {});
    const ст = await екран(стор); відп.кінець = new Date().toISOString(); відп.текст = ст.текст; відп.елем = ст.елем; відп.справжніх = справжніх;
    fs.writeFileSync(path.join(черга, ім + '.відп.json'), JSON.stringify(відп, null, 1));
    журнал(`${ім} ${к.дія} ${к.мітка || ''} ${відп.помилка || ''}`);
    n++;
  }
  await браузер.close();
}
головна().catch(e => { fs.writeFileSync(path.join(вихід, 'збій.txt'), String(e.stack)); console.error(e); process.exit(1); });
