/* Сцена 2 (телефон 390×844, жива модель Sonnet через стенд): інструменти розмови її словами — зберегти, перелік,
   новий, відкрити, видалити (картка й дотик), палітра, екран, дія екрана, довідка, пошук у каталозі, суд речі з фото
   й словами, підтвердити розуміння, перемкнути профіль; і репліки, де вона нічого не просить.
   Запуск: env СЦЕНА=с2 ZHYVA=sonnet node сцена_2_інструменти.js. Результати — `результати_с2.json` після кожного кроку. */
const fs = require('fs'), path = require('path');
const {жінка, пауза} = require('./жінка.js');
const СЦЕНА = process.env.СЦЕНА || 'с2';
const рез = {};
const зберегти = () => fs.writeFileSync(path.join(__dirname, 'результати_' + СЦЕНА + '.json'), JSON.stringify(рез, null, 1));

(async () => {
  const ж = await жінка(process.env.РОЗМІР || 'телефон');
  const {стор} = ж;
  const крок = async (ід, ф) => { const т0 = Date.now(); console.log('→', ід);
    try { рез[ід] = Object.assign({ок: true}, await ф() || {}); }
    catch (е) { рез[ід] = {ок: false, помилка: String(е).slice(0, 500)}; console.log('✗', ід, String(е).slice(0, 200)); await ж.скинути().catch(() => {}); }
    рез[ід].с = Math.round((Date.now() - т0) / 1000); зберегти(); };
  const збережені = () => стор.evaluate(async () => (await усіСценарії()).map(с => ({ід: с.ід, назва: с.назва || '', про: проЩоСценарійП(с)})));
  const профілі = () => стор.evaluate(() => ({активний: АКТИВНИЙ, усі: ПРОФІЛІ.map(п => ({ід: п.ід, назва: п.назва || ''}))}));
  /* репліка, знімок розмови, стан */
  const хід = async (ім, слова, о = {}) => { const р = await ж.сказати(слова, о); await ж.зн(ім);
    return {р, бульбашка: await стор.evaluate(() => { const б = [...document.querySelectorAll('#чат-стрічка .репліка.ші')].pop(); return б ? б.innerText.replace(/\s+/g, ' ').slice(0, 1500) : null; }),
      кнопки_в_бульбашці: await стор.evaluate(() => { const б = [...document.querySelectorAll('#чат-стрічка .репліка.ші')].pop(); return б ? [...б.querySelectorAll('button')].map(к => к.innerText.trim()).filter(Boolean) : []; }),
      екран: await стор.evaluate(() => Екран.стан.режим + ' / ' + (Екран.стан.сторінка || '') + ' / ' + (window.MirrorRoom?.currentExtra?.() || '')),
      збережені: await збережені(), профілі: await профілі()}; };

  await крок('старт', async () => { await ж.почати(); await ж.профіль();
    await стор.evaluate(() => { const п = document.getElementById('пр-імʼя'); if (п) { п.value = 'Оля'; п.dispatchEvent(new Event('input', {bubbles: true})); п.dispatchEvent(new Event('change', {bubbles: true})); } });
    await пауза(800); await ж.зн('00_головний'); return {профілі: await профілі()}; });

  await крок('х1_день', () => хід('01_день', 'Завтра звичайний робочий день в офісі, буде прохолодно.'));
  await крок('х14_суд_фото', () => хід('15_суд_фото', 'Чи пасує мені цей жакет?', {фото: ['ж-05046@morandi.ua.jpg']}));
  await крок('х15_суд_словами', () => хід('16_суд_словами', 'А бежевий тренч мені пасуватиме?'));
  рез.консоль = ж.S.консоль.slice(0, 40); зберегти();
  await ж.закрити();
  console.log('готово');
})().catch(е => { console.error(е); process.exit(1); });
