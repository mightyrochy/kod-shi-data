/* Сцена 5 (телефон 390×844): шлях відкинутого запису. Відповідь дає жива модель Sonnet, а стенд її псує (`ПСУВАЧ` у
   `спільне.js`): (1) смуга погоди — код поза переліком у кожній спробі, решта відповіді справжня → картка має показати
   її слова в «Не записано» з «Змінити»; (2) уся відповідь не JSON у кожній спробі → «не вийшло, спробуй ще раз».
   Це перевірка коду на зіпсованій відповіді, а не поведінки моделі. Запуск: env СЦЕНА=с5 ZHYVA=sonnet node сцена_5_збій.js */
const fs = require('fs'), path = require('path');
const {жінка, пауза} = require('./жінка.js');
const {ПСУВАЧ} = require('./спільне.js');
const СЦЕНА = process.env.СЦЕНА || 'с5';
const рез = {};
const зберегти = () => fs.writeFileSync(path.join(__dirname, 'результати_' + СЦЕНА + '.json'), JSON.stringify(рез, null, 1));
const розмова = запит => /"situation_so_far"/.test(запит) && /talking with a woman/.test(запит);

(async () => {
  const ж = await жінка(process.env.РОЗМІР || 'телефон');
  const {стор} = ж;
  const крок = async (ід, ф) => { const т0 = Date.now(); console.log('→', ід);
    try { рез[ід] = Object.assign({ок: true}, await ф() || {}); }
    catch (е) { рез[ід] = {ок: false, помилка: String(е).slice(0, 500)}; console.log('✗', ід, String(е).slice(0, 200)); await ж.скинути().catch(() => {}); }
    рез[ід].с = Math.round((Date.now() - т0) / 1000); рез[ід].зіпсовано = ПСУВАЧ.зіпсовано.splice(0); зберегти(); };
  const картка = async ім => { await ж.скинути(); await ж.шухляда(false); await стор.click('#mirror-home').catch(() => {}); await пауза(600);
    await стор.locator('[data-ux=pair-summary]:visible, [data-ux=pair-occasion]:visible').first().click(); await пауза(1200);
    await стор.locator('.pair-understanding').first().screenshot({path: path.join(__dirname, 'знімки', СЦЕНА + '_' + ім + '_тел.png')}).catch(() => ж.зн(ім));
    return стор.evaluate(() => [...document.querySelectorAll('#mirror-work .pair-fact')].map(р => р.innerText.replace(/\s+/g, ' ').slice(0, 200))); };

  await крок('старт', async () => { await ж.почати(); await ж.профіль(); });

  await крок('з1_смуга_поза_переліком', async () => {
    ПСУВАЧ.ф = (запит, текст) => { if (!розмова(запит)) return текст;
      try { const о = JSON.parse(текст); if (о.facts && о.facts.weather_band) { о.facts.weather_band.value = 'tropical'; return JSON.stringify(о); } } catch (_) {}
      return текст; };
    const р = await ж.сказати('Завтра йду в театр, на вулиці буде плюс вісім.');
    ПСУВАЧ.ф = null;
    await ж.зн('01_відповідь');
    const рядки = await картка('02_картка_не_записано');
    return {р, рядки, стан: await ж.знімокСтану()}; });

  await крок('з1_змінити', async () => {
    const к = стор.locator('#mirror-work [data-ux=pair-correct-words]').first();
    const є = await к.count();
    if (є) { await к.click(); await пауза(1200); }
    await ж.зн('03_після_змінити');
    return {кнопка: є, поле: await стор.evaluate(() => document.getElementById('чат-поле').value), екран: await стор.evaluate(() => Екран.стан.режим + ' / ' + (Екран.стан.сторінка || ''))}; });

  await крок('з1_виправила', async () => {
    const р = await ж.сказати('Плюс вісім і без дощу.');
    const рядки = await картка('04_картка_після_правки');
    return {р, рядки, стан: await ж.знімокСтану()}; });

  await крок('з2_нічого_не_прийнято', async () => {
    ПСУВАЧ.ф = (запит, текст) => розмова(запит) ? 'Вибач, не можу відповісти у форматі.' : текст;
    const р = await ж.сказати('А ще я хочу чорні туфлі.');
    ПСУВАЧ.ф = null;
    await ж.зн('05_нічого_не_прийнято');
    const рядки = await картка('06_картка_після_збою');
    return {р, рядки, стан: await ж.знімокСтану()}; });

  рез.консоль = ж.S.консоль.slice(0, 40); зберегти();
  await ж.закрити();
  console.log('готово');
})().catch(е => { console.error(е); process.exit(1); });
