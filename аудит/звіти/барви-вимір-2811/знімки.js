/* Знімки «Барви» 390×844 на теплих, холодних і порожніх відповідях драпування, до й після вибору гами.
   Без моделі: міст `палітри` — справжній Python на записаному профілі `стенд_вх.json`, екран — зібраний показ у jsdom.
   Запуск з теки `джерела`: OUT=<тека> LBL=до|після NODE_PATH=node_modules node ../аудит/звіти/барви-вимір-2811/знімки.js [index.html] */
const fs=require('fs'), path=require('path'), Module=require('module'), {spawnSync}=require('child_process');
const джерела=path.resolve(__dirname,'..','..','..','джерела');
const вихід=process.env.OUT||__dirname, мітка=process.env.LBL||'після', html=process.argv[2];
process.argv.length=html?3:2;
const файл=path.join(джерела,'тест_показу.js'), код=fs.readFileSync(файл,'utf8');
const мод=new Module(файл); мод.filename=файл; мод.paths=Module._nodeModulePaths(джерела);
мод._compile(код.slice(0,код.indexOf('\n(async () => {'))+'\nmodule.exports={сторінка,чекатиСтарт,чекатиНа};',файл);
const {сторінка,чекатиСтарт,чекатиНа}=мод.exports;
const профіль=JSON.parse(fs.readFileSync(path.join(джерела,'стенд_вх.json'),'utf8'));
const ТЕПЛІ={"білий":"вершковий","метал":"золото","нейтралі":"теплі","барви":"приглушені"};
const ХОЛОДНІ={"білий":"чисто-білий","метал":"срібло","нейтралі":"холодні","барви":"яскраві"};
const НАБОРИ={теплі:ТЕПЛІ,холодні:ХОЛОДНІ,порожні:{}};
const міст=вх=>{const р=spawnSync('python3',['-c','import sys,bridge;print(bridge.виклик("палітри",sys.argv[1]))',JSON.stringify(вх)],
  {cwd:джерела,encoding:'utf8',timeout:20000}); if(р.status!==0)throw new Error(р.stderr); return JSON.parse(р.stdout);};
(async()=>{
 const {chromium}=require(path.join(джерела,'node_modules','playwright'));
 const browser=await chromium.launch();
 try{
  for(const [ім,драп] of Object.entries(НАБОРИ)){
   const {дом,w,d}=сторінка({url:'https://example.test/'});
   await чекатиСтарт(w);
   w.eval("КОЛІР = {шкіра:'#f2d6c4', волосся:'#4a4644', очі:'#6b8cae', кільце:null, точки:null}");
   w._заглушкаМоста=async(н,д)=>{
     if(н==='палітри')return міст(Object.assign({},профіль,{драп_сирий:драп,вибір_кольору:(д&&д.вибір_кольору)||{}}));
     if(н==='мова'||н==='вибір_палітри')return {повідомлення:{}};
     return {помилка:'не цей ендпойнт'};};
   w.eval("містП=(...а)=>window._заглушкаМоста(...а); модельМовиП=async()=>'{}'; режим('палітра')");
   await w.eval("оновитиПалітруП()");
   const знімок=async(крок)=>{
     await new Promise(р=>setTimeout(р,300));
     for(const е of d.querySelectorAll('.екран'))е.style.display='none';
     const ек=d.getElementById('е-палітра')||d.querySelector('.екран.активний'); if(ек)ек.style.display='block';
     const копія=дом.serialize();
     const page=await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:2});
     await page.route('**/*',р=>р.abort());
     await page.setContent(копія.replace(/<script[\s\S]*?<\/script>/g,''));
     await page.addStyleTag({content:'*{animation:none!important;transition:none!important;opacity:1!important} #mirror-conversation{display:none!important}'});
     await page.locator('#пал-основа').scrollIntoViewIfNeeded();
     await page.evaluate(()=>window.scrollBy(0,-120));
     await page.screenshot({path:path.join(вихід,`${ім}-${крок}-${мітка}.png`)});
     await page.close();
     console.log(ім,крок,'чипів:',d.querySelectorAll('#пал-основа .чип').length);
   };
   await знімок('до-вибору');
   await w.eval("обратиГамуПалітриП('насичені','her')");
   await new Promise(р=>setTimeout(р,800));
   await знімок('після-вибору');
   w.close();
  }
 }finally{await browser.close();}
})().catch(е=>{console.error(е);process.exitCode=1});
