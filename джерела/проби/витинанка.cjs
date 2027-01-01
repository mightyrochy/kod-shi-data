/* #7847. Програти аркуш із запису та з голосом, без мережі. */
const test = require('node:test');
const assert = require('node:assert/strict');
const {JSDOM} = require('jsdom');
const source = require('node:fs').readFileSync(require('node:path').join(__dirname,'../показ/дзеркало/assembly.js'),'utf8');

function page(){
  const w = new JSDOM('<main></main>',{runScripts:'outside-only'}).window;
  let now = 1000, next;
  w.Date.now = () => now;
  w.requestAnimationFrame = fn => { next=fn; return 1; };
  w.cancelAnimationFrame = () => { next=null; };
  w.eval(source);
  const host=w.document.querySelector('main');
  return {w,host,at:sec=>{now=1000+sec*1000;next?.(now);}};
}
const sheet = {colors:[{роль:'акцент',hex:'#6d1a2e'}], eyes:'#759087', hair:'#e5cd99',
  lines:{colours:'Барви.',day:'Образ.'}};

test('Запис Оксани: рух пари прорізів, дві фрази і її портрет',()=>{
  const {w,host,at}=page();
  const run=w.MirrorAssembly.paper(host,{startedAt:1000,stage:0,recording:{...sheet,portrait:'blob:оксана'}});
  const face=host.querySelector('image');
  assert.equal(face.getAttribute('href'),'blob:оксана');
  assert.equal(face.style.opacity,'0');
  assert.equal(host.style.getPropertyValue('--accent'),'#6d1a2e');
  assert.equal(host.querySelector('p').textContent,'Барви.');
  at(25);
  assert.equal(host.querySelector('p').textContent,'Образ.');
  assert.equal(face.style.opacity,'1');
  at(38);
  const paper=host.querySelector('.paper-seam'), before=paper.getAttribute('stroke-dasharray');
  at(104);
  assert.notEqual(paper.getAttribute('stroke-dasharray'),before);
  assert.equal(host.querySelector('p').textContent,'');
  run.stop(); w.close();
});

test('Без портрета, з обмеженням руху: лише квітка. Голос застарілого дня не надходить',async()=>{
  const {w,host,at}=page();
  w.matchMedia=()=>({matches:true});
  let release;
  w.ЗБ={почато:1000};
  w.ВИБІР={готова:{кольори:sheet.colors}};
  w.кольориПалітриП=p=>p.кольори;
  w.ФОТО_Є={}; w.КОЛІР={};
  w.картаСценаріюЯдраП=()=>({рядки:[{текст:'День'}]});
  w.модельЯдраП=w.модельРозмовиЯдраП=w.статьПрофіляП=()=>({});
  const calls=[];
  w.містП=async (_,msg)=>{
    calls.push(msg.вхід.кроки.join(','));
    return new Promise(resolve=>{release=resolve;});
  };
  const run=w.MirrorAssembly.paper(host,{startedAt:1000,stage:0});
  assert.equal(host.querySelector('image').getAttribute('href'),null);
  const flower=host.querySelector('.paper-heart').getAttribute('transform');
  at(10);
  assert.equal(host.querySelector('.paper-heart').getAttribute('transform'),flower);
  const old=w.ЗБ, late=release;
  w.ЗБ={почато:11000};
  at(11);
  late({кінець:true,слово:'Запізнилося.'});
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(calls,['colours,day','colours,day']);
  assert.equal(w.MirrorAssembly.record(old).lines.colours,undefined);
  release({кінець:true,слово:['Барви.','Образ.'].join(String.fromCharCode(10))});
  await new Promise(resolve=>setImmediate(resolve));
  at(12);
  assert.equal(host.querySelector('p').textContent,'Барви.');
  run.stop();w.close();
});

test('Різання, згин, пелюстки й рух до 104 с. Той самий аркуш лишається над речами та на готовій картці',()=>{
  const {w,host,at}=page(), d=w.document;
  d.documentElement.dataset.mirrorMaterial='vytynanka';
  const run=w.MirrorAssembly.paper(host,{startedAt:1000,stage:0,recording:{...sheet,portrait:'blob:оксана'}});
  const svg=host.querySelector('svg'), edge=svg.querySelector('.paper-sheet'), flower=svg.querySelector('.paper-heart');
  const start=edge.getAttribute('d');
  at(5);
  assert.notEqual(edge.getAttribute('d'),start);
  const other=svg.querySelector('.paper-wings').lastElementChild;
  at(11);
  const folded=other.getAttribute('transform');
  at(15);
  assert.notEqual(other.getAttribute('transform'),folded);
  for(let i=16;i<=24;i+=.25){
    at(i);
    if(Number(svg.querySelector('image').style.opacity)>0)assert.equal(flower.style.display,'none');
  }
  const parts=['.paper-light','[data-fold="6"]','[data-fold="10"]'].map(q=>svg.querySelector(q));
  const positions=parts.map(()=>new Set());
  for(let i=38;i<=104;i++){
    at(i);
    parts.forEach((part,j)=>positions[j].add(part.getAttribute('transform')));
  }
  for(const path of positions)assert.equal(path.size,67);
  d.documentElement.dataset.room='образи';
  d.body.insertAdjacentHTML('beforeend','<div id="mirror-look-sides"><div class="pair-fitting-placeholder"></div><button>Речі</button></div>');
  const card=d.querySelector('#mirror-look-sides');
  card.firstChild.append(host);
  at(105);
  assert.equal(card.querySelector('image').getAttribute('href'),'blob:оксана');
  card.innerHTML='<button class="pair-fitted"><img src="blob:образ"></button>';
  run.stop();
  assert.equal(card.querySelector('svg'),svg);
  at(108);
  assert.equal(card.querySelectorAll('image')[1].getAttribute('href'),card.querySelector('img').src);
  assert.equal(card.querySelector('.paper-opening').getAttribute('ry'),'192');
  const photo=card.querySelector('img'), aperture=card.querySelector('.paper-opening');
  const height=Number(aperture.getAttribute('ry'))*2;
  for(const [width,h] of [[3,4],[2,3],[9,16]]){
    Object.defineProperties(photo,{naturalWidth:{value:width,configurable:true},naturalHeight:{value:h,configurable:true}});
    photo.dispatchEvent(new w.Event('load'));
    const frame=card.querySelector('.paper-photo');
    assert.ok(frame,'окремий кадр постаті з м’якими краями');
    const shown=Number(frame.getAttribute('height'));
    assert.ok(Math.abs(shown/height-.86)<.001,'постать заповнює віконце');
    assert.ok(Math.abs(Number(frame.getAttribute('width'))/shown-width/h)<.001,'пропорції фото збережено');
    // Вужчі місця овалу біля голови й взуття. Перевіряємо середню половину ширини фото.
    for(const u of [.25,.75])for(const v of [.05,.95]){
      const x=Number(frame.getAttribute('x'))+u*Number(frame.getAttribute('width'));
      const y=Number(frame.getAttribute('y'))+v*shown;
      assert.ok((x/Number(aperture.getAttribute('rx')))**2+(y/(height/2))**2<=1,'голова й ступні в овалі');
    }
  }
  w.close();
});

test('Під ножицями і після згину залишається та сама права половина з птахом',()=>{
  const {w,host,at}=page();
  const run=w.MirrorAssembly.paper(host,{startedAt:1000,stage:0,recording:sheet});
  const wings=host.querySelector('.paper-wings'), right=wings.firstElementChild, left=wings.lastElementChild;
  const visible=()=>assert.equal(Number(wings.style.opacity||1),1);
  visible();
  const guide=host.querySelector('.paper-trace');
  const start=guide.getAttribute('d');
  at(6);
  assert.notEqual(guide.getAttribute('d'),start);
  at(11.8);
  visible();
  assert.equal(host.querySelector('.paper-cut').style.display,'none');
  assert.equal(left.getAttribute('transform'),'scale(0 1)');
  for(const t of [12.5,13,14,15]){
    at(t);
    visible();
    assert.equal(host.querySelector('.paper-wings').firstElementChild,right);
    assert.equal(left.getAttribute('href'),right.getAttribute('href'));
  }
  assert.equal(left.getAttribute('transform'),'scale(-1 1)');
  run.stop();w.close();
});

test('Палітра стилістки приходить після старту. Аркуш на місці, дві фрази одним запитом',async()=>{
  const {w,host,at}=page();
  w.ЗБ={почато:1000};
  w.ВИБІР={}; w.ФОТО_Є={}; w.КОЛІР={};
  w.поточнаПалітраП=()=>null;
  w.картаСценаріюЯдраП=()=>({рядки:[{текст:'У театр'}]});
  w.модельЯдраП=w.модельРозмовиЯдраП=w.статьПрофіляП=()=>({});
  const calls=[];
  w.містП=async (_,msg)=>{
    calls.push(msg.вхід);
    return {кінець:true,слово:'Пляшковий личить до очей.\nУ театрі сьогодні прем’єра.'};
  };
  const run=w.MirrorAssembly.paper(host,{startedAt:1000,stage:0});
  const svg=host.querySelector('svg');
  at(4);
  assert.equal(calls.length,0);
  w.ЗБ.барви_збору=[{роль:'основа',hex:'#194c40',назва:'пляшковий'}];
  at(5);
  await new Promise(resolve=>setImmediate(resolve));
  at(8);
  assert.equal(host.querySelector('svg'),svg);
  assert.equal(host.style.getPropertyValue('--ink'),'#194c40');
  assert.equal(host.querySelector('p').textContent,'Пляшковий личить до очей.');
  at(19);
  assert.equal(host.querySelector('p').textContent,'У театрі сьогодні прем’єра.');
  assert.equal(calls.length,1);
  assert.equal(calls[0].кроки.join(','),'colours,day');
  assert.equal(calls[0].факти.day,'У театр');
  assert.equal(calls[0].факти.colours.join(','),'пляшковий');
  run.stop(); w.close();
});
