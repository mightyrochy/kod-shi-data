/* Сцена 4 (комп'ютер 1280×800, жива модель Sonnet через стенд): там, де вікно інше, — розмова постійною панеллю
   ліворуч. День словами → відповідь і картка дня поруч → картка інструмента в розмові (пошук у каталозі, палітра).
   Запуск: env СЦЕНА=с4 РОЗМІР=к1280 ZHYVA=sonnet node сцена_4_1280.js. Результати — `результати_с4.json`. */
const fs = require('fs'), path = require('path');
const {жінка, пауза} = require('./жінка.js');
const СЦЕНА = process.env.СЦЕНА || 'с4';
const рез = {};
const зберегти = () => fs.writeFileSync(path.join(__dirname, 'результати_' + СЦЕНА + '.json'), JSON.stringify(рез, null, 1));

(async () => {
  const ж = await жінка(process.env.РОЗМІР || 'к1280');
  const {стор} = ж;
  const крок = async (ід, ф) => { const т0 = Date.now(); console.log('→', ід);
    try { рез[ід] = Object.assign({ок: true}, await ф() || {}); }
    catch (е) { рез[ід] = {ок: false, помилка: String(е).slice(0, 500)}; console.log('✗', ід, String(е).slice(0, 200)); await ж.скинути().catch(() => {}); }
    рез[ід].с = Math.round((Date.now() - т0) / 1000); зберегти(); };
  const бульбашка = () => стор.evaluate(() => { const б = [...document.querySelectorAll('#чат-стрічка .репліка.ші')].pop(); return б ? б.innerText.replace(/\s+/g, ' ').slice(0, 1500) : null; });

  await крок('старт', async () => { await ж.почати(); await ж.профіль(); await ж.зн('00_головний'); return {здоровя: await ж.здоровя()}; });
  await крок('к1_день', async () => {
    const р = await ж.сказати('У суботу вдень весілля подруги, буде тепло, градусів двадцять три. Довго стоятиму на церемонії.');
    await ж.зн('01_відповідь');
    await стор.locator('[data-ux=pair-summary]:visible, [data-ux=pair-occasion]:visible').first().click().catch(() => {}); await пауза(1200);
    await ж.зн('02_картка_дня');
    return {р, стан: await ж.знімокСтану(), здоровя: await ж.здоровя()}; });
  await крок('к2_пошук', async () => { const р = await ж.сказати('Знайди мені в каталозі бежеві туфлі.'); await ж.зн('03_пошук'); return {р, бульбашка: await бульбашка(), здоровя: await ж.здоровя()}; });
  await крок('к3_палітра', async () => { const р = await ж.сказати('Покажи мою палітру.'); await ж.зн('04_палітра'); return {р, бульбашка: await бульбашка(), здоровя: await ж.здоровя()}; });

  рез.консоль = ж.S.консоль.slice(0, 40); зберегти();
  await ж.закрити();
  console.log('готово');
})().catch(е => { console.error(е); process.exit(1); });
