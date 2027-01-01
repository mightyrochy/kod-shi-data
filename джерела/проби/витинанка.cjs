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
  lines:{colours:'Барви.',sketches:'Образ.'}};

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
  assert.deepEqual(calls,['colours,sketches','colours,sketches']);
  assert.equal(w.MirrorAssembly.record(old).lines.colours,undefined);
  release({кінець:true,слово:['Барви.','Образ.'].join(String.fromCharCode(10))});
  await new Promise(resolve=>setImmediate(resolve));
  at(12);
  assert.equal(host.querySelector('p').textContent,'Барви.');
  run.stop();w.close();
});
