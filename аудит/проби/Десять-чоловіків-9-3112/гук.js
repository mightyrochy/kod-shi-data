/* Драйвер #7807 (з восьмої): стенд і продукт не правляться на диску. Вставлення в текст стенда під час його завантаження — дотики,
   яких сам стенд не робить: стать — кнопкою «Чоловік» в аркуші профілю (#7626), лисий — «волосся нема» в колориті,
   без мірок — кнопкою «Не знаю обхватів», розмір і «Розкажи про себе» — полями профілю, набір барв — дотиком
   до смужки в розмові (НАБІР_ПЕРЕД=<номер ходу>). Заміни після збору йдуть на картку руки 1, а не на першу на екрані.
   Нове: після кожної репліки після збору — текст картки руки 1, факти слова після дії (#7796) і сам виклик; питання
   видалення підтверджує дотик «видалити». */
const Module = require('module');
const компілюй = Module.prototype._compile;
const СТАТЬ = `  {
    await розділПрофілю('стать-блок');
    console.log('СТАТЬ ДО ДОТИКУ:', await стор.evaluate(() => ДАНІ_ПРОФІЛЮ_П.sex || null));
    await знімок('stat_do_dotyku', '#аркуш');
    await стор.click('#стать-man');
    await чекатиСтан(стор, 'стать обрано дотиком', () => ДАНІ_ПРОФІЛЮ_П.sex === 'man', null, 60000);
    console.log('СТАТЬ ПРОФІЛЮ:', await стор.evaluate(() => ДАНІ_ПРОФІЛЮ_П.sex));
    await знімок('stat_pislia_dotyku', '#аркуш');
    await стор.click('#аркуш-готово');
  }
`;
const ПРОФІЛЬ = `  if (ЖІНКА.розмір_профілю || ЖІНКА.про_себе){
    await згорнутиПару();
    if (ЖІНКА.розмір_профілю){
      await розділПрофілю('мір-блок');
      await стор.fill('#мр-розмір', ЖІНКА.розмір_профілю);
      await стор.locator('#мр-розмір').blur();
      await стор.click('#аркуш-готово');
    } else await стор.click('#mirror-person');
    if (ЖІНКА.про_себе){
      await стор.click('#пр-розкажи');
      await стор.fill('#пр-розповідь', ЖІНКА.про_себе);
      await стор.click('#пр-розібрати');
      await стор.locator('#пр-уподобання-правка').waitFor({state: 'visible', timeout: 300000});
      await знімок('pro_sebe_zapysy', '#пр-уподобання-правка');
      await стор.click('#пр-уподобання-зберегти');
      await стор.locator('#пр-уподобання-список').waitFor({state: 'visible', timeout: 300000});
      await знімок('pro_sebe_zberezheno', '.профіль-уподобання');
      console.log('ПРО СЕБЕ:', JSON.stringify(await стор.evaluate(() => уподобанняПрофіляП())));
    }
    await стор.click('#mirror-home');
    await чекатиСтан(стор, 'повернення додому після профілю', () => Екран.стан.режим === 'сценарій', null, 60000);
  }
  if (ХІД_Н6) await пройтиН6();`;
const НАБІР = `      if (process.env['НАБІР_ПЕРЕД'] === String(і + 2)) {
        const барви = () => стор.evaluate(() => ({смужка: document.querySelector('#чат-барви .барви-ряд')?.getAttribute('aria-label') || null,
          вибір: ВИБІР, набори: [...document.querySelectorAll('#чат-барви .барви-набір')].map(к => к.getAttribute('aria-label'))}));
        if (ПАРА) await відкритиРозмовуПари(стор);
        await стор.locator('#чат-барви .барви-ряд').waitFor({state: 'visible', timeout: 300000});
        console.log('НАБІР до дотику:', JSON.stringify(await барви()));
        await стор.locator('#чат-барви .барви-ряд').click();
        await знімок('nabory_smuzhka', null, {тут: true});
        await стор.locator('#чат-барви .барви-набір').nth(1).click();
        console.log('НАБІР після дотику:', JSON.stringify(await барви()));
        await знімок('nabir_obrano', null, {тут: true});
      }
`;
const РУКА1 = `    const поз1 = await стор.evaluate(() => П.картки.findIndex(к => String(к.рука) === '1' && !к.збій));
    if (поз1 < 0) throw new Error('гук: картки руки 1 нема');
    console.log('ЗАМІНИ на картці руки 1, позиція', поз1);
    if (попередній.видно !== поз1) {
      await показатиОбразСтенд(стор, поз1);`;
const ПІСЛЯ_ХОДУ = `      const вид = await стор.evaluate(() => {
        const к = document.querySelector('.питання-видалення');
        const кн = к && [...к.querySelectorAll('button')].find(b => /видалити/i.test(b.textContent) && b.offsetParent);
        const текст = к ? к.innerText : null;
        if (кн) кн.click();
        return текст === null ? null : {текст, торкнулась: кн ? кн.textContent : null};
      });
      if (вид) { console.log('ВИДАЛЕННЯ:', JSON.stringify(вид)); await new Promise(в => setTimeout(в, 4000)); }
      const факти = await стор.evaluate(() => {
        const ост = ЧАТ_П.slice(ЧАТ_П.findLastIndex(р => р.хто === 'людина') + 1);
        const чистий = о => { try { return JSON.parse(JSON.stringify(о, (к, v) => typeof v === 'string' && v.length > 1500 ? v.slice(0, 1500) + '…' : v) ?? 'null'); } catch (_) { return null; } };
        const поз = (П?.картки || []).findIndex(к => к && String(к.рука) === '1');
        return {репліки: ост.map(р => ({хто: р.хто, текст: р.текст || '', слово_після: чистий((р.мова_шару || []).flatMap(з => з.слово_після || [])),
                  виклики: чистий((р.мова_шару || []).map(з => ({потреба: з.потреба, виклик: з.інструмент_виклик || null, зміна: з.зміна_образу || null}))),
                  інструмент: чистий(р.інструмент && Object.fromEntries(Object.entries(р.інструмент).filter(([к]) => к !== 'палітра')))})),
                картка_текст: поз < 0 ? null : document.getElementById('к-' + поз)?.innerText ?? null,
                екран: [...document.querySelectorAll('#чат-стрічка > .репліка')].slice(-2).map(е => е.innerText)};
      });
`;
const заміни = [
  ['  if (ПАРА && (ФОТО_ЗРІСТ_ПРОФІЛЮ || ПОРТРЕТ)) await розділПрофілю(\'ф-блок\');', s => СТАТЬ + s],
  ["  await стор.fill('#кол-відповідь', JSON.stringify({photo: 'usable', ...колоритЗГекса(ЖІНКА), ...(ЖІНКА.колорит || {}), unknown: {}}));",
   () => "  { const к = {photo: 'usable', ...колоритЗГекса(ЖІНКА), ...(ЖІНКА.колорит || {}), unknown: {}};\n    if (ЖІНКА.лисий) { delete к.hair_depth; delete к.hair_tone; delete к.hair_grey; к.unknown = {hair_depth: 'none'}; }\n    await стор.fill('#кол-відповідь', JSON.stringify(к)); }"],
  ["    await стор.fill('#' + і, String(v));", s => "    if (!ЖІНКА.без_мірок) " + s.trim() + "\n  if (ЖІНКА.без_мірок) { await стор.click('#мр-без'); await стор.locator('#аркуш-готово').waitFor({state: 'hidden', timeout: 5000}).catch(() => {}); await розділПрофілю('мір-блок'); }"],
  // `ПРОМПТ_КОЛІР` у продукті вже нема, а стенд бере з нього лише підпис для логу
  [', запит: ПРОМПТ_КОЛІР.slice(0, 60)', () => ''],
  ['  if (ХІД_Н6) await пройтиН6();', () => ПРОФІЛЬ],
  ["      const було = await стор.evaluate(() => ЧАТ_П.length);\n      if (ПАРА) await відкритиРозмовуПари(стор);\n      await стор.fill('#чат-поле', лист.вона);", s => НАБІР + s],
  ['    if (попередній.видно !== 0) {\n      await показатиОбразСтенд(стор, 0);', () => РУКА1],
  ["      const після = await станОбразів(стор);\n      const різниця", s => ПІСЛЯ_ХОДУ + s],
  ["до: попередній, після, різниця});", () => "до: попередній, після, різниця, факти, видалення: вид});"],
];
Module.prototype._compile = function(код, файл){
  if (файл.endsWith('рв6_стенд.js')) for (const [що, чим] of заміни) {
    if (!код.includes(що)) throw new Error('гук: у стенді нема місця вставки: ' + що.slice(0, 60));
    код = код.replace(що, () => чим(що));
  }
  return компілюй.call(this, код, файл);
};
