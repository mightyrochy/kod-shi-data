/* 20:45:16 */
await стор.click('[data-ux=features]');
await стор.waitForTimeout(1500);
await с.зняти('00_можливості');
return await стор.evaluate(() => [...document.querySelectorAll('button,[data-ux]')].filter(e => e.getClientRects().length).map(e => (e.id ? '#' + e.id + ' ' : '') + (e.dataset.ux || '') + ' «' + (e.innerText || e.getAttribute('aria-label') || '').replace(/\s+/g, ' ').slice(0, 40) + '»'));
/* 20:46:18 */
await стор.locator('[data-ux=features]:visible').first().click();
await стор.waitForTimeout(1500);
await с.зняти('00_можливості');
return await стор.evaluate(() => [...document.querySelectorAll('button,[data-ux]')].filter(e => e.getClientRects().length).map(e => (e.id ? '#' + e.id + ' ' : '') + (e.dataset.ux || '') + ' «' + (e.innerText || e.getAttribute('aria-label') || '').replace(/\s+/g, ' ').slice(0, 40) + '»'));
/* 20:46:24 */
await стор.locator('[data-ux=pair-home]:visible').click();
await стор.fill('#чат-поле', 'зранку малого в садок, тоді робота, о сьомій день народження свекрухи');
await стор.click('#чат-слати');
await стор.waitForTimeout(25000);
await с.зняти('01_відповідь_на_день');
return await стор.evaluate(()=>({режим: Екран.стан.режим, чат: ЧАТ_П.map(r=>({хто:r.хто, текст:(r.текст||'').slice(0,600)})), видно: document.body.innerText.slice(0,2000)}));
/* 20:46:51 */
await стор.fill('#чат-поле', 'ні, танців не буде, посидимо за столом');
await стор.click('#чат-слати');
await стор.waitForTimeout(30000);
await с.зняти('02_відповідь_на_танці');
return await стор.evaluate(()=>({режим: Екран.стан.режим, чат: ЧАТ_П.map(r=>({хто:r.хто, текст:(r.текст||'').slice(0,600)})), видно: document.body.innerText.slice(0,2000), картка: document.querySelector('#сц-картка')?.innerText}));
/* 20:47:28 */
const v = await стор.evaluate(()=>{ const c=document.querySelector('#сц-картка'); return {visible: !!c?.getClientRects().length, режимЖ: typeof екранЖінки==='function'?екранЖінки():null}; });
const b = await стор.evaluate(()=>[...document.querySelectorAll('[data-ux]')].filter(e=>e.getClientRects().length).map(e=>e.dataset.ux+' «'+e.innerText.replace(/\s+/g,' ').slice(0,30)+'»'));
return {v,b};
/* 20:47:30 */
await стор.locator('[data-ux=pair-summary]:visible').first().click();
await стор.waitForTimeout(3000);
await с.зняти('03_картка_дня');
await стор.screenshot({path: path.join(с.тека,'знімки','04_картка_дня_повна.jpg'), fullPage:true, type:'jpeg', quality:45});
return await стор.evaluate(()=>({режимЖ: екранЖінки(), видно: document.body.innerText.slice(0,2500)}));
/* 20:47:38 */
await стор.getByText('«тоді робота»').first().scrollIntoViewIfNeeded();
await стор.evaluate(()=>{ const e=[...document.querySelectorAll('*')].find(x=>x.childElementCount===0 && x.textContent.trim()==='«тоді робота»'); e.scrollIntoView({block:'center'}); });
await стор.waitForTimeout(800);
await с.зняти('04_картка_дня_етапи');
return await стор.evaluate(()=>document.querySelector('#pair-scene')?.innerText);
/* 20:47:44 */
await стор.getByText('Барви образу').first().click();
await стор.waitForTimeout(6000);
await с.зняти('05_барви');
return await стор.evaluate(()=>({режим:Екран.стан.режим, видно: document.querySelector('#е-палітра')?.innerText, кнопки:[...document.querySelectorAll('#е-палітра button, #е-палітра select, #е-палітра [data-ux]')].filter(e=>e.getClientRects().length).map(e=>e.tagName+' '+e.id+' '+(e.dataset.ux||'')+' '+(e.dataset.код||e.dataset.value||'')+' «'+(e.innerText||e.getAttribute('aria-label')||'').replace(/\s+/g,' ').slice(0,40)+'» '+(e.getAttribute('aria-pressed')||''))}));
/* 20:47:53 */
const t = await стор.evaluate(()=>document.querySelector('#е-палітра').innerHTML.length);
await стор.screenshot({path: path.join(с.тека,'знімки','05_барви_повна.jpg'), fullPage:true, type:'jpeg', quality:45});
return {t, видно: await стор.evaluate(()=>document.body.innerText.slice(0,3000)), всі:await стор.evaluate(()=>[...document.querySelectorAll('#е-палітра *')].filter(e=>e.getClientRects().length && (e.tagName==='SUMMARY'||e.tagName==='BUTTON'||e.tagName==='DETAILS'||e.tagName==='SELECT')).map(e=>e.tagName+' '+e.id+' '+e.className+' «'+(e.innerText||'').slice(0,30)+'»'))};
/* 20:47:56 */
await стор.click('.пал-увесь > summary');
await стор.waitForTimeout(3000);
await стор.locator('.пал-увесь').scrollIntoViewIfNeeded();
await с.зняти('06_увесь_вибір');
return await стор.evaluate(()=>{const d=document.querySelector('.пал-увесь'); return {текст:d.innerText.slice(0,3000), ел:[...d.querySelectorAll('button,select,input,[role=radio]')].filter(e=>e.getClientRects().length).map(e=>[e.tagName,e.id,e.className.slice(0,40),(e.dataset.поле||''),(e.dataset.код||e.value||''),(e.getAttribute('aria-pressed')||''),(e.innerText||e.title||e.getAttribute('aria-label')||'').replace(/\s+/g,' ').slice(0,30)].join('|'))}});
/* 20:48:58 */
return await стор.evaluate(()=>({режим:Екран.стан.режим, det:[...document.querySelectorAll('details')].map(d=>d.id+'|'+d.className+'|'+!!d.getClientRects().length+'|'+(d.querySelector('summary')?.innerText||'')), html: document.querySelector('.пал-увесь')?.outerHTML.slice(0,500)}));
/* 20:49:03 */
const s = стор.locator('summary', {hasText:'Увесь вибір'}).first();
await s.click();
await стор.waitForTimeout(4000);
await с.зняти('06_увесь_вибір');
return await стор.evaluate(()=>{const d=[...document.querySelectorAll('details')].find(x=>x.querySelector('summary')?.innerText.includes('Увесь')); return {cls:d.className, текст:d.innerText.slice(0,3000), ел:[...d.querySelectorAll('button,select,input,[role=radio]')].filter(e=>e.getClientRects().length).map(e=>[e.tagName,e.id,e.className.slice(0,40),(e.dataset.поле||''),(e.dataset.код||e.value||''),(e.getAttribute('aria-pressed')||''),(e.innerText||e.title||e.getAttribute('aria-label')||'').replace(/\s+/g,' ').slice(0,30)].join('|'))}});
/* 20:50:06 */
return await стор.evaluate(()=>{const d=[...document.querySelectorAll('details')].find(x=>x.querySelector('summary')?.innerText.includes('Увесь')); const all=[...d.querySelectorAll('*')].filter(e=>e.onclick||e.tagName==='BUTTON'||e.tagName==='LABEL'||e.tagName==='INPUT'||e.getAttribute('role')); return {n:all.length, tags:[...new Set(all.map(e=>e.tagName+'.'+String(e.className).slice(0,30)))], зразки: all.slice(0,8).map(e=>e.outerHTML.slice(0,250)), html: d.innerHTML.slice(0,1500)}});
/* 20:50:15 */
const ряд = () => стор.evaluate(()=>[...document.querySelectorAll('#пал-основа .чип')].map(e=>(e.getAttribute('aria-pressed')==='true'?'[*] ':'')+e.innerText.trim()));
const тиск = async k => { await стор.click(`[data-ключ="${k}"]`); await стор.waitForTimeout(1500); };
const out={};
out.без_вибору=await ряд();
await тиск('палітра-гама:приглушені'); out.приглушені=await ряд();
await тиск('палітра-гама:насичені'); out.насичені=await ряд();
await тиск('палітра-гама-стилістці:'); out.знову=await ряд();
return out;
/* 20:50:27 */
const ряд = () => стор.evaluate(()=>[...document.querySelectorAll('#пал-основа .чип')].map((e,i)=>(e.getAttribute('aria-pressed')==='true'?'[*] ':'')+e.innerText.trim()+' @'+i));
const тиск = async k => { await стор.click(`[data-ключ="${k}"]`); await стор.waitForTimeout(1500); };
const код = await стор.evaluate(()=>[...document.querySelectorAll('#пал-основа .чип')].find(e=>e.innerText.trim()==='темний пурпурно-червоний (винний)').dataset.ключ);
const обране = async (ім)=>{ const r=await ряд(); await стор.locator('#пал-основа').scrollIntoViewIfNeeded(); await с.зняти(ім+'_ряд', '#пал-увесь'); return {усього:r.length, позначені:r.filter(x=>x.startsWith('[*]')), винні:r.filter(x=>x.includes('винн'))}; };
const out={код};
await тиск(код); out.після_вибору=await обране('07_основа_обрана');
await тиск('палітра-гама:приглушені'); out.приглушені=await обране('08_гама_приглушені');
await тиск('палітра-гама:насичені'); out.насичені=await обране('09_гама_насичені');
await тиск('палітра-гама:приглушені'); out.приглушені2=await обране('10_гама_знову_приглушені');
out.верх = await стор.evaluate(()=>{const e=document.querySelector('#пал-увесь').parentElement; return e.innerText.slice(0,2500)});
return out;
/* 20:50:37 */
await с.зняти('11_барви_після_основи_й_гами');
return await стор.evaluate(()=>({t:document.body.innerText.slice(0,2500), режим:Екран.стан.режим}));
/* 20:50:39 */
const до = журнал.length;
await стор.locator('button:visible', {hasText:'Зібрати з цими'}).first().click();
await стор.waitForTimeout(5000);
await с.зняти('12_після_зібрати_з_цими');
return {режим: await стор.evaluate(()=>Екран.стан.режим), t:(await стор.evaluate(()=>document.body.innerText)).slice(0,1500), викл:журнал.length-до};
/* 20:50:41 */
const до = с.журнал.length;
await стор.locator('button:visible', {hasText:'Зібрати з цими'}).first().click();
await стор.waitForTimeout(5000);
await с.зняти('12_після_зібрати_з_цими');
return {режим: await стор.evaluate(()=>Екран.стан.режим), t:(await стор.evaluate(()=>document.body.innerText)).slice(0,1500), викл:с.журнал.length-до, до};
/* 20:50:49 */
const т0=Date.now();
while (Date.now()-т0 < 560000) { await стор.waitForTimeout(5000); const r = await стор.evaluate(()=>({р:Екран.стан.режим, з:document.body.innerText.includes('Збираю образи')})); if (r.р!=='очікування' && !r.з) break; }
return {с:(Date.now()-т0)/1000, режим: await стор.evaluate(()=>Екран.стан.режим), t:(await стор.evaluate(()=>document.body.innerText)).slice(0,3000), викл:с.журнал.length, примірка: с.журнал.filter(x=>JSON.stringify(x).includes('примірка')).length};
/* 20:53:52 */
const зб=[];
for (let i=0;i<4;i++){
  const r = await стор.evaluate(()=>({n:П.картки.length, t:(document.querySelector('.сцена, #образи, main')||document.body).innerText}));
  await с.зняти('13_картка_рука'+(i+1));
  await с.зняти('14_картка_рука'+(i+1)+'_повна', undefined);
  зб.push(await стор.evaluate(()=>document.body.innerText));
  if (i<3) { await стор.locator('#пж-далі:visible').first().click(); await стор.waitForTimeout(2500); }
}
fs.writeFileSync(path.join(с.тека,'картки_тексти.txt'), зб.map((t,i)=>'=== екран '+(i+1)+' ===\n'+t).join('\n\n'));
return await стор.evaluate(()=>П.картки.map(k=>({рука:k.рука, речі:(k.речі||[]).map(x=>[x.слот, x.назва, x.id, x.власна||'']), ключі:Object.keys(k)})));
/* 20:54:11 */
await стор.locator('#пж-назад:visible').first().click().catch(()=>{});
const k = стор.locator('button:visible', {hasText:'Додати фото'}).first();
await k.scrollIntoViewIfNeeded(); await с.зняти('15_картка_без_фото_кнопка');
await k.click(); await стор.waitForTimeout(2500);
await с.зняти('16_після_додати_фото');
return await стор.evaluate(()=>({режим:Екран.стан.режим, f:[...document.querySelectorAll('input[type=file]')].map(e=>[e.id, e.closest('[id]')?.id, !!e.closest('div')?.getClientRects().length]), t:document.body.innerText.slice(0,1500)}));
/* 20:54:17 */
const k = стор.locator('button:visible', {hasText:'Додати фото'}).first();
const [fc] = await Promise.all([стор.waitForEvent('filechooser',{timeout:6000}).catch(()=>null), k.click()]);
await стор.waitForTimeout(1500);
return {fc: fc ? await fc.element().evaluate(e=>[e.id, e.closest('[id]')?.id]) : null, html: await k.evaluate(e=>e.outerHTML)};
/* 20:54:27 */
const шлях='/home/user/kod-shi-data/ohliad-koloru/foto/00d246aed519d64d8fd72cf803e3f951.jpg';
const до=с.журнал.length; const т0=Date.now();
const k = стор.locator('button:visible', {hasText:'Додати фото'}).first();
const [fc] = await Promise.all([стор.waitForEvent('filechooser',{timeout:8000}), k.click()]);
await fc.setFiles({name:'povnyi_zrist.jpg', mimeType:'image/jpeg', buffer: fs.readFileSync(шлях)});
await стор.waitForTimeout(8000);
await с.зняти('17_після_вибору_фото');
return {с:(Date.now()-т0)/1000, нові: с.журнал.slice(до).map(x=>[x.назва||x.ім||Object.keys(x), x.статус||x.status]), режим: await стор.evaluate(()=>Екран.стан.режим), t:(await стор.evaluate(()=>document.body.innerText)).slice(0,900)};
/* 20:54:41 */
const лік=()=>с.журнал.filter(x=>(x.назва||x.ім||'')==='примірка' || Object.values(x).includes('примірка')).length;
const out={після_фото:лік()};
for (let i=0;i<3;i++){ await стор.locator('#пж-далі:visible').first().click(); await стор.waitForTimeout(4000); await с.зняти('18_після_фото_картка'+(i+2)); }
out.після_гортання=лік();
out.тексти = await стор.evaluate(()=>document.body.innerText.slice(0,400));
for (let i=0;i<3;i++){ await стор.locator('#пж-назад:visible').first().click(); await стор.waitForTimeout(3000); }
out.після_гортання_назад=лік();
await с.зняти('19_назад_на_першу');
await стор.locator('button:visible, a:visible', {hasText:'До люстерка'}).first().click(); await стор.waitForTimeout(3000);
await с.зняти('20_головна_після');
out.головна=(await стор.evaluate(()=>document.body.innerText)).slice(0,500);
return out;
/* 20:56:03 */
const лік=()=>с.журнал.filter(x=>Object.values(x).includes('примірка')).length;
const поз=()=>стор.evaluate(()=>({поз:Number(Екран.стан.образ?.поз||0)+1, рука:П.картки[Number(Екран.стан.образ?.поз||0)].рука, т:document.body.innerText.match(/Примірка ще не готова|Повторити примірку|Приміряти образ|Приміряю[^\n]*|Немає фото[^\n]*/g)}));
const out=[['старт', лік(), await поз()]];
const крок=async(кн,ім)=>{ const b=стор.locator(кн+':visible').first(); if(await b.isDisabled()) return; await b.click(); await стор.waitForTimeout(5000); out.push([ім, лік(), await поз()]); await с.зняти(ім); };
await крок('#пж-назад','21_назад_2');
await крок('#пж-назад','22_назад_1');
await крок('#пж-далі','23_вперед_2');
await крок('#пж-далі','24_вперед_3');
await крок('#пж-далі','25_вперед_4');
await стор.locator('button:visible, a:visible', {hasText:'До люстерка'}).first().click(); await стор.waitForTimeout(3000);
await с.зняти('26_головна'); out.push(['головна', лік(), await стор.evaluate(()=>[Екран.стан.режим, document.body.innerText.slice(0,600)])]);
return out;
/* 20:57:27 */
const лік=с.журнал.filter(x=>Object.values(x).includes('примірка')).length;
const кн=await стор.evaluate(()=>[...document.querySelectorAll('button,a')].filter(e=>e.getClientRects().length && /До люстерка|Готово/.test(e.innerText) && !e.classList.contains('studio-skip')).map(e=>e.outerHTML.slice(0,200)));
return {лік, кн, файли: fs.readdirSync(path.join(с.тека,'VIDPOVIDI')).filter(f=>f.includes('примірка')), знімки: fs.readdirSync(path.join(с.тека,'знімки')).filter(f=>/^2/.test(f))};
/* 20:57:33 */
const лік=()=>с.журнал.filter(x=>Object.values(x).includes('примірка')).length;
const поз=()=>стор.evaluate(()=>Number(Екран.стан.образ?.поз||0)+1);
const out=[['старт',лік(),await поз()]];
for (const [кн,ім] of [['#пж-назад','25_назад_3'],['#пж-назад','25b_назад_2'],['#пж-назад','25c_назад_1'],['#пж-далі','25d_вперед_2'],['#пж-назад','25e_назад_1']]) {
  const b=стор.locator(кн+':visible').first(); if(await b.isDisabled()) { out.push([ім,'кнопка вимкнена',await поз()]); continue; }
  await b.click(); await стор.waitForTimeout(5000); out.push([ім,лік(),await поз()]); await с.зняти(ім);
}
await стор.locator('[data-ux="face"]:visible').first().click(); await стор.waitForTimeout(3000);
await с.зняти('26_головна'); out.push(['головна',лік(),await стор.evaluate(()=>[Екран.стан.режим, document.body.innerText.slice(0,600)])]);
return out;
/* 20:58:15 */
const v=await стор.evaluate(()=>П.картки.map(k=>({рука:k.рука, текст:k.опис||k.текст, як_носити:k.як_носити, речі:k.речі.map(x=>({слот:x.слот,назва:x.назва,id:x.id,фото:x.фото||x.зображення||''}))})));
fs.writeFileSync(path.join(с.тека,'картки.json'), JSON.stringify(v,null,1));
return v.map(k=>[k.рука,k.речі.filter(x=>x.слот==='головний_убір').map(x=>[x.назва,x.id])]);
