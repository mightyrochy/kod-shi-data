const fs = require('fs'), path = require('path');
const {chromium} = require('/usr/local/lib/node_modules_global/playwright');
const J = process.argv[3] + '/джерела';
const {прочитатиДовідникJSON, підставитиШаблон, зібратиШаблонПоказу} = require(J + '/показ_шаблон.js');
const мітка = process.argv[2];
const ВИХІД = process.argv[4];
let html = підставитиШаблон(зібратиШаблонПоказу(path.join(J, 'показ.html')), {
  __МОДУЛІ_ПОКАЗУ__: 'ЗАГЛУШКА', __ЗБІРКА_ПОКАЗУ__: 'знімок', __ВІДБИТОК__: 'abc', __ФІД_ПОКАЗУ__: 'каталог_brief.xml',
  __КАТАЛОГ_ПОКАЗУ__: 'каталог_стенд.xml · 639 речей', __ДОВІДНИК_ПОКАЗУ__: прочитатиДовідникJSON(J)})
  .replaceAll('__РЕЗЕРВ_КАНАЛУ__', () => fs.readFileSync(J + '/резерв_каналу.json', 'utf8'))
  .replace(/<script [^>]*src="https:\/\/cdn\.jsdelivr\.net[^"]*"[^>]*><\/script>/, '<script>window.loadPyodide=null;</script>');
const ФОТО = fs.readFileSync('/home/user/kod-shi-data/аудит/проби/Прохід-через-міст-2026-11-21/вхід/full.jpg');
const РЕЧІ = [
  {слот:'outerwear', назва:'пальто у клітинку', фото:'https://alot.com.ua/imgs/b705.jpg', колір:'#8a7a6a'},
  {слот:'shoes', назва:'бежеві туфлі', фото:'https://favoriteshoes.com.ua/a.jpeg', колір:'#d8c3a5'},
  {слот:'bag', назва:'чорна сумка', фото:'https://favoriteshoes.com.ua/b.jpeg', колір:'#222'},
  {слот:'gloves', назва:'чорні рукавички', фото:'https://images.theoriginals.com.ua/c.webp', колір:'#333'}];
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({viewport:{width:390,height:844}, deviceScaleFactor:1, isMobile:true, hasTouch:true});
  const page = await ctx.newPage();
  page.on('console', m => { if (/try_on|error/i.test(m.text())) console.log('con:', m.text().slice(0,200)); });
  page.on('pageerror', e => console.log('pageerror', String(e).slice(0,200)));
  await page.route('**/*', async r => {
    const u = r.request().url();
    if (u.startsWith('https://mightyrochy.github.io/kod-shi-data/')) return r.fulfill({status:200, contentType:'text/html', body: html});
    const р = РЕЧІ.find(x => x.фото === u);
    if (р) return r.fulfill({status:200, contentType:'image/svg+xml', body:`<svg xmlns="http://www.w3.org/2000/svg" width="200" height="260"><rect width="200" height="260" fill="${р.колір}"/></svg>`});
    return r.abort();
  });
  await page.goto('https://mightyrochy.github.io/kod-shi-data/показ.html');
  await page.waitForFunction(() => typeof приміряти === 'function' && typeof рендер === 'function', null, {timeout: 20000});
  await page.evaluate(({b64, речі}) => {
    window.__запити = [];
    const мертва = 'https://alot.com.ua/imgs/b705.jpg';
    const bin = atob(b64); const u8 = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    читатиКв = async () => new Blob([u8], {type:'image/jpeg'});
    містП = async (ім, дані) => ({промпт: JSON.stringify({task:'ПРИМІРЯННЯ', дані, makeup: null})});
    підготуватиПоверненняП = async () => null;
    повернутиЛюдинуП = async (п, кар) => { const кадр = 'data:' + кар.media_type + ';base64,' + кар.data; return {кадр, звіт: {символів: кадр.length}}; };
    _дзвінокП = async повід => {
      const урли = повід.flatMap(м => Array.isArray(м.content) ? м.content : []).filter(б => б.type==='image' && б.source.type==='url').map(б => б.source.url);
      const впало = урли.filter(у => у === мертва).length; window.__запити.push(впало);
      if (впало) return new Response(JSON.stringify({error:{type:'провайдер', message:'images/edits: '+впало+' фото за адресою не дійшло — виклик OpenAI не зроблено (масив зображень зсунув би номери речей)'}}), {status:422, headers:{'x-images-dropped':String(впало)}});
      return new Response(JSON.stringify({content:[{type:'image', source:{media_type:'image/jpeg', data:b64}}], usage:{}}), {status:200, headers:{'x-images-dropped':'0'}});
    };
    const _st = setTimeout; setTimeout = (f, мс, ...а) => _st(f, мс >= 1000 && мс <= 2000 ? 50 : мс, ...а);
    ЗБ = {картки: Array(4).fill(null), етап: [0,0,0,0], стадії: [], діагноз: [], почато: Date.now()};
    режим('очікування');
    П = {в:'ПОКАЗ-V1', прогін:'знімок', картки:[{рука:1, опис:'Образ для вечора.', речі: речі.map((р,і) => ({слот:р.слот, назва:р.назва, фото:р.фото, id:'річ-'+і}))}]};
    ПРОФІЛЬ_СТВОРЕНО = true; рендер(); режим('образи');
  }, {b64: ФОТО.toString('base64'), речі: РЕЧІ});
  await page.waitForTimeout(1500); await page.evaluate(() => { режим('образи'); });
  await page.waitForTimeout(1000);
  /* стан проходу 18.12: рука 1 мала кадр моделі, повернення не вдалось (head_mismatch) */
  await page.evaluate(({b64}) => {
    const к = П.картки[0], кадр = 'data:image/jpeg;base64,' + b64;
    к.картинка = кадр;
    к.етапи = {повернення: {чому:'head_mismatch', кадр_моделі:true, символів:кадр.length}};
    к.примірка = {речей:3, з:3, всього:4, без_фото:['сукня'], режим:'за фото', модель:'gpt-image'};
    ПОКАЗ_ПРИМІРКИ_П.set(к, {іде:false, малює:false, код:'не_повернуто', слова:'', підпис:''});
    перемалюватиКартку(0); показатиПримірку(0);
  }, {b64: ФОТО.toString('base64')});
  await page.waitForTimeout(800);
  await page.evaluate(() => document.getElementById('mirror-look-sides').scrollIntoView());
  await page.screenshot({path:`${ВИХІД}/${мітка}-1-перед-заміною.png`});
  /* заміна речі, як у `картки.js`: нова картка поверх старої, кадр скинуто */
  await page.evaluate(() => {
    const к = П.картки[0];
    Object.assign(к, {речі: к.речі, етапи: к.етапи});
    if (typeof скинутиКадрПриміркиП === 'function') скинутиКадрПриміркиП(к); else к.картинка = null;
    перемалюватиКартку(0);
  });
  await page.waitForTimeout(800);
  await page.evaluate(() => document.getElementById('mirror-look-sides').scrollIntoView());
  await page.screenshot({path:`${ВИХІД}/${мітка}-2-після-заміни.png`});
  console.log(мітка, 'код:', await page.evaluate(() => показПриміркиП(0).код), 'рядок:', await page.evaluate(() => { const e = document.getElementById('прм-0'); return e ? e.textContent : null; }), 'кнопка:', await page.evaluate(() => !!document.getElementById('прмк-0')));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
