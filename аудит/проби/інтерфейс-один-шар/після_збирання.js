/* Екрани ПІСЛЯ збирання без моделі (доробка #6457): сторінці дають готовий прогін образів записом у сховище (`образи` в
   IndexedDB — той самий запис, що пише `зберегтиОбраз`; картинки — прості плями з `фікстура/`), далі — ті самі кроки, що в
   `інтерфейс-перелік-1/після_живої.js`, і ще рядки 12, 41, 56, 60, 62. Модель і міст не кличемо (міст відповідає 503).
   Запуск: KORIN=<тека збірки> SHOTS=<тека знімків> NODE_PATH=<playwright> node після_збирання.js <телефон|к1280|к1440>
   Пише `знімки/ж_<крок>_<розмір>.png` і `результати_збирання_<розмір>.json`; та сама послідовність біжить на збірці «до» й «після». */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок, БАЗА} = require('./спільне.js');
const здоровя = require('./здоровя.js');
const розмір = process.argv[2] || 'телефон', стан = undefined;
const суф = {телефон: 'тел', к1280: '1280', к1440: '1440'}[розмір];
const рез = {}, пауза = мс => new Promise(р => setTimeout(р, мс));
const Ф = н => БАЗА + '/фікстура/' + н;
const річ = (i, назва, слот, ціна) => ({id: 'тест@' + i, назва, слот, ціна, фото: Ф('річ-' + i + '.png'), фото_усі: [Ф('річ-' + i + '.png')],
  урл: 'https://shop.example/item-' + i, крамниця: 'shop.example', наявність: true});
const картка = (рука, текст, опис, речі, i) => ({рука: String(рука), позиція: i, текст, опис, речі, мітки: [], знахідки: [], питання: [], етапи: {}, свідомі: [],
  фото_не_ті: [], дібрав_код_слоти: [], картинка: Ф('образ-' + (i + 1) + '.png')});
const П = {в: 'ПОКАЗ-V1', збірка: 'тест', каталог: 'т', профіль: 'Оля', прогін: 'пров-1', розклад: '1234', випадок_рядок: 'Побачення · ввечері · ресторан',
  картки: [
    картка(1, 'Цей образ для вечора: сукня й тепле пальто.', 'Sweater dress with a coat', [річ(1, 'Сукня міді трикотажна', 'сукня', 2400), річ(2, 'Пальто вовняне', 'верх', 5200), річ(3, 'Ботильйони шкіряні', 'взуття', 3100)], 0),
    картка(2, 'Другий образ — спокійніший, зі спідницею.', 'Skirt and knit', [річ(4, 'Спідниця плісе', 'низ', 1900), річ(5, 'Светр тонкий', 'верх', 1700), річ(6, 'Лофери', 'взуття', 2800)], 1),
    картка(3, 'Третій — з акцентом у сумці.', 'Trousers and bag', [річ(7, 'Штани прямі', 'низ', 2100), річ(1, 'Сукня міді трикотажна', 'сукня', 2400)], 2)]};



(async () => {
  const S = await відкрити(розмір, {стан});
  const {стор} = S;
  await S.ctx.grantPermissions(['clipboard-read', 'clipboard-write'], {origin: 'http://127.0.0.1:8765'}).catch(() => {});
  стор.setDefaultTimeout(20000);
  const зн = ім => знімок(стор, 'ж_' + ім + '_' + суф);
  const скинути = async () => { for (let i = 0; i < 3; i++) { await стор.evaluate(() => { const з = document.querySelector('#збій-прибрати'); if (з) з.click();
      if (Екран.стан.аркуш) закритиАркуш(); document.querySelectorAll('dialog[open]').forEach(д => д.close());
      const к = [...document.querySelectorAll('[data-ux=collapse]')].find(е => е.offsetParent); if (к) к.click(); }); await пауза(200); } };
  const дому = async () => { await скинути(); await стор.click('#mirror-home'); await пауза(600); await скинути(); };
  const меню = async п => { await дому(); await стор.locator('[data-ux=features]:visible').first().click(); await пауза(500);
    await стор.locator('#mirror-work [data-ux="' + п + '"]:visible').first().click(); await пауза(1500); };
  const лічильник = () => стор.evaluate(() => (document.querySelector('#mirror-work').innerText.match(/(\d) \/ (\d)\s+оцінено (\d) з (\d)/) || []).slice(1).join('/'));
  const крок = async (ід, ф) => { try { рез[ід] = Object.assign({ок: true}, await ф() || {}); }
    catch (е) { рез[ід] = {ок: false, помилка: String(е).replace(/\x1b\[[0-9;]*m/g, '').split('\n').slice(0, 3).join(' ⏎ ').slice(0, 300)}; console.log('✗', ід, рез[ід].помилка); await скинути().catch(() => {}); } };
  const з_ = () => стор.evaluate(здоровя);

  await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await пауза(2000); await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
  await стор.evaluate(async п => { п.сценарій_знімок = станСценарію(); п.сценарій = {ід: null, назва: 'Побачення'}; const d = await дб(); await tx(d, 'образи', 'readwrite', s => s.put({ключ: 'пров-1', прогін: 'пров-1', час: '2026-12-10T18:00:00.000Z', випадок: п.випадок_рядок, П: п}, 'пров-1')); }, П);
  /* лічильник викликів `замінитиРічП` — чи дійшла дія до функції і з якою позицією (поведінку функції не міняємо) */
  await стор.evaluate(() => { window.__зам = []; const о = замінитиРічП; window.замінитиРічП = (...а) => { window.__зам.push({поз: а[0], ід: а[1], позНаЕкрані: Екран.стан.образ.поз, екран: Екран.стан.режим}); return о(...а); }; });
  await крок('бібліотека', async () => { await меню('library'); await зн('01_бібліотека');
    return {образів: await стор.locator('[id^=біб-образ-]').count(), текст: await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 400)), здоровя: await з_(), файл: 'ж_01_бібліотека_' + суф}; });
  await крок('образ_картка', async () => { await стор.click('#біб-образ-0'); await пауза(2000); await зн('02_образ');
    const о = await стор.evaluate(() => ({режим: Екран.стан.режим, речей: document.querySelectorAll('[data-ux=pair-piece]').length, шухляда: document.documentElement.dataset.drawer,
      кнопки: [...document.querySelectorAll('#mirror-work button')].filter(б => б.offsetParent).map(б => б.innerText.replace(/\s+/g, ' ').trim()).filter(Boolean),
      слова_код: /(^|[^а-яіїєґ])код([^а-яіїєґ]|$)/i.test(document.querySelector('#mirror-work').innerText)}));
    return {...о, лічильник: await лічильник(), здоровя: await з_(), файл: 'ж_02_образ_' + суф}; });
  await крок('перемикання', async () => { const л = [await лічильник()];
    await стор.click('#пж-далі'); await пауза(900); л.push(await лічильник()); await зн('03_образ_2');
    await стор.click('#пж-низ-далі'); await пауза(900); л.push(await лічильник());
    await стор.click('#пж-назад'); await пауза(900); л.push(await лічильник());
    await стор.click('#пж-низ-назад'); await пауза(900); л.push(await лічильник());
    return {послідовність: л, файл: 'ж_03_образ_2_' + суф}; });
  await крок('картка_речі_замінити', async () => { await стор.locator('[data-ux=pair-piece]:visible').nth(1).click(); await пауза(1200); await зн('04_річ_діалог');
    const д = await стор.evaluate(() => ({назва: document.getElementById('mirror-sheet-title').innerText, т: document.getElementById('mirror-sheet-content').innerText.replace(/\s+/g, ' ').slice(0, 300), кнопки: [...document.querySelectorAll('#mirror-sheet button')].map(б => (б.dataset.ux || '') + '|' + б.innerText.replace(/\s+/g, ' '))}));
    await стор.locator('#mirror-sheet [data-ux=pair-native-replace]').first().click().catch(() => {}); await пауза(1200); await зн('05_після_не_ця');
    const п = await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').match(/Ти позначила[^.]*\.[^.]*\./) || [''])[0];
    await скинути(); const пов = стор.locator('#обр-не-ця-повернути');
    let післяПовернути = 'кнопки нема'; if (await пов.count()) { await пов.click(); await пауза(800); післяПовернути = await стор.evaluate(() => /Ти позначила/.test(document.querySelector('#mirror-work').innerText) ? 'позначка лишилась' : 'позначка зникла'); }
    return {діалог: д, позначка: п, післяПовернути, речейВОбразіПісля: await стор.locator('[data-ux=pair-piece]').count(), виклики_замінитиРічП: await стор.evaluate(() => window.__зам), екранПісля: await стор.evaluate(() => (window.екранЖінки ? екранЖінки() : (document.documentElement.dataset.pairPage || document.documentElement.dataset.room))), файл: 'ж_05_після_не_ця_' + суф}; });
  await крок('вердикт', async () => { const н = await стор.evaluate(() => { const к = document.querySelector('[id^=зап-]'); return к ? к.id.replace('зап-', '') : '0'; });
    await стор.locator('[data-код=as_is]:visible').first().click(); await пауза(300); await стор.locator('#ком-' + н).fill('Перевірка вердикту рукою.'); await стор.locator('#зап-' + н).click(); await пауза(1200); await зн('06_вердикт');
    return {стан: await стор.evaluate(() => (document.body.innerText.match(/[^.\n]*(записано|Записано)[^.\n]*/) || [''])[0]), лічильник: await лічильник(), файл: 'ж_06_вердикт_' + суф}; });
  await крок('зворот_і_примірка', async () => { const зв = стор.locator('[data-ux=pair-reverse]').first(); await зв.click(); await пауза(900);
    const плитки = await стор.evaluate(() => { const г = document.querySelector('.pair-reverse-pieces'); if (г) г.scrollIntoView({block: 'center'}); return [...document.querySelectorAll('.pair-reverse-pieces [data-ux=pair-piece]')].map(б => ({підпис: б.getAttribute('aria-label'), зображення: !!б.querySelector('img,svg,canvas,[style*=background]'), текст: b_(б)})); function b_(б){ return б.innerText.trim().slice(0, 40); } }); await пауза(400); await зн('07_зворот');
    const т1 = await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 200)); await зв.click().catch(() => {});
    await стор.locator('#mirror-work button:visible', {hasText: 'Приміряти на себе'}).first().click(); await пауза(3000); await зн('08_примірка');
    return {плитки, зворотТекст: т1, примірка: await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 260)), файл: 'ж_08_примірка_' + суф}; });
  await крок('усі_образи_і_сценарій', async () => { await скинути(); const б = стор.locator('#до-бібліотеки'); if (!(await б.count())) await стор.locator('#біб-образ-0').click().catch(() => {});
    await б.click(); await пауза(1200); const р1 = await стор.evaluate(() => Екран.стан.режим);
    await стор.click('#біб-образ-0'); await пауза(1500); await стор.click('#обр-сценарій'); await пауза(1500); await зн('09_сценарій_образу'); const р2 = await стор.evaluate(() => ({режим: Екран.стан.режим, т: document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 260)}));
    return {післяУсіОбрази: р1, післяСценарій: р2, здоровя: await з_(), файл: 'ж_09_сценарій_образу_' + суф}; });
  await крок('скопіювати_вердикти', async () => { await дому(); await стор.click('#mirror-person'); await пауза(1500);
    await стор.locator('summary:has-text("Вердикти на цьому телефоні")').click(); await пауза(500); await зн('10_вердикти_секція');
    await стор.click('#ж-копія'); await пауза(1200);
    const буф = await стор.evaluate(() => navigator.clipboard.readText().catch(е => 'ПОМИЛКА ' + е));
    return {статус: await стор.evaluate(() => [...document.querySelectorAll('#mirror-work *')].filter(е => !е.children.length && /Скопійовано|не вдалось/i.test(е.innerText || '')).map(е => е.innerText).join(' | ')),
      довжина: буф.length, початок: буф.slice(0, 160), маєКолонки: /вердикт_людини/.test(буф), маєJSON: /"wear"/.test(буф), файл: 'ж_10_вердикти_секція_' + суф}; });

  /* рядки, що без моделі видно, але в переліку стояли «не перевірено» або не зняті на екранах після збирання */
  const ФОТО = path.resolve(__dirname, '../../../джерела/аудит/фото_v2');
  const ВБРАННЯ = path.join(ФОТО, 'ж-02675@sunwin-store.com.jpg');
  await крок('знак_додому_62', async () => { await меню('library'); const до = await стор.evaluate(() => (window.екранЖінки ? екранЖінки() : (document.documentElement.dataset.pairPage || document.documentElement.dataset.room)));
    await стор.click('#mirror-home'); await пауза(800); await зн('11_знак_додому');
    return {було: до, стало: await стор.evaluate(() => (window.екранЖінки ? екранЖінки() : (document.documentElement.dataset.pairPage || document.documentElement.dataset.room))), шухляда: await стор.evaluate(() => document.documentElement.dataset.drawer || ''), файл: 'ж_11_знак_додому_' + суф}; });
  await крок('аркуш_закривається_13', async () => { await скинути(); await стор.click('#mirror-person'); await пауза(1200);
    const р = стор.locator('#mirror-work button', {hasText: 'Як до тебе звертатися?'}); const о = {};
    const ар = () => стор.evaluate(() => !!Екран.стан.аркуш);
    await р.first().click(); await пауза(600); о.відкрився = await ар(); await зн('12_аркуш_відкритий'); await стор.click('#аркуш-готово'); await пауза(450); о.готово = !(await ар());
    await р.first().click(); await пауза(600); await стор.mouse.click(розмір === 'телефон' ? 195 : 12, розмір === 'телефон' ? 60 : 12); await пауза(450); о.заслона = !(await ар());
    await р.first().click(); await пауза(600); await стор.keyboard.press('Escape'); await пауза(450); о.escape = !(await ар());
    return {...о, файл: 'ж_12_аркуш_відкритий_' + суф}; });
  await крок('люди_нова_і_перемикання_12', async () => { await скинути(); await стор.click('#mirror-person'); await пауза(1000);
    await стор.locator('#mirror-work button', {hasText: 'Люди на цьому телефоні'}).first().click(); await пауза(700);
    const чит = () => стор.evaluate(() => [...document.querySelectorAll('#пф-вибір option')].map(о => о.textContent + (о.selected ? '*' : '')));
    const до = await чит(); await зн('13a_люди_до');
    await стор.click('#пф-новий'); await пауза(1500); await зн('13_люди_нова');
    const після = await чит(); const значення = await стор.evaluate(() => [...document.querySelectorAll('#пф-вибір option')].map(о => о.value));
    if (значення.length > 1) await стор.evaluate(в => { const с = document.getElementById('пф-вибір'); с.value = в; с.dispatchEvent(new Event('change', {bubbles: true})); }, значення[0]);
    await пауза(1500); await зн('13b_люди_перемкнуто');
    return {до, після, післяПеремикання: await чит(), екран: await стор.evaluate(() => Екран.стан.режим), файл: 'ж_13_люди_нова_' + суф}; });
  await крок('чернетка_нагоди_41', async () => { await скинути(); await дому(); await стор.locator('[data-ux=pair-occasion]:visible').first().click(); await пауза(1000);
    await стор.click('[data-ux=occasion][data-value=побачення]'); await пауза(800);
    const до = await стор.evaluate(() => полеВипадкуП('сц-нагода')); await пауза(1500);
    await стор.reload(); await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000}); await пауза(2500);
    await стор.click('#mirror-intro button').catch(() => {}); await пауза(500);
    return {нагодаДо: до, нагодаПісляПерезавантаження: await стор.evaluate(() => полеВипадкуП('сц-нагода')), екран: await стор.evaluate(() => (window.екранЖінки ? екранЖінки() : (document.documentElement.dataset.pairPage || document.documentElement.dataset.room)))}; });
  await крок('мої_речі_додати_60', async () => { await меню('closet'); await зн('14_мої_речі'); const т0 = await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 200));
    await стор.locator('[data-ux=rack-new-own]:visible, #mirror-work button:has-text("Додати свою річ")').first().click(); await пауза(1200); await зн('15_додати_річ');
    return {до: т0, форма: await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 400)), файл: 'ж_15_додати_річ_' + суф}; });
  await крок('оцінити_вбрання_56', async () => { await скинути(); await дому(); await стор.locator('[data-ux=assess]:visible').first().click(); await пауза(1200); await зн('16_оцінити_порожньо');
    const до = await стор.evaluate(() => document.getElementById('оц-оцінити').disabled);
    await стор.setInputFiles('#оц-файл', {name: 'vbrannia.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(ВБРАННЯ)}); await пауза(2500);
    await стор.fill('#оц-питання', 'Що скажеш про це вбрання?'); await пауза(500); await зн('17_оцінити_фото_додано');
    return {кнопкаВимкненаДо: до, кнопкаВимкненаПісля: await стор.evaluate(() => document.getElementById('оц-оцінити').disabled), текст: await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 300)), здоровя: await з_(), файл: 'ж_17_оцінити_фото_додано_' + суф}; });

  fs.writeFileSync(path.join(process.env.SHOTS || __dirname, 'результати_збирання_' + суф + '.json'), JSON.stringify({розмір, консоль: S.консоль, рез}, null, 1));
  console.log('готово', розмір, Object.entries(рез).filter(([, v]) => !v.ок).map(([k]) => k));
  await S.браузер.close();
})().catch(е => { console.error(е); process.exit(1); });
