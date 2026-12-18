/* Сцена 3 (телефон 390×844, жива модель Sonnet через стенд): день лише плитками. Подія з плитки → щабель ошатності
   виводить модель одним викликом без її репліки → картка «Моя нагода» каже його виведеним і дає змінити → інша подія
   → щабель виводять наново → її рівень рукою важить більше → «Так, збирай» іде одразу.
   Запуск: env СЦЕНА=с3 ZHYVA=sonnet node сцена_3_плитки.js. Результати — `результати_с3.json`. */
const fs = require('fs'), path = require('path');
const {жінка, пауза} = require('./жінка.js');
const {ЖУРНАЛ_МОДЕЛІ} = require('./спільне.js');
const СЦЕНА = process.env.СЦЕНА || 'с3';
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
  const рядки = () => стор.evaluate(() => [...document.querySelectorAll('#mirror-work .pair-fact')].map(р => р.innerText.replace(/\s+/g, ' ').slice(0, 200)));
  const щабель = () => стор.evaluate(() => { const с = (ситуаціяЯдраП() || {}).сказала || {}; return {подія: с.подія, ошатність: с.ошатність}; });
  const плитка = async назва => { await стор.locator('#mirror-occasions [data-ux=occasion]', {hasText: назва}).first().click(); };
  const доКартки = async () => { await стор.locator('#pair-case-next [data-ux=pair-summary]').first().click(); await пауза(800); };
  const доПлиток = async () => { await стор.click('#mirror-home').catch(() => {}); await пауза(500);
    await стор.locator('[data-ux=pair-occasion]:visible, [data-ux=pair-summary]:visible').first().click(); await пауза(800);
    if (!await стор.locator('#mirror-occasions').isVisible()) { await стор.evaluate(() => window.MirrorRoom?.go?.({mode: 'сценарій', page: 'occasion', top: true})); await пауза(800); } };
  /* чекати, доки щабель з'явиться в Ситуації (чи мине `с` секунд) */
  const чекатиЩабля = async (с = 120) => { const т0 = Date.now();
    await стор.waitForFunction(() => { const о = ((ситуаціяЯдраП() || {}).сказала || {}).ошатність; return о && о.значення && о.значення !== 'невідомо'; }, null, {timeout: с * 1000, polling: 500}).catch(() => {});
    return Math.round((Date.now() - т0) / 100) / 10; };

  await крок('старт', async () => { await ж.почати(); await ж.профіль(); await ж.зн('00_головний'); return {викликів: викликів()}; });

  await крок('п1_робота', async () => {
    await доПлиток(); await ж.зн('01_плитки');
    const до = викликів();
    await плитка('робота'); const чекали = await чекатиЩабля(); await пауза(1500);
    await ж.зн('02_плитка_робота');
    await доКартки(); await пауза(1000); await ж.зн_повний('03_картка_робота');
    return {викликів_за_дотик: викликів() - до, щабель_за_с: чекали, щабель: await щабель(), рядки: await рядки()}; });

  await крок('п2_ще_дотики', async () => {
    /* ще дотики рукою (мета) — нового виклику щабля бути не має */
    const до = викликів();
    await стор.locator('[data-ux=pair-goal][data-value=експресія]').first().click(); await пауза(2500);
    await стор.locator('[data-ux=pair-goal][data-value=лестити]').first().click(); await пауза(2500);
    return {викликів_за_дотики: викликів() - до, рядки: await рядки()}; });

  await крок('п3_змінити_подію', async () => {
    const до = викликів();
    await доПлиток(); await плитка('театр');
    await пауза(1000);
    const одразу = await щабель();
    const чекали = await чекатиЩабля(); await пауза(1500);
    await доКартки(); await пауза(1000); await ж.зн_повний('04_картка_театр');
    return {викликів: викликів() - до, щабель_одразу: одразу, щабель_за_с: чекали, щабель: await щабель(), рядки: await рядки()}; });

  await крок('п4_правка_щабля', async () => {
    const змінити = стор.locator('#mirror-work .pair-fact', {hasText: 'Ошатн'}).locator('[data-ux=pair-edit]').first();
    const є = await змінити.count();
    let аркуш = null, вибрано = null;
    if (є) {
      await змінити.click(); await пауза(1200); await ж.зн('05_редактор_ошатності');
      аркуш = await стор.evaluate(() => (document.querySelector('#аркуш') || document.body).innerText.replace(/\s+/g, ' ').slice(0, 1200));
      /* перший інший варіант у списку дрес-коду */
      вибрано = await стор.evaluate(() => { const с = document.querySelector('#аркуш select') || document.getElementById('сц-дрес'); if (!с) return null;
        const о = [...с.options].find(о => о.value && !о.selected && о.value !== с.value); if (!о) return null; с.value = о.value; с.dispatchEvent(new Event('change', {bubbles: true})); return о.value + ' · ' + о.text; });
      await пауза(3000); await ж.скинути(); await пауза(1500);
    }
    await ж.зн_повний('06_картка_після_правки');
    return {кнопка_змінити: є, аркуш, вибрано, щабель: await щабель(), рядки: await рядки()}; });

  await крок('п5_збирай', async () => {
    const до = викликів(); const т0 = Date.now();
    await стор.locator('[data-ux=pair-build]:visible').first().click();
    await пауза(3000); await ж.зн('07_збирання_почато');
    const з = await стор.evaluate(() => { try { const з = зрізЗбиранняП(); return {є: з.є, готово: з.готово, статус: з.статус}; } catch (е) { return String(е); } });
    const с = await ж.чекатиОбразів(); await ж.зн('08_образи');
    const діагноз = await стор.evaluate(() => { try { return JSON.stringify(ЗБ_П?.діагноз || (typeof ЗБ !== 'undefined' ? ЗБ.діагноз : null)).slice(0, 1500); } catch (_) { return null; } });
    return {за_3_с: з, мс_до_дотику: Date.now() - т0, чекали_с: с, викликів: викликів() - до, діагноз}; });

  рез.консоль = ж.S.консоль.slice(0, 40); зберегти();
  await ж.закрити();
  console.log('готово');
})().catch(е => { console.error(е); process.exit(1); });
