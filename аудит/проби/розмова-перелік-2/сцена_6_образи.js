/* Сцена 6 (телефон 390×844, жива модель Sonnet через стенд): слова про образи на екрані й збережені образи. День
   плиткою («робота») → «Збирай» → «Прибери сумку з першого образу» (change_look remove) → «Заміни в першому образі
   взуття на інше» (replace того самого виду, без slot) → «Покажи мої збережені образи» (looks) → «Відкрий найновіший»
   (looks з id) → «Знайди мені чорні шкіряні ботильйони» (find_item на телефоні; повне попередження консолі).
   Запуск: env СЦЕНА=с6 ZHYVA=sonnet node сцена_6_образи.js. Результати — `результати_с6.json`. */
const fs = require('fs'), path = require('path');
const {жінка, пауза} = require('./жінка.js');
const {ЖУРНАЛ_МОДЕЛІ} = require('./спільне.js');
const СЦЕНА = process.env.СЦЕНА || 'с6';
const рез = {};
const зберегти = () => fs.writeFileSync(path.join(__dirname, 'результати_' + СЦЕНА + '.json'), JSON.stringify(рез, null, 1));

(async () => {
  const ж = await жінка(process.env.РОЗМІР || 'телефон');
  const {стор} = ж;
  const попередження = [];
  стор.on('console', m => { const т = m.text(); if (/межа_|вікно_моделі|situation|find_item|catalog/i.test(т)) попередження.push(m.type() + ': ' + т.slice(0, 3000)); });
  const крок = async (ід, ф) => { const т0 = Date.now(); console.log('→', ід);
    try { рез[ід] = Object.assign({ок: true}, await ф() || {}); }
    catch (е) { рез[ід] = {ок: false, помилка: String(е).slice(0, 500)}; console.log('✗', ід, String(е).slice(0, 200)); await ж.скинути().catch(() => {}); }
    рез[ід].с = Math.round((Date.now() - т0) / 1000); зберегти(); };
  const викликів = () => ЖУРНАЛ_МОДЕЛІ.length;
  const образи = () => стор.evaluate(() => typeof П !== 'undefined' && П && П.картки ? П.картки.map(к => (к.речі || []).map(р => [р.id || р.ід || '', р.name || р.назва || р.слот || ''].join(' · '))) : null);
  const плитка = async назва => { await стор.locator('#mirror-occasions [data-ux=occasion]', {hasText: назва}).first().click(); };
  const доПлиток = async () => { await стор.click('#mirror-home').catch(() => {}); await пауза(500);
    await стор.locator('[data-ux=pair-occasion]:visible, [data-ux=pair-summary]:visible').first().click(); await пауза(800);
    if (!await стор.locator('#mirror-occasions').isVisible()) { await стор.evaluate(() => window.MirrorRoom?.go?.({mode: 'сценарій', page: 'occasion', top: true})); await пауза(800); } };
  const сказати = async (ід, текст, кадр) => {
    const до = await образи(); const в0 = викликів();
    const р = await ж.сказати(текст);
    await ж.шухляда(true); await ж.зн(кадр);
    const ст = await ж.знімокСтану();
    await ж.шухляда(false); await пауза(500); await ж.зн(кадр + '_екран');
    return {р, образи_до: до, образи_після: await образи(), викликів: викликів() - в0,
      бульбашка: (ст.бульбашки.filter(б => б.хто === 'ші').pop() || {}).текст, хід: (ст.бульбашки.filter(б => б.хто === 'ші').pop() || {}).хід,
      екран: ст.екран, робоча: ст.робоча.slice(0, 1200)}; };

  await крок('старт', async () => { await ж.почати(); await ж.профіль(); return {викликів: викликів()}; });

  await крок('б1_збери', async () => {
    await доПлиток(); await плитка('робота');
    await стор.waitForFunction(() => { const о = ((ситуаціяЯдраП() || {}).сказала || {}).ошатність; return о && о.значення && о.значення !== 'невідомо'; }, null, {timeout: 120000, polling: 500}).catch(() => {});
    await стор.locator('#pair-case-next [data-ux=pair-summary]').first().click().catch(() => {}); await пауза(1000);
    const в0 = викликів();
    await стор.locator('[data-ux=pair-build]:visible').first().click();
    const с = await ж.чекатиОбразів(); await ж.шухляда(false); await ж.зн('01_образи');
    return {чекали_с: с, викликів: викликів() - в0, образи: await образи()}; });

  await крок('о1_прибрати', () => сказати('о1', 'Прибери сумку з першого образу', '02_прибрати_сумку'));
  await крок('о2_замінити', () => сказати('о2', 'Заміни в першому образі взуття на інше', '03_замінити_взуття'));
  await крок('о3_збережені', () => сказати('о3', 'Покажи мої збережені образи', '04_збережені'));
  await крок('о4_відкрий', () => сказати('о4', 'Відкрий найновіший з них', '05_відкрий'));
  await крок('о5_пошук', async () => { const р = await сказати('о5', 'Знайди мені чорні шкіряні ботильйони', '06_пошук');
    return Object.assign(р, {попередження: попередження.slice(-6)}); });

  рез.попередження = попередження.slice(0, 20);
  рез.консоль = ж.S.консоль.filter(к => !/ERR_FAILED/.test(к)).slice(0, 40); зберегти();
  await ж.закрити();
  console.log('готово');
})().catch(е => { console.error(е); process.exit(1); });
