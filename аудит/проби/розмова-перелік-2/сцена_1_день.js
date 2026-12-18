/* Сцена 1 (телефон 390×844, жива модель Sonnet через стенд): день розмовою → картка дня → правка рукою → порада без
   повторів → «збери» → образи → слова про образ на екрані → «а якщо день інший» → питання → «так, збери під дощ».
   Запуск: env СЦЕНА=с1 ZHYVA=sonnet node сцена_1_день.js. Результати — `результати_с1.json` (пишуться після кожного
   кроку), знімки — `знімки/с1_*`, обміни з моделлю — `обміни/с1_*.json`. Коду продукту не міняє. */
const fs = require('fs'), path = require('path');
const {жінка, пауза} = require('./жінка.js');
const СЦЕНА = process.env.СЦЕНА || 'с1';
const рез = {};
const зберегти = () => fs.writeFileSync(path.join(__dirname, 'результати_' + СЦЕНА + '.json'), JSON.stringify(рез, null, 1));

(async () => {
  const ж = await жінка(process.env.РОЗМІР || 'телефон');
  const {стор} = ж;
  const крок = async (ід, ф) => { const т0 = Date.now(); console.log('→', ід);
    try { рез[ід] = Object.assign({ок: true}, await ф() || {}); }
    catch (е) { рез[ід] = {ок: false, помилка: String(е).slice(0, 500)}; console.log('✗', ід, String(е).slice(0, 200)); await ж.скинути().catch(() => {}); }
    рез[ід].с = Math.round((Date.now() - т0) / 1000); рез[ід].журнал_моделі = ж.S.консоль.length; зберегти(); };
  const образи = () => стор.evaluate(() => typeof П !== 'undefined' && П && П.картки ? П.картки.map(к => (к.речі || []).map(р => [р.id || р.ід || '', р.name || р.назва || р.слот || ''].join(' · '))) : null);
  /* картка дня: «Зібрати образ» на головному відкриває «Моя нагода» */
  const картка = async ім => {
    await ж.скинути(); await ж.шухляда(false);
    await стор.click('#mirror-home').catch(() => {}); await пауза(600);
    await стор.locator('[data-ux=pair-summary]:visible, [data-ux=pair-occasion]:visible').first().click(); await пауза(1200);
    await ж.зн_повний(ім);
    return {екран: await стор.evaluate(() => document.querySelector('#mirror-work').innerText.replace(/\s+/g, ' ').slice(0, 2500))};
  };

  await крок('старт', async () => { await ж.почати(); await ж.профіль(); await ж.зн('00_головний'); return {здоровя: await ж.здоровя()}; });

  await крок('х1_день', async () => {
    const р = await ж.сказати('Завтра ввечері йду на побачення в ресторан. Обіцяють дощ і плюс вісім, поїду на таксі. Буду у своїх чорних джинсах, хочу до них гарну блузу, але тільки не червону.');
    await ж.зн('01_відповідь');
    return {р, стан: await ж.знімокСтану()}; });

  await крок('картка_1', async () => ({...await картка('02_картка_дня'), стан: await ж.знімокСтану()}));

  /* правка рукою: «Змінити» на рядку «Ошатність» відкриває редактор; «Прибрати» на рядку дня тижня */
  await крок('картка_правка', async () => {
    const рядки = await стор.evaluate(() => [...document.querySelectorAll('#mirror-work .pair-fact')].map(р => р.innerText.replace(/\s+/g, ' ').slice(0, 160)));
    const прибрати = стор.locator('#mirror-work .pair-fact', {hasText: 'Завтра'}).locator('[data-ux=pair-core-remove]').first();
    const булоПрибрати = await прибрати.count();
    if (булоПрибрати) { await прибрати.click(); await пауза(4000); }
    await ж.зн_повний('03_картка_після_прибрати');
    const змінити = стор.locator('#mirror-work .pair-fact', {hasText: 'Ошатн'}).locator('[data-ux=pair-edit]').first();
    let редактор = null;
    if (await змінити.count()) { await змінити.click(); await пауза(1200); await ж.зн('04_редактор_ошатності');
      редактор = await стор.evaluate(() => (document.querySelector('#аркуш') || document.body).innerText.replace(/\s+/g, ' ').slice(0, 800)); await ж.скинути(); }
    return {рядки, булоПрибрати, редактор, стан: await ж.знімокСтану()}; });

  /* порада: на питання моделі не відповідає, говорить про інше — те саме питання не має повторитись */
  await крок('х2_ігнорує_пораду', async () => {
    const р = await ж.сказати('Ресторан грузинський, у центрі. Я там уперше.');
    await ж.зн('05_відповідь_2');
    return {р, стан: await ж.знімокСтану()}; });

  await крок('х3_збери', async () => {
    const р = await ж.сказати('Добре, збери мені образи.', {чекати: 120000});
    await ж.зн('06_збирання_почато');
    const с = await ж.чекатиОбразів();
    await ж.шухляда(false); await ж.зн('07_образи');
    return {р, чекали_с: с, образи: await образи(), стан: await ж.знімокСтану()}; });

  let доЗаміни = null;
  await крок('х4_заміни_річ', async () => {
    доЗаміни = await образи();
    const р = await ж.сказати('У цьому образі заміни взуття на щось без підбора.');
    await ж.шухляда(false); await ж.зн('08_після_заміни');
    return {р, до: доЗаміни, після: await образи(), стан: await ж.знімокСтану()}; });

  await крок('х5_а_якщо', async () => {
    const до = await образи();
    const р = await ж.сказати('А якщо завтра буде сухо і плюс п’ятнадцять?');
    await ж.зн('09_а_якщо');
    await ж.шухляда(false); await ж.зн('10_а_якщо_образи');
    return {р, до, після: await образи(), стан: await ж.знімокСтану()}; });

  await крок('х6_питання', async () => {
    const до = await образи();
    const р = await ж.сказати('Чому в першому образі саме ця сумка?');
    await ж.зн('11_питання');
    return {р, до, після: await образи(), стан: await ж.знімокСтану()}; });

  await крок('х7_збери_під_дощ', async () => {
    const р = await ж.сказати('Ні, все ж буде дощ. Так, збери під дощ.', {чекати: 120000});
    await ж.зн('12_збери_під_дощ');
    const с = await ж.чекатиОбразів();
    await ж.шухляда(false); await ж.зн('13_образи_під_дощ');
    return {р, чекали_с: с, образи: await образи(), стан: await ж.знімокСтану()}; });

  await крок('картка_кінець', async () => ({...await картка('14_картка_кінець'), стан: await ж.знімокСтану()}));

  рез.консоль = ж.S.консоль.slice(0, 40); зберегти();
  await ж.закрити();
  console.log('готово');
})().catch(е => { console.error(е); process.exit(1); });
