/* Драйвер #7528: стенд і продукт не правляться на диску. Два вставлення в текст стенда під час його завантаження:
   стать профілю — 'man' одразу після підйому сторінки (вибір статі на сайті схований); лисий — «волосся нема» в колориті. */
const Module = require('module');
const компілюй = Module.prototype._compile;
const заміни = [
  ['  НАЗВИ_РОДІВ_ОПИСУ = await стор.evaluate(',
   "  await стор.evaluate(() => обратиСтатьП('man'));\n  console.log('СТАТЬ ПРОФІЛЮ:', await стор.evaluate(() => ДАНІ_ПРОФІЛЮ_П.sex));\n  НАЗВИ_РОДІВ_ОПИСУ = await стор.evaluate("],
  ["  await стор.fill('#кол-відповідь', JSON.stringify({photo: 'usable', ...колоритЗГекса(ЖІНКА), ...(ЖІНКА.колорит || {}), unknown: {}}));",
   "  { const к = {photo: 'usable', ...колоритЗГекса(ЖІНКА), ...(ЖІНКА.колорит || {}), unknown: {}};\n    if (ЖІНКА.лисий) { delete к.hair_depth; delete к.hair_tone; delete к.hair_grey; к.unknown = {hair_depth: 'none'}; }\n    await стор.fill('#кол-відповідь', JSON.stringify(к)); }"],
];
Module.prototype._compile = function(код, файл){
  if (файл.endsWith('рв6_стенд.js')) for (const [що, чим] of заміни) {
    if (!код.includes(що)) throw new Error('гук: у стенді нема місця вставки: ' + що.slice(0, 60));
    код = код.replace(що, () => чим);
  }
  return компілюй.call(this, код, файл);
};
