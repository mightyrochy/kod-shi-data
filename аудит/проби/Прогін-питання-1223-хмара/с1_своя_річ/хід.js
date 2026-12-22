/* 20:34:40 */
await с.зняти('00_додому');
return await стор.evaluate(() => [...document.querySelectorAll('button,[data-ux]')].filter(e => e.getClientRects().length).map(e => (e.id ? '#' + e.id + ' ' : '') + (e.dataset.ux || '') + ' «' + (e.innerText || e.getAttribute('aria-label') || '').replace(/\s+/g, ' ').slice(0, 50) + '»'));
/* 20:34:42 */
await стор.click('[data-ux=closet]');
await стор.waitForTimeout(1500);
await стор.click('[data-ux=rack-new-own]');
await стор.waitForTimeout(500);
await стор.setInputFiles('#rack-own-form input[type=file]', '/home/user/kod-shi-data/аудит/проби/фото_сцен/bluza.jpg');
await стор.fill('#rack-own-form [name=name]', 'Моя жовта блуза');
await стор.selectOption('#rack-own-form [name=slot]', 'top');
await стор.waitForTimeout(800);
await с.зняти('01_форма_своєї_речі');
return await стор.evaluate(() => document.getElementById('rack-own-form').innerText);
/* 20:34:48 */
await стор.click('#rack-own-form button[type=submit]');
await стор.waitForTimeout(1500);
await с.зняти('02_щойно_додано');
return await стор.evaluate(() => document.getElementById('mirror-extras')?.innerText);
/* 20:34:52 */
for (let i=0;i<80;i++){ await стор.waitForTimeout(5000); const t=await стор.evaluate(()=>document.getElementById('mirror-extras')?.innerText); if(!/Описується/.test(t)) break; }
await с.зняти('03_після_опису');
const d = await стор.evaluate(async () => (await window.Rack.wardrobe()).map(x => ({...x, record: x.record})));
return {екран: await стор.evaluate(()=>document.getElementById('mirror-extras')?.innerText), гардероб: d, виклики: с.журнал.map(j=>[j.n,j.назва,j.статус,j.с])};
/* 20:35:13 */
await стор.click('[data-ux=rack-new-own]');
await стор.waitForTimeout(800);
const n = await стор.evaluate(()=>[...document.querySelectorAll('#rack-own-form')].length + ' inputs ' + document.querySelectorAll('#rack-own-form input[type=file]').length);
await стор.locator('#rack-own-form input[name=image]').setInputFiles('/home/user/kod-shi-data/аудит/проби/фото_сцен/bluza.jpg');
await стор.waitForTimeout(1500);
return [n, await стор.evaluate(()=>{const f=document.querySelector('#rack-own-form');return {files:f.elements.image.files.length, sampler:!f.querySelector('.rack-sampler').hidden}})];
/* 20:35:20 */
await стор.evaluate(()=>{window.__л=[];for(const t of ['change','input','cancel'])document.addEventListener(t,e=>{window.__л.push([t,e.target.id,e.target.name,e.target.files?.length, e.target.value?.slice?.(0,40)])},true);
  const d=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value');Object.defineProperty(HTMLInputElement.prototype,'value',{set(v){if(this.type==='file')window.__л.push(['set value',this.name,String(v),new Error().stack.slice(0,400)]);d.set.call(this,v)},get(){return d.get.call(this)},configurable:true});});
await стор.locator('#rack-own-form input[name=image]').setInputFiles('/home/user/kod-shi-data/аудит/проби/фото_сцен/bluza.jpg');
await стор.waitForTimeout(1500);
return await стор.evaluate(()=>[window.__л, document.querySelector('#rack-own-form').elements.image.files.length, document.querySelector('#rack-own-form').innerText.slice(0,300)]);
/* 20:35:25 */
await стор.locator('#rack-own-form input[name=image]').setInputFiles({name:'bluza.jpg',mimeType:'image/jpeg',buffer:fs.readFileSync('/home/user/kod-shi-data/аудит/проби/фото_сцен/bluza.jpg')});
await стор.waitForTimeout(1500);
return await стор.evaluate(()=>{const f=document.querySelector('#rack-own-form');return {files:f.elements.image.files.length, sampler:!f.querySelector('.rack-sampler').hidden}});
/* 20:35:31 */
await стор.click('#аркуш-готово').catch(()=>{});
await стор.locator('#mirror-sheet button').filter({hasText:'✕'}).click().catch(()=>стор.keyboard.press('Escape'));
await стор.waitForTimeout(500);
await стор.click('[data-ux=rack-item]');
await стор.click('[data-ux=rack-remove-own]');
await стор.click('[data-ux=rack-delete-own]');
await стор.waitForTimeout(1500);
await стор.click('[data-ux=rack-new-own]');
await стор.locator('#rack-own-form input[name=image]').setInputFiles({name:'bluza.jpg',mimeType:'image/jpeg',buffer:fs.readFileSync('/home/user/kod-shi-data/аудит/проби/фото_сцен/bluza.jpg')});
await стор.fill('#rack-own-form [name=name]', 'Моя жовта блуза');
await стор.selectOption('#rack-own-form [name=slot]', 'top');
await стор.waitForTimeout(800);
await с.зняти('01_форма_своєї_речі');
await стор.click('#rack-own-form button[type=submit]');
await стор.waitForTimeout(1500);
await с.зняти('02_щойно_додано');
return await стор.evaluate(() => document.getElementById('mirror-extras')?.innerText);
/* 20:38:36 */
for (let i=0;i<80;i++){ await стор.waitForTimeout(5000); const t=await стор.evaluate(()=>document.getElementById('mirror-extras')?.innerText); if(!/Описується/.test(t)) break; }
await с.зняти('03_після_опису');
const d = await стор.evaluate(async () => (await window.Rack.wardrobe()).map(x => ({name:x.name, photo:x.photo, record: x.record})));
return {екран: await стор.evaluate(()=>document.getElementById('mirror-extras')?.innerText), гардероб: d.map(x=>({name:x.name,photo:x.photo,slot_source:x.record?.slot_source, complete:x.record?.complete, desc:x.record?.description, kind:x.record?.code?.kind, colour:x.record?.code?.colour, code:x.record?.code})), виклики: с.журнал.map(j=>[j.n,j.назва,j.статус,j.с,j.фото])};
/* 20:38:44 */
await стор.click('[data-ux=rack-item]');
await стор.waitForTimeout(800);
await с.зняти('04_картка_моєї_речі');
const t = await стор.evaluate(()=>document.getElementById('mirror-sheet')?.innerText);
await стор.click('[data-ux=rack-ask-look]');
await стор.waitForTimeout(3000);
await с.зняти('05_прохання_образу');
return [t, await стор.evaluate(()=>({чат: document.getElementById('чат-поле')?.value, режим: Екран.стан.режим, текст: document.body.innerText.slice(0,1500)}))];
/* 20:38:51 */
await стор.click('#чат-слати');
await стор.waitForTimeout(40000);
await с.зняти('06_після_надсилання');
return await стор.evaluate(()=>({режим: Екран.стан.режим, чат: ЧАТ_П.map(r=>({хто:r.хто||r.role, текст:(r.текст||r.text||'').slice(0,400)})), keys: Object.keys(ЧАТ_П[0]||{}), видно: document.body.innerText.slice(0,2500)}));
/* 20:39:37 */
const t0=Date.now();
while (Date.now()-t0 < 570000){ await стор.waitForTimeout(8000); const s=await стор.evaluate(()=>({р:Екран.стан.режим, т:document.body.innerText.slice(0,200)})); if(s.р!=='очікування' && !/Збираю образи/.test(s.т)) break; }
return {режим: await стор.evaluate(()=>Екран.стан.режим), сек:(Date.now()-t0)/1000, виклики: с.журнал.map(j=>[j.n,j.назва,j.статус,j.с,j.знаків])};
/* 20:42:19 */
await стор.waitForTimeout(5000);
await с.зняти('07_картки_екран');
const res = await стор.evaluate(()=>({
  кількість: П.картки.length,
  картки: П.картки.map((к,i)=>({поз:i, рука:к.рука, збій:к.збій||null, речі:(к.речі||[]).map(р=>({n:р.назва, id:р.id, власна:р.власна||false, з_гардероба:р.з_гардероба||false, слот:р.слот})), ключі:Object.keys(к)})),
  екран: document.querySelector('#е-образи')?.innerText.slice(0,3000)
}));
return res;
/* 20:42:29 */
const тексти={};
for (let i=0;i<4;i++){
  const п = await стор.evaluate(()=>({поз:Екран.стан.образ.поз, рука:П.картки[Екран.стан.образ.поз]?.рука}));
  тексти[п.поз+'_рука'+п.рука] = await стор.evaluate(()=>document.querySelector('#е-образи').innerText);
  await с.зняти('08_картка_рука'+п.рука);
  if (i<3) { await стор.locator('#е-образи button:visible', {hasText:'›'}).last().click(); await стор.waitForTimeout(2500); }
}
fs.writeFileSync(path.join(с.тека,'картки.txt'), Object.entries(тексти).map(([k,v])=>'===== поз '+k+' =====\n'+v).join('\n\n'));
return Object.keys(тексти);
/* 20:43:33 */
return await стор.evaluate(() => [...document.querySelectorAll('button,[data-ux]')].filter(e => e.getClientRects().length).map(e => (e.id ? '#' + e.id + ' ' : '') + (e.dataset.ux || '') + ' «' + (e.innerText || e.getAttribute('aria-label') || '').replace(/\s+/g, ' ').slice(0, 30) + '» ' + e.className.slice(0,40)));
/* 20:43:36 */
await с.зняти('08_де_я');
return await стор.evaluate(()=>({режим:Екран.стан.режим, vis: getComputedStyle(document.querySelector('#е-образи')).display, поз: Екран.стан.образ?.поз}));
/* 20:43:41 */
await стор.click('#біб-образ-0');
await стор.waitForTimeout(3000);
await с.зняти('09_з_бібліотеки');
return await стор.evaluate(()=>({режим:Екран.стан.режим, поз:Екран.стан.образ?.поз, n: П?.картки?.length, b:[...document.querySelectorAll('button')].filter(e => e.getClientRects().length).map(e => (e.id ? '#' + e.id + ' ' : '') + (e.dataset.ux || '') + ' «' + (e.innerText || e.getAttribute('aria-label') || '').replace(/\s+/g, ' ').slice(0, 30) + '»')}));
/* 20:43:49 */
const тексти={};
for (let i=0;i<4;i++){
  const п = await стор.evaluate(()=>({поз:Екран.стан.образ.поз, рука:П.картки[Екран.стан.образ.поз]?.рука}));
  тексти[п.поз+'_рука'+п.рука] = await стор.evaluate(()=>document.querySelector('#е-образи').innerText);
  await стор.waitForTimeout(3500);
  await с.зняти('10_картка_рука'+п.рука);
  await стор.screenshot({path: path.join(с.тека,'знімки','11_картка_рука'+п.рука+'_повна.jpg'), fullPage:true, type:'jpeg', quality:45});
  if (i<3) { await стор.click('#пж-далі'); await стор.waitForTimeout(1500); }
}
fs.writeFileSync(path.join(с.тека,'картки.txt'), Object.entries(тексти).map(([k,v])=>'===== поз '+k+' =====\n'+v).join('\n\n'));
return Object.keys(тексти);
