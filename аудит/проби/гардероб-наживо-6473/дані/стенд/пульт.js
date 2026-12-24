/* Телефон жінки під рукою ведучої: справжня зібрана сторінка в Chromium 390×844; кроки приходять кодом на місцевий порт. */
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),http=require('http');
const Н='/tmp/w/наживо/',ТЕКА=path.resolve(process.argv[2]),ПОРТ=+process.argv[3],МІСТ=+process.argv[4];
const БАЗА='http://127.0.0.1:8765',КЕШ=Н+'pyodide/';
fs.mkdirSync(ТЕКА,{recursive:true});
const с=мс=>new Promise(р=>setTimeout(р,мс)),ж=(т)=>fs.appendFileSync(ТЕКА+'/хід.txt',new Date().toISOString().slice(11,19)+' '+т+'\n');
(async()=>{
  const бр=await chromium.launch({headless:true,proxy:process.env.HTTPS_PROXY?{server:process.env.HTTPS_PROXY,bypass:'localhost,127.0.0.1'}:undefined});
  const к=await бр.newContext({viewport:{width:390,height:844},deviceScaleFactor:1,isMobile:true,hasTouch:true,locale:'uk-UA',timezoneId:'Europe/Kyiv',ignoreHTTPSErrors:true,
    userAgent:'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36'});
  const цеМіст=u=>decodeURIComponent(u.pathname).endsWith('/міст');
  await к.route(u=>u.origin===БАЗА&&!цеМіст(u),r=>{const ім=decodeURIComponent(new URL(r.request().url()).pathname).slice(1)||'index.html',ф=Н+'стенд/'+ім;
    return fs.existsSync(ф)?r.fulfill({status:200,contentType:ім.endsWith('.html')?'text/html; charset=utf-8':'application/octet-stream',body:fs.readFileSync(ф)}):r.fulfill({status:404,body:''});});
  await к.route('https://cdn.jsdelivr.net/pyodide/**',async r=>{const ім=new URL(r.request().url()).pathname.split('/').pop(),ф=КЕШ+ім;
    if(!fs.existsSync(ф)){const в=await r.fetch({timeout:180000});if(!в.ok())return r.fulfill({response:в});fs.writeFileSync(ф,await в.body());}
    const тип=ім.endsWith('.wasm')?'application/wasm':/\.m?js$/.test(ім)?'application/javascript':ім.endsWith('.json')?'application/json':'application/octet-stream';
    return r.fulfill({status:200,contentType:тип,headers:{'access-control-allow-origin':'*'},body:fs.readFileSync(ф)});});
  await к.route(u=>u.origin!==БАЗА&&!/cdn\.jsdelivr\.net\/pyodide/.test(u.href),async r=>{try{await r.fulfill({response:await r.fetch({timeout:15000})});}catch(_){try{await r.abort();}catch(__){}}});
  await к.route(цеМіст,async r=>{const т0=Date.now();try{const в=await fetch('http://127.0.0.1:'+МІСТ+'/',{method:'POST',body:r.request().postData()||'{}',headers:{'content-type':'application/json'},signal:AbortSignal.timeout(960000)});
      const т=await в.text(),заг={};for(const х of['x-model','x-images-dropped'])if(в.headers.get(х))заг[х]=в.headers.get(х);
      ж('міст '+в.status+' '+((Date.now()-т0)/1000).toFixed(1)+'с');await r.fulfill({status:в.status,contentType:'application/json',headers:заг,body:т}).catch(()=>{});
    }catch(е){ж('міст ЗБІЙ '+е);await r.fulfill({status:502,contentType:'application/json',body:'{"error":{"message":"bridge"}}'}).catch(()=>{});}});
  let стор;
  const відкрити=async()=>{стор=await к.newPage();стор.setDefaultTimeout(15000);
    стор.on('console',м=>{if(/error|warning/.test(м.type()))ж('консоль '+м.type()+': '+м.text().slice(0,500));});
    стор.on('pageerror',е=>ж('ПОМИЛКА СТОРІНКИ '+String(е.stack||е).slice(0,600)));
    await стор.goto(БАЗА+'/index.html#міст='+БАЗА+'/міст&т=tok-zhinka&модель=claude-sonnet-5-6&модель_мови=claude-sonnet-5-6',{waitUntil:'load',timeout:180000});return стор;};
  await відкрити();ж('відкрито');let н=0;
  const знім=async(ім)=>{const ф=ТЕКА+'/'+String(++н).padStart(3,'0')+(ім?'-'+ім:'')+'.png';await стор.screenshot({path:ф});return ф;};
  const видно=()=>стор.evaluate(()=>{const в=[];for(const е of document.querySelectorAll('button,a,input,textarea,select,summary,[data-ux]')){const р=е.getBoundingClientRect();if(р.width<2||р.height<2||р.bottom<=0||р.top>=innerHeight)continue;
     const т=document.elementFromPoint(Math.min(Math.max(р.left+р.width/2,1),innerWidth-1),Math.min(Math.max(р.top+р.height/2,1),innerHeight-1));if(!(т&&(т===е||е.contains(т)||т.contains(е))))continue;
     в.push(е.tagName.toLowerCase()+(е.dataset.ux?'['+е.dataset.ux+']':'')+(е.name?'{'+е.name+'}':'')+' '+(е.innerText||е.placeholder||е.getAttribute('aria-label')||'').replace(/\s+/g,' ').slice(0,70));}return в;});
  const текст=()=>стор.evaluate(()=>document.body.innerText.replace(/\n{2,}/g,'\n').slice(0,6000));
  http.createServer((з,в)=>{let т='';з.on('data',х=>т+=х);з.on('end',async()=>{try{
      const р=await (new Function('стор','с','ж','знім','видно','текст','fs','к','відкрити','return (async()=>{'+т+'})()'))(стор,с,ж,знім,видно,текст,fs,к,відкрити);
      в.end(typeof р==='string'?р:JSON.stringify(р,null,1)??'');}catch(е){в.end('ЗБІЙ '+(е.stack||е));}});}).listen(ПОРТ,'127.0.0.1');
})().catch(е=>{ж('ВПАВ '+е.stack);process.exit(1);});
