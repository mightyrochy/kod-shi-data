// Запуск: NODE_PATH=$(npm root -g) node знімки.js <тека-знімків>; перед тим — python3 зібрати_після.py (з кореня репо)
const {chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch();
 for(const f of ['до','після']) for(const [n,w,h] of [['тел',390,844],['пк',1280,800]]){
  const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:1});
  const errs=[];p.on('pageerror',e=>errs.push(e.message.slice(0,90)));
  await p.goto(`file:///tmp/shots/${f}.html`);
  await p.waitForTimeout(9000);
  await p.evaluate(()=>{ПРОФІЛЬ_СТВОРЕНО=true;режим('сценарій');});await p.waitForTimeout(800);
  await p.evaluate(()=>{try{ЧАТ_П.push({хто:'людина',текст:'Іду в театр, надворі мороз.'},{хто:'ші',текст:'Тоді вдягни щось тепле, але елегантне.'});показатиРозмову();}catch(e){console.log(e.message)}});
  const st=await p.evaluate(()=>document.documentElement.dataset.pairPage+'|'+document.querySelector('#pair-handle')?.offsetWidth);
  if(w<500){await p.click('#pair-handle').catch(e=>console.log('handle',e.message.slice(0,60)));await p.waitForTimeout(800);}
  await p.screenshot({path:`${process.argv[2]}/${f}-${n}-1.png`});
  if(f==='після'){
   const k=p.locator('#розмова-нова');
   console.log(n,st,await k.isVisible());
   await k.click();await p.waitForTimeout(400);await p.screenshot({path:`${process.argv[2]}/${f}-${n}-2.png`});
   await k.click();await p.waitForTimeout(800);await p.screenshot({path:`${process.argv[2]}/${f}-${n}-3.png`});
  }
  console.log(f,n,st,errs.slice(0,3));
 }
 await b.close();
})();
