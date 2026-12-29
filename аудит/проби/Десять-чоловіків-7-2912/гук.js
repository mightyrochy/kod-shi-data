/* Драйвер #7669: стенд і продукт не правляться на диску. Вставлення в текст стенда під час його завантаження — дотики,
   яких сам стенд не робить: стать — кнопкою «Чоловік» в аркуші профілю (#7626), лисий — «волосся нема» в колориті,
   без мірок — кнопкою «Не знаю обхватів», розмір і «Розкажи про себе» — полями профілю. */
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
const ВИДАЛЕННЯ = `  if (process.env['ВИДАЛИТИ_ОБРАЗ']) {
    const склад = () => стор.evaluate(() => [...document.querySelectorAll('#е-бібліотека .look-entry')].map(б => б.innerText.replace(/\\s+/g, ' ').trim()));
    const уБібліотеку = async () => {
      await стор.evaluate(() => режим('бібліотека'));
      await стор.locator('#е-бібліотека .look-entry').first().waitFor({state: 'visible', timeout: 120000});
    };
    await стор.evaluate(() => window.MirrorRoom.close());
    await уБібліотеку();
    const до = await склад(); console.log('ВИДАЛЕННЯ до:', до.length, JSON.stringify(до));
    await стор.locator('#е-бібліотека .look-delete').first().click();
    await стор.locator('#look-confirm').waitFor({state: 'visible'});
    await знімок('vydalennia_pytannia', '#mirror-sheet');
    await стор.click('#look-confirm');
    await стор.locator('#look-undo').waitFor({state: 'visible', timeout: 120000});
    await знімок('vydalennia_zroblene', '#mirror-sheet');
    const після = await склад(); console.log('ВИДАЛЕННЯ після:', після.length);
    await стор.click('#look-undo');
    await чекатиСтан(стор, 'образ повернуто', n => document.querySelectorAll('#е-бібліотека .look-entry').length === n, до.length, 120000);
    const назад = await склад(); console.log('ВИДАЛЕННЯ повернуто:', назад.length, 'склад той самий:', JSON.stringify(назад) === JSON.stringify(до), JSON.stringify(назад));
    await знімок('vydalennia_povernuto', '#е-бібліотека');
  }
`;
const заміни = [
  ["  await браузер.close();\n  кінецьПрогону('усі сцени стенда'", s => ВИДАЛЕННЯ + s],
  ['  if (ПАРА && (ФОТО_ЗРІСТ_ПРОФІЛЮ || ПОРТРЕТ)) await розділПрофілю(\'ф-блок\');', s => СТАТЬ + s],
  ["  await стор.fill('#кол-відповідь', JSON.stringify({photo: 'usable', ...колоритЗГекса(ЖІНКА), ...(ЖІНКА.колорит || {}), unknown: {}}));",
   () => "  { const к = {photo: 'usable', ...колоритЗГекса(ЖІНКА), ...(ЖІНКА.колорит || {}), unknown: {}};\n    if (ЖІНКА.лисий) { delete к.hair_depth; delete к.hair_tone; delete к.hair_grey; к.unknown = {hair_depth: 'none'}; }\n    await стор.fill('#кол-відповідь', JSON.stringify(к)); }"],
  ["    await стор.fill('#' + і, String(v));", s => "    if (!ЖІНКА.без_мірок) " + s.trim() + "\n  if (ЖІНКА.без_мірок) { await стор.click('#мр-без'); await розділПрофілю('мір-блок'); }"],
  ['  if (ХІД_Н6) await пройтиН6();', () => ПРОФІЛЬ],
];
Module.prototype._compile = function(код, файл){
  if (файл.endsWith('рв6_стенд.js')) for (const [що, чим] of заміни) {
    if (!код.includes(що)) throw new Error('гук: у стенді нема місця вставки: ' + що.slice(0, 60));
    код = код.replace(що, () => чим(що));
  }
  return компілюй.call(this, код, файл);
};
