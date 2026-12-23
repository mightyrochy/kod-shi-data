// Помічники дотиків, що йшли перед кожною командою до ../Прохід-як-людина-1223/стенд_проходу.js (сам стенд не змінено).
const видно = () => стор.evaluate(() => { const r=[]; const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT); let n; while(n=w.nextNode()){const t=n.textContent.trim(); if(!t) continue; const e=n.parentElement; const k=document.createRange(); k.selectNodeContents(n); const b=k.getBoundingClientRect(); if(!b.width||b.bottom<=0||b.top>=innerHeight||b.right<=0||b.left>=innerWidth) continue; const c=document.elementFromPoint(Math.min(innerWidth-1,Math.max(0,b.left+Math.min(b.width/2,20))),Math.min(innerHeight-1,Math.max(0,b.top+b.height/2))); if(c&&(e.contains(c)||c.contains(e))) r.push(t.replace(/\s+/g,' '));} return r.join(' | ');});
const кн = async (назва, н=0) => { журнал({торкнула: назва}); const л=стор.getByRole('button',{name:назва}).filter({visible:true}).nth(н); await л.scrollIntoViewIfNeeded(); await л.tap(); await спати(700); };
const відповідь = async (с=200) => { await спати(1500); const t0=Date.now(); let тихо=0; while(Date.now()-t0<с*1000){ if(уПольоті()===0 && !(await стор.getByText('Думаю…').filter({visible:true}).count())){ if(++тихо>=6) break; } else тихо=0; await спати(500);} const п=+((Date.now()-t0)/1000-1.5).toFixed(0); журнал({'відповідь_с':п}); return п; };
/* Додати свою річ на екрані «Мої речі»: фото, дотик по фото (відтінок), назва, вид, барва, «Додати», чекати опису. */
const додайРіч = async (файл, назва, вид, барва) => {
  if (!await стор.getByText('Своя річ',{exact:true}).filter({visible:true}).count()) await кн('Додати свою річ'); await спати(900);
  const аркуш = стор.locator('label:has(select)').filter({visible:true}).locator('xpath=ancestor::*[.//input[@type="file"]][1]').first();
  журнал({фото: файл}); await аркуш.locator('input[type=file]').first().setInputFiles('/tmp/foto/'+файл); await спати(2500);
  await з(назва+' фото вибрано');
  const поле = н => стор.locator('label').filter({hasText:н}).filter({visible:true}).locator('input:not([type=file]):not([type=color])').first();
  const зобр = аркуш.locator('img,canvas').filter({visible:true}).first();
  if (await зобр.count()) { const b=await зобр.boundingBox(); журнал({торкнула:'фото, щоб узяти відтінок'}); await стор.touchscreen.tap(b.x+b.width*0.45,b.y+b.height*0.45); await спати(500); }
  журнал({написала:назва}); await поле('Назва').fill(назва); 
  журнал({обрала:вид}); await стор.locator('label:has(select)').filter({visible:true}).locator('select').selectOption({label:вид});
  if (барва) { журнал({написала:барва}); await поле('Барва').fill(барва); }
  await спати(500); await з(назва+' заповнила'); await кн('Додати',0).catch(()=>{}); 
  if (await стор.getByText('Своя річ',{exact:true}).filter({visible:true}).count()) await стор.locator('button').filter({hasText:/^\s*Додати\s*$/}).filter({visible:true}).last().tap();
  const с = await відповідь(90); журнал({опис_речі_с:с}); return с; };
const головна = async () => { await стор.getByRole('button',{name:'На головне люстерко'}).first().tap(); await спати(900); };
/* Сказати в розмові: останнє видиме поле «Напиши…», стрілка, чекати відповіді. */
const скажи = async (текст, назва) => { журнал({написала:текст}); const п=стор.locator('textarea[placeholder^="Напиши"]').filter({visible:true}).last(); await п.tap(); await п.fill(текст); await спати(400);
  await стор.getByRole('button',{name:'Надіслати'}).filter({visible:true}).last().tap(); const с=await відповідь(240); await спати(1200); await з(назва); return с; };
/* Останні репліки розмови цілком, навіть коли аркуш її не показує. */
const розмова = (n=2) => стор.evaluate(n => { const в=[...document.querySelectorAll('[class*=репл],[class*=повід],[class*=чат] > *')].filter(e=>e.innerText&&e.innerText.trim()); return в.slice(-n).map(e=>'['+e.className+'] '+e.innerText.trim()).join('\n--\n'); }, n);
