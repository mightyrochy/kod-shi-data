const assert = require('node:assert/strict');
const {цільЗаміни, барви, пошукДня, палітраЗбору} = require('./докази.js');
const речі = [{id:'s', слот:'взуття'}, {id:'b', слот:'низ'}];
assert.equal(цільЗаміни(речі, ['s','b'], 'низ').id, 'b');
assert.equal(цільЗаміни(речі, ['s'], 'низ').id, 's');
assert.equal(цільЗаміни(речі, ['s','b'], 'верх').id, 's');
const п = пошукДня([{хто:'людина', текст:'покажи сумку'}, {хто:'ші', текст:'Дивлюся.'},
  {хто:'ші', текст:'Є дві.', інструмент:{tool:'find_item',done:true,варіанти:[
    {номер:2, id:'b', назва:'Синя', ціна:700}, {номер:1, id:'a', назва:'Біла', ціна:800, розмір_нема:'M'}
  ]}}], [{id:1}, {id:2,sizes:['S'],findings:[{code:'ok'},{withheld:true}]}]);
assert.equal(п.відповідь,'Дивлюся.\nЄ дві.');
assert.deepEqual(п.варіанти.map(в=>в.розмір), [['S'],'M']);
assert.deepEqual(п.варіанти[0].причина, [{code:'ok'}]);
assert.equal(п.варіанти[0].ціна,700);
assert.equal(п.варіанти[1].причина,null);
async function смужка(){
  let ід = 1;
  const стор = {waitForSelector:async()=>true, evaluate:async()=>({ід}), click:async()=>{},
    locator:()=>({first:()=>({count:async()=>1, click:async()=>{ід=2;}})})};
  for(const спосіб of ['показаний','словами','інший']){
    const к = await барви(стор, спосіб);
    assert.equal(к.показано.ід,1);
    assert.equal(к.обрано.ід,спосіб === 'інший'?2:1);
  }
}
смужка().catch(e=>{console.error(e);process.exitCode=1;});

const своя = {схема:'нейтрали+акцент', вибір_кольору:{база:'light_grayish_brown'},
  акцент:'moderate_green', автори:{акцент:'conversation'}};
assert.equal(палітраЗбору(null, своя).база, 'light_grayish_brown');
assert.equal(палітраЗбору(null, своя).акцент, 'moderate_green');
const записана = {база:'deep_blue', акцент:'moderate_red'};
assert.equal(палітраЗбору(записана, своя), записана);
for (const вхід of [null, {}, {...своя, схема:null}, {...своя, вибір_кольору:null}, {...своя, автори:{}}])
  assert.equal(палітраЗбору(null, вхід), null);
