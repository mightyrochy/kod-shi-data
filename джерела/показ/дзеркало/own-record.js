"use strict";
/* Запис її речі в гардеробі робиться сам, без дотику. Черги окремо нема: чекає запису кожна своя річ, у якої його ще
   нема, тож обрив, закрита сторінка й річ зі старої версії — один випадок. Фото йде моделі лише після «Додати» з рядком
   про це у формі (`describeNotice`). Дорога та сама, що й для каталогу: фото → опис → код за описом → прийом у ядрі. */
(() => {
  const PAUSES=[1,10,60,1440].map(minutes=>minutes*60000);
  const REST=5*60000;
  // Модель недоступна взагалі: чекає вся черга, а не ця річ.
  const UNAVAILABLE=new Set(['кредити','ліміт_доби','перевантаження','мережа','доступ']);
  // Її вид речі — місце запису; «Прикраси» й «Інше» місця не кажуть.
  const PLACES={top:'top',bottom:'bottom',dress:'dress',coat:'outerwear',shoes:'shoes',bag:'bag'};
  let link,running=false,again=false,resting=false,timer=0;

  const recorded=p=>Object.entries(p.мітки_речі?.code??p.мітки_речі?.код??{})
    .some(([field,value])=>!['slot','місце'].includes(field)&&!['unknown','невідомо'].includes(value));
  const waits=p=>link.own(p)&&!recorded(p);
  const photoOf=p=>p.image?.startsWith('data:image/jpeg;base64,')?p.image:'';

  // Доки записує одна вкладка, друга чекає; далі вона перечитує сховище й бере лише те, чого ще нема.
  function exclusive(profile,work){
    if(navigator.locks)return navigator.locks.request('own-record:'+profile,work);
    console.warn('own record · no navigator.locks');
    return work();
  }
  async function describe(p){
    const img=new Image();img.src=photoOf(p);await img.decode();
    const photo={ід:'ф1',тип:'image/jpeg',дані:photoOf(p).split(',')[1],ширина:img.naturalWidth,висота:img.naturalHeight};
    const [it]=(await описРечейЗФотоП([photo],{}, {речі_з_фото:[]},p.name)).речі_з_фото;
    if(!it.опис)throw Error('photo_items: no description');
    return {description:it.опис,slot:it.слот||'unknown',raw:{photo_kind:it.вид,body_evidence:it.body_evidence}};
  }
  // Без фото про річ відомо лише те, що вона сказала.
  const words=p=>[p.name,p.slotLabel,p.hue].filter(Boolean).join('. ')+'.';
  async function record(profile,p){
    let seen=p.мітки_речі;
    if(photoOf(p)&&!seen?.description){
      seen=await describe(p);
      // Опис зберігаємо одразу: якщо далі обірветься, фото вдруге не йде.
      await save(profile,p.id,it=>{it.мітки_речі=seen;});
    }
    const fresh=await записЗаОписомП(seen?.description||words(p),{},PLACES[p.slot]||seen?.slot,
      seen?.raw?.photo_kind,seen?.raw?.body_evidence);
    const accepted=await містП('річ_з_фото',{опис_фото:'прийом',записано:fresh,
      річ_гардероба:{id:p.id,name:p.name,slot:p.slot,photo:!!photoOf(p)}});
    if(!accepted?.мітки_речі)throw Error('item_record_rejected: '+(accepted?.вади||[accepted?.помилка]).join('; '));
    await save(profile,p.id,it=>{it.мітки_речі=accepted.мітки_речі;delete it.recordTry;});
  }
  const save=(profile,id,edit)=>link.write(profile,d=>{
    const it=d.closet.find(p=>p.id===id);
    if(!it||!waits(it))return false;
    edit(it);
  });
  const due=p=>!(p.recordTry?.after>Date.now());
  function later(ms){clearTimeout(timer);timer=setTimeout(wake,Math.min(ms,PAUSES.at(-1)));}
  async function drain(profile){
    while(profile===link.profile()){
      const d=await link.read(profile),queue=d.describeNotice?d.closet.filter(waits):[];
      if(!queue.length)return;
      if(!link.ready()){resting=true;later(REST);return;}
      const p=queue.find(due);
      if(!p){later(Math.min(...queue.map(it=>it.recordTry.after))-Date.now());return;}
      resting=false;link.show();
      try{await record(profile,p);}
      catch(err){
        const kind=видЗбоюЗПричиниП(err);
        console.warn('own record · '+p.id+' · '+(kind||'item')+' · '+(err?.message||err));
        if(UNAVAILABLE.has(kind)){resting=true;later(REST);return;}
        const count=(p.recordTry?.count||0)+1;
        await save(profile,p.id,it=>{it.recordTry={count,after:Date.now()+PAUSES[Math.min(count,PAUSES.length)-1]};});
      }
      link.show();
    }
  }
  async function wake(){
    if(!link?.profile())return;
    again=true;
    if(running)return;
    running=true;clearTimeout(timer);
    try{
      while(again){
        again=false;
        const profile=link.profile(),d=await link.read(profile);
        if(d.describeNotice&&d.closet.some(waits))await exclusive(profile,()=>drain(profile));
      }
    }catch(err){console.warn('own record · queue · '+(err?.message||err));}
    finally{running=false;link.show();}
  }
  function status(p,d){
    if(!waits(p))return '';
    return d.describeNotice&&!resting&&link.ready()&&due(p)?'Описується…':'Опису ще нема';
  }
  function start(host){
    link=host;
    addEventListener('online',wake);
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)wake();});
    void wake();
  }
  window.MirrorOwnRecord={start,wake,status,recorded};
})();
