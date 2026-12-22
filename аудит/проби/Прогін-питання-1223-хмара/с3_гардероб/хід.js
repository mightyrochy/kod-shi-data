/* 20:59:53 */
await стор.locator('[data-ux=closet]:visible').first().click(); await стор.waitForTimeout(2000);
await с.зняти('00_мої_речі_порожньо');
return await стор.evaluate(()=>({режим:Екран.стан.режим, дод:Екран.стан.образ, кн:[...document.querySelectorAll('button[data-ux]')].filter(e=>e.getClientRects().length).map(e=>e.dataset.ux+'|'+e.innerText.trim()), профіль: document.body.innerText.slice(0,600)}));
/* 21:00:00 */
await стор.locator('[data-ux=rack-scan]:visible').first().click(); await стор.waitForTimeout(3000);
await стор.fill('#rack-query','вовняний светр'); await стор.press('#rack-query','Enter'); await стор.waitForTimeout(5000);
await с.зняти('01_каталог_пошук');
return await стор.evaluate(()=>({плитки:[...document.querySelectorAll('#rack-results [data-ux=rack-item]')].slice(0,6).map(e=>e.innerText.replace(/\n/g,' | ')+' @'+e.dataset.value), n:document.querySelector('.rack-count')?.innerText}));
/* 21:00:16 */
const Q=[['вовняний светр',2],['гольф жіночий',2],['блуза',2],['сорочка жіноча',2],['штани вовняні',2],['штани класичні',2],['джинси прямі',2],['спідниця міді',2],['сукня трикотажна',2],['жакет',2],['кардиган',2],['пальто вовняне',2],['пуховик жіночий',1],['чоботи шкіряні',2],['черевики жіночі',2],['лофери',1],['сумка шкіряна',2],['шарф вовняний',2],['шапка жіноча',2],['рукавички шкіряні',2],['сережки',2],['колготки теплі',2]];
const додано=[], пропуски=[];
for (const [q,n] of Q) {
  await стор.fill('#rack-query', q); await стор.press('#rack-query','Enter');
  await стор.waitForFunction(()=>{const d=document.querySelector('#rack-results'); return d && d.querySelector('.rack-grid [data-ux=rack-item]')},null,{timeout:30000}).catch(()=>{});
  await стор.waitForTimeout(2500);
  const ids=await стор.evaluate(()=>[...document.querySelectorAll('#rack-results [data-ux=rack-item]')].map(e=>[e.dataset.value,e.innerText.replace(/\n/g,' | ')]));
  let взято=0;
  for (const [id,txt] of ids) {
    if (взято>=n) break;
    if (додано.some(x=>x[0]===id)) continue;
    try {
      await стор.locator(`#rack-results [data-ux=rack-item][data-value="${id}"]`).first().click({timeout:8000});
      const own=стор.locator('[data-ux=rack-own]:visible').first();
      await own.waitFor({timeout:8000});
      await own.click(); await стор.waitForTimeout(1500);
      додано.push([id,txt,q]); взято++;
    } catch(e) { пропуски.push([id,txt,String(e.message).slice(0,120)]); await стор.keyboard.press('Escape'); await стор.waitForTimeout(800); break; }
  }
  if (взято<n) пропуски.push([q,'взято '+взято]);
}
fs.writeFileSync(path.join(с.тека,'гардероб_додано.txt'), додано.map(x=>x[2]+' | '+x[1]+' | '+x[0]).join('\n'));
await с.зняти('02_каталог_після_додавання');
return {n:додано.length, пропуски, викл:с.журнал.length};
/* 21:02:48 */
await стор.locator('[data-ux=face]:visible').first().click().catch(()=>{}); await стор.waitForTimeout(1500);
if (!(await стор.locator('[data-ux=closet]:visible').count())) { await стор.locator('[data-ux=face]:visible').first().click().catch(()=>{}); await стор.waitForTimeout(1500); }
await стор.locator('[data-ux=closet]:visible').first().click(); await стор.waitForTimeout(3000);
await с.зняти('03_мої_речі_40');
const w = await стор.evaluate(async()=>{const r=await window.Rack.wardrobe(); return r.map(x=>x.id)});
return {w:w.length, t:(await стор.evaluate(()=>document.body.innerText)).slice(0,1500)};
/* 21:02:56 */
await стор.locator('[data-ux=face]:visible').first().click().catch(()=>{}); await стор.waitForTimeout(2000);
const до=await стор.evaluate(()=>ЧАТ_П.length);
await стор.fill('#чат-поле','Завтра звичайний робочий день в офісі, надворі нуль. Збери мені образ.'); await стор.click('#чат-слати');
const т0=Date.now();
while (Date.now()-т0<90000){ await стор.waitForTimeout(3000); const n=await стор.evaluate(()=>ЧАТ_П.length); const р=await стор.evaluate(()=>Екран.стан.режим); if (р==='очікування'||р==='образи'|| (n>до+1 && Date.now()-т0>15000)) break; }
await с.зняти('04_відповідь');
return {чат: await стор.evaluate(()=>ЧАТ_П.slice(-4).map(m=>[m.хто,m.текст,m.тема||''])), режим: await стор.evaluate(()=>Екран.стан.режим), викл:с.журнал.length};
/* 21:03:13 */
const т0=Date.now();
while (Date.now()-т0 < 560000) { await стор.waitForTimeout(5000); const r = await стор.evaluate(()=>({р:Екран.стан.режим, з:document.body.innerText.includes('Збираю образи')})); if (r.р!=='очікування' && !r.з) break; }
await с.зняти('05_після_збору');
return {с:(Date.now()-т0)/1000, режим: await стор.evaluate(()=>Екран.стан.режим), t:(await стор.evaluate(()=>document.body.innerText)).slice(0,600), чат: await стор.evaluate(()=>ЧАТ_П.slice(-2).map(m=>[m.хто,m.текст])), викл:с.журнал.length};
/* 21:06:20 */
const зб=[];
for (let i=0;i<4;i++){
  await с.зняти('06_картка_'+(i+1));
  зб.push(await стор.evaluate(()=>document.body.innerText));
  if (i<3) { await стор.locator('#пж-далі:visible').first().click(); await стор.waitForTimeout(2500); }
}
fs.writeFileSync(path.join(с.тека,'картки_тексти.txt'), зб.map((t,i)=>'=== екран '+(i+1)+' ===\n'+t).join('\n\n'));
const w=await стор.evaluate(async()=>(await window.Rack.wardrobe()).map(x=>x.id));
const v=await стор.evaluate((w)=>П.картки.map(k=>({рука:k.рука, текст:k.опис||k.текст, про_речі:k.про_речі, як_носити:k.як_носити, речі:k.речі.map(x=>({слот:x.слот,назва:x.назва,id:x.id,власна:x.власна,з_гардероба:x.з_гардероба,фото:x.фото||x.зображення||'', з_w: w.includes(x.id)}))})), w);
fs.writeFileSync(path.join(с.тека,'картки.json'), JSON.stringify(v,null,1));
return v.map(k=>({рука:k.рука, речі:k.речі.map(x=>x.назва+(x.з_w?' [ГАРДЕРОБ'+(x.з_гардероба?',з_г':'')+']':'')+(x.з_гардероба&&!x.з_w?' [з_г]':''))}));
/* 21:06:46 */
await стор.locator('#пж-назад:visible').first().click(); await стор.waitForTimeout(1500);
await стор.locator('#пж-назад:visible').first().click(); await стор.waitForTimeout(1500);
const t=await стор.evaluate(()=>document.body.innerText);
await с.зняти('07_рука1_повна', undefined);
await стор.setViewportSize({width:390,height:2600}); await стор.waitForTimeout(2000);
await с.зняти('08_рука1_уся');
await стор.setViewportSize({width:390,height:844});
return {поз: t.match(/\d \/ 4/)?.[0], речі: await стор.evaluate(()=>[...document.querySelectorAll('[class*=rack], [class*=плит], figure')].filter(e=>/гардероб|Маю|твоє|у тебе/i.test(e.innerText)).slice(0,10).map(e=>e.className+' | '+e.innerText.slice(0,100)))};
/* 21:06:57 */
return await стор.evaluate(async()=>{const w=(await window.Rack.wardrobe()).map(x=>x.id); return П.картки.slice(0).map(k=>({рука:k.рука, речі:k.речі.map(x=>({id:x.id,ціна:x.ціна??x.price,hers:w.includes(x.id),з:x.з_гардероба, ф:(x.фото||x.image||x.зображення||''), ключі:Object.keys(x).join(',')}))})).filter(k=>k.рука===1||k.рука===2)});
/* 21:07:06 */
const u=['https://feelyou.com.ua/wp-content/uploads/2026/10/temna-vyshnia-4.jpg','https://www.miraton.ua/upload/webp_cache/1740x2280q90-000219152_1_.webp'];
await стор.setViewportSize({width:390,height:2600}); await стор.waitForTimeout(8000);
const r=await стор.evaluate(()=>[...document.querySelectorAll('img')].filter(e=>e.getClientRects().length).map(e=>[e.getAttribute('src')?.slice(0,90), e.complete, e.naturalWidth]));
const miss=await стор.evaluate(()=>[...document.querySelectorAll('*')].filter(e=>e.childElementCount===0&&e.textContent.trim()==='Фото недоступне'&&e.getClientRects().length).map(e=>e.parentElement.outerHTML.slice(0,400)));
await стор.setViewportSize({width:390,height:844});
return {r,miss};
