/* 21:08:53 */
await стор.locator('[data-ux=assess]:visible').first().click(); await стор.waitForTimeout(2500);
await с.зняти('00_оцінити');
return await стор.evaluate(()=>({режим:Екран.стан.режим, t:document.body.innerText.slice(0,1200), кн:[...document.querySelectorAll('button,input,textarea,label')].filter(e=>e.getClientRects().length).map(e=>[e.tagName,e.id,e.dataset.ux||'',(e.innerText||e.placeholder||e.type||'').slice(0,40)].join('|'))}));
/* 21:08:59 */
return await стор.evaluate(()=>{const s=[...document.querySelectorAll('summary,details')].filter(e=>e.getClientRects().length); return {s:s.map(e=>[e.tagName,e.id,e.className,e.innerText.slice(0,200)].join('|')), m:document.querySelector('#оц-нагода,[id^=оц-]')?.id, ids:[...document.querySelectorAll('[id^=оц]')].map(e=>e.id+':'+e.tagName+(e.getClientRects().length?'':'(прих)'))}});
/* 21:09:10 */
const шлях='/home/user/kod-shi-data/ohliad-koloru/foto/02db861537c1b10a589fac9097584d22.webp';
await стор.setInputFiles('#оц-файл', {name:'vbrannia1.webp', mimeType:'image/webp', buffer: fs.readFileSync(шлях)});
await стор.waitForTimeout(6000);
await стор.fill('#оц-питання','Чи поєднуються ці кольори?');
await с.зняти('01_фото_й_питання');
const т0=Date.now();
await стор.click('#оц-оцінити');
while (Date.now()-т0<500000){ await стор.waitForTimeout(5000); const r=await стор.evaluate(()=>({х:!!document.querySelector('#оц-допит-поле'), п:!!ОЦ.іде})); if (r.х && !r.п) break; }
await стор.waitForTimeout(3000);
await с.зняти('02_картка_оцінки');
return {с:(Date.now()-т0)/1000, t:(await стор.evaluate(()=>document.querySelector('#е-оцінка, #оц-результат')?.closest('section')?.innerText || document.body.innerText)), викл: с.журнал.length};
/* 21:17:43 */
await с.зняти('02_перелік_речей');
const т0=Date.now();
await стор.locator('button:visible', {hasText:'Так, оцінюй'}).first().click();
while (Date.now()-т0<500000){ await стор.waitForTimeout(3000); const r=await стор.evaluate(()=>({х:!!document.querySelector('#оц-допит-поле'), п:!!ОЦ.іде})); if (r.х && !r.п) break; }
await стор.waitForTimeout(2000);
await с.зняти('03_картка_оцінки');
return {с:(Date.now()-т0)/1000, t: await стор.evaluate(()=>document.querySelector('#оц-результат').innerText), викл: с.журнал.length};
/* 21:17:52 */
await стор.locator('#оц-результат summary', {hasText:'Чого я не знаю'}).first().click().catch(()=>{});
await стор.waitForTimeout(500);
await стор.setViewportSize({width:390,height:2000}); await стор.waitForTimeout(1500);
await с.зняти('04_картка_оцінки_уся');
const t=await стор.evaluate(()=>document.querySelector('#оц-результат').innerText);
await стор.setViewportSize({width:390,height:844});
return {t, викл: с.журнал.map(x=>[x.n,x.назва,x.знаків,x.фото,x.час,x.с])};
/* 21:17:59 */
if (!(await стор.locator('#оц-допит-поле').isVisible())) await стор.locator('summary', {hasText:'Спитати ще'}).first().click();
await стор.locator('#оц-допит-поле').scrollIntoViewIfNeeded();
await стор.fill('#оц-допит-поле','Чи буде тепло?');
const до=await стор.evaluate(()=>(ОЦ.результат.допит||[]).length); const n=с.журнал.length; const т0=Date.now();
await стор.click('#оц-допит-слати');
while (Date.now()-т0<300000){ await стор.waitForTimeout(3000); const r=await стор.evaluate(()=>({д:(ОЦ.результат.допит||[]).length, п:document.querySelector('#оц-допит-стрічка')?.innerText||''})); if (r.д>до && !/Думаю|…$/.test(r.п.trim().slice(-20))) break; }
await стор.waitForTimeout(5000);
await стор.locator('#оц-допит').scrollIntoViewIfNeeded();
await с.зняти('05_друге_питання');
return {с:(Date.now()-т0)/1000, допит: await стор.evaluate(()=>ОЦ.результат.допит), стрічка: await стор.evaluate(()=>document.querySelector('#оц-допит-стрічка').innerText), викл: с.журнал.slice(n).map(x=>[x.n,x.назва,x.знаків,x.фото,x.с])};
/* 21:18:09 */
await стор.locator('summary', {hasText:'Нагода й погода'}).first().click(); await стор.waitForTimeout(500);
return await стор.evaluate(()=>({нагоди:[...document.querySelector('#оц-нагода').options].map(o=>o.value+':'+o.text), стан:ОЦ.результат?.сценарій}));
/* 21:18:13 */
await стор.selectOption('#оц-нагода','побачення'); await стор.selectOption('#оц-смуга','frost');
await с.зняти('06_нагода_мороз_обрані');
const n=с.журнал.length; const т0=Date.now();
await стор.locator('#оц-оцінити').click();
await стор.waitForTimeout(5000);
while (Date.now()-т0<400000){ await стор.waitForTimeout(3000); const r=await стор.evaluate(()=>({п:!!ОЦ.іде, так:[...document.querySelectorAll('button')].some(b=>b.getClientRects().length&&b.innerText.trim()==='Так, оцінюй'), х:!!document.querySelector('#оц-допит-поле'), t:document.querySelector('#оц-результат').innerText.slice(0,200)})); if (!r.п && (r.х||r.так)) break; }
await с.зняти('07_після_оцінити_ще');
return {с:(Date.now()-т0)/1000, t: await стор.evaluate(()=>document.querySelector('#е-оцінка, #оц-результат').closest('section').innerText), викл: с.журнал.slice(n).map(x=>[x.n,x.назва,x.знаків,x.фото,x.с])};
/* 21:18:42 */
await стор.locator('button:visible', {hasText:'Так, оцінюй'}).first().click();
const т0=Date.now();
while (Date.now()-т0<300000){ await стор.waitForTimeout(3000); const r=await стор.evaluate(()=>({х:!!document.querySelector('#оц-допит-поле'), п:!!ОЦ.іде})); if (r.х && !r.п) break; }
await стор.locator('#оц-результат summary', {hasText:'Чого я не знаю'}).first().click().catch(()=>{});
await стор.setViewportSize({width:390,height:2000}); await стор.waitForTimeout(1500);
await с.зняти('08_картка_після_зміни_нагоди');
const t=await стор.evaluate(()=>document.querySelector('#оц-результат').innerText);
await стор.setViewportSize({width:390,height:844});
return {t, сц: await стор.evaluate(()=>ОЦ.результат.сценарій), викл:с.журнал.length};
/* 21:18:53 */
await стор.locator('[data-ux=face]:visible').first().click(); await стор.waitForTimeout(1500);
await стор.locator('[data-ux=assess]:visible').first().click(); await стор.waitForTimeout(2000);
return await стор.evaluate(()=>({фото:ОЦ.фото.length, н:ОЦ.нагода, с:ОЦ.смуга, п:ОЦ.питання, р:!!ОЦ.результат}));
/* 21:19:03 */
await стор.locator('#оц-фото button, #оц-фото [role=button]').filter({hasText:'✕'}).first().click().catch(async()=>{ await стор.evaluate(()=>прибратиФотоОцінкиП(0)); });
await стор.waitForTimeout(1500);
if (!(await стор.locator('#оц-нагода').isVisible())) await стор.locator('summary', {hasText:'Нагода й погода'}).first().click();
await стор.selectOption('#оц-нагода',''); await стор.selectOption('#оц-смуга','');
const шлях='/home/user/kod-shi-data/ohliad-koloru/foto/0e28a4adb994efacaa2fe95e834dfbc3.jpg';
await стор.setInputFiles('#оц-файл', {name:'vbrannia2.jpg', mimeType:'image/jpeg', buffer: fs.readFileSync(шлях)});
await стор.waitForTimeout(5000);
await стор.fill('#оц-питання','Чи буде тепло?');
await с.зняти('09_друге_фото_питання');
const n=с.журнал.length; const т0=Date.now();
await стор.click('#оц-оцінити'); await стор.waitForTimeout(4000);
while (Date.now()-т0<400000){ await стор.waitForTimeout(3000); const r=await стор.evaluate(()=>({п:!!ОЦ.іде, так:[...document.querySelectorAll('button')].some(b=>b.getClientRects().length&&b.innerText.trim()==='Так, оцінюй'), х:!!document.querySelector('#оц-допит-поле')})); if (!r.п && (r.х||r.так)) break; }
await с.зняти('10_друге_фото_перелік');
const перелік=await стор.evaluate(()=>document.querySelector('#оц-речі').innerText);
if (await стор.locator('button:visible', {hasText:'Так, оцінюй'}).count()) await стор.locator('button:visible', {hasText:'Так, оцінюй'}).first().click();
while (Date.now()-т0<400000){ await стор.waitForTimeout(3000); const r=await стор.evaluate(()=>({х:!!document.querySelector('#оц-допит-поле'), п:!!ОЦ.іде})); if (r.х && !r.п) break; }
await стор.locator('#оц-результат summary', {hasText:'Чого я не знаю'}).first().click().catch(()=>{});
await стор.setViewportSize({width:390,height:2000}); await стор.waitForTimeout(1500);
await с.зняти('11_друге_фото_картка');
const t=await стор.evaluate(()=>document.querySelector('#оц-результат').innerText);
await стор.setViewportSize({width:390,height:844});
return {перелік, t: t.split('Вдягнеш?')[0], викл: с.журнал.slice(n).map(x=>[x.n,x.назва,x.с]), с:(Date.now()-т0)/1000};
/* 21:22:06 */
return await стор.evaluate(()=>({бракує: чогоБракує(), суд_кольори: ОЦ.результат?.суд && JSON.stringify(ОЦ.результат.суд).slice(0,300), кол: typeof кольориЄП==='function'?кольориЄП():null, в: ОЦ.результат?.сценарій, профіль: АКТИВНИЙ}));
/* 21:22:17 */
return await стор.evaluate(()=>{const с=ОЦ.результат.суд; const s=JSON.stringify(с); const out={ключі:Object.keys(с)}; for (const k of ['колорит','твоїх власних','особа','кольори','her_']) { const i=s.indexOf(k); out[k]= i<0?null:s.slice(Math.max(0,i-300), i+300); } out.пікселі_кольори = JSON.stringify((typeof профільДляСудуП==='function'?профільДляСудуП():null)); return out;});
/* 21:22:26 */
const v=await стор.evaluate(()=>({фото2:{питання:ОЦ.результат.питання, картка:document.querySelector('#оц-результат').innerText, кольори_є:кольориЄП(), колорит:(JSON.stringify(ОЦ.результат.суд).match(/"_колорит":\{"поля":\{[^}]*\}/)||[''])[0]}}));
fs.writeFileSync(path.join(с.тека,'фото2.json'), JSON.stringify(v,null,1));
return v.фото2.колорит;
