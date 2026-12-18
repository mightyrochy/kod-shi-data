/* Стан показу читаємо без очікування тиші моста: вона настає вже після складання. */
function подіяЗбору(умова){
  const стан = зрізЗбиранняП();
  const тепер = {почато: стан.почато || 0, зайнято: стан.зайнято, готово: !!стан.готово,
    статус: стан.статус, прогін: П?.прогін ?? null,
    картки: [...document.querySelectorAll('#картки .картка, #mirror-look-sides .pair-outfit')]
      .some(к => к.getClientRects().length > 0)};
  if (!умова) return тепер;
  if (тепер.почато && тепер.почато !== умова.до.почато){
    if (умова.етап === 'старт') return тепер;
    const картки = тепер.картки && тепер.прогін !== умова.до.прогін;
    if (картки && (умова.етап === 'перша' || (тепер.готово && !тепер.зайнято)))
      return {...тепер, час: Date.now()};
    if (тепер.готово && !тепер.зайнято && !стан.успіх)
      return {...тепер, відмова: тепер.статус.код || 'збір завершився без карток'};
  }
  if (тепер.статус.подій !== умова.до.статус.подій && тепер.статус.код && !тепер.зайнято)
    return {...тепер, відмова: тепер.статус.код};
  return null;
}

const показ = стор => стор.показПідЧасМоста || стор;
const станЗбору = стор => показ(стор).evaluate(подіяЗбору);
const новийЗбір = (до, після) => Boolean(після.почато && до.почато !== після.почато);

async function чекатиЗбір(стор, до, етап, timeout){
  const ручка = await показ(стор).waitForFunction(подіяЗбору, {до, етап}, {timeout});
  try { return await ручка.jsonValue(); }
  finally { await ручка.dispose(); }
}

async function початиЗбір(стор, до, дотик, timeout){
  const тепер = await станЗбору(стор);
  if (новийЗбір(до, тепер)) return {...тепер, розмова: true};
  await дотик();
  return чекатиЗбір(стор, до, 'старт', timeout);
}

/* Шухляда розмови пари сама закривається, коли жінка переходить на інший екран (`setDrawer(false)` у `room.js`: збір,
   нова сторінка сценарію, режим). Тому «видно? → клацни» — гонка: кнопка зникає між питанням і дотиком, і дотик чекає
   на невидиму кнопку до таймауту (#6563). Тут перевірка й дотик — один синхронний шматок у сторінці, а після дотику
   чекаємо стану, який ставить продукт, а не часу: кнопки згортання не видно (шухляда закрита), або поле чату видно
   (шухляда відкрита). Закрита сама чи закрита дотиком — стан той самий, і це не помилка. Видимість — як у Playwright:
   є коробка й visibility visible. */
const КНОПКА_ЗГОРТАННЯ = '#mirror-conversation [data-ux="collapse"]';
const ПЕРЕМИКАЧІ_РОЗМОВИ = '#pair-handle, #ші-пілюля';
const ПОЛЕ_ЧАТУ = '#чат-поле';

async function згорнутиРозмовуПари(стор){
  await стор.evaluate(вибір => {
    const е = document.querySelector(вибір);
    if (е && е.getClientRects().length > 0 && getComputedStyle(е).visibility === 'visible') е.click();
  }, КНОПКА_ЗГОРТАННЯ);
  await стор.waitForFunction(вибір => {
    const е = document.querySelector(вибір);
    return !е || е.getClientRects().length === 0 || getComputedStyle(е).visibility !== 'visible';
  }, КНОПКА_ЗГОРТАННЯ);
}

async function відкритиРозмовуПари(стор){
  await стор.evaluate(({поле, перемикачі}) => {
    const видно = е => !!е && е.getClientRects().length > 0 && getComputedStyle(е).visibility === 'visible';
    if (видно(document.querySelector(поле))) return;
    [...document.querySelectorAll(перемикачі)].find(видно)?.click();
  }, {поле: ПОЛЕ_ЧАТУ, перемикачі: ПЕРЕМИКАЧІ_РОЗМОВИ});
  await стор.waitForFunction(поле => {
    const е = document.querySelector(поле);
    return !!е && е.getClientRects().length > 0 && getComputedStyle(е).visibility === 'visible';
  }, ПОЛЕ_ЧАТУ);
}

module.exports = {станЗбору, новийЗбір, чекатиЗбір, початиЗбір, згорнутиРозмовуПари, відкритиРозмовуПари};
