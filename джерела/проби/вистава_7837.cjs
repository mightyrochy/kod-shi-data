/* Амара, жі3, збережене «На щодень» у профілях #7813. Лише макет, без запису дня. */
const test = require('node:test');
const assert = require('node:assert/strict');
const {JSDOM} = require('jsdom');
const запис = require('../фікстури/макет_7837.json');
const код = require('node:fs').readFileSync(require('node:path').join(__dirname,'../показ/вистава.js'),'utf8');

function сцена(t, доступ=false){
  const w = new JSDOM(`<section id="знайомство"><div class="pair-chat-head"><strong>Знайомство</strong>
    <button id="знай-пропустити">Пропустити</button></div><div id="знай-лист"></div><div id="знай-низ">
    <textarea id="знай-поле">Моя чернетка</textarea><div id="знай-голос"></div></div></section>`,
    {runScripts:'outside-only'}).window;
  t.after(() => w.close());
  const д = {тема:'name',репліки:[{}]}, q = s => w.document.querySelector(s);
  const ел = (тег, кл='', текст='') => Object.assign(w.document.createElement(тег),{className:кл,textContent:текст});
  const час = new Map(), запити = [], журнал = [];
  let мить = 0, номер = 0, аркуш = 0;
  function далі(мс){
    const кінець = мить + мс;
    for (;;){
      const перший = [...час.values()].sort((а,б) => а.коли-б.коли)[0];
      if (!перший || перший.коли > кінець) break;
      час.delete(перший.ід);
      мить = перший.коли;
      перший.дія();
    }
    мить = кінець;
  }
  Object.assign(w,{
    $:ід => w.document.getElementById(ід), ел, елЖінціП:ел, текстЖінціП:(в,т) => в.textContent=т,
    setTimeout:(дія,мс) => { час.set(++номер,{дія,коли:мить+мс,ід:номер}); return номер; },
    clearTimeout:ід => час.delete(ід), cancelAnimationFrame(){}, matchMedia:()=>({matches:true}),
    АКТИВНИЙ:'глядач', станЗнайомстваП:()=>д, ростиПоле(){}, голосЗнайомстваП:null, Екран:{перемалювати(){}},
    MirrorIndex:{get:(ід,стать) => {
      assert.equal(стать,'woman');
      return запис.товари.find(р => р.id === ід);
    }},
    MirrorRoom:{ik:()=>'',modelReady:()=>доступ},
    MirrorAssembly:{paper(в,{recording}){
      assert.equal(recording.portrait, запис.портрет);
      ++аркуш;
      return {stop(){ --аркуш; }};
    }},
    ГОЛОС_П:{friend:'',loose:''}, модельРозмовиЯдраП:()=>'', текстВинятку:String,
    блокиВТекст:б=>б, модельП_блоки:async(...а)=>{
      запити.push(а);
      const додати = а[13]();
      додати('Один');
      const хвіст = запити.length === 1 ? '\nДва\nТри\nЧотири\nП’ять\nШість' : ' раз';
      додати(хвіст);
      а[3]['x-cost-usd']='0.00001';
      return 'Один'+хвіст;
    }
  });
  w.console.info = (...а) => журнал.push(а);
  w.console.warn = (...а) => журнал.push(а);
  w.eval('const ІСТОРІЇ_П=[];\n'+код+'\nwindow.вистава=ВиставаП;window.історії=ІСТОРІЇ_П;');
  const {товари, ...приклад} = запис;
  w.історії.push(приклад);
  return {w, q, шоу:w.вистава, д, далі, аркуш:()=>аркуш, запити, журнал, час};
}

test('Без доступу від нагоди до знайомства минає 40,5 секунди, дотику не потрібно', async t=>{
  const {q, w, шоу, д, далі, аркуш, запити, час}=сцена(t);
  await шоу.почати();
  assert.match(q('.вистава').textContent,/Амара/);
  assert.ok(q('#знай-низ').hidden);
  далі(6000);
  assert.equal(q('.вистава-зразки').children.length,3);
  далі(6500);
  q('.вистава-пара button:last-child').click();
  assert.equal(q('.вистава-метал').value,запис.метал);
  далі(6000);
  assert.equal(q('.вистава-лічба').textContent.replace(/\D/g,''),String(запис.відбір.лишилось));
  далі(6500);
  assert.equal(аркуш(),1);
  далі(7500);
  assert.equal(аркуш(),0);
  assert.equal(q('.вистава-сума').textContent.replace(/\D/g,''),'7230');
  assert.equal(q('.вистава-речі').children.length,4);
  далі(8000);
  assert.equal(q('.вистава'),null);
  assert.equal(w.document.activeElement.value,'Моя чернетка');
  assert.equal(шоу.пропонуємо(д),false);
  assert.equal(час.size,0);
  assert.equal(запити.length,0);
});

test('Один потік на показ, окремий на питання, без чернетки й портрета глядача', async t=>{
  const {q, шоу, д, запити, журнал}=сцена(t,true);
  await шоу.почати();
  assert.equal(q('.вистава-голос').textContent,'Один');
  q('.вистава-полотно').click();
  assert.equal(q('.вистава-голос').textContent,'Два');
  шоу.відповісти('Чому синій?');
  await Promise.resolve();
  assert.equal(q('.вистава-голос').textContent,'Один раз');
  assert.equal(запити.length,2);
  assert.match(запити[1][0][1].text,/Чому синій/);
  assert.doesNotMatch(JSON.stringify(запити),/чернетка|портрет.jpg|глядач/);
  assert.equal(журнал[0][1].usd,'0.00001');
  assert.ok(журнал[0][1].перші_мс>=0);
  шоу.пропустити();
  assert.equal(q('.вистава-голос').textContent,'Шість');
  шоу.пропустити();
  assert.ok(запити.every(а=>а[7].aborted && а[12].фоновий));
  assert.deepEqual(д,{тема:'name',репліки:[{}]});
});

test('Розпродана річ виключає цілу історію, наступний запис має пройти свою перевірку',async t=>{
  const {w, q, шоу, д, запити}=сцена(t,true);
  w.Math.random=()=>0;
  w.історії.unshift({...w.історії[0],імʼя:'Інша',речі:['продано']});
  w.MirrorIndex.get=ід=>ід==='продано'?{id:ід,available:false,price:12}:запис.товари.find(р=>р.id===ід);
  await шоу.почати();
  assert.match(q('.вистава').textContent,/Амара/);
  шоу.закінчити(false);
  w.історії.pop();
  await шоу.почати();
  assert.equal(шоу.триває(),false);
  assert.equal(шоу.пропонуємо(д),true);
  assert.equal(запити.length,1);
  assert.match(q('#знай-голос').textContent,/не можу показати/);
});

test('Скасування під час завантаження захищає наступний профіль від запізнілого показу', async t=>{
  const {w, шоу, q, запити}=сцена(t,true);
  const початок = шоу.почати();
  w.АКТИВНИЙ='інший';
  assert.equal(шоу.своя(),false);
  шоу.закінчити(false);
  await початок;
  assert.equal(q('.вистава'),null);
  assert.equal(q('#знай-поле').value,'');
  assert.equal(запити.length,0);
});

test('Якщо каталог завис, знайомство з чернеткою знову доступне за десять секунд', t=>{
  const {w, q, шоу, далі, запити}=сцена(t,true);
  w.MirrorIndex.get=()=>new Promise(()=>{});
  void шоу.почати();
  далі(10000);
  assert.equal(шоу.триває(),false);
  assert.equal(q('#знай-поле').value,'Моя чернетка');
  assert.equal(запити.length,0);
});

test('Пропуск відкриває картку, пояснення не затримує її понад хвилину', async t=>{
  const {q, шоу, далі, час}=сцена(t);
  await шоу.почати();
  шоу.пропустити();
  assert.match(q('.вистава-речі').textContent,/vilni.store/);
  const чому=q('details');
  чому.open=true;
  чому.ontoggle();
  далі(9000);
  assert.ok(шоу.триває());
  далі(40000);
  assert.equal(шоу.триває(),false);
  assert.equal(час.size,0);
});

test('Відповідь на минуле питання не перекриває наступного кроку', async t=>{
  const {w, q, шоу}=сцена(t,true);
  await шоу.почати();
  let завершити;
  w.модельП_блоки=()=>new Promise(так=>{ завершити=так; });
  шоу.відповісти('Хто це?');
  q('.вистава-полотно').click();
  завершити('Амара');
  await new Promise(так=>setImmediate(так));
  assert.equal(q('.вистава-голос').textContent,'Два');
});
