/* Додатковий прохід без моделі (доробка за листом ведучої): профілі «Люди», знак додому, макіяж/відтінок губ, палітра, чернетка нагоди після перезавантаження, ручне складання, «Додати свою річ». Запуск: РОЗМІР=<телефон|к1280|к1440> NODE_PATH=… node додатково.js: «Оцінити вбрання» з фото на комп'ютерному розмірі 1280×800. Модель — лише стенд
   `ZHYVA=sonnet` (`claude -p`), міст не кличемо. Профіль заповнюється тим самим способом, що в `прохід.js`.
   Запуск: ZHYVA=sonnet NODE_PATH=<теку з playwright> node жива_сцена_2.js
   Пише знімки `знімки/ж2_<режим>_*_<розмір>.png` і `результати_оцінка_<режим>_<розмір>.json`. Змінні: РОЗМІР, БЕЗ_ПИТАННЯ, КРОКІВ. Коду продукту не міняє. */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок} = require('./спільне.js');
const здоровя = require('./здоровя.js');
const ФОТО = path.resolve(__dirname, '../../../джерела/аудит/фото_v2');
const ВБРАННЯ = path.join(ФОТО, 'ж-02675@sunwin-store.com.jpg'), ПОРТРЕТ = path.join(ФОТО, 'ж-07560@natalibolgar.com.jpg');
const пауза = мс => new Promise(р => setTimeout(р, мс));
const рез = {};
const РОЗ = process.env.РОЗМІР || 'к1280', ОБРАНІ = (process.env.КРОКИ || '').split(',').filter(Boolean), СУФ = ({телефон: 'тел', к1280: '1280', к1440: '1440'})[РОЗ], РЕЖИМ = process.env.ZHYVA ? 'жива' : 'без_моделі';

(async () => {
  const S = await відкрити(РОЗ, {живий: true});
  const {стор} = S; стор.setDefaultTimeout(30000);
  const зн = ім => знімок(стор, 'дод_' + ім + '_' + СУФ);
  const текст = () => стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' '));
  const скинути = async () => { await стор.evaluate(() => { if (Екран.стан.аркуш) закритиАркуш(); document.querySelectorAll('dialog[open]').forEach(д => д.close()); }); await пауза(300); };
  const рядок = async р => { await стор.locator('#mirror-work button', {hasText: р}).first().click(); await пауза(700); };
  await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
  await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
  await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
  /* профіль: ім'я, кольори, обхвати, портрет */
  await стор.setInputFiles('#ф-портрет input[type=file]', {name: 'portret.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(ПОРТРЕТ)}); await пауза(+(process.env.ЧЕКАТИ_ПОРТРЕТ || 15000)); await скинути();
  await рядок('Твої кольори'); for (let i = 0; i < 3; i++) await стор.locator('#аркуш select').nth(i).selectOption({index: 3}); await стор.click('#аркуш-готово'); await пауза(500);
  await рядок('Обхвати'); { const в = [168, 38, 92, 72, 98]; for (let i = 0; i < 5; i++) await стор.locator('#аркуш input').nth(i).fill(String(в[i])); await стор.click('#аркуш-готово'); await пауза(500); }
  await стор.click('[data-ux=pair-profile-done]'); /* «Зберегти й продовжити» дочитує кольори з портрета й лише тоді веде на головний: ждемо його, інакше він пізніше витягне зі сторінки оцінки */ await стор.waitForFunction(() => /Зібрати образ/.test(document.querySelector('#mirror-work').innerText), null, {timeout: 60000}); await пауза(800);
  const скинути2 = async () => { await стор.evaluate(() => { try { if (Екран.стан.аркуш) закритиАркуш(); } catch {} document.querySelectorAll('dialog[open]').forEach(д => { try { д.close(); } catch {} }); try { closeDrawer?.(); } catch {} }); await пауза(300); };
  const видимі = () => стор.evaluate(() => [...document.querySelectorAll('button,[role=button],a,summary,select,input,textarea')].filter(б => б.offsetParent).map(б => (б.id || '') + '|' + (б.dataset.ux || '') + '|' + ((б.innerText || б.value || б.placeholder || '').trim().slice(0, 40))).slice(0, 80));
  const меню = async п => { await скинути2(); await стор.click('#mirror-home'); await пауза(600); await скинути2(); await стор.locator('[data-ux=features]:visible').first().click(); await пауза(500); await стор.locator('#mirror-work [data-ux="' + п + '"]:visible').first().click(); await пауза(1200); };
  const відкритиУточнити = () => стор.evaluate(() => document.querySelectorAll('details').forEach(д => { if (/Уточнити умови/.test(д.innerText)) д.open = true; }));
  const крок = async (ім, ф) => { if (ОБРАНІ.length && !ОБРАНІ.includes(ім)) return; try { рез[ім] = await ф(); } catch (е) { рез[ім] = {помилка: String(е.message).slice(0, 300)}; } console.log('==', ім, JSON.stringify(рез[ім]).slice(0, 900)); };
  /* головний → відкриваємо меню «Можливості» */
  await крок('розвідка_головний', async () => ({текст: (await текст()).slice(0, 300), видимі: (await видимі()).slice(0, 30)}));
  await крок('знак_додому', async () => {
    await меню('library'); const а = (await текст()).slice(0, 80); await зн('знак_до_образи');
    await стор.evaluate(() => document.getElementById('mirror-home').click()); await пауза(900);
    const б = await текст(); await зн('знак_після');
    return {було: а, стало: б.slice(0, 100), навМожливості: /Зібрати образ/.test(б)};
  });
  await крок('люди_розвідка', async () => {
    await стор.evaluate(() => document.getElementById('mirror-person').click()); await пауза(900);
    await стор.locator('#mirror-work button', {hasText: 'Люди на цьому'}).first().click(); await пауза(900);
    await зн('люди_аркуш_відкрито');
    const опції1 = await стор.evaluate(() => [...document.querySelectorAll('#пф-вибір option')].map(о => о.textContent + '|' + о.value));
    await стор.click('#пф-новий'); await пауза(1500); await зн('люди_після_нового');
    const після = await стор.evaluate(() => ({аркуш: !!Екран.стан.аркуш, режим: Екран.стан.режим, опції: [...document.querySelectorAll('#пф-вибір option')].map(о => о.textContent + '|' + о.value + '|' + о.selected), текст: document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 300), діалоги: [...document.querySelectorAll('dialog[open]')].map(д => д.innerText.slice(0, 200))}));
    /* повернутися до першого профілю: у новому «Люди» схованi на знайомстві — пробуємо через «Профіль» */
    await стор.evaluate(() => document.getElementById('mirror-person').click()); await пауза(900);
    const є = await стор.locator('#mirror-work button', {hasText: 'Люди на цьому'}).count();
    let перемикання = null;
    if (є) {
      await стор.locator('#mirror-work button', {hasText: 'Люди на цьому'}).first().click(); await пауза(900);
      await стор.selectOption('#пф-вибір', {index: 0}); await пауза(1800); await зн('люди_після_перемикання');
      перемикання = await стор.evaluate(() => ({опції: [...document.querySelectorAll('#пф-вибір option')].map(о => о.textContent + '|' + о.selected), текст: document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 300), режим: Екран.стан.режим}));
    } else { await зн('люди_нема_ряду'); перемикання = {немаРядка: true, текст: (await текст()).slice(0, 250), видимі: (await видимі()).slice(0, 20)}; }
    return {опції1, після, перемикання};
  });
  await крок('палітра_чипи', async () => {
    await меню('pair-palette'); for (let i = 0; i < 90; i++) { if (await стор.evaluate(() => document.querySelectorAll('[data-сімя]').length)) break; await пауза(1000); } await пауза(800); await зн('палітра_чипи');
    return await стор.evaluate(() => { const ч = [...document.querySelectorAll('[data-сімя]')].filter(е => е.offsetParent); const сім = []; ч.forEach(е => { const к = е.dataset.сімя; if (!сім.length || сім[сім.length - 1][0] !== к) сім.push([к, 0]); сім[сім.length - 1][1]++; }); const дет = [...document.querySelectorAll('#mirror-work details')].filter(д => д.offsetParent).map(д => (д.querySelector('summary')?.innerText || '').slice(0, 80) + ' / чипів у ній: ' + д.querySelectorAll('[data-сімя]').length); return {чипів_видно: ч.length, групи_підряд: сім.slice(0, 30), розкривачі: дет, текст: document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 300), приклад: ч.slice(0, 2).map(е => е.outerHTML.slice(0, 260)), зТитулом: ч.filter(е => (е.title || е.getAttribute('aria-describedby'))).length, відімкнено: ч.filter(е => (е.disabled || е.getAttribute('aria-disabled') === 'true')).length, рядкиПояснень: [...document.querySelectorAll('#mirror-work p, #mirror-work small')].filter(х => х.offsetParent).map(х => х.innerText.slice(0, 80)).slice(0, 12)}; });
  });
  await крок('макіяж_губи', async () => {
    await меню('pair-summary'); await відкритиУточнити(); await пауза(400);
    await стор.evaluate(() => document.querySelector('details [data-ux=pair-edit][data-value=макіяж]').click()); await пауза(1000);
    await стор.locator('#аркуш-тіло button, #аркуш-тіло label', {hasText: 'Помітний'}).first().click(); const т0 = Date.now(); let сек = null;
    for (let i = 0; i < 100; i++) { if (await стор.evaluate(() => document.querySelectorAll('#сц-губи-ряд .чип').length)) { сек = Math.round((Date.now() - т0) / 1000); break; } await пауза(1000); }
    await пауза(500); await зн('макіяж_помітний_аркуш');
    const а = {секундДоВідтінків: сек};
    Object.assign(а, await стор.evaluate(() => ({стан: document.getElementById('сц-губи-стан').innerText.slice(0, 120), у_ряду: document.querySelectorAll('#сц-губи-ряд .чип').length, решта_чипів: document.querySelectorAll('#сц-губи-решта .чип').length, решта_напис: (document.querySelector('#сц-губи-решта summary')?.innerText || '').slice(0, 100), нота: document.getElementById('сц-губи-нота').innerText.slice(0, 160)})));
    await стор.evaluate(() => document.querySelector('#сц-губи-ряд .чип')?.click()); await пауза(900);
    а.обрано = await стор.evaluate(() => document.getElementById('сц-губи-обрано')?.value ?? null);
    а.нотаПісля = await стор.evaluate(() => document.getElementById('сц-губи-нота').innerText.slice(0, 160));
    await стор.evaluate(() => { const d = document.querySelector('#сц-губи-решта details'); if (d) d.open = true; }); await пауза(400); await зн('макіяж_відтінок_обрано');
    а.свійВідтінок = await стор.evaluate(() => { document.getElementById('сц-губи-свій')?.click(); return {поле: !!(document.getElementById('сц-губи-поле') && !document.getElementById('сц-губи-поле').hidden)}; });
    await стор.evaluate(() => [...document.querySelectorAll('[data-ux=occasion]')].find(б => б.dataset.value === 'побачення')?.click()); await пауза(900);
    await стор.evaluate(() => document.querySelector('[data-ux=pair-summary]')?.click()); await пауза(900);
    await стор.evaluate(() => { const б = [...document.querySelectorAll('#mirror-work button')].find(б => /Так, збирай/.test(б.innerText)); б && б.click(); }); await пауза(2500); await зн('неповний_збирай');
    а.післяЗбирай = (await текст()).slice(0, 500); а.аркуш = await стор.evaluate(() => (Екран.стан.аркуш || '') + '|' + (document.getElementById('аркуш-тіло')?.innerText || '').replace(/\s+/g, ' ').slice(0, 200));
    return а;
  });
  await крок('чернетка_після_перезавантаження', async () => {
    await меню('pair-occasion'); await стор.evaluate(() => [...document.querySelectorAll('[data-ux=occasion]')].find(б => б.dataset.value === 'театр').click()); await пауза(1000);
    await меню('pair-summary'); await відкритиУточнити(); await пауза(300);
    await стор.evaluate(() => document.querySelector('details [data-ux=pair-edit][data-value=дрес]').click()); await пауза(700);
    await стор.locator('#аркуш select').first().selectOption({label: 'Коктейльне'}).catch(() => {}); await пауза(400); await стор.click('#аркуш-готово'); await пауза(900);
    const до = await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 400)); await зн('чернетка_до');
    await стор.reload({waitUntil: 'load'}); await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000}); await стор.click('#mirror-intro button').catch(() => {}); await пауза(1500);
    await меню('pair-summary'); await пауза(600);
    const після = await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 400)); await зн('чернетка_після');
    return {до, після};
  });
  await крок('своя_річ_розвідка', async () => {
    await меню('closet'); await зн('мої_речі');
    return {текст: (await текст()).slice(0, 300), видимі: (await видимі()).filter(х => !/^(mirror|чат)/.test(х)).slice(0, 30)};
  });
  await крок('своя_річ_додати', async () => {
    await меню('closet'); await стор.evaluate(() => document.querySelector('[data-ux=rack-new-own]').click()); await пауза(900); await зн('своя_річ_форма');
    const опції = await стор.evaluate(() => [...document.querySelectorAll('#rack-own-form [name=slot] option')].map(о => о.textContent).slice(0, 12));
    await стор.setInputFiles('#rack-own-form [name=image]', {name: 'moia-richch.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(ВБРАННЯ)}); await пауза(1500);
    await стор.fill('#rack-own-form [name=name]', 'Моя бордова сукня'); await стор.fill('#rack-own-form [name=hue]', 'бордова');
    await зн('своя_річ_заповнено');
    await стор.evaluate(() => document.querySelector('#rack-own-form button[type=submit]').click()); await пауза(2500); await зн('своя_річ_після');
    const після = (await текст()).slice(0, 300);
    await скинути2(); await меню('closet'); const списокПісля = (await текст()).slice(0, 300); await зн('мої_речі_після_додавання');
    await стор.reload({waitUntil: 'load'}); await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000}); await стор.click('#mirror-intro button').catch(() => {}); await пауза(1500);
    await меню('closet'); const післяПерезавантаження = (await текст()).slice(0, 300);
    return {опції, після, списокПісля, післяПерезавантаження};
  });
  await крок('головний_неповний_профіль', async () => {
    await стор.evaluate(() => document.getElementById('mirror-person').click()); await пауза(900);
    await стор.locator('#mirror-work button', {hasText: 'Люди на цьому'}).first().click(); await пауза(800);
    await стор.click('#пф-новий'); await пауза(1500);
    await стор.evaluate(() => document.getElementById('mirror-home').click()); await пауза(1200); await зн('неповний_головний');
    const а = {текст: (await текст()).slice(0, 400), режим: await стор.evaluate(() => Екран.стан.режим)};
    await стор.evaluate(() => document.querySelector('[data-ux=pair-occasion]')?.click()); await пауза(1200); await зн('неповний_зібрати_образ');
    а.післяЗібрати = (await текст()).slice(0, 400);
    а.режимПісля = await стор.evaluate(() => Екран.стан.режим);
    а.діалог = await стор.evaluate(() => document.querySelector('dialog[open]')?.innerText.slice(0, 200) || null);
    await стор.evaluate(() => [...document.querySelectorAll('[data-ux=occasion]')].find(б => б.dataset.value === 'побачення')?.click()); await пауза(900);
    await стор.evaluate(() => document.querySelector('[data-ux=pair-summary]')?.click()); await пауза(900);
    await стор.evaluate(() => { const б = [...document.querySelectorAll('#mirror-work button')].find(б => /Так, збирай/.test(б.innerText)); б && б.click(); }); await пауза(2500); await зн('неповний_збирай');
    а.післяЗбирай = (await текст()).slice(0, 500); а.аркуш = await стор.evaluate(() => (Екран.стан.аркуш || '') + '|' + (document.getElementById('аркуш-тіло')?.innerText || '').replace(/\s+/g, ' ').slice(0, 200));
    return а;
  });
  await крок('ручне_розвідка', async () => {
    await меню('compose'); await зн('ручне_1'); const а = {текст: (await текст()).slice(0, 400), видимі: (await видимі()).filter(х => !/^(mirror|чат)/.test(х)).slice(0, 25)};
    return а;
  });
  await крок('ручне_каталог', async () => {
    await стор.evaluate(() => document.querySelector('[data-ux=rack-add-side]').click()); await пауза(1200); await зн('ручне_2');
    const а = {після_додати: (await видимі()).filter(х => !/^(mirror|чат)/.test(х)).slice(0, 20)};
    await стор.evaluate(() => [...document.querySelectorAll('[data-ux=rack-scan],button')].find(б => /З каталогу|Каталог/.test(б.innerText) && б.offsetParent)?.click()); await пауза(1500);
    а.після_каталог = (await видимі()).filter(х => !/^(mirror|чат)/.test(х)).slice(0, 25);
    return а;
  });
  await крок('ручне_додати_замінити', async () => {
    const а = {};
    await стор.evaluate(() => document.querySelector('[data-ux=rack-item]').click()); await пауза(1200); await зн('ручне_3_річ');
    а.діалог = await стор.evaluate(() => [...document.querySelectorAll('dialog[open] button')].map(б => (б.dataset.ux || '') + '|' + б.innerText.replace(/\s+/g, ' ').slice(0, 40)));
    await стор.evaluate(() => [...document.querySelectorAll('dialog[open] button')].find(б => /Варіант 1/.test(б.innerText))?.click()); await пауза(1500); await зн('ручне_4_додано');
    а.після_додати = (await текст()).slice(0, 300);
    а.кнопки = (await видимі()).filter(х => /rack|pair-/.test(х)).slice(0, 14);
    await стор.evaluate(() => document.querySelector('[data-ux=rack-edit]')?.click()); await пауза(1200); await зн('ручне_5_картка');
    а.картка = await стор.evaluate(() => [...document.querySelectorAll('dialog[open] button, #аркуш button')].map(б => (б.dataset.ux || '') + '|' + б.innerText.replace(/\s+/g, ' ').slice(0, 40)));
    await стор.evaluate(() => document.querySelector('[data-ux=rack-replace]')?.click()); await пауза(1500); await зн('ручне_6_замінити');
    а.замінити = (await видимі()).filter(х => /rack/.test(х)).slice(0, 10);
    await стор.evaluate(() => document.querySelector('[data-ux=rack-set-store]')?.click()); await пауза(1800);
    await стор.evaluate(() => [...document.querySelectorAll('[data-ux=rack-item]')].filter(е => е.offsetParent)[1]?.click()); await пауза(1800);
    а.вибір = await стор.evaluate(() => [...document.querySelectorAll('dialog[open] button, #mirror-work button')].map(б => (б.dataset.ux || '') + '|' + б.innerText.replace(/\s+/g, ' ').slice(0, 40)).filter(х => /rack/.test(х)).slice(0, 14));
    await зн('ручне_7_вибір_заміни');
    а.кнопкиПісляВибору = await стор.evaluate(() => [...document.querySelectorAll('button')].filter(б => б.offsetParent && /rack-(accept|keep|more|add|own)/.test(б.dataset.ux || '')).map(б => (б.dataset.ux) + '|' + б.innerText.replace(/\s+/g, ' ').slice(0, 40)));
    а.заголовок = (await текст()).slice(0, 160);
    await стор.evaluate(() => document.querySelector('dialog[open] [data-ux=rack-add]')?.click()); await пауза(1800); await зн('ручне_7б_порівняння');
    а.порівняння = (await текст()).slice(0, 300);
    а.кнопкиПорівняння = await стор.evaluate(() => [...document.querySelectorAll('button')].filter(б => б.offsetParent && /rack-(accept|keep|another)/.test(б.dataset.ux || '')).map(б => б.dataset.ux + '|' + б.innerText.replace(/\s+/g, ' ').slice(0, 30)));
    await стор.evaluate(() => document.querySelector('[data-ux=rack-accept-replacement]')?.click()); await пауза(1500); await зн('ручне_8_замінено');
    а.кінець = (await текст()).slice(0, 400);
    return а;
  });
  fs.writeFileSync(path.join(__dirname, 'результати_додатково_' + СУФ + '.json'), JSON.stringify({консоль: S.консоль.slice(0, 40), рез}, null, 1));
  console.log('готово'); await S.браузер.close();
})().catch(е => { console.error(е); process.exit(1); });
