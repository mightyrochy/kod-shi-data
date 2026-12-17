/* Доробка проби: рядки, що лишалися непройденими (без моделі). Нова людина й перемикання, головний екран із неповним профілем,
   колір губ, чипи-основи, чернетка нагоди після перезавантаження, ручне складання, своя річ у гардероб, знак «Люстерко».
   Запуск: NODE_PATH=<теку з playwright> node ще_прохід.js <телефон|к1280|к1440>. Пише `знімки/ще_<крок>_<тел|1280|1440>.png`
   і `результати_ще_<розмір>.json`. Модель не кличе (міст відповідає «моделі нема»). */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок} = require('./спільне.js');
const РОЗ = process.argv[2] || 'телефон', СУФ = ({телефон: 'тел', к1280: '1280', к1440: '1440'})[РОЗ];
const ФОТО = path.resolve(__dirname, '../../../джерела/аудит/фото_v2/ж-02675@sunwin-store.com.jpg');
const пауза = мс => new Promise(р => setTimeout(р, мс));
const рез = {};
(async () => {
  const S = await відкрити(РОЗ, {}); const {стор} = S; стор.setDefaultTimeout(20000);
  const зн = ім => знімок(стор, 'ще_' + ім + '_' + СУФ);
  const скинути = async () => { for (let i = 0; i < 3; i++){
    await стор.evaluate(() => { if (Екран.стан.аркуш) закритиАркуш(); document.querySelectorAll('dialog[open]').forEach(д => д.close());
      const к = [...document.querySelectorAll('[data-ux=collapse]')].find(е => е.offsetParent); if (к) к.click(); });
    await пауза(200); } };
  const дому = async () => { await скинути(); await стор.click('#mirror-home'); await пауза(600); await скинути(); };
  const меню = async п => { await дому(); await стор.locator('[data-ux=features]:visible').first().click(); await пауза(500);
    await стор.locator('#mirror-work [data-ux="' + п + '"]:visible').first().click(); await пауза(1200); };
  const текст = (н = 400) => стор.evaluate(н => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, н), н);
  const клік = (сел) => стор.evaluate(с => { const е = [...document.querySelectorAll(с)].find(х => х.offsetParent) || document.querySelector(с); е.click(); }, сел);
  const крок = async (ід, ф) => { try { рез[ід] = Object.assign({ок: true}, await ф() || {}); }
    catch (е) { рез[ід] = {ок: false, помилка: String(е).replace(/\x1b\[[0-9;]*m/g, '').split('\n').slice(0, 3).join(' ⏎ ').slice(0, 300)}; console.log('✗', ід, рез[ід].помилка); await скинути().catch(() => {}); } };
  await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await стор.click('#mirror-intro button').catch(() => {}); await пауза(900);

  /* 26 · 62: головний екран із неповним профілем; знак «Люстерко» веде додому */
  await крок('знак_додому', async () => { await стор.click('#mirror-home'); await пауза(900);
    const з = await текст(); await зн('62_знак_додому_з_профілю'); return {текстПісля: з, навМіст: /Зібрати образ/.test(з)}; });
  await крок('головний_неповний_профіль', async () => { await дому(); await зн('26_головний_неповний_профіль');
    const р = await стор.evaluate(() => { const е = document.getElementById('сц-увага'); return {видно: !!е.offsetParent, батько: е.parentElement.id, батькоDisplay: getComputedStyle(е.parentElement).display, текст: е.innerText.slice(0, 90), чогоБракує: чогоБракує()}; });
    await меню('pair-summary'); const на_нагоді = await стор.evaluate(() => { const е = document.getElementById('сц-увага'); return {видно: !!е.offsetParent, текст: е.innerText.slice(0, 90)}; }); await зн('26_нагода_неповний_профіль'); return Object.assign(р, {на_Моїй_нагоді: на_нагоді}); });

  /* 12: нова людина й перемикання */
  await крок('люди_нова_і_перемикання', async () => { await дому(); await стор.click('#mirror-person'); await пауза(900);
    await стор.locator('#mirror-work button', {hasText: 'Люди на цьому'}).first().click(); await пауза(900); await зн('12_люди_аркуш');
    await клік('#пф-новий'); await пауза(1200); await зн('12_новий_профіль');
    const після_нового = await текст(160);
    await скинути(); await стор.click('#mirror-person'); await пауза(900);
    await стор.locator('#mirror-work button', {hasText: 'Люди на цьому'}).first().click(); await пауза(900);
    const варіанти = await стор.evaluate(() => [...document.querySelectorAll('#пф-вибір option')].map(о => о.textContent + '|' + о.selected));
    await стор.selectOption('#пф-вибір', {index: 0}); await пауза(1800);
    await стор.locator('#mirror-work button', {hasText: 'Люди на цьому'}).first().click(); await пауза(900);
    const після = await стор.evaluate(() => [...document.querySelectorAll('#пф-вибір option')].map(о => о.textContent + '|' + о.selected)); await зн('12_перемкнуто_назад');
    return {після_нового, варіанти, після}; });

  /* 34: колір губ */
  await крок('макіяж_губи', async () => { await меню('pair-summary'); await стор.evaluate(() => document.querySelectorAll('details').forEach(д => { д.open = true; }));
    await пауза(400); await стор.evaluate(() => [...document.querySelectorAll('[data-ux=pair-edit]')].find(е => е.dataset.value === 'макіяж').click()); await пауза(1200);
    await стор.locator('#аркуш button.плитка', {hasText: /^Помітний$/}).first().click();
    for (let i = 0; i < 24; i++){ await пауза(2500); if (await стор.evaluate(() => document.querySelectorAll('#сц-губи-ряд .чип').length)) break; } await зн('34_макіяж_помітний');
    const відтінків = await стор.evaluate(() => document.querySelectorAll('#сц-губи-ряд .чип').length);
    const підказка = await стор.evaluate(() => (document.getElementById('сц-губи-стан')?.innerText || '').slice(0, 120));
    await стор.locator('#аркуш .чип', {hasText: /^теракота$/}).first().click(); await пауза(1200); await скинути(); await пауза(500); await стор.evaluate(() => document.querySelectorAll('details').forEach(д => { д.open = true; })); await пауза(500);
    const рядок = await стор.evaluate(() => [...document.querySelectorAll('[data-ux=pair-edit][data-value=макіяж]')].map(е => е.innerText.replace(/\s+/g, ' ').slice(0, 60))[0]);
    await зн('34_макіяж_на_картці'); return {відтінків, підказка, рядок}; });

  /* 36: чипи-основи (потрібні кольори в профілі) */
  await крок('палітра_основи', async () => { await дому(); await стор.click('#mirror-person'); await пауза(900);
    await стор.locator('#mirror-work button', {hasText: 'Твої кольори'}).first().click(); await пауза(900);
    for (let i = 0; i < 3; i++) await стор.locator('#аркуш select').nth(i).selectOption({index: 3});
    await стор.click('#аркуш-готово'); await пауза(800); await меню('pair-palette'); let д = null;
    for (let i = 0; i < 16; i++){ await пауза(5000); д = await стор.evaluate(() => { const ч = [...document.querySelectorAll('[data-сімя]')], пор = [];
        ч.forEach(е => { if (!пор.length || пор[пор.length - 1] !== е.dataset.сімя) пор.push(е.dataset.сімя); });
        return {всього: ч.length, порядок: пор, вимкнених: ч.filter(е => е.getAttribute('aria-disabled') === 'true' || е.disabled).length, замків: /🔒|замок|відкриється/i.test(document.body.innerText), нерадимо: /не радимо/i.test(document.body.innerText)}; }); if (д.всього) break; }
    await зн('36_палітра_основи'); return д; });

  /* 41: чернетка нагоди переживає перезавантаження */
  await крок('чернетка_після_перезавантаження', async () => { await меню('pair-occasion'); await стор.evaluate(() => [...document.querySelectorAll('[data-ux=occasion]')].find(е => /театр/i.test(е.innerText) && е.offsetParent).click()); await пауза(900);
    await меню('pair-summary'); const до = await текст(160); await пауза(2000);
    await стор.reload({waitUntil: 'load'}); await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено); await пауза(2500);
    await стор.click('#mirror-intro button').catch(() => {}); await пауза(900);
    await меню('pair-summary'); const після = await текст(160); await зн('41_нагода_після_перезавантаження');
    return {до, після, збереглась: /Театр/.test(після)}; });

  /* 48: ручне складання, «Замінити» міняє лише Варіант 1 */
  await крок('ручне_складання', async () => { await меню('compose');
    await стор.locator('[data-ux=rack-add-side]:visible').first().click({force: true}); await пауза(1000);
    await стор.locator('#mirror-sheet [data-ux=rack-set-store]').click(); await пауза(2500);
    await стор.locator('[data-ux=rack-item]:visible').first().click({force: true}); await пауза(1500);
    await стор.locator('[data-ux=rack-add]:visible').first().click({force: true}); await пауза(1800); await зн('48_ручне_додано');
    const до = await текст(260);
    await стор.locator('[data-ux=rack-edit]:visible').first().click({force: true}); await пауза(1200);
    await стор.locator('#mirror-sheet [data-ux=rack-replace]').first().click(); await пауза(2000);
    await стор.locator('#mirror-sheet [data-ux=rack-set-store]').click(); await пауза(2000);
    await стор.locator('[data-ux=rack-item]:visible').nth(2).click({force: true}); await пауза(1500);
    await стор.locator('[data-ux=rack-add]:visible').first().click({force: true}); await пауза(1800); await зн('48_ручне_замінити');
    const питання = await текст(260);
    await стор.locator('[data-ux=rack-accept-replacement]:visible').first().click({force: true}); await пауза(1800); await зн('48_ручне_замінено');
    const після = await текст(300); return {до, питання, після, другийВаріантПорожній: /Варіант 2 Додати річ/.test(після)}; });

  /* 60: додати свою річ у гардероб */
  await крок('своя_річ', async () => { await меню('closet'); const до = await текст(160);
    await стор.locator('[data-ux=rack-new-own]:visible').first().click({force: true}); await пауза(1200);
    await стор.setInputFiles('#mirror-sheet input[type=file]', {name: 'moia.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(ФОТО)}); await пауза(1500);
    await стор.fill('#mirror-sheet input[name=name]', 'Моя чорна сукня'); await стор.selectOption('#mirror-sheet select[name=slot]', {index: 2}); await стор.fill('#mirror-sheet input[name=hue]', 'чорний');
    await зн('60_своя_річ_заповнена'); await стор.locator('#mirror-sheet button[type=submit]').click(); await пауза(2000); await зн('60_своя_річ_додана');
    const після = await текст(260); return {до, після, є: /Моя чорна сукня/.test(після)}; });

  fs.writeFileSync(path.join(__dirname, 'результати_ще_' + СУФ + '.json'), JSON.stringify({консоль: S.консоль.slice(0, 40), рез}, null, 1));
  console.log('готово', РОЗ, Object.entries(рез).filter(([, в]) => !в.ок).map(([к]) => к)); await S.браузер.close();
})().catch(е => { console.error(е); process.exit(1); });
