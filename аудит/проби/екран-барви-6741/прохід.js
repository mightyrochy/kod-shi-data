/* Екран «Барви» у Chromium зі справжнім мостом (`bridge.виклик` у CPython) і підставленими відповідями моделі.
   node прохід.js <зібраний.html> <тека знімків> <позначка: до|після> */
const {chromium} = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path'), {spawn} = require('child_process');
const [html, тека, позначка] = process.argv.slice(2);
const ДЖЕРЕЛА = path.resolve(__dirname, '../../../джерела');

const пітон = spawn('python3', [path.join(__dirname, 'міст.py'), ДЖЕРЕЛА], {cwd: ДЖЕРЕЛА, stdio: ['pipe', 'pipe', 'inherit']});
let буфер = ''; const черга = [];
пітон.stdout.on('data', д => { буфер += д; let н; while ((н = буфер.indexOf('\n')) >= 0){
  черга.shift()(JSON.parse(буфер.slice(0, н)).в); буфер = буфер.slice(н + 1); } });
const міст = (ім, дані) => new Promise(р => { черга.push(р); пітон.stdin.write(JSON.stringify({ім, дані}) + '\n'); });

/* Речення «моделі» — з коду заяви й значень, щоб на екрані було видно, чиє воно. */
let НОМЕР = {};
const реченняЗаяви = код => {
  const н = НОМЕР[код] ||= Object.keys(НОМЕР).length + 1;
  return 'Пояснення номер ' + н + ' — підстава, яку назвало ядро.';
};
/* Речення, що мусить стояти на картці, будуємо з підстав саме її палітри. */
const реченняПалітри = чому => чому.map(з => реченняЗаяви(з.код)).join(' ');
function відповідьМоделі(промпт){
  const т = промпт.slice(промпт.lastIndexOf('ПОВІДОМЛЕННЯ:') + 'ПОВІДОМЛЕННЯ:'.length).trim();
  const заяви = JSON.parse(т.slice(0, т.lastIndexOf(']') + 1));
  return JSON.stringify(Object.fromEntries(заяви.map(з => [з.key, реченняЗаяви(з.code)])));
}

const ЖІНКА = {шкіра: '#deb295', волосся: '#f1dbaa', очі: '#759087', кільце: null, точки: null,
  колорит: {поля: {skin_depth: 'light', skin_undertone: 'warm', hair_depth: 'light', hair_tone: 'golden', hair_grey: 'none',
    eye_family: 'blue', eye_depth: 'light', clarity: 'soft'}, невідомо: {}, слово: []}};
const без = ключ => { const ж = JSON.parse(JSON.stringify(ЖІНКА)); ж.колорит.поля[ключ] = null; ж.колорит.невідомо[ключ] = 'hidden'; return ж; };
/* Міст і модель на сторінці: міст — справжній, модель — підставлена; рис жінки сторінка не знімає з фото, тож пишемо їх. */
const підставити = (с, жінка, метал) => с.evaluate(({ж, метал}) => {
  window.містП = async (ім, дані) => JSON.parse(await window.__міст(ім, дані === undefined ? {} : дані));
  window.модельП_блоки = async блоки => [{type: 'text', text: await window.__модель(блоки.map(б => б.text || '').join(''))}];
  Object.assign(КОЛІР, ж); КОЛІР.колір_очей = 'blue'; if (метал) ДРАП.метал = метал;
}, {ж: жінка, метал});

(async () => {
  const сторінка = fs.readFileSync(html);
  const сервер = http.createServer((q, r) => { r.writeHead(200, {'content-type': 'text/html; charset=utf-8'}); r.end(сторінка); });
  await new Promise(р => сервер.listen(0, р));
  const браузер = await chromium.launch();
  const провали = [];
  const тест = (назва, умова, дет) => { console.log((умова ? '  ✓ ' : '  ✗ ') + назва + (умова ? '' : ' ' + JSON.stringify(дет))); if (!умова) провали.push(назва); };

  async function відкрити({жінка = ЖІНКА, метал = 'золото', ширина = 390, висота = 844, модель = true} = {}){
    const контекст = await браузер.newContext({viewport: {width: ширина, height: висота}, deviceScaleFactor: позначка ? 2 : 1,
      hasTouch: ширина < 1000, serviceWorkers: 'block'});
    await контекст.route(u => !u.hostname.includes('localhost'), r => r.abort());
    const с = await контекст.newPage();
    с.помилки = []; с.on('pageerror', e => с.помилки.push(String(e)));
    await с.exposeFunction('__міст', міст);
    await с.exposeFunction('__модель', відповідьМоделі);
    await с.goto(`http://localhost:${сервер.address().port}/` + (модель ? '' : '#модель_мови=none'));
    await с.waitForFunction(() => window.Екран === undefined && Екран.стан.вхід, null, {timeout: 20000}).catch(async () =>
      с.waitForFunction(() => Екран.стан.вхід));
    await підставити(с, жінка, метал);
    return с;
  }
  const палітри = async с => {
    const t0 = Date.now();
    await с.evaluate(() => { режим('палітра'); window.__готово = оновитиПалітруП(); });
    await с.waitForSelector('#е-палітра .пал-готова, #пал-брак:not([hidden])');
    const кольори = Date.now() - t0;
    await с.evaluate(() => window.__готово);
    return {кольори, речення: Date.now() - t0};
  };
  const спокій = с => с.evaluate(async () => { await ЧЕРГА_РОЗМОВИ_ЯДРА_П; await new Promise(р => setTimeout(р, 1500)); });
  const зріз = с => с.evaluate(() => {
    const к = [...document.querySelectorAll('.пал-готова')], в = document.getElementById('пал-взята');
    return {картки: к.length, вибрана: к.findIndex(x => x.matches('.вибр')),
      під_вибраною: !!document.querySelector('.пал-готова.вибр + #пал-взята'),
      перша: !!в && в.previousElementSibling?.matches('.ряд') === true,
      взята: в?.textContent || '', чому: к.map(x => x.querySelector('.пал-чому')?.textContent || null),
      метал: к.map(x => x.querySelector('.пал-смуга i.словом')?.textContent), вибір: ВИБІР,
      бік: document.documentElement.scrollWidth > innerWidth, стан: document.getElementById('пал-стан').textContent};
  });
  const знімок = async (с, назва) => позначка && с.screenshot({path: path.join(тека, `${позначка}-${назва}.png`)});
  const дотик = async (с, ключ) => { await с.locator(`[data-ключ="${ключ}"]`).click(); await спокій(с); };
  const верх = (с, ключ) => с.evaluate(к => document.querySelector(`[data-ключ="${к}"]`).getBoundingClientRect().top, ключ);
  const взяти = async (с, і, місце = 'nearest') => {
    const ключ = await с.locator('.пал-готова').nth(і).getAttribute('data-ключ');
    await с.locator(`[data-ключ="${ключ}"]`).evaluate((е, block) => е.scrollIntoView({block}), місце);
    const було = await верх(с, ключ);
    const прокрутка = await с.evaluate(() => Math.round(document.getElementById('mirror-work').scrollTop));
    await дотик(с, ключ);
    return {ключ, зсув: Math.round(await верх(с, ключ) - було), прокрутка, після: await с.evaluate(() => Math.round(document.getElementById('mirror-work').scrollTop))};
  };
  const замінити = async (с, роль) => {
    await дотик(с, 'палітра-заміни:' + роль);
    const ключ = await с.locator('.пал-заміни .чип:not(.вибр)').first().getAttribute('data-ключ');
    await дотик(с, ключ);
    return ключ.split(':').at(-1);
  };

  for (const [ширина, висота] of [[390, 844], [1280, 800]]){
    console.log(`\n${ширина}×${висота}`);
    const с = await відкрити({ширина, висота});
    const час = await палітри(с); await спокій(с);
    console.log('  час від відкриття: кольори', час.кольори, 'мс, речення', час.речення, 'мс');
    let з = await зріз(с);
    const треба = (await с.evaluate(() => ПАЛІТРА.готові.map(п => п.чому))).map(реченняПалітри);
    тест('картки є, на кожній саме її «чому»', з.картки >= 3 && JSON.stringify(з.чому) === JSON.stringify(треба), [з.чому, треба]);
    const перша = await взяти(с, 0); з = await зріз(с);
    тест('узята: розгорнута під своєю карткою, картка не від’їхала', з.під_вибраною && Math.abs(перша.зсув) <= 1 && /Замінити/.test(з.взята), [з.під_вибраною, перша.зсув]);
    await знімок(с, `взята-${ширина}`);
    const друга = await взяти(с, 1, 'center'); з = await зріз(с);
    тест('взяла нижчу з середини екрана: вона не від’їхала', з.вибрана === 1 && Math.abs(друга.зсув) <= 1, [з.вибрана, друга]);
    await взяти(с, 0);
    await с.evaluate(() => { document.getElementById('mirror-work').scrollTop = 0; });
    const згори = await взяти(с, 1); з = await зріз(с);
    console.log('  нижча, взята біля верху сторінки: зсув', згори.зсув, 'px (прокрутка', згори.прокрутка, '→', згори.після + ')');
    тест('…біля верху сторінки: не від’їхала або сторінка вже на самому верху', Math.abs(згори.зсув) <= 1 || згори.після === 0, згори);
    await взяти(с, 0, 'center');
    const чомуДо = (await зріз(с)).чому[0];
    const основа = await замінити(с, 'основа'); з = await зріз(с);
    тест('заміна основи', з.вибір.вибір_кольору.база === основа && з.під_вибраною, [з.вибір, основа]);
    console.log('  чому до:', чомуДо, '\n  після основи:', з.чому[0]);
    const акцент = await замінити(с, 'акцент'); з = await зріз(с);
    тест('заміна акценту, основа лишилась', з.вибір.акцент === акцент && з.вибір.вибір_кольору.база === основа, [з.вибір, акцент]);
    console.log('  після акценту:', з.чому[0]);
    const підстави = await с.evaluate(() => ПАЛІТРА.взята.чому);
    console.log('  підстави ядра для взятої:', підстави.map(з => з.код.replace('palette_', '') + '/' + з.роль).join(', '));
    тест('після замін на картці — підстави, які ядро порахувало для нинішніх кольорів', з.чому[0] === реченняПалітри(підстави), [з.чому[0], підстави]);
    тест('убік не гортається', !з.бік, з.бік);
    await с.locator('.пал-готова.вибр').evaluate(е => е.scrollIntoView());
    await знімок(с, `заміна-${ширина}`);
    await с.evaluate(async () => { await зберегтиЧернетку(); });
    const доПерезавантаження = (await зріз(с)).вибір;
    await с.reload(); await с.waitForFunction(() => Екран.стан.вхід && !!ВИБІР.готова);
    await підставити(с, ЖІНКА, 'золото');
    await с.evaluate(() => { document.getElementById('mirror-work').scrollTop = 0; });
    await палітри(с); await спокій(с); з = await зріз(с);
    тест('після перезавантаження та сама взята, розгорнута на місці',
      з.вибір.акцент === доПерезавантаження.акцент && з.вибір.вибір_кольору?.база === доПерезавантаження.вибір_кольору.база
      && (з.під_вибраною || (з.вибрана < 0 && з.перша)), [з.вибрана, з.під_вибраною, з.перша]);
    await дотик(с, 'палітра-готова-стилістці:'); з = await зріз(с);
    тест('«хай обере стилістка»: розгорнутої нема, вибір знятий', !з.взята && !з.вибір.готова && !з.вибір.акцент, [з.взята, з.вибір]);
    тест('без винятків', !с.помилки.length, с.помилки);
    await с.context().close();
  }

  console.log('\nпалітри вже нема в переліку');
  {
    const с = await відкрити(); await палітри(с); await взяти(с, 0);
    await с.evaluate(async () => { ВИБІР.готова = {...ВИБІР.готова, ід: 'нема-такої'}; await оновитиПалітруП(); });
    const з = await зріз(с);
    тест('розгорнута стоїть першою', з.перша && з.вибрана < 0 && /Замінити/.test(з.взята), [з.перша, з.вибрана]);
    await знімок(с, 'не-в-переліку-390'); await с.context().close();
  }
  for (const [назва, жінка] of [['без підтону', без('skin_undertone')], ['без рис', {...ЖІНКА, колорит: null}]]){
    console.log('\n' + назва);
    const с = await відкрити({жінка, метал: null}); await палітри(с); await спокій(с);
    let з = await зріз(с);
    const брак = await с.locator('#пал-брак-текст').textContent();
    console.log('  карток', з.картки, '· брак:', брак);
    тест('брак названо словами', !!брак && await с.locator('#пал-брак').isVisible(), [брак, await с.evaluate(() => ПАЛІТРА.готові_брак)]);
    if (з.картки){ await взяти(с, 0); з = await зріз(с); тест('узята розгорнута під карткою', з.під_вибраною, з); }
    await знімок(с, назва.replace(' ', '-') + '-390');
    тест('без винятків', !с.помилки.length, с.помилки);
    await с.context().close();
  }
  console.log('\n«срібло» після відкриття екрана');
  for (const взяла of [false, true]){
    const с = await відкрити(); await палітри(с); await спокій(с);
    if (взяла) await взяти(с, 0);
    const до = (await зріз(с)).метал;
    const ситуація = JSON.parse(require('child_process').execFileSync('python3', ['-c',
      "import json; from ядро.поняття import Ситуація, Факт; print(json.dumps(Ситуація(1, {'прикраси': Факт('silver', 'форма')}).в_json(), ensure_ascii=False))"], {cwd: ДЖЕРЕЛА}));
    await с.evaluate(с2 => прийнятиСитуаціюЯдраП(розмоваЯдраП(), {ситуація: с2}), ситуація);
    await с.waitForFunction(() => [...document.querySelectorAll('.пал-готова i.словом')].every(і => і.textContent === 'срібло'), null, {timeout: 10000}).catch(() => {});
    await спокій(с);
    const з = await зріз(с);
    тест((взяла ? 'узяла (металу сама не обирала)' : 'нічого не брала') + ': метал на всіх картках — срібло',
      до.every(м => м === 'золото') && з.метал.every(м => м === 'срібло')
      && (!взяла || (/срібло/.test(з.взята) && !/золото/.test(з.взята.split('Замінити').join(' ')))), [до, з.метал, з.взята, з.чому[0]]);
    if (взяла) console.log('  чому взятої:', з.чому[0]);
    await с.context().close();
  }
  console.log('\nбез моделі');
  {
    const с = await відкрити({модель: false}); await палітри(с); await спокій(с); await взяти(с, 0);
    const з = await зріз(с);
    const порожні = await с.locator('.пал-чому').count();
    const порожніх = await с.locator('.пал-чому:empty').count(), смуг = await с.locator('.пал-готова .пал-смуга i').count();
    console.log('  на картці без моделі:', з.чому[0]);
    тест('картки з кольорами, порожнього рядка під речення нема', з.картки >= 3 && смуг >= з.картки * 4 && порожніх === 0 && з.під_вибраною, [з.картки, порожні, порожніх, з.стан]);
    await знімок(с, 'без-моделі-390'); await с.context().close();
  }
  await браузер.close(); сервер.close(); пітон.kill();
  console.log('\nпровалів:', провали.length); process.exit(провали.length ? 1 : 0);
})().catch(e => { console.error(e); пітон.kill(); process.exit(1); });
