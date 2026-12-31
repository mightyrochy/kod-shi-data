// node zhyvo.js <woman|man> <new|old> "репліка" ["репліка2"…] — справжня сторінка, справжнє ядро, модель через claude -p
const {chromium}=require('playwright'),http=require('http'),{spawn}=require('child_process'),fs=require('fs'),os=require('os');
const [,,імʼя]=process.argv, {стать,репліки}=JSON.parse(fs.readFileSync('/tmp/kom/roz/сцени.json','utf8'))[імʼя], міст='new', ВИХІД=process.env.OUT||'/tmp/kom/roz/do', Д='/tmp/w-p/джерела';
const п=spawn('python3',['-u','-c','import sys, json, pickle, bridge\nfrom ядро import протокол as П\n_к=П._каталог({"каталог":pickle.load(open(sys.argv[1],"rb"))})\nП._каталог=lambda в:_к if в.get("каталог") else ()\nfor р in sys.stdin:\n    print(json.dumps(json.loads(bridge.виклик(*(lambda о:(о["ім"],json.dumps(о["в"],ensure_ascii=False)))(json.loads(р)))), ensure_ascii=False), flush=True)',стать==='man'?'/tmp/kom/men.pkl':'/tmp/kom/kat.pkl'],{cwd:Д,stdio:['pipe','pipe','inherit']});
const ч=[];let бф='';п.stdout.setEncoding('utf8');п.stdout.on('data',ш=>{бф+=ш;let і;while((і=бф.indexOf('\n'))>=0){const р=бф.slice(0,і);бф=бф.slice(і+1);ч.shift()(р);}});
const ядро=вхід=>new Promise(в=>{ч.push(в);п.stdin.write(JSON.stringify(JSON.parse(вхід))+'\n');});
const К={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-expose-headers':'*','x-model':'claude-sonnet-5-6'};
let викликів=0;
http.createServer((з,в)=>{ if(з.method==='GET'){const ш=з.url.split(/[?#]/)[0];if(ш==='/'){в.writeHead(200,{'content-type':'text/html; charset=utf-8'});return в.end(fs.readFileSync('/tmp/kom/index_t.html','utf8').replace('const ФІД_П = ""','const ФІД_П = "жива"'));}в.writeHead(404,К);return в.end();}
 if(з.method==='OPTIONS'){в.writeHead(204,К);return в.end();}
 let т='';з.on('data',д=>т+=д);з.on('end',()=>{ if(т==='{}'||!т){в.writeHead(400,{...К,'content-type':'application/json'});return в.end('{"error":{"type":"міст","message":"невідомий провайдер"}}');}
  const д=JSON.parse(т),потік=міст==='new'&&/event-stream/.test(з.headers.accept||'');
  const зміст=д.messages.at(-1).content,текст=typeof зміст==='string'?зміст:зміст.filter(б=>б.type==='text').map(б=>б.text).join('\n');
  const фото=typeof зміст==='string'?[]:зміст.filter(б=>б.type==='image');викликів++;
  const с=typeof д.system==='string'?д.system:(д.system||[]).map(б=>б.text).join('\n')||'Answer exactly as the task asks.';
  const к=spawn('claude',['-p',...(фото.length?['--input-format','stream-json','--verbose']:[]),'--model','sonnet','--effort','low','--tools','','--strict-mcp-config','--no-session-persistence','--system-prompt',с,'--output-format','stream-json','--include-partial-messages','--verbose'],{cwd:fs.mkdtempSync(os.tmpdir()+'/zh')});
  к.stdin.end(фото.length?JSON.stringify({type:'user',message:{role:'user',content:зміст}})+'\n':текст);let б='',вся='',usage={};
  if(потік)в.writeHead(200,{...К,'content-type':'text/event-stream'});
  к.stdout.setEncoding('utf8');к.stdout.on('data',ш=>{б+=ш;let і;while((і=б.indexOf('\n'))>=0){const р=б.slice(0,і);б=б.slice(і+1);let е;try{е=JSON.parse(р)}catch{continue}
   if(е.type!=='stream_event')continue;const п=е.event;if(п.type==='content_block_delta'&&п.delta.type==='text_delta')вся+=п.delta.text;
   if(потік)в.write('event: '+п.type+'\ndata: '+JSON.stringify(п)+'\n\n');}});
  к.on('close',()=>{if(потік)return в.end();в.writeHead(200,{...К,'content-type':'application/json'});в.end(JSON.stringify({content:[{type:'text',text:вся}],stop_reason:'end_turn',usage}));});
 });}).listen(0,async function(){const порт=this.address().port;
 const b=await chromium.launch(),p=await b.newPage({viewport:{width:390,height:844},deviceScaleFactor:1});p.on('console',m=>process.env.DBG&&console.log('C',m.text().slice(0,300)));p.on('requestfailed',r=>process.env.DBG&&console.log('RF',r.url().slice(0,80),r.failure()?.errorText));p.on('pageerror',e=>console.log('ERR',e.message));
 await p.exposeFunction('__ядро',ядро);
 await p.goto('http://localhost:'+порт+'/#міст=http://localhost:'+порт+'&т=tok-a1');await p.waitForTimeout(3000);await p.getByText('Так, використовувати').click({timeout:4000}).catch(()=>console.log('без питання про адресу'));await p.waitForTimeout(5000);
 await p.evaluate(х=>{window.__порт=х},'http://localhost:'+порт);await p.evaluate(async с=>{document.getElementById('mirror-intro')?.close?.();містП=async(ім,в)=>{в=JSON.parse(JSON.stringify(в));if(в.вхід&&'каталог' in в.вхід&&!Array.isArray(в.вхід.каталог))в.вхід.каталог='жива';const г=JSON.parse(await __ядро(JSON.stringify({ім,в})));if(г?.помилка||г?.збій)console.log('МІСТ',JSON.stringify(г).slice(0,400));return г};мостуНемаП=()=>false;МІСТ_П.адреса=window.__порт;МІСТ_П.токен='tok-a1';КОЛІР={шкіра:'#deb295',волосся:'#6b4a33',очі:'#759087',джерело:'портрет'};
  window.__а=АКТИВНИЙ;if(!АКТИВНИЙ)console.log("АКТИВНОГО НЕМА "+document.body.innerText.slice(0,300));await обратиСтатьП(с);ПРОФІЛЬ_СТВОРЕНО=true;const мм=с==='man'?{зріст:182,груди:102,плечі:118,талія:88,стегна:100}:{зріст:168,груди:90,плечі:102,талія:72,стегна:98};for(const[к,v]of Object.entries(мм))записатиПолеПрофіляП(к,v);бракуєКольорівП=()=>false;MirrorRoom.pair.stage('mirror');
  window.__ж=[];const вид=()=>{const б=[...document.querySelectorAll('#чат-стрічка > .репліка.ші')].at(-1),к=document.getElementById('чат-зібрати');const с=document.getElementById('чат-стрічка');
   return JSON.stringify({n:document.querySelectorAll('#чат-стрічка > .репліка.ші').length,т:(б?.firstChild?.textContent||'')||б?.textContent||'',y:б?Math.round(б.getBoundingClientRect().top):null,кн:к&&!к.hidden&&к.offsetParent?к.textContent:'',стан:document.getElementById('чат-стан').textContent})};
  let б='';setInterval(()=>{const в=вид();if(в!==б){б=в;__ж.push([performance.now(),в]);}},50);},стать==='man'?'man':'woman');
 const запис=[];
 const знімок=()=>p.evaluate(()=>{const вид=e=>e&&!e.hidden&&e.offsetParent;const т=i=>{const e=document.getElementById(i);return e&&!e.hidden?e.innerText:''};
  return {чат:ЧАТ_П.map((р,н)=>({хто:р.хто,модель:р.хто==='ші'?р.текст||'':undefined,текст:р.текст,дія:р.інструмент?.tool,потреба:р.мова_шару?.[0]?.потреба,мс:р.мова_шару?.[0]?.мс})),
   екран:[...document.querySelectorAll('#чат-стрічка > .репліка')].map(б=>({ші:б.classList.contains('ші'),т:б.innerText})),
   пропозиція:т('чат-пропозиція'),кнопка:т('чат-зібрати'),дії:[...document.querySelectorAll('#чат-дії button')].map(к=>к.textContent),стан:document.getElementById('чат-стан').textContent,картки:(П?.картки||[]).map(к=>(к.речі||[]).map(р=>р.назва))}});
 for(const сц of репліки){const р=typeof сц==='string'?{т:сц}:сц;const з0=Date.now();
  if(р.фото){const д=fs.readFileSync(р.фото).toString('base64');await p.evaluate(([д])=>{ФОТО_ВКЛАДЕНІ_П=[{ід:'ф'+Date.now(),тип:'image/jpeg',дані:д,ширина:800,висота:1200}];показатиРозмову();},[д]);}
  if(р.зібрати){await p.evaluate(()=>{window.__к=null;Promise.resolve(зібратиОбразиП()).then(()=>window.__к=1,e=>window.__к='збір '+e)});}
  else await p.evaluate(т=>{window.__к=null;const п=document.getElementById('чат-поле');п.value=т;Promise.resolve(слатиЧатП()).then(()=>window.__к=1,e=>window.__к='хід '+e)},р.т);
  let к;for(let і=0;і<6000;і++){await p.waitForTimeout(100);к=await p.evaluate(()=>window.__к&&!СТАН_РОЗМОВИ_П.хід&&!зрізЗбиранняП().зайнято&&!ОЦ?.іде&&window.__к);if(к)break;}
  if(р.т&&/збирай/.test(р.т)&&!/не /.test(р.т)){await p.waitForTimeout(2500);for(let і=0;і<9000;і++){if(!await p.evaluate(()=>зрізЗбиранняП().зайнято))break;await p.waitForTimeout(100);}}if(р.фото){const к=p.getByText('Так, оцінюй');await к.click({timeout:120000}).catch(()=>console.log('нема кнопки'));await p.waitForTimeout(3000);for(let і=0;і<3000;і++){if(!await p.evaluate(()=>ОЦ.іде||зрізЗбиранняП().зайнято))break;await p.waitForTimeout(100);}await p.screenshot({path:ВИХІД+'/'+імʼя+'-картка.png',fullPage:true});console.log('КАРТКА',await p.evaluate(()=>[...document.querySelectorAll('[id*="оцінк"],[id*="оц-"]')].map(e=>e.id+': '+(e.offsetParent?e.innerText:'')).filter(т=>т.length>30).join('\n###').slice(0,5000)));}await p.waitForTimeout(1200);if(process.env.DBG)console.log('СТАТУС',await p.evaluate(()=>JSON.stringify([зрізЗбиранняП(),document.getElementById('зб-статус')?.textContent]).slice(0,900)));const с=await знімок();запис.push({людина:р.т||(р.зібрати?'[торкнулась «Зібрати»]':''),кінець:к,с:((Date.now()-з0)/1000).toFixed(1),...с});
  fs.mkdirSync(ВИХІД,{recursive:true});fs.writeFileSync(ВИХІД+'/'+імʼя+'.json',JSON.stringify(запис,null,1));
  console.log('──',імʼя,р.т||'[збір]',к,((Date.now()-з0)/1000).toFixed(1)+'с');console.log(с.екран.slice(-3).map(e=>(e.ші?'  Л: ':'  Я: ')+e.т).join('\n'),'\n  [',с.пропозиція,'|',с.кнопка,'|',с.дії.join(', '),'|',с.стан,']');}
 await p.screenshot({path:ВИХІД+'/'+імʼя+'.png'});await b.close();п.kill();console.log('викликів моделі',викликів);process.exit(0);});
