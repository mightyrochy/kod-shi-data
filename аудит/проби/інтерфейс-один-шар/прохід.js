/* Прохід «Інтерфейс-перелік-1» БЕЗ моделі: нинішній main (index.html з кореня) у Chromium, від порожнього профілю.
   Запуск: NODE_PATH=<тека з playwright> node прохід.js <телефон|к1280|к1440>
   Пише знімки в `знімки/` і `результати_<розмір>.json`: {крок: {...факти}}. Вердикти ставить людина на сторінці ПЕРЕЛІК.md
   за цими фактами й знімками. Живі сцени (розмова, збирання, оцінка з фото) — `жива_сцена.js`. Коду продукту не міняє. */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок, БАЗА} = require('./спільне.js');
const здоровя = require('./здоровя.js');
const розмір = process.argv[2] || 'телефон';
const суф = {телефон: 'тел', к1280: '1280', к1440: '1440'}[розмір];
const ФОТО = path.resolve(__dirname, '../../../джерела/аудит/фото_v2');
const ПОРТРЕТ = path.join(ФОТО, 'ж-07560@natalibolgar.com.jpg'), ЗРІСТ = path.join(ФОТО, 'ж-02675@sunwin-store.com.jpg');
const рез = {};
const пауза = мс => new Promise(р => setTimeout(р, мс));

(async () => {
  const S = await відкрити(розмір);
  const {стор} = S;
  стор.setDefaultTimeout(20000);
  const зн = (ім, о) => знімок(стор, ім + '_' + суф, о);
  const ар = () => стор.evaluate(() => !!Екран.стан.аркуш);
  const скинути = async () => { for (let i = 0; i < 3; i++){
    await стор.evaluate(() => { if (Екран.стан.аркуш) закритиАркуш(); document.querySelectorAll('dialog[open]').forEach(д => д.close());
      const к = [...document.querySelectorAll('[data-ux=collapse]')].find(е => е.offsetParent); if (к) к.click(); });
    await пауза(200); } };
  const дому = async () => { await скинути(); await стор.click('#mirror-home'); await пауза(600); await скинути(); };
  const меню = async п => { await дому(); await стор.locator('[data-ux=features]:visible').first().click(); await пауза(500);
    await стор.locator('#mirror-work [data-ux="' + п + '"]:visible').first().click(); await пауза(1200); };
  const текст = () => стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 600));
  const крок = async (ід, ф) => { try { const р = await ф(); рез[ід] = Object.assign({ок: true}, р || {}); }
    catch (е) { рез[ід] = {ок: false, помилка: String(е).replace(/\x1b\[[0-9;]*m/g, '').split('\n').filter(р => /intercepts|waiting for locator|Timeout/.test(р)).slice(0, 3).join(' ⏎ ').slice(0, 400) || String(е).slice(0, 300)}; console.log('✗', ід, рез[ід].помилка); await скинути().catch(() => {}); } };
  const відкритиРядок = async р => { await стор.locator('#mirror-work button', {hasText: р}).first().click(); await пауза(700); };
  /* три способи закрити аркуш: «Готово», дотик по заслоні (поза вікном), Escape */
  const закриття = async відкрити_ => {
    const о = {}; await відкрити_(); о.відкрився = await ар();
    await стор.click('#аркуш-готово'); await пауза(450); о.готово = !(await ар());
    await відкрити_(); await стор.mouse.click(розмір === 'телефон' ? 195 : 12, розмір === 'телефон' ? 60 : 12); await пауза(450); о.заслона = !(await ар());
    await відкрити_(); await стор.keyboard.press('Escape'); await пауза(450); о.escape = !(await ар());
    return о; };
  const вхід = {};

  await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});

  await крок('заставка', async () => { await пауза(300);
    const було = await стор.evaluate(() => !!document.querySelector('#mirror-intro[open]'));
    await зн('01_заставка'); await стор.click('#mirror-intro button'); await пауза(500);
    return {булоВідкрито: було, післяПропустити: await стор.evaluate(() => !!document.querySelector('#mirror-intro[open]')), файл: '01_заставка_' + суф}; });
  await крок('профіль_порожній', async () => { await зн('02_профіль_порожній');
    return {режим: await стор.evaluate(() => Екран.стан.режим), текст: await текст(), здоровя: await стор.evaluate(здоровя), файл: '02_профіль_порожній_' + суф}; });

  /* фото */
  await крок('фото_портрет', async () => { const [ч] = await Promise.all([стор.waitForEvent('filechooser'), стор.click('[data-ux=pair-photos]')]).catch(() => [null]);
    await пауза(500);
    await стор.setInputFiles('#ф-портрет input[type=file]', {name: 'portret.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(ПОРТРЕТ)}).catch(() => {});
    await пауза(3500); await скинути();
    const ф = await стор.evaluate(() => зрізПрофіляП().фото.стан); await зн('03_фото_портрет'); return {стан: ф, мостЗапитів: S.міст.length, файл: '03_фото_портрет_' + суф}; });
  await крок('фото_зріст', async () => { await скинути();
    await стор.setInputFiles('#ф-зріст input[type=file]', {name: 'zrist.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(ЗРІСТ)}); await пауза(2500);
    const ф = await стор.evaluate(() => зрізПрофіляП().фото.стан); await зн('04_фото_зріст'); return {стан: ф, файл: '04_фото_зріст_' + суф}; });
  await крок('кнопка_додати_фото_зріст', async () => { await скинути();
    const є = await стор.locator('[data-ux=pair-photo]:visible').count();
    return {кнопокЗНаписом: є, примітка: 'кнопка відкриває вікно вибору файла напряму (`pair.js:376`)'}; });

  /* рядки профілю: аркуш відкривається, три способи закрити, зміна зберігається */
  await крок('рядок_імя', async () => { const з = await закриття(() => відкритиРядок('Як до тебе звертатися?'));
    await відкритиРядок('Як до тебе звертатися?'); await стор.fill('#пр-імʼя', 'Оля К.'); await стор.locator('#аркуш input[type=checkbox]').first().check().catch(() => {});
    await зн('05_ім’я_аркуш'); await стор.click('#аркуш-готово'); await пауза(500);
    const кн = await стор.evaluate(() => document.querySelector('[data-ux=pair-name]').innerText); return {...з, післяЗміни: кн, файл: '05_ім’я_аркуш_' + суф}; });
  await крок('рядок_кольори', async () => { const з = await закриття(() => відкритиРядок('Твої кольори'));
    await відкритиРядок('Твої кольори'); const н = await стор.locator('#аркуш select').count();
    await стор.locator('#аркуш select').nth(0).selectOption({index: 3}); await стор.locator('#аркуш select').nth(1).selectOption({index: 3}); await стор.locator('#аркуш select').nth(2).selectOption({index: 3});
    await зн('06_кольори_аркуш'); await стор.click('#аркуш-готово'); await пауза(500);
    const р = await стор.evaluate(() => [...document.querySelectorAll('#mirror-work button')].find(b => /Твої кольори/.test(b.innerText)).innerText.replace(/\s+/g, ' '));
    return {...з, полів: н, рядокПісля: р, файл: '06_кольори_аркуш_' + суф}; });
  await крок('рядок_до_лиця', async () => { const з = await закриття(() => відкритиРядок('Що тобі до лиця'));
    await відкритиРядок('Що тобі до лиця'); await стор.locator('#аркуш').getByText('Золото', {exact: true}).first().click(); await пауза(500);
    await зн('07_до_лиця_аркуш'); await стор.click('#аркуш-готово'); await пауза(500);
    const р = await стор.evaluate(() => [...document.querySelectorAll('#mirror-work button')].find(b => /Що тобі до лиця/.test(b.innerText)).innerText.replace(/\s+/g, ' '));
    return {...з, рядокПісля: р, файл: '07_до_лиця_аркуш_' + суф}; });
  await крок('рядок_обхвати', async () => { const з = await закриття(() => відкритиРядок('Обхвати'));
    await відкритиРядок('Обхвати'); const інп = стор.locator('#аркуш input'); const в = [168, 38, 92, 72, 98];
    for (let i = 0; i < 5; i++) await інп.nth(i).fill(String(в[i])); await зн('08_обхвати_аркуш'); await стор.click('#аркуш-готово'); await пауза(500);
    const р = await стор.evaluate(() => [...document.querySelectorAll('#mirror-work button')].find(b => /^Обхвати/.test(b.innerText)).innerText.replace(/\s+/g, ' '));
    return {...з, рядокПісля: р, файл: '08_обхвати_аркуш_' + суф}; });
  await крок('рядок_розширені', async () => { const з = await закриття(() => відкритиРядок('Розширені виміри'));
    await відкритиРядок('Розширені виміри'); await стор.locator('#аркуш input').first().fill('58'); await зн('09_розширені_аркуш'); await стор.click('#аркуш-готово'); await пауза(500);
    const р = await стор.evaluate(() => [...document.querySelectorAll('#mirror-work button')].find(b => /Розширені виміри/.test(b.innerText)).innerText.replace(/\s+/g, ' '));
    return {...з, рядокПісля: р, файл: '09_розширені_аркуш_' + суф}; });
  await крок('рядок_люди', async () => { const з = await закриття(() => відкритиРядок('Люди на цьому телефоні'));
    await відкритиРядок('Люди на цьому телефоні'); await зн('10_люди_аркуш'); const т = await стор.evaluate(() => document.getElementById('аркуш-тіло').innerText.replace(/\s+/g, ' ').slice(0, 200));
    await стор.click('#аркуш-готово'); return {...з, текстАркуша: т, файл: '10_люди_аркуш_' + суф}; });
  await крок('профіль_низ', async () => { await стор.evaluate(() => document.getElementById('mirror-work').scrollTo(0, 99999)); await пауза(300); await зн('11_профіль_низ');
    return {текст: await текст(), здоровя: await стор.evaluate(здоровя), файл: '11_профіль_низ_' + суф}; });
  await крок('зберегти_і_продовжити', async () => { await стор.evaluate(() => document.getElementById('mirror-work').scrollTo(0, 0));
    const до = await текст(); await стор.click('[data-ux=pair-profile-done]'); await пауза(1500);
    await зн('12_після_зберегти_і_продовжити'); return {режимПісля: await стор.evaluate(() => Екран.стан.режим), було: до.slice(0, 200), файл: '12_після_зберегти_і_продовжити_' + суф}; });

  await крок('збереження_після_перезавантаження', async () => { await стор.reload({waitUntil: 'load'}); await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
    await стор.click('#mirror-intro button').catch(() => {}); await пауза(1000); const головний = await текст();
    await стор.click('#mirror-person'); await пауза(1200); await зн('12а_профіль_після_перезавантаження');
    const п = await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 520)); await дому();
    return {головнийПісля: головний.slice(0, 120), профільПісля: п, фото: await стор.evaluate(() => зрізПрофіляП().фото.стан), файл: '12а_профіль_після_перезавантаження_' + суф}; });
  /* головний екран */
  await крок('головний', async () => { await зн('13_головний');
    const ід = await стор.evaluate(() => ({правий: !!document.querySelector('#правий,.правий'), бік: !!document.querySelector('#бік,.бік'), шапка: [...document.querySelectorAll('#mirror-home,#mirror-style,#mirror-person')].map(е => е.id + ':' + Math.round(е.getBoundingClientRect().width)),
      кнопки: [...document.querySelectorAll('#mirror-work [data-ux]')].filter(е => е.offsetParent).map(е => е.innerText.replace(/\s+/g, ' ').trim()).filter(Boolean)}));
    return {...ід, текст: await текст(), здоровя: await стор.evaluate(здоровя), файл: '13_головний_' + суф}; });
  await крок('мікрофон', async () => { await дому(); await стор.click('#чат-мікрофон'); await пауза(1500); await зн('15_мікрофон');
    const н = await стор.evaluate(() => [...document.querySelectorAll('#mirror-conversation *')].filter(е => е.children.length === 0 && /Мікрофон/.test(е.innerText || '')).map(е => е.innerText.slice(0, 200)));
    /* правка надиктованого рукою: у поле можна дописати й виправити з клавіатури */
    await стор.fill('#чат-поле', 'надиктовано'); await стор.locator('#чат-поле').press('End'); await стор.keyboard.type(' і виправлено рукою');
    return {підказка: н, значенняПоля: await стор.evaluate(() => document.getElementById('чат-поле').value), файл: '15_мікрофон_' + суф}; });

  /* нагода: плитки, умови, правка рядків, палітра, збереження */
  await крок('плитки_нагоди', async () => { await дому(); await стор.locator('[data-ux=pair-occasion]:visible').first().click(); await пауза(1000); await скинути(); await зн('16_плитки_нагоди');
    const п = await стор.evaluate(() => [...document.querySelectorAll('#mirror-choices [data-ux=occasion]')].map(б => б.innerText.trim() + ':' + б.dataset.value));
    return {кількість: п.length, плитки: п, здоровя: await стор.evaluate(здоровя), файл: '16_плитки_нагоди_' + суф}; });
  await крок('плитка_вибір', async () => { await стор.click('[data-ux=occasion][data-value=побачення]'); await пауза(700);
    const пр = await стор.evaluate(() => [...document.querySelectorAll('#mirror-choices [data-ux=occasion]')].map(б => б.dataset.value + ':' + б.getAttribute('aria-pressed')));
    await стор.click('[data-ux=occasion][data-value=""]'); await пауза(700); await зн('17_плитка_інше'); const інше = await стор.evaluate(() => ({ар: !!Екран.стан.аркуш, діал: [...document.querySelectorAll('dialog[open]')].map(д => д.id), шухляда: document.documentElement.dataset.drawer, активний: document.activeElement && document.activeElement.id}));
    await скинути(); await стор.click('[data-ux=occasion][data-value=побачення]'); await пауза(500);
    return {післяПобачення: пр, післяІнше: інше, файл: '17_плитка_інше_' + суф}; });
  await крок('умови_нагоди', async () => { await стор.click('[data-ux=pair-summary]:visible'); await пауза(1200); await скинути(); await зн('18_умови_нагоди');
    return {текст: await текст(), здоровя: await стор.evaluate(здоровя), файл: '18_умови_нагоди_' + суф}; });
  await крок('умови_уточнити_і_цілі', async () => { await стор.locator('summary:has-text("Уточнити умови")').click(); await пауза(600); await зн('20_умови_уточнити');
    const р = await стор.evaluate(() => [...document.querySelectorAll('details[open] [data-ux^=pair-edit],details[open] [data-ux=pair-future]')].map(б => (б.dataset.value || '') + ':' + б.innerText.replace(/\s+/g, ' ').slice(0, 30)));
    await стор.click('[data-ux=pair-goal][data-value=експресія]'); await пауза(500);
    return {рядки: р, ціль: await стор.evaluate(() => [...document.querySelectorAll('[data-ux=pair-goal]')].map(б => б.dataset.value + ':' + (б.getAttribute('aria-pressed') || б.className))), файл: '20_умови_уточнити_' + суф}; });
  await крок('умови_правка_рядка', async () => { await меню('pair-summary'); await скинути(); await стор.evaluate(() => document.querySelectorAll('details').forEach(д => { if (/Уточнити умови/.test(д.innerText)) д.open = true; })); await пауза(500); const р = async () => { await стор.evaluate(() => { const к = [...document.querySelectorAll('[data-ux=collapse]')].find(е => е.offsetParent); if (к && innerWidth < 700) к.click(); }); await пауза(300); await стор.evaluate(() => document.querySelectorAll('details').forEach(д => { if (/Уточнити умови/.test(д.innerText)) д.open = true; })); await пауза(300); await стор.evaluate(() => document.querySelector('details [data-ux=pair-edit][data-value=дрес]').click()); await пауза(700); };
    const з = await закриття(р); await р(); await зн('19_умови_правка_ошатності'); const т = await стор.evaluate(() => document.getElementById('аркуш-тіло').innerText.replace(/\s+/g, ' ').slice(0, 200));
    await стор.locator('#аркуш select').first().selectOption({label: 'Коктейльне'}).catch(() => {}); await пауза(500);
    await стор.click('#аркуш-готово'); await пауза(600);
    return {...з, текстАркуша: т, рядокПісля: await стор.evaluate(() => document.querySelector('details [data-ux=pair-edit][data-value=дрес]').closest('div,section,li').innerText.replace(/\s+/g, ' ').slice(0, 160)), файл: '19_умови_правка_ошатності_' + суф}; });
  await крок('палітра_екран_і_назад', async () => { await скинути(); await стор.click('[data-ux=pair-palette]:visible'); await пауза(1500); await зн('21_палітра');
    const о = {режим: await стор.evaluate(() => Екран.стан.режим), текст: await текст(), здоровя: await стор.evaluate(здоровя), чипів: await стор.evaluate(() => document.querySelectorAll('#пал-картка button').length)};
    await стор.locator('#mirror-work [data-ux=pair-home], #mirror-work button:has-text("До люстерка")').first().click(); await пауза(800); о.післяНазад = await стор.evaluate(() => Екран.стан.режим); о.файл = '21_палітра_' + суф; return о; });
  await крок('зберегти_нагоду_і_мої_нагоди', async () => { await меню('pair-summary'); await скинути();
    await стор.click('[data-ux=pair-save-case]:visible'); await пауза(900); await зн('22_зберегти_нагоду');
    const форма = await стор.evaluate(() => ({ар: !!Екран.стан.аркуш, назва: (document.getElementById('аркуш-назва') || {}).innerText, т: document.getElementById('аркуш-тіло').innerText.replace(/\s+/g, ' ').slice(0, 200)}));
    const кн = await стор.locator('#аркуш button:has-text("Зберегти як новий"), #аркуш button:has-text("Зберегти")').first().click().then(() => 'клік').catch(е => 'нема кнопки'); await пауза(900); await скинути();
    await меню('cases'); await зн('23_мої_нагоди'); const список = await текст();
    return {форма, кнопкаЗбереження: кн, мої_нагоди: список, файл: '23_мої_нагоди_' + суф}; });
  await крок('нагоди_видалення_з_підтвердженням', async () => { const о = {};
    const всі = await стор.evaluate(() => [...document.querySelectorAll('#mirror-work button')].filter(б => б.offsetParent).map(б => б.id + '|' + б.innerText.replace(/\s+/g, ' ').slice(0, 24)));
    о.кнопки = всі;
    const вид = стор.locator('#mirror-work button:has-text("Видалити"), #mirror-work button[aria-label*="идали"]').first();
    if (!(await вид.count())) { о.видалення = 'кнопки «Видалити» нема'; return о; }
    await вид.click(); await пауза(600); await зн('24_видалення_перший_дотик'); о.післяПершого = await текст();
    await вид.click(); await пауза(800); о.післяДругого = await текст(); о.файл = '24_видалення_перший_дотик_' + суф; return о; });
  await крок('новий_сценарій', async () => { const н = стор.locator('#сцн-новий'); const є = await н.count(); if (є) { await н.click(); await пауза(900); }
    return {кнопка: є, режимПісля: await стор.evaluate(() => Екран.стан.режим)}; });

  /* меню «Можливості»: кожен пункт відкривається */
  const пункти = ['pair-occasion', 'pair-summary', 'pair-palette', 'compose', 'assess', 'anchor', 'catalog', 'buy', 'closet', 'library', 'cases', 'profile', 'pair-measures', 'my-colors', 'pair-drape', 'write', 'access', 'pair-test'];
  await крок('меню_пункти', async () => { const о = {};
    for (const п of пункти) { try { await меню(п); await зн('меню_' + п);
      о[п] = {режим: await стор.evaluate(() => Екран.стан.режим), заг: await стор.evaluate(() => (document.querySelector('#mirror-heading h1') || {}).innerText), аркуш: await ар(),
        діалоги: await стор.evaluate(() => [...document.querySelectorAll('dialog[open]')].map(д => д.id + ':' + д.innerText.replace(/\s+/g, ' ').slice(0, 120))), здоровя: await стор.evaluate(здоровя), файл: 'меню_' + п + '_' + суф};
      } catch (е) { о[п] = {помилка: String(е).split('\n')[0].slice(0, 160)}; await скинути(); } }
    return о; });
  await крок('меню_у_планах', async () => { await дому(); await стор.locator('[data-ux=pair-plans]:visible').first().click(); await пауза(900); await зн('25_у_планах');
    return {режим: await стор.evaluate(() => Екран.стан.режим), текст: await текст(), діалоги: await стор.evaluate(() => [...document.querySelectorAll('dialog[open]')].map(д => д.innerText.replace(/\s+/g, ' ').slice(0, 300))), файл: '25_у_планах_' + суф}; });
  await крок('тема_оформлення', async () => { await дому(); await стор.click('#mirror-style'); await пауза(800); await зн('26_оформлення_діалог');
    const варіанти = await стор.evaluate(() => [...document.querySelectorAll('[data-ux=hand]')].map(б => б.dataset.value + ':' + б.innerText.replace(/\s+/g, ' ')));
    const до = await стор.evaluate(() => document.documentElement.dataset.hand); await стор.locator('[data-ux=hand]').nth(2).click(); await пауза(2800); await скинути(); await зн('27_оформлення_клини');
    return {варіанти, до, після: await стор.evaluate(() => document.documentElement.dataset.hand), збережено: await стор.evaluate(() => localStorage.getItem('liusterko-material')), файл: '27_оформлення_клини_' + суф}; });
  await крок('темна_тема_системи', async () => { const ф = () => стор.evaluate(() => getComputedStyle(document.body).backgroundColor + ' | ' + getComputedStyle(document.documentElement).getPropertyValue('color-scheme'));
    const до = await ф(); await стор.emulateMedia({colorScheme: 'dark'}); await пауза(700); await зн('28_темна_система'); const після = await ф(); await стор.emulateMedia({colorScheme: 'light'});
    return {світла: до, темна: після, файл: '28_темна_система_' + суф}; });
  await крок('розмова_без_моделі', async () => { await стор.fill('#чат-поле', 'Іду на побачення в ресторан, увечері'); await зн('14_розмова_введено');
    const відкл = await стор.evaluate(() => document.getElementById('чат-слати').disabled); await стор.click('#чат-слати'); await пауза(45000); await зн('14_розмова_без_моделі_відповідь');
    const о = await стор.evaluate(() => ({стрічка: document.getElementById('mirror-thread').innerText.replace(/\s+/g, ' ').slice(0, 400), статус: document.getElementById('mirror-chat-status').innerText, поле: document.getElementById('чат-поле').value}));
    return {кнопкаСлатиБулаВимкнена: відкл, ...о, запитівДоМоста: S.міст.length, файл: '14_розмова_без_моделі_відповідь_' + суф}; });

  await крок('нова_версія', async () => { await стор.route('**/build.txt*', r => r.fulfill({status: 200, contentType: 'text/plain', body: 'f'.repeat(40) + '\n'}));
    let навіг = 0; стор.on('framenavigated', ф => { if (ф === стор.mainFrame()) навіг++; });
    await дому(); await стор.evaluate(() => перевіритиНовішуЗбірку()); await пауза(1500); await зн('29_нова_версія_смужка');
    const видно = await стор.evaluate(() => { const е = document.getElementById('нова-версія'); return !е.hidden && e_ok(е); function e_ok(x){ return x.getBoundingClientRect().height > 0; } });
    const текстСмужки = await стор.evaluate(() => document.getElementById('нова-версія').innerText.replace(/\s+/g, ' '));
    const урл0 = стор.url(); await пауза(2500); const навігДоКліку = навіг;
    return {видно, текстСмужки, навігацій_до_кліку: навігДоКліку, адреса: урл0.slice(0, 80), файл: '29_нова_версія_смужка_' + суф}; });
  await крок('нова_версія_оновити', async () => { const до = стор.url(); await стор.click('#нова-версія-кн'); await пауза(2500);
    return {адресаДо: до.slice(-60), адресаПісля: стор.url().slice(-90)}; });

  fs.writeFileSync(path.join(process.env.SHOTS || __dirname, 'результати_' + суф + '.json'), JSON.stringify({розмір, консоль: S.консоль, зовнішніЗапити: S.зовнішні.length, запитівДоМоста: S.міст.length, рез}, null, 1));
  console.log('готово', розмір, Object.entries(рез).filter(([, v]) => !v.ок).map(([k]) => k));
  await S.браузер.close();
})().catch(е => { console.error(е); process.exit(1); });
