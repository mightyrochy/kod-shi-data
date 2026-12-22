/* 21:23:51 */
const до=await стор.evaluate(()=>ЧАТ_П.length);
await стор.fill('#чат-поле','Хочу колор-блок. Завтра йду в гості до подруги, надворі мінус три. Збери мені образ.'); await стор.click('#чат-слати');
const т0=Date.now();
while (Date.now()-т0<90000){ await стор.waitForTimeout(3000); const n=await стор.evaluate(()=>ЧАТ_П.length); if (n>до+1) break; }
await стор.waitForTimeout(3000);
await с.зняти('00_колорблок_відповідь');
return {чат: await стор.evaluate(()=>ЧАТ_П.slice(-4).map(m=>[m.хто,m.текст,m.тема||''])), режим: await стор.evaluate(()=>Екран.стан.режим)};
/* 21:24:16 */
const т0=Date.now();
while (Date.now()-т0 < 560000) { await стор.waitForTimeout(5000); const r = await стор.evaluate(()=>({р:Екран.стан.режим, з:document.body.innerText.includes('Збираю образи')})); if (r.р!=='очікування' && !r.з) break; }
await стор.waitForTimeout(3000);
const зб=[];
for (let i=0;i<4;i++){
  await с.зняти('01_колорблок_картка_'+(i+1));
  зб.push(await стор.evaluate(()=>document.body.innerText));
  const b=стор.locator('#пж-далі:visible').first(); if (i<3 && !(await b.isDisabled())) { await b.click(); await стор.waitForTimeout(2500); }
}
fs.writeFileSync(path.join(с.тека,'картки_колорблок.txt'), зб.map((t,i)=>'=== екран '+(i+1)+' ===\n'+t).join('\n\n'));
const v=await стор.evaluate(()=>П.картки.map(k=>({рука:k.рука, речі:k.речі.map(x=>({слот:x.слот,назва:x.назва,id:x.id,барва:x.барва}))})));
fs.writeFileSync(path.join(с.тека,'картки_колорблок.json'), JSON.stringify(v,null,1));
return {с:(Date.now()-т0)/1000, v:v.map(k=>({рука:k.рука, речі:k.речі.map(x=>x.назва+(x.барва?' ('+(typeof x.барва==='string'?x.барва:JSON.stringify(x.барва))+')':''))})), викл:с.журнал.length};
/* 21:27:33 */
await стор.locator('[data-ux=face]:visible').first().click().catch(()=>{}); await стор.waitForTimeout(2000);
const кн=await стор.evaluate(()=>[...document.querySelectorAll('[data-ux]')].filter(e=>e.getClientRects().length).map(e=>e.dataset.ux+'|'+e.innerText.slice(0,30)));
await стор.locator('[data-ux=pair-summary]:visible, [data-ux=pair-occasion]:visible').first().click(); await стор.waitForTimeout(2000);
await с.зняти('02_картка_дня_колорблок');
const d=await стор.evaluate(()=>document.body.innerText.slice(0,1500));
const p=стор.locator('[data-ux=pair-palette]:visible').first(); if (await p.count()) { await p.click(); await стор.waitForTimeout(3000); await с.зняти('03_барви_колорблок'); }
return {кн, d, b: await стор.evaluate(()=>document.body.innerText.slice(0,900))};
/* 21:27:42 */
const t=await стор.evaluate(()=>document.body.innerText);
await стор.setViewportSize({width:390,height:2400}); await стор.waitForTimeout(1500); await с.зняти('04_барви_колорблок_усі'); await стор.setViewportSize({width:390,height:844});
return t.split('\n').filter(x=>/блок|Барви образу|основа:|схема|хай обере|стилістка/i.test(x));
