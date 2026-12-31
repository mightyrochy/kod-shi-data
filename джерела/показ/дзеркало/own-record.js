"use strict";
/* Запис її речі в гардеробі робиться сам, без дотику. Черги окремо нема: чекає запису кожна своя річ, у якої його ще
   нема, тож обрив, закрита сторінка й річ зі старої версії — один випадок. Фото йде моделі лише після «Додати» з рядком
   про це у формі (`describeNotice`). Запис — рядки моделі дослівно (`записатиРечіП`): читає їх ядро. Старий запис
   (`мітки_речі`) лишається поруч: повернеться старий код — річ не доведеться описувати знову.
   Видно не все — стилістка просить (`запис.просить`): ще одне фото чи слово, раз. Відповідь лягає в ту саму річ (`image2`,
   `answer`), і запис робиться наново (`recordAgain`), як і після нової назви; доки нового нема, служить старий. */
(() => {
  const PAUSES=[1,10,60,1440].map(minutes=>minutes*60000);
  const REST=5*60000;
  // Модель недоступна взагалі: чекає вся черга, а не ця річ.
  const UNAVAILABLE=new Set(['кредити','ліміт_доби','перевантаження','мережа']);
  let link,running=false,again=false,resting=false,timer=0,waitingForAccess=false;

  const recorded=p=>!!p.запис?.рядки;
  const waits=p=>link.own(p)&&(!recorded(p)||!!p.recordAgain);
  const nameless=p=>!!p.unsaid?.includes('name');
  // Назву й вид, які дав попередній запис (`fromRecord`), моделі як її слово не кажемо: повторила б свою ж помилку.
  const said=(p,k)=>!p.unsaid?.includes(k)&&!p.fromRecord?.includes(k);
  const ask=p=>link.own(p)&&recorded(p)&&!p.recordAgain&&!p.image2&&!p.answer?p.запис.просить||'':'';
  // Мітка своя на кожну зміну: змінила річ, поки модель відповідала, — робимо ще раз.
  function rewrite(p){p.recordAgain=Date.now()+Math.random();delete p.recordTry;}
  // Ні назви від неї, ні речі на фото — сказати ще нема чого.
  const blank=p=>nameless(p)&&(!!p.photoUnseen||!recorded(p));
  // Чи є що сказати про річ, яку вона назвала: запис, старий запис або хоч місце й барва, коли описати її не вийшло.
  const known=p=>!blank(p)&&(recorded(p)||!!p.мітки_речі||!!p.recordTry);
  /* Запис для ядра. Стара річ чекає нового опису й сама в добір не йде; не вийшло описати (`record_failed`) — ядро бере
     відоме зі старого запису, і річ не зависає (`річ_гардероба.для_добору`).
     Рядок лягає і в збережений день (`НазванаРіч.товар`), тож старий запис іде поруч із новим: ядро архіву дня без нього
     не читає, і образ із її річчю там не міняється. Речі без старого запису — найменший, який архів бере: місце.
     Чого новий запис не має, те й не береться зі старого: ядро прочитало б чуже за його. */
  const NEW=['редакція','рядки','доповнення','крамниця','річ'];
  const lines=({просить,...запис})=>запис;
  const old=p=>Object.fromEntries(Object.entries(p.мітки_речі||{slot:p.slot,code:{},complete:true}).filter(([k])=>!NEW.includes(k)));
  const row=p=>recorded(p)?{record:{...old(p),...lines(p.запис)}}:known(p)?{record:p.мітки_речі||{},...(p.recordTry?{record_failed:true}:{})}:{};
  const photosOf=p=>[p.image,p.image2].filter(s=>s?.startsWith('data:image/jpeg;base64,')).map(s=>s.split(',')[1]);

  // Доки записує одна вкладка, друга чекає; далі вона перечитує сховище й бере лише те, чого ще нема.
  function exclusive(profile,work){
    if(navigator.locks)return navigator.locks.request('own-record:'+profile,work);
    console.warn('own record · no navigator.locks');
    return work();
  }
  async function record(profile,p){
    const frames=Object.fromEntries(photosOf(p).map((data,i)=>['ф'+(i+1),{тип:'image/jpeg',дані:data}]));
    const words=[said(p,'slot')&&p.slotLabel,p.said?.colour||p.hue,p.answer&&p.answer.ask+' — '+p.answer.word].filter(Boolean).join(', ');
    const thing={ід:p.id,...(said(p,'name')?{назва:p.name}:{}),...(words?{слова:words}:{}),фото:Object.keys(frames)};
    const answer=await записатиРечіП([thing],frames,{},{фоновий:true});
    const written=answer.записи[p.id];
    if(!written?.рядки)throw Error('own_item: no record');
    const unseen=!!answer.не_видно?.includes(p.id);
    await save(profile,p.id,(it,d)=>{link.named(d,it,answer.назви?.[p.id],answer.місця?.[p.id]);it.запис=written;delete it.recordTry;if(it.recordAgain===p.recordAgain)delete it.recordAgain;if(unseen)it.photoUnseen=true;else delete it.photoUnseen;});
  }
  const save=(profile,id,edit)=>link.write(profile,d=>{
    const it=link.things(d).find(p=>p.id===id);
    if(!it||!waits(it))return false;
    edit(it,d);
  });
  const due=p=>!(p.recordTry?.after>Date.now());
  function later(ms){clearTimeout(timer);timer=setTimeout(wake,Math.min(ms,PAUSES.at(-1)));}
  async function drain(profile){
    while(profile===link.profile()){
      const d=await link.read(profile),queue=d.describeNotice?link.things(d).filter(waits):[];
      if(!queue.length)return;
      if(!link.ready()){waitingForAccess=true;return;}
      const p=queue.find(due);
      if(!p){later(Math.min(...queue.map(it=>it.recordTry.after))-Date.now());return;}
      resting=false;link.show();
      try{await record(profile,p);}
      catch(err){
        const kind=видЗбоюЗПричиниП(err);
        console.warn('own record · '+p.id+' · '+(kind||'item')+' · '+(err?.message||err));
        if(kind==='доступ'||kind==='провайдер'){waitingForAccess=true;return;}
        if(UNAVAILABLE.has(kind)){resting=true;later(REST);return;}
        const count=(p.recordTry?.count||0)+1;
        await save(profile,p.id,it=>{it.recordTry={count,after:Date.now()+PAUSES[Math.min(count,PAUSES.length)-1]};});
      }
      link.show();
    }
  }
  async function wake(){
    if(waitingForAccess||!link?.profile())return;
    again=true;
    if(running)return;
    running=true;clearTimeout(timer);
    try{
      while(again&&!waitingForAccess){
        again=false;
        const profile=link.profile(),d=await link.read(profile);
        if(d.describeNotice&&link.things(d).some(waits))await exclusive(profile,()=>drain(profile));
      }
    }catch(err){console.warn('own record · queue · '+(err?.message||err));}
    finally{running=false;link.show();}
  }
  // Зміна вкладки чи таймер не повертають доступ. Прийнятий код або успішний запит — так.
  function resume(){
    if(!waitingForAccess)return;
    waitingForAccess=false;
    return wake();
  }
  const writing=(p,d)=>!!(waits(p)&&d.describeNotice&&!resting&&!waitingForAccess&&link.ready()&&due(p));
  function status(p,d){
    if(writing(p,d))return 'Описується…';
    if(link.own(p)&&!recorded(p))return 'Опису ще нема';
    return p.photoUnseen&&link.own(p)?'На фото її не видно':'';
  }
  // Її відповідь на прохання. Редакція гардероба та сама, як і від запису: показаний екран лишається на місці.
  async function answer(id,{image,word}){
    await link.write(link.profile(),d=>{
      const it=link.things(d).find(p=>p.id===id),asked=it&&ask(it);
      if(!asked)return false;
      if(image)it.image2=image;
      if(word)it.answer={ask:asked,word};
      rewrite(it);
    });
    link.show();
    void wake();
  }
  function start(host){
    link=host;
    addEventListener('online',wake);
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)wake();});
    void wake();
  }
  window.MirrorOwnRecord={start,wake,resume,status,writing,recorded,known,row,ask,answer,rewrite};
})();
