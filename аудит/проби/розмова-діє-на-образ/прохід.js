/* Прохід мірила (а) наряду «Розмова-діє-на-образ» через справжній міст на моделі сторінки: одне збирання «офіс, пішки
   20 хв, −8, сніг», три репліки після образів і картка «театр… таксі, підбор до 5 см» без збирання.
   Запуск з кореня: STOR=<тека збірки з index.html> PYODIDE=/tmp/pyodide NODE_PATH=/opt/node-tools/node_modules \
     node аудит/проби/розмова-діє-на-образ/прохід.js <тека-результату>
   Інфраструктура — `Живий-через-міст/стенд/повтор_міст.js` (маршрути сайту й моста, профіль через «Інший шлях до
   кольорів»), слова — з мірила наряду. Повні обміни моста — у <тека>/службове/обміни.jsonl (у git — лише usage). */
const fs = require('fs'), path = require('path');
const {chromium} = require('playwright');
const {знайомствоПовтору, зібратиВПовторі} = require('../повтор_дій.js');
const {станЗбору} = require('../потік_стенда.js');
const джерело = fs.readFileSync(path.join(__dirname, '../живий-як-людина-4/стенд/людина.js'), 'utf8');
const екран = eval('(' + джерело.slice(джерело.indexOf('async function екран('), джерело.indexOf('const {знімокРук')).trim() + ')');
const тека = path.resolve(process.argv[2]), службове = path.join(тека, 'службове'), знімки = path.join(тека, 'знімки');
for (const p of [тека, службове, знімки]) fs.mkdirSync(p, {recursive: true});
const сон = n => new Promise(r => setTimeout(r, n));
const хід = т => { fs.appendFileSync(path.join(тека, 'хід.md'), т + '\n'); console.log(т.slice(0, 300)); };
let стор, крок = 0, активні = 0, останній = 0, викликів = 0;

async function кадр(опис){
  крок++; const ім = String(крок).padStart(3, '0') + '.jpg';
  await стор.screenshot({path: path.join(знімки, ім), type: 'jpeg', quality: 70, timeout: 0});
  const с = await екран(стор);
  хід(`\n### ${крок} · ${new Date().toISOString()} · \`знімки/${ім}\`\n- ${опис}\n- на екрані: ${с.текст.replace(/\n/g, ' / ').slice(0, 1500)}`);
  return с;
}
async function спокій(мін = 1500){
  const т0 = Date.now();
  while (true){
    const думає = await стор.evaluate(() => /Думаю…/.test(document.body.innerText)
      || (typeof ЗБИРАННЯ_ЗАЙНЯТО_П !== 'undefined' && ЗБИРАННЯ_ЗАЙНЯТО_П)
      || (typeof СТАН_РОЗМОВИ_П !== 'undefined' && !!СТАН_РОЗМОВИ_П.хід));
    if (!активні && !думає && Date.now() - останній >= мін) break;
    if (Date.now() - т0 > 600000) { хід('- спокій: 10 хв без тиші — іду далі'); break; }
    await сон(1500);
  }
}
/* Стан образів: позиція → рука й речі (ід, слот, назва); межі під образом; яку картку видно. */
const образи = () => стор.evaluate(() => ({
  видно: Екран.стан.образ?.поз ?? null, режим: Екран.стан.режим,
  межі: (document.getElementById('обр-межі') || {}).innerText || '',
  випадок: (document.getElementById('обр-випадок') || {}).innerText || '',
  картки: (П?.картки || []).map((к, поз) => к ? {поз, рука: к.рука, збій: !!к.збій,
    речі: (к.речі || []).map(р => ({id: String(р.id), слот: р.слот, назва: р.назва}))} : null)}));
const чат = () => стор.evaluate(() => ЧАТ_П.map(р => ({хто: р.хто, текст: String(р.текст || ''),
  інструмент: р.інструмент ? Object.keys(р.інструмент) : undefined})));
const картка = () => стор.evaluate(() => ({ядро: typeof картаСценаріюЯдраП === 'function' ? картаСценаріюЯдраП() : null,
  записане: (document.getElementById('сц-записане') || {}).innerText || ''}));

async function сказати(текст){
  const поле = await знайомствоПовтору(стор, 'поле для тексту: підказка: Напиши, як подрузі');
  const ввід = поле?.лок || стор.locator('#чат-поле');
  if (!await ввід.isVisible()) await стор.locator('#pair-handle').click().catch(() => {});
  await стор.locator('#чат-поле').fill(текст);
  const було = (await чат()).length;
  await стор.locator('#чат-слати').click();
  await сон(2000); await спокій(3000);
  const ч = await чат();
  хід(`- ВОНА: «${текст}»\n- СТИЛІСТКА: ${ч.slice(було).filter(р => р.хто !== 'людина').map(р => '«' + р.текст + '»' + (р.інструмент ? ' [інструмент: ' + р.інструмент.join(',') + ']' : '')).join(' / ') || '(нема)'}`);
  return ч.slice(було);
}
function різниця(до, після){
  const р = [];
  (після.картки || []).forEach((к, поз) => {
    const д = (до.картки || [])[поз];
    if (!к || !д) { р.push(`образ ${поз + 1}: нема картки до/після`); return; }
    const а = д.речі.map(x => x.id), б = к.речі.map(x => x.id);
    const зник = д.речі.filter(x => !б.includes(x.id)), нові = к.речі.filter(x => !а.includes(x.id));
    р.push(`образ ${поз + 1} (рука ${к.рука}): ` + (!зник.length && !нові.length ? 'без змін'
      : `прибрано ${зник.map(x => x.слот + ' «' + x.назва + '»').join(', ') || '—'}; нове ${нові.map(x => x.слот + ' «' + x.назва + '»').join(', ') || '—'}; решта ${к.речі.length - нові.length} з ${д.речі.length} на місці`));
  });
  return р;
}
async function доОбразу(предикат, опис){
  const о = await образи();
  const поз = о.картки.findIndex(к => к && !к.збій && предикат(к));
  if (поз < 0) { хід(`- нема образу, де ${опис}`); return null; }
  await стор.evaluate(п => { if (Екран.стан.режим !== 'образи') режим('образи'); показатиОбраз(п); }, поз);
  await сон(1500);
  хід(`- на екрані образ ${поз + 1}: ${опис} (перехід до картки — як гортання)`);
  return поз;
}

(async () => {
  const браузер = await chromium.launch({headless: true, proxy: process.env.HTTPS_PROXY ? {server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1'} : undefined});
  const ctx = await браузер.newContext({viewport: {width: 390, height: 844}, deviceScaleFactor: 1, isMobile: true, hasTouch: true,
    locale: 'uk-UA', timezoneId: 'Europe/Kyiv', ignoreHTTPSErrors: true,
    userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36'});
  стор = await ctx.newPage(); стор.setDefaultTimeout(15000);
  стор.on('console', m => { if (['warning', 'error'].includes(m.type())) fs.appendFileSync(path.join(службове, 'консоль.txt'), new Date().toISOString() + ' ' + m.text() + '\n'); });
  стор.on('pageerror', e => fs.appendFileSync(path.join(службове, 'консоль.txt'), String(e) + '\n'));
  const база = 'https://mightyrochy.github.io', МІСТ = 'https://lyusterko-mist.mighty-rochy.workers.dev/';
  await стор.route(u => u.origin === база, async r => {
    const ім = decodeURIComponent(new URL(r.request().url()).pathname).replace(/^\/kod-shi-data\//, '').replace(/^\//, '') || 'index.html';
    const ф = path.join(process.env.STOR, ім);
    await r.fulfill({status: fs.existsSync(ф) ? 200 : 404, contentType: 'text/html; charset=utf-8', body: fs.existsSync(ф) ? fs.readFileSync(ф) : 'нема ' + ім});
  });
  await стор.route('https://cdn.jsdelivr.net/pyodide/**', async r => {
    const ім = new URL(r.request().url()).pathname.split('/').pop(), ф = path.join(process.env.PYODIDE, ім);
    await r.fulfill({status: fs.existsSync(ф) ? 200 : 404, contentType: ім.endsWith('.wasm') ? 'application/wasm' : /\.m?js$/.test(ім) ? 'application/javascript' : ім.endsWith('.json') ? 'application/json' : 'application/octet-stream', body: fs.existsSync(ф) ? fs.readFileSync(ф) : 'нема ' + ім});
  });
  await стор.route(u => u.origin !== база && u.origin + '/' !== МІСТ && !/cdn\.jsdelivr\.net\/pyodide/.test(u.href), async r => {
    try { await r.fulfill({response: await r.fetch({timeout: 15000})}); } catch (_) { await r.abort().catch(() => {}); }
  });
  await стор.route(u => u.origin + '/' === МІСТ, async route => {
    if (route.request().method() !== 'POST') return route.fallback();
    if (викликів >= Number(process.env.STELYA || 120)) return route.fulfill({status: 503, contentType: 'application/json', body: '{"error":{"type":"стеля","message":"стеля проходу"}}'});
    викликів++; активні++; останній = Date.now(); const т0 = Date.now(), тіло = route.request().postData() || '{}', початок = new Date().toISOString();
    try {
      const r = await route.fetch({timeout: 960000}); const body = await r.text();
      let usage = null, model = null; try { const j = JSON.parse(body); usage = j.usage || null; model = j.model || null; } catch (_) {}
      fs.appendFileSync(path.join(службове, 'обміни.jsonl'), JSON.stringify({час: початок, с: (Date.now() - т0) / 1000, статус: r.status(), запит: тіло, відповідь: body}) + '\n');
      fs.appendFileSync(path.join(тека, 'міст.jsonl'), JSON.stringify({t: початок, ms: Date.now() - т0, status: r.status(), model, usage}) + '\n');
      await route.fulfill({response: r, body});
    } catch (e) {
      fs.appendFileSync(path.join(тека, 'міст.jsonl'), JSON.stringify({t: початок, ms: Date.now() - т0, помилка: String(e)}) + '\n');
      await route.fulfill({status: 502, body: JSON.stringify({error: {message: String(e)}})}).catch(() => {});
    } finally { активні--; останній = Date.now(); }
  });
  await стор.goto(база + '/kod-shi-data/index.html#міст=' + МІСТ + '&т=tok-stub', {waitUntil: 'load', timeout: 180000});
  await (await стор.waitForFunction(() => typeof Екран !== 'undefined' && Екран.стан.запущено, null, {timeout: 180000})).dispose();
  await спокій();
  хід(`# Прохід мірила (а) «Розмова-діє-на-образ» — ${process.env.MITKA || ''}\n`);
  /* профіль: кольори відповіддю чату (як с2), ім'я, обхвати */
  const дія = async (мітка, значення) => {
    const з = await знайомствоПовтору(стор, мітка);
    if (з?.виконано) return;
    if (!з) throw new Error('нема елемента: ' + мітка);
    if (значення !== undefined) await з.лок.fill(значення); else await з.лок.click();
  };
  await дія('кнопка: Нема портрета під рукою? Є інший шлях до кольорів');
  await дія('поле для тексту: підказка: Встав відповідь чату цілком, як є', '{"photo": "usable", "skin_depth": "light", "skin_undertone": "cool", "hair_depth": "light", "hair_tone": "ash", "hair_grey": "partial", "eye_family": "blue", "eye_depth": "light", "clarity": "soft"}');
  await дія('кнопка: Застосувати кольори'); await сон(5000); await спокій();
  await дія("поле: Ім'я або псевдонім · підказка: напр., Оля К.", 'Олена');
  await дія('кнопка: Далі');
  for (const [м, з] of [['Зріст', '166'], ['Плечі', '100'], ['Груди', '92'], ['Талія', '74'], ['Стегна', '98']])
    await дія('поле: ' + м + ' см', з);
  await дія('кнопка: Готово'); await сон(2000); await спокій();
  await кадр('профіль готовий');
  /* А: офіс */
  await сказати('Завтра в офіс, іду пішки хвилин 20, мінус вісім і сніг.');
  await кадр('сценарій після першої репліки');
  хід('- картка сценарію (ядро): ' + JSON.stringify(await картка()));
  const до = await станЗбору(стор);
  const зібрано = await зібратиВПовторі(стор, до);
  хід('- збирання: ' + JSON.stringify({відмова: зібрано.відмова || null, прогін: зібрано.прогін}));
  await спокій(5000);
  let о0 = await образи();
  хід('- образи після збирання: ' + JSON.stringify(о0));
  await кадр('образи після збирання');
  /* 1) заміна взуття словами */
  let поз = await доОбразу(к => к.речі.some(р => р.слот === 'взуття'), 'є взуття');
  await кадр('образ із взуттям перед реплікою');
  await сказати('Заміни черевики на водонепроникні без підборів');
  await сон(5000); await спокій(5000);
  let о1 = await образи();
  хід('- після «заміни черевики»: ' + JSON.stringify(о1) + '\n- різниця: ' + різниця(о0, о1).join(' | '));
  await кадр('після «заміни черевики…»');
  /* 2) сукня замість штанів */
  поз = await доОбразу(к => к.речі.some(р => р.слот === 'низ'), 'є низ (штани чи спідниця)');
  await кадр('образ із низом перед реплікою');
  await сказати('Хочу сукню замість штанів у цьому образі.');
  await сон(5000); await спокій(5000);
  const о2 = await образи();
  хід('- після «сукню замість штанів»: ' + JSON.stringify(о2) + '\n- різниця: ' + різниця(о1, о2).join(' | ') + '\n- рядок меж: «' + о2.межі + '»');
  await кадр('після «сукню замість штанів»');
  /* 3) зміна дня питанням */
  await сказати('А якщо буде не мороз, а дощ і плюс два?');
  const о3 = await образи();
  хід('- після «а якщо дощ і плюс два»: різниця: ' + різниця(о2, о3).join(' | ') + '\n- рядок меж: «' + о3.межі + '»');
  await кадр('після «а якщо дощ і плюс два?»');
  /* В: театр — новий сценарій, лише картка */
  await стор.evaluate(() => новийСценарій && новийСценарій()).catch(e => хід('- новий сценарій: ' + e));
  await сон(2000); await спокій();
  await сказати('У п\'ятницю ввечері йду в театр, мінус п\'ять, їду на таксі, підбор максимум 5 см.');
  await сон(3000); await спокій(4000);
  хід('- картка сценарію театру (ядро): ' + JSON.stringify(await картка()));
  await стор.evaluate(() => { if (Екран.стан.режим !== 'сценарій') режим('сценарій'); });
  await сон(1500);
  await кадр('картка сценарію театру');
  const умови = стор.locator('[data-ux="pair-summary"]:visible').first();
  if (await умови.isVisible().catch(() => false)) { await умови.click().catch(() => {}); await сон(1200); await кадр('умови театру відкрито'); }
  хід(`\n- викликів моста: ${викликів}`);
  await браузер.close();
})().catch(e => { fs.writeFileSync(path.join(тека, 'збій.txt'), String(e.stack)); console.error(e); process.exit(1); });
