// node відкрити.js <збірка> <стан.json> <кеш pyodide> <вихід> — відкриває збережене без моделі, пише звіт.json і знімки
const fs=require('fs'),http=require('http'),path=require('path');const {chromium}=require('playwright');
const [,,збірка,стан,кеш,вих]=process.argv;fs.mkdirSync(вих,{recursive:true});
const сервер=http.createServer((q,s)=>{const f=path.join(збірка,decodeURIComponent(q.url.split('?')[0].replace(/^\/$/,'/index.html')));if(!fs.existsSync(f)){s.writeHead(404);return s.end();}
 s.writeHead(200,{'content-type':f.endsWith('.html')?'text/html; charset=utf-8':f.endsWith('.js')?'text/javascript':'application/octet-stream'});fs.createReadStream(f).pipe(s);}).listen(8765);
(async()=>{
 const б=await chromium.launch({proxy:process.env.HTTPS_PROXY?{server:process.env.HTTPS_PROXY,bypass:'127.0.0.1,localhost'}:undefined});
 const к=await б.newContext({viewport:{width:390,height:844},locale:'uk-UA',timezoneId:'Europe/Kyiv',storageState:стан});
 const с=await к.newPage();const конс=[];с.on('console',m=>{if(/error|warning/.test(m.type()))конс.push(m.text().slice(0,400))});с.on('pageerror',e=>конс.push('ВИНЯТОК '+e.message.slice(0,600)));
 await с.route('**/pyodide/v0.26.4/full/**',r=>r.fulfill({path:path.join(кеш,r.request().url().split('/').pop()),headers:{'access-control-allow-origin':'*'}}));
 let модель=0;await с.route(/workers\.dev|anthropic/,r=>{модель++;return r.abort()});
 await с.goto('http://127.0.0.1:8765/index.html',{waitUntil:'load',timeout:120000});
 await с.waitForFunction(()=>typeof Екран!=='undefined'&&!!Екран.стан.запущено,null,{timeout:120000});
 await с.evaluate(()=>document.querySelector('#mirror-intro>button')?.click());await с.waitForTimeout(800);
 const зв={};
 зв.штамп=await с.evaluate(()=>document.documentElement.outerHTML.match(/збірка: [0-9a-f]{40}/)?.[0]||null);
 зв.сховище=await с.evaluate(async()=>({профілів:ПРОФІЛІ.length,активний:!!АКТИВНИЙ,образів:(await усіОбрази()).length,сценаріїв:(await усіСценарії()).length}));
 await с.evaluate(()=>режим('бібліотека'));await с.waitForTimeout(1500);
 зв.бібліотека=await с.evaluate(()=>({стан:БІБЛІОТЕКА_П.стан,плиток:БІБЛІОТЕКА_П.плитки.length}));await с.screenshot({path:вих+'/бібліотека.png'});
 зв.картки=[];
 for(let н=0;н<зв.бібліотека.плиток;н++){
  await с.evaluate(()=>режим('бібліотека'));await с.waitForTimeout(700);
  const в=await с.evaluate(async н=>String(await відкритиОбразБібліотекиП(н)),н);await с.waitForTimeout(2500);
  зв.картки.push(await с.evaluate(({н,в})=>{const п=БІБЛІОТЕКА_П.плитки[н];const в_=document.querySelector('#к-'+п.поз);return {в,поз:п.поз,екран:режимЕкрана(),речі:(п.картка.речі||[]).map(р=>р.назва),текст:(в_?.innerText||'').replace(/\s+/g,' ').slice(0,4000)}},{н,в}));
  await с.screenshot({path:вих+'/картка'+н+'.png'});
 }
 /* дія ядра зі збереженою Ситуацією образу: варіанти заміни рахує код, без моделі */
 зв.ядро=await с.evaluate(async()=>{const о=[];for(const [i,к] of П.картки.entries()){if(!к.ядро?.запис_заміни){о.push({i,нема:true});continue;}
   const р=(к.речі||[]).find(р=>!р.власна&&р.слот)||к.речі[0];
   try{const в=await містП('ядро',{дія:'заміна',вхід:{запис:к.ядро.запис_заміни,розмова:розмоваЯдраП(),позиція:i,прибрати:String(р.id??р.н),сід:к.збирання.сід,слова:null,слот_нової:null,зняти:false,не_ця:[],профіль:П.знімок.вхід,каталог:к.рука<3?ФІД_П:[],модель:{...модельЯдраП(),мова_картки:'uk'},...(к.рука<3?{речі_картки:к.ядро.речі,гардероб:await window.Rack.wardrobe()}:{})}});
    о.push({i,рука:к.рука,слот:р.слот,запитів:(в.запити||[]).length,збій:в.збій||в.помилка||null});}catch(e){о.push({i,рука:к.рука,кидок:String(e).slice(0,600)})}}return о;});
 await с.evaluate(async()=>{const с=(await усіСценарії())[0];await відкритиСценарій(с.ід)});await с.waitForTimeout(3000);
 зв.сценарій=await с.evaluate(()=>({екран:режимЕкрана(),назва:СЦ.назва,реплік:ЧАТ_П.length,ситуація:!!ситуаціяЯдраП(),речі:(ситуаціяЯдраП()?.сказала?.речі_з_фото?.значення||[]).map(р=>({назва:р.назва,слот:р.слот,запис:!!р.запис,мітки:!!р.мітки_речі})),текст:document.querySelector('main,#mirror-studio,body').innerText.replace(/\s+/g,' ').slice(0,2500)}));
 await с.screenshot({path:вих+'/сценарій.png'});
 зв.збої=await с.evaluate(async()=>{try{return (await усіВердикти()).filter(з=>/збій|error/i.test(JSON.stringify(з).slice(0,300))).map(з=>JSON.stringify(з).slice(0,400)).slice(-20)}catch(e){return String(e)}});
 зв.модель=модель;зв.консоль=конс;
 fs.writeFileSync(вих+'/звіт.json',JSON.stringify(зв,null,1));console.log(JSON.stringify(зв,null,1).slice(0,9000));
 await б.close();сервер.close();process.exit(0);
})().catch(e=>{console.log('ЗБІЙ',e);process.exit(1)});
