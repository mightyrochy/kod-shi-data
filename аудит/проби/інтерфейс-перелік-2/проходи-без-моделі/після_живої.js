/* Другий прохід «Інтерфейс-перелік-1»: екрани, що з'являються лише після збирання образів, — на стані ПІСЛЯ живої сцени
   (сховище браузера, збережене Playwright `storageState` з indexedDB; модель вдруге не кличемо, моста нема — 503).
   Запуск: NODE_PATH=<теку з playwright> node після_живої.js <телефон|к1280|к1440> <шлях до стану.json>
   Пише знімки `знімки/ж_<крок>_<розмір>.png` і `результати_після_живої_<розмір>.json`. Коду продукту не міняє. */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок} = require('./спільне.js');
const здоровя = require('./здоровя.js');
const розмір = process.argv[2] || 'телефон', стан = process.argv[3];
const суф = {телефон: 'тел', к1280: '1280', к1440: '1440'}[розмір];
const рез = {}, пауза = мс => new Promise(р => setTimeout(р, мс));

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
  await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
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
    let післяПовернути = 'кнопки нема'; if (await пов.count()) { await пов.click({timeout: 4000}).catch(() => {}); await пауза(800); післяПовернути = await стор.evaluate(() => /Ти позначила/.test(document.querySelector('#mirror-work').innerText) ? 'позначка лишилась' : 'позначка зникла'); }
    return {діалог: д, позначка: п, післяПовернути, речейВОбразіПісля: await стор.locator('[data-ux=pair-piece]').count(), файл: 'ж_05_після_не_ця_' + суф}; });
  await крок('вердикт', async () => { const н = await стор.evaluate(() => { const к = document.querySelector('[id^=зап-]'); return к ? к.id.replace('зап-', '') : '0'; });
    await стор.locator('[data-код=as_is]:visible').first().click(); await пауза(300); await стор.locator('#ком-' + н).fill('Перевірка вердикту рукою.'); await стор.locator('#зап-' + н).click(); await пауза(1200); await зн('06_вердикт');
    return {стан: await стор.evaluate(() => (document.body.innerText.match(/[^.\n]*(записано|Записано)[^.\n]*/) || [''])[0]), лічильник: await лічильник(), файл: 'ж_06_вердикт_' + суф}; });
  await крок('зворот_і_примірка', async () => { const зв = стор.locator('[data-ux=pair-reverse]').first(); await зв.click(); await пауза(900); await зн('07_зворот');
    const т1 = await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 200)); await зв.click().catch(() => {});
    await стор.locator('[data-ux=pair-fit]').first().click(); await пауза(6000); await зн('08_примірка');
    return {зворотТекст: т1, примірка: await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 260)), файл: 'ж_08_примірка_' + суф}; });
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

  fs.writeFileSync(path.join(__dirname, 'результати_після_живої_' + суф + '.json'), JSON.stringify({розмір, консоль: S.консоль, рез}, null, 1));
  console.log('готово', розмір, Object.entries(рез).filter(([, v]) => !v.ок).map(([k]) => k));
  await S.браузер.close();
})().catch(е => { console.error(е); process.exit(1); });
