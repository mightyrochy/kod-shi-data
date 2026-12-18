/* Сцена 7 (телефон 390×844, жива модель Sonnet через стенд): доведення трьох рядків «не перевірено».
   п1 — день плиткою «робота» без жодної репліки: чи з'являється в розмові текст моделі, що виводить щабель (рядок 18);
   г1 — «Завтра о сьомій вечора йду в театр»: година → частина дня на картці (рядок 3);
   о1 — фото свого вбрання з «Оціни мій образ…»: оцінка з розмови, `need look` (рядок 42).
   Запуск: env СЦЕНА=с7 ZHYVA=sonnet node сцена_7_доведення.js. Результати — `результати_с7.json`. */
const fs = require('fs'), path = require('path');
const {жінка, пауза} = require('./жінка.js');
const {ЖУРНАЛ_МОДЕЛІ} = require('./спільне.js');
const СЦЕНА = process.env.СЦЕНА || 'с7';
const рез = {};
const зберегти = () => fs.writeFileSync(path.join(__dirname, 'результати_' + СЦЕНА + '.json'), JSON.stringify(рез, null, 1));

(async () => {
  const ж = await жінка(process.env.РОЗМІР || 'телефон');
  const {стор} = ж;
  const крок = async (ід, ф) => { const т0 = Date.now(); console.log('→', ід);
    try { рез[ід] = Object.assign({ок: true}, await ф() || {}); }
    catch (е) { рез[ід] = {ок: false, помилка: String(е).slice(0, 500)}; console.log('✗', ід, String(е).slice(0, 200)); await ж.скинути().catch(() => {}); }
    рез[ід].с = Math.round((Date.now() - т0) / 1000); зберегти(); };
  const викликів = () => ЖУРНАЛ_МОДЕЛІ.length;
  const чат = () => стор.evaluate(() => ЧАТ_П.map(р => ({хто: р.хто, текст: String(р.текст || '').slice(0, 600), тема: р.тема || null})));
  const рядки = () => стор.evaluate(() => [...document.querySelectorAll('#mirror-work .pair-fact')].map(р => р.innerText.replace(/\s+/g, ' ').slice(0, 200)));
  const доПлиток = async () => { await стор.click('#mirror-home').catch(() => {}); await пауза(500);
    await стор.locator('[data-ux=pair-occasion]:visible, [data-ux=pair-summary]:visible').first().click(); await пауза(800);
    if (!await стор.locator('#mirror-occasions').isVisible()) { await стор.evaluate(() => window.MirrorRoom?.go?.({mode: 'сценарій', page: 'occasion', top: true})); await пауза(800); } };
  const доКартки = async () => { await ж.шухляда(false); await стор.click('#mirror-home').catch(() => {}); await пауза(500);
    await стор.locator('[data-ux=pair-summary]:visible, [data-ux=pair-occasion]:visible').first().click(); await пауза(1200); };
  const зкартки = async ім => { const к = стор.locator('.pair-understanding').first();
    if (await к.count()) await к.screenshot({path: path.join(__dirname, 'знімки', СЦЕНА + '_' + ім + '_тел.png')}); else await ж.зн_повний(ім); };

  await крок('старт', async () => { await ж.почати(); await ж.профіль(); return {викликів: викликів(), чат: await чат()}; });

  await крок('п1_плитка_без_репліки', async () => {
    const чат_до = await чат(); const в0 = викликів();
    await доПлиток(); await стор.locator('#mirror-occasions [data-ux=occasion]', {hasText: 'робота'}).first().click();
    await стор.waitForFunction(() => { const о = ((ситуаціяЯдраП() || {}).сказала || {}).ошатність; return о && о.значення && о.значення !== 'невідомо'; }, null, {timeout: 120000, polling: 500}).catch(() => {});
    await пауза(4000);
    const щабель = await стор.evaluate(() => JSON.stringify(((ситуаціяЯдраП() || {}).сказала || {}).ошатність || null));
    const чат_після = await чат();
    await ж.шухляда(true); await пауза(600); await ж.зн('01_розмова_після_плитки');
    const видно = await стор.evaluate(() => (document.querySelector('#чат-стрічка, #чат, .чат') || document.body).innerText.replace(/\s+/g, ' ').slice(0, 1500));
    const відповіді = ЖУРНАЛ_МОДЕЛІ.slice(в0).map(з => String(з.відповідь || '').slice(0, 400));
    return {викликів: викликів() - в0, щабель, чат_до, чат_після, видно_в_розмові: видно, відповіді_моделі: відповіді}; });

  await крок('г1_година', async () => {
    const р = await ж.сказати('Ні, завтра о сьомій вечора йду в театр.');
    await ж.зн('02_відповідь_година');
    const ст = await ж.знімокСтану();
    await доКартки(); await зкартки('03_картка_година');
    return {р, етапи: JSON.stringify(JSON.parse(ст.сказала || '{}').етапи || null).slice(0, 1500),
      картка: ст.картка, рядки: await рядки()}; });

  await крок('о1_оцінка_з_фото', async () => {
    const в0 = викликів();
    const р = await ж.сказати('Оціни мій образ на цей вечір — ось я в ньому.', {фото: ['ж-02675@sunwin-store.com.jpg']});
    await ж.зн('04_відповідь_оцінка');
    const т0 = Date.now();
    await стор.waitForFunction(() => typeof ОЦ !== 'undefined' && !ОЦ.іде && (ОЦ.результат || ОЦ.перелік || Екран.стан.режим !== 'оцінка'), null, {timeout: 900000, polling: 2000}).catch(е => console.log('⏱ оцінки нема', String(е).slice(0, 100)));
    await пауза(3000);
    await ж.шухляда(false); await ж.зн('05_оцінка_екран'); await ж.зн_повний('06_оцінка_повна');
    const оцінка = await стор.evaluate(() => ({режим: Екран.стан.режим, сторінка: Екран.стан.сторінка, іде: ОЦ.іде,
      є_результат: !!ОЦ.результат, перелік: ОЦ.перелік ? JSON.stringify(ОЦ.перелік).slice(0, 1500) : null,
      результат: ОЦ.результат ? JSON.stringify(ОЦ.результат).slice(0, 2500) : null,
      екран: (document.querySelector('#mirror-work') || document.body).innerText.replace(/\s+/g, ' ').slice(0, 2500)}));
    const ст = await ж.знімокСтану();
    return {р, чекали_оцінку_с: Math.round((Date.now() - т0) / 1000), викликів: викликів() - в0, оцінка,
      бульбашки: ст.бульбашки.slice(-3)}; });

  /* перелік речей з фото вона підтверджує дотиком («Так, оцінюй») — далі суд */
  await крок('о2_так_оцінюй', async () => {
    const в0 = викликів(); const т0 = Date.now();
    await стор.locator('button:visible', {hasText: 'Так, оцінюй'}).first().click();
    await пауза(3000);
    await стор.waitForFunction(() => !ОЦ.іде, null, {timeout: 900000, polling: 2000}).catch(е => console.log('⏱ суду нема', String(е).slice(0, 100)));
    await пауза(3000);
    await ж.шухляда(false); await ж.зн('07_вердикт'); await ж.зн_повний('08_вердикт_повний');
    const ст = await ж.знімокСтану();
    return {чекали_с: Math.round((Date.now() - т0) / 1000), викликів: викликів() - в0,
      екран: await стор.evaluate(() => (document.querySelector('#mirror-work') || document.body).innerText.replace(/\s+/g, ' ').slice(0, 3000)),
      бульбашки: ст.бульбашки.slice(-2)}; });

  рез.консоль =ж.S.консоль.filter(к => !/ERR_FAILED/.test(к)).slice(0, 40); зберегти();
  await ж.закрити();
  console.log('готово');
})().catch(е => { console.error(е); process.exit(1); });
