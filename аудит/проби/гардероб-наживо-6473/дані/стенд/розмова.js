const розм=async(текст0,мітка,відп='Збирай, будь ласка')=>{const р={текст0,репліки:[]};
  await стор.evaluate(()=>{try{if(Екран.стан.аркуш)закритиАркуш();}catch(_){}}); await стор.keyboard.press('Escape'); await с(400);
  const видн=async sel=>await стор.locator(sel+':visible').count();
  for(const sel of ['[data-ux=face]','button:has-text("На головне люстерко")']) if(await видн(sel)){await стор.locator(sel+':visible').first().click().catch(()=>{});await с(1200);}
  const нр=стор.locator('button:visible',{hasText:/^Нова розмова$/}); if(await нр.count()){await нр.first().click();await с(1500);}
  const слати=async т=>{await стор.locator('textarea:visible').first().fill(т);await стор.locator('button[aria-label="Надіслати"]:visible').first().click();р.репліки.push([Math.round((Date.now()-т0)/1000),'вона',т]);};
  let т0=Date.now(); ж('ПРОХАННЯ '+мітка); await слати(текст0); let разів=0,остання=Date.now(),зб=false;
  while(Date.now()-т0<520000){await с(3000);
    const г=await стор.evaluate(()=>{const з=зрізЗбиранняП();return {є:з.є,готово:з.готово,успіх:з.успіх,стадія:з.стадія,режим:Екран.стан.режим,аркуш:!!Екран.стан.аркуш}});
    if(г.аркуш){р.репліки.push([Math.round((Date.now()-т0)/1000),'аркуш']); await с(800);
      const сел=await стор.$$('#аркуш-тіло select'); const хочу=['світла','нейтральний','середньо-темне','нейтральний','нема','карі','середні'];
      for(let i=0;i<хочу.length&&i<сел.length;i++) await сел[i].selectOption({label:хочу[i]}).catch(()=>ж('не обрано '+i));
      for(const [і,v] of [['мр-зріст',167],['мр-плечі',96],['мр-груди',92],['мр-талія',74],['мр-стегна',100]]) await стор.evaluate(([і,v])=>{const е=document.getElementById(і);if(!е)return;е.value=v;for(const т of ['input','change'])е.dispatchEvent(new Event(т,{bubbles:true}));},[і,String(v)]);
      await с(400); await стор.locator('#аркуш-готово').click(); остання=Date.now(); continue;}
    if(г.є&&!г.готово){зб=true;остання=Date.now();}
    if(г.режим==='образи'&&г.готово&&зб)break; if(г.готово&&г.успіх===false&&зб)break;
    if((!г.є||г.готово)&&!зб&&Date.now()-остання>40000&&разів<2){разів++; const сл=(await стор.evaluate(()=>document.body.innerText)).slice(-900); р.репліки.push([Math.round((Date.now()-т0)/1000),'екран',сл]); await слати(відп); остання=Date.now();} }
  р.с=Math.round((Date.now()-т0)/1000); ж('КІНЕЦЬ '+мітка+' '+р.с); await с(4000); await стор.evaluate(()=>scrollTo(0,0));
  р.знімок=await знім(мітка); р.екран=(await стор.evaluate(()=>document.body.innerText)).replace(/\n+/g,' · ').slice(0,4000);
  р.картки=await стор.evaluate(()=>JSON.parse(JSON.stringify((П?.картки||[]).map(к=>к&&({...к,речі:(к.речі||[]).map(x=>({...x,фото:undefined,кадри:undefined}))})),(k,v)=>typeof v==='string'&&v.length>1500?v.slice(0,200):v)));
  fs.writeFileSync('/tmp/w/наживо/ж5/'+мітка+'.json',JSON.stringify(р,null,1)); return {с:р.с,репліки:р.репліки,к:р.картки.length};};
