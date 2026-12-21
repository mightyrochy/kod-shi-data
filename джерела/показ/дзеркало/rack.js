"use strict";
(() => {
  const R=window.MirrorRoom,M=window.MirrorMaterial,I=window.MirrorIndex;
  const e=R.escape,b=R.button,ik=R.ik,$=id=>document.getElementById(id);
  const catalogOptions={top:'Верх',bottom:'Низ',dress:'Сукня',coat:'Верхній шар',shoes:'Взуття',bag:'Сумка',jewels:'Прикраси',other:'Інше'};
  const makeId=()=>globalThis.crypto?.randomUUID?.()||Date.now().toString(36)+Math.random().toString(36).slice(2);
  const safeLink=s=>{try{const u=new URL(s);return ['https:','http:'].includes(u.protocol)?u.href:'';}catch{return '';}};
  const imageUrl=s=>typeof s==='string'&&s.startsWith('data:image/jpeg;base64,')?s:safeLink(s);
  const cash=p=>typeof p?.price==='number'&&Number.isFinite(p.price)?R.money(p.price):'Ціну не вказано';
  const blank=()=>({version:1,closet:[],saved:[],outfit:{name:'',side:0,sets:[[],[]],id:''},compare:{left:null,right:null,decision:''}});
  const key=p=>'дзеркало:речі:1:'+p;
  const cache=new Map(),handles=new Map(),products=new Map();
  let picker='',query='',offset=0,seq=0,shown=[],total=0,selectedRecord=null,chosenSide=null,actionSeq=0;
  const future=(key,name)=>b('pair-future',name+' · у планах','',key,'studio-text pair-planned');
  async function load(p){
    if(!p)return blank();
    if(!cache.has(p)&&!handles.has(p)){
      const promise=читатиКв(key(p)).then(v=>{if(!cache.has(p))cache.set(p,v?.version===1?v:blank());return cache.get(p);}).finally(()=>handles.delete(p));
      handles.set(p,promise);
    }
    return cache.get(p)||handles.get(p);
  }
  // Звіряємо саме стан, на якому була показана дія, у транзакції запису.
  async function change(edit,p,expected=cache.get(p)){
    if(!p)throw Error('Профіль ще завантажується.');
    expected ||= await load(p);
    const db=await дб();
    return new Promise((ok,no)=>{
      const tx=db.transaction('кв','readwrite'),store=tx.objectStore('кв'),get=store.get(key(p));let updated;
      get.onsuccess=()=>{
        try{
          updated=get.result?.version===1?get.result:blank();
          if(p!==R.activeProfile())throw Error('Профіль змінився.');
          if(updated.revision!==expected.revision){
            cache.delete(p);
            throw Object.assign(Error('Дані змінилися. Відкрий розділ ще раз.'),{stale:true});
          }
          edit(updated);
          updated.revision=makeId();
          store.put(updated,key(p));
        }catch(err){tx.abort();no(err);}
      };
      tx.oncomplete=()=>{cache.set(p,updated);ok(updated);};tx.onerror=()=>no(tx.error);tx.onabort=()=>no(tx.error||Error('Не вдалося зберегти.'));
    });
  }
  const scope=()=>({profile:R.activeProfile(),screen:R.currentExtra(),mode:режимЕкрана()});
  const current=ctx=>!!ctx.profile&&ctx.profile===R.activeProfile()&&ctx.screen===R.currentExtra()&&ctx.mode===режимЕкрана();
  function reportFailure(ctx,err){
    if(!current(ctx))return;
    if(err.stale)R.route('бібліотека');
    R.dialog('Не вдалося виконати дію','<p>'+e(err?.message||'Перевір доступ до пам’яті браузера.')+'</p>');
  }
  function once(action){
    return async (...args)=>{
      const ctx=scope();
      try{return await action(...args);}catch(err){reportFailure(ctx,err);}
    };
  }
  // Після окремого підтвердження змінюємо ту ж картку, не додаючи другу відповідь.
  let pendingCard;
  function finishCard(card,done,cancelled=false){
    if(!card||card!==pendingCard)return;
    pendingCard=null;
    if(!card.live()||!ЧАТ_П.some(r=>r.інструмент===card.result))return;
    Object.assign(card.result,{done,чекає_підтвердження:false,скасовано:cancelled});
    показатиРозмову();
    void зберегтиЧернетку();
  }
  $('mirror-sheet').addEventListener('close',()=>{
    if(!$('mirror-sheet').open&&pendingCard?.modal&&!pendingCard.busy)finishCard(pendingCard,false,true);
  });
  function leaveReplacement(){
    if(pendingCard?.replacement&&!pendingCard.busy)finishCard(pendingCard,false,true);
  }
  function confirmed(name,fn){
    return async (...args)=>{
      const card=pendingCard?.accept===name&&pendingCard.button===args[1]?pendingCard:null;
      if(card)card.busy=true;
      try{
        const result=await fn(...args);
        finishCard(card,result!==false);
        return result;
      }catch(err){finishCard(card,false);throw err;}
    };
  }
  const set=(name,fn)=>R.register(name,once(confirmed(name,fn)));
  function resetScreen(){
    ++seq;++actionSeq;shown=[];picker='';query='';replace=null;editConfirmation=null;
    selectedRecord=null;chosenSide=null;offered.clear();pendingCard=null;shownComparison=null;
  }
  const owned=(d,p)=>!!p&&(p.owned===true||d.closet.some(it=>it.id===p.id));
  function amount(items,d){return items.reduce((s,p)=>{if(owned(d,p))return s;if(typeof p.price==='number')s.sum+=p.price;else s.unknown++;return s;},{sum:0,unknown:0});}
  function receipt(items,d){const a=amount(items,d);return R.money(a.sum)+(a.unknown?' · без ціни '+a.unknown:'');}
  function photo(p){const src=imageUrl(p?.image);return '<span class="rack-photo">'+(src?'<img alt="'+e(p.name)+'" src="'+e(src)+'" loading="lazy" referrerpolicy="no-referrer">':'')+'<span class="rack-noimage">'+ik('вішак')+'<small>Фото відсутнє</small></span></span>';}
  document.addEventListener('error',ev=>{const im=ev.target;if(im?.tagName==='IMG'&&im.closest('.rack-photo'))im.hidden=true;},true);
  function savedDescription(p){return p.мітки_речі?.description ?? p.мітки_речі?.опис;}
  const цінаПропозиції=ціна=>ціна==null||ціна===0?null:ціна;
  const таСамаЦіна=(a,b)=>{
    a=цінаПропозиції(a); b=цінаПропозиції(b);
    return a===b&&(a===null||Number.isFinite(a)&&a>0);
  };
  const доказБарви=p=>p?.colour_evidence||(typeof p?.colourFacts==='string'?[p.hue??'',p.color??'',p.colourFacts]:undefined);
  const даніБарви=в=>Array.isArray(в)&&в.length===3&&[0,1,2].every(i=>typeof в[i]==='string')&&!!в[2];
  const таСамаБарва=(a,b)=>даніБарви(a)&&даніБарви(b)&&a.every((v,i)=>v===b[i]);
  let shownComparison;
  const isLocalComparisonId=id=>typeof id==='string'&&/^(own|legacy)-.+/.test(id);
  function comparisonColor(p){
    const color=R.tone(p.color).toLowerCase();
    return color.length===4?'#'+[...color.slice(1)].map(c=>c+c).join(''):color;
  }
  // Підпис зберігає ознаки варіанта без байтів локального фото.
  function comparisonSignature(p){
    return p&&JSON.stringify([p.id,p.instanceId??null,p.name,p.hue||'',comparisonColor(p),
      safeLink(p.url),safeLink(p.image),p.shop||'',цінаПропозиції(p.price),
      p.slot||'other',p.slotLabel||'',p.material||'',доказБарви(p)??null,p.мітки_речі??null]);
  }
  function ownComparisonInstance(p){
    if(!p?.name)return;
    const url=safeLink(p.url);
    const copy=typeof p.id==='string'&&p.id.includes('@')&&url&&
      (comparisonColor(p)||safeLink(p.image)||[...new URL(url).searchParams].some(([k,v])=>
        (k==='variant'||k.startsWith('attribute_')&&k!=='attribute_')&&v.trim()));
    if((typeof p.instanceId==='string'&&p.instanceId.trim())||isLocalComparisonId(p.id)||copy)
      return comparisonSignature(p);
  }
  function confirmedComparisonOwn(d,id,signature){
    return signature&&d?.closet?.find(p=>p.id===id&&ownComparisonInstance(p)===signature);
  }
  function comparisonSide(d,p){
    if(!p)return null;
    const signature=ownComparisonInstance(p);
    const match=confirmedComparisonOwn(d,p.id,signature);
    const own=p.comparisonSource==='closet'||p.owned===true||isLocalComparisonId(p.id)||!!match||
      (!p.comparisonSource&&d.closet.some(q=>q.id===p.id));
    return {p,own,match,signature};
  }
  const sideSignature=side=>side&&JSON.stringify([comparisonSignature(side.p),side.own,!!side.match]);
  const comparisonSides=d=>[comparisonSide(d,d.compare.left),comparisonSide(d,d.compare.right)];
  const каталожна=(d,p)=>p&&!comparisonSide(d,p).own&&(p.url||p.id.includes('@')||p.colour_evidence);
  const переобрати='Дані пропозиції змінилися або їх не вдалося підтвердити. Обери річ у каталозі ще раз.';
  function slim(p){return {id:p.id,name:p.name,...(p.owned?{owned:true}:{}),...(доказБарви(p)?{colour_evidence:доказБарви(p)}:{}),price:p.price??null,shop:p.shop||'',slot:p.slot||'other',slotLabel:p.slotLabel||'',color:R.tone(p.color),hue:p.hue||'',image:p.image||'',url:safeLink(p.url),material:p.material||'',...(p.мітки_речі?{мітки_речі:p.мітки_речі}:{})};}
  async function lookup(id,profile){const d=await load(profile);
    if(R.currentExtra()==='catalog')return shown.find(p=>p.id===id);
    if(R.currentExtra()==='found'){
      const choice=shown.find(p=>p.id===id);
      if(choice){
        const own=d.closet.find(p=>p.id===id);
        if(own)return own;
        if(id.startsWith('own-')||id.startsWith('legacy-'))return null;
        return products.get(id)||await I.get(id).catch(()=>null)||choice;
      }
    }
    return d.closet.find(p=>p.id===id)||d.outfit.sets.flat().find(p=>p.id===id)||d.saved.flatMap(r=>r.things).find(p=>p.id===id)||[d.compare.left,d.compare.right].find(p=>p?.id===id)||products.get(id)||await I.get(id);}
  function tile(p,action='rack-item',own=false){return '<button type="button" class="rack-tile" data-ux="'+action+'" data-value="'+e(p.id)+'">'+photo(p)+'<small>'+e(p.shop||p.slotLabel||'Своя річ')+'</small><b>'+e(p.name)+'</b><span>'+e(own?'У гардеробі':cash(p))+'</span></button>';}
  // Однакові назви в різних крамницях можливі. Зберігаємо порядок і номери відповіді.
  const lastSearch=()=>ЧАТ_П.findLast(r=>r.інструмент?.tool==='find_item')?.інструмент;
  function found(){
    const result=lastSearch();
    if(!result?.done||!result.варіанти?.length)return null;
    return {ід:'rack-found',назва:'Знайдені в розмові речі',тут:R.currentExtra()==='found'&&
      result.варіанти.length===shown.length&&result.варіанти.every((p,i)=>p.id===shown[i].id)};
  }
  function showFound(result=lastSearch()){
    if(!result?.done||!result.варіанти?.length||!ЧАТ_П.some(r=>r.інструмент===result))return false;
    picker='';
    shown=result.варіанти.map(p=>slim({id:p.id,name:p.назва,price:p.ціна,url:p.урл,image:p.фото}));
    const grid=shown.map((p,i)=>'<div><strong>Варіант '+(i+1)+'</strong>'+tile(p)+'</div>').join('');
    R.showExtra('found','Знайдені в розмові речі','<div class="rack-grid">'+grid+'</div>',b('catalog','Каталог','пошук'));
  }
  function catalogTitle(){return ({left:'Річ із крамниці',right:'Друга річ',set:'Річ до образу',anchor:'Під одну річ'})[picker]||'Каталог';}
  function pickerBack(){return picker==='left'||picker==='right'?'buy':picker==='set'?'compose':picker==='anchor'?'anchor':'face';}
  let shelfSeed;
  function searchPage(purpose=''){
    shelfSeed=globalThis.crypto.getRandomValues(new Uint32Array(1))[0];
    picker=purpose;query='';offset=0;shown=[];
    R.showExtra('catalog',catalogTitle(),'<form id="rack-search" class="rack-search">'+ik('пошук')+'<label for="rack-query" class="rack-sr">Пошук речі</label><input type="search" enterkeyhint="search" id="rack-query" value="'+e(query)+'" placeholder="Назва, барва, ціна"><button class="studio-primary" type="submit">Знайти</button></form><div id="rack-results" aria-live="polite"></div>',b(pickerBack(),'Назад','назад'));
    return find(false);
  }
  async function find(more){
    const ticket=++seq,div=$('rack-results');if(!div)return;
    if(!more){offset=0;shown=[];div.textContent='Шукаю…';}
    try{
      const result=await I.search(query,{offset:more?offset:0,limit:18,seed:shelfSeed});
      if(ticket!==seq||!div.isConnected)return false;
      const fresh=result.results.map(slim);fresh.forEach(p=>products.set(p.id,p));shown=more?[...shown,...fresh]:fresh;total=result.total;offset=shown.length;
      if(!shown.length){div.innerHTML='<p>Нічого не знайдено.</p>';return;}
      let grid=div.querySelector('.rack-grid');
      if(!more||!grid){div.innerHTML='<p class="rack-count">'+new Intl.NumberFormat('uk-UA').format(total)+' · ціни каталогу</p><div class="rack-grid"></div>';grid=div.querySelector('.rack-grid');}
      grid.insertAdjacentHTML('beforeend',fresh.map(p=>tile(p)).join(''));div.querySelector('[data-ux="rack-more"]')?.remove();if(offset<total)div.insertAdjacentHTML('beforeend',b('rack-more','Ще речі','плюс'));
    }catch{if(ticket===seq&&div.isConnected)div.innerHTML='<p>Каталог недоступний.</p>'+b('rack-retry','Повторити','оберт');return false;}
  }
  function search(words){
    $('rack-query').value=words;
    query=words.trim();
    return find(false);
  }
  document.addEventListener('submit',ev=>{if(ev.target.id==='rack-search'){ev.preventDefault();search($('rack-query').value);}});
  // Картка і чат пропонують ті самі дії в поточному режимі вибору.
  function targetSide(d){
    return d.outfit.side ?? 0;
  }
  function itemActions(p,d){
    const own=owned(d,p);
    const primary=picker==='left'||picker==='right'?['rack-use','Порівняти']:
      picker==='anchor'?['rack-anchor','Зібрати під цю річ']:['rack-add','Додати до образу'];
    const pending=picker==='set'?replace:null;
    const side=pending?.side??targetSide(d),target=pending?.native||d.outfit.sets[side];
    if(primary[0]==='rack-add')primary[1]+=' · Варіант '+(side+1);
    const list=primary[0]==='rack-add'&&target.some(q=>q.id===p.id)?[]:[primary];
    if(!picker)list.push(['rack-candidate','Порівняти']);
    if(own&&(p.id.startsWith('own-')||p.id.startsWith('legacy-'))&&p.image&&R.modelReady())
      list.push(['rack-describe',savedDescription(p)?'Оновити дані за описом без фото':'Надіслати фото й назву стилістці для опису']);
    list.push(d.closet.some(it=>it.id===p.id)?['rack-remove-own','Прибрати з гардероба']:['rack-own','Маю цю річ']);
    return list;
  }
  async function item(id){
    const ctx=scope(),p=await lookup(id,ctx.profile),d=await load(ctx.profile);if(!p||!current(ctx))return;
    const own=owned(d,p);
    const buttons=itemActions(p,d).map(([key,label],i)=>b(key,label,'',id,i?'studio-text':'studio-primary'));
    R.dialog(p.name,'<div class="rack-detail">'+photo(p)+'<div><b>'+e(own?'Своя річ':cash(p))+'</b><small>'+e(p.shop||p.slotLabel)+'</small>'+(p.hue?'<p>'+e(p.hue)+'</p>':'')+(p.material?'<p>'+e(p.material)+'</p>':'')+(p.url?'<a class="studio-link" target="_blank" rel="noopener noreferrer" href="'+e(p.url)+'">До крамниці</a>':'')+'</div></div>'+toolsLine(buttons));
  }
  async function describeOwn(id,button){
    const ctx=scope(),p=(await load(ctx.profile)).closet.find(it=>it.id===id);
    if(!current(ctx)||!R.modelReady()||!p||!p.image?.startsWith('data:image/jpeg;base64,')||button.disabled)return;
    button.disabled=true;
    try{
      let record;
      if(savedDescription(p)){
        record=await записЗаОписомП(savedDescription(p),{},p.мітки_речі.slot ?? p.мітки_речі.місце,
                                      p.мітки_речі.raw?.photo_kind, p.мітки_речі.raw?.body_evidence);
      }else{
        const img=new Image();img.src=p.image;await img.decode();
        if(!current(ctx)||!button.isConnected)return;
        const photo={ід:'ф1',тип:'image/jpeg',дані:p.image.split(',')[1],ширина:img.naturalWidth,висота:img.naturalHeight};
        const response=await речіЗФотоШаромП([photo],{}, {речі_з_фото:[]},p.name);
        const [it]=response.речі_з_фото;
        if(!it?.опис)throw Error('На фото не вдалося розпізнати цю річ.');
        const step=response.запис?.факти?.find(entry=>entry.ід===it.ід);
        record=it.мітки_речі||{description:it.опис,slot:step?.slot||'unknown',raw:{photo_kind:it.вид,body_evidence:it.body_evidence}};
      }
      await change(d=>{
        const saved=d.closet.find(it=>it.id===id);
        if(saved&&saved.image===p.image)saved.мітки_речі=record;
      },ctx.profile);
      if(current(ctx)&&button.isConnected){
        await item(id);
        R.say(record.code?'Опис та дані речі збережено.':'Зберегла опис. Дані можна оновити без фото.');
      }
    }finally{button.disabled=false;}
  }
  function toolsLine(list){return '<div class="rack-actions">'+list.join('')+'</div>';}
  async function closet(purpose='',ctx=scope()){
    if(!current(ctx))return;
    const ticket=++actionSeq,d=await load(ctx.profile);if(ticket!==actionSeq||!current(ctx))return;
    picker=purpose;
    const head=purpose==='right'?'З мого гардероба':purpose==='anchor'?'Під мою річ':'Мої речі';
    const content=toolsLine([b('rack-new-own','Додати свою річ','плюс','','studio-primary'),b('rack-scan',purpose==='anchor'?'Знайти в каталозі':'Каталог','пошук')])+
      (d.closet.length?'<div class="rack-grid">'+d.closet.map(it=>tile(it,'rack-item',true)).join('')+'</div>':'<p class="rack-empty">У гардеробі ще немає речей.</p>')+
      (purpose==='anchor'?b('take-photo','Додати фото до розмови','камера'):'')+
      toolsLine([future('wardrobe','Виділити речі з фото'),future('closet-search','Пошук у моїх речах')])+
      (previousCloset(d)?b('rack-import','Перенести свої речі з попередньої версії','вішак'):'');
    R.showExtra('wardrobe',head,content,b(purpose==='right'?'buy':purpose==='set'?'compose':'face','Назад','назад'));
  }
  function previousCloset(d){
    let old;
    try{old=JSON.parse(localStorage.getItem('liusterko-mirror-3'));}catch{return null;}
    if(!old?.pid||d.imports?.includes(old.pid))return null;
    const items=(old.closet||[]).filter(it=>it.pid===old.pid&&it.id&&!it.ref&&it.name&&(!it.photo||it.photo.startsWith('photo-')));
    return items.length?{pid:old.pid,items}:null;
  }
  async function importOwn(){
    const ctx=scope(),profile=ctx.profile,old=previousCloset(await load(profile));
    if(!old||!current(ctx))return;
    const use=picker;
    let db;
    if(old.items.some(it=>it.photo)){
      db=await new Promise((resolve,reject)=>{
        const req=indexedDB.open('liusterko-local-photos');
        req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);
      });
    }
    let items;
    try{
      items=await Promise.all(old.items.map(async it=>{
        let image='';
        if(it.photo&&db?.objectStoreNames.contains('images'))image=await new Promise((resolve,reject)=>{
          const req=db.transaction('images').objectStore('images').get(it.photo);
          req.onsuccess=()=>resolve(imageUrl(req.result));req.onerror=()=>reject(req.error);
        });
        return {id:'legacy-'+it.id,name:String(it.name),image,shop:'',price:null,slot:it.slot||'other',slotLabel:catalogOptions[it.slot]||'',color:R.tone(it.color),hue:it.hue||'',url:'',material:''};
      }));
    }finally{db?.close();}
    await change(d=>{
      d.imports ||= [];
      if(d.imports.includes(old.pid))return;
      for(const it of items)if(!d.closet.some(existing=>existing.id===it.id))d.closet.push(it);
      d.imports.push(old.pid);
    },profile);
    if(current(ctx))await closet(use,ctx);
  }
  function formError(field,message){
    field.setCustomValidity(message);
    const form=field.form;
    let note=form.querySelector('[role=alert]');
    if(!note){note=document.createElement('div');note.setAttribute('role','alert');form.append(note);}
    note.textContent=message;
    field.addEventListener('input',()=>{field.setCustomValidity('');note.textContent='';},{once:true});
    field.focus();
  }
  function ownForm(){R.dialog('Своя річ','<form id="rack-own-form"><label>Фото<input type="file" name="image" accept="image/*"></label><div class="rack-sampler" hidden><canvas aria-label="Вибрати відтінок на фото"></canvas><small>Торкнися фото, щоб узяти відтінок.</small></div><label>Назва<input name="name" required maxlength="110" autocomplete="off"></label><label>Вид речі<select name="slot">'+Object.entries(catalogOptions).map(([k,n])=>'<option value="'+k+'">'+n+'</option>').join('')+'</select></label><div class="rack-fields"><label>Барва<input name="hue" maxlength="45"></label><label>Відтінок<input type="color" name="swatch" value="#796e60"><input type="hidden" name="color" value=""></label></div><button class="studio-primary" type="submit">Додати</button></form>');}
  document.addEventListener('input',ev=>{
    if(ev.target.matches('#rack-own-form [name=swatch]'))ev.target.form.elements.color.value=ev.target.value;
  });
  document.addEventListener('change',async ev=>{
    const input=ev.target;if(!input.matches('#rack-own-form [name=image]'))return;
    const box=input.form.querySelector('.rack-sampler'),file=input.files[0];box.hidden=true;
    if(!file)return;
    if(!file.type.startsWith('image/')||file.size>18*1024*1024){
      formError(input,'Обери зображення до 18 МБ.');return;
    }
    const url=URL.createObjectURL(file);
    try{
      const img=new Image();img.src=url;await img.decode();if(input.files[0]!==file||!box.isConnected)return;
      const c=box.querySelector('canvas'),scale=Math.min(1,650/Math.max(img.width,img.height));
      c.width=Math.max(1,Math.round(img.width*scale));c.height=Math.max(1,Math.round(img.height*scale));
      c.getContext('2d',{willReadFrequently:true}).drawImage(img,0,0,c.width,c.height);box.hidden=false;
     }catch(err){
      if(input.files[0]!==file||!box.isConnected)return;
      box.hidden=true;
      console.warn('Фото гардероба не прочиталося',err);
      formError(input,'Фото не прочиталось. Спробуй інше.');
    }finally{URL.revokeObjectURL(url);}
  });
  document.addEventListener('click',ev=>{
    const c=ev.target;if(!c.matches('.rack-sampler canvas'))return;
    const rect=c.getBoundingClientRect(),x=Math.min(c.width-1,Math.max(0,Math.floor((ev.clientX-rect.left)*c.width/rect.width)));
    const y=Math.min(c.height-1,Math.max(0,Math.floor((ev.clientY-rect.top)*c.height/rect.height)));
    const pixel=c.getContext('2d').getImageData(x,y,1,1).data;
    const value='#'+Array.from(pixel.slice(0,3),n=>n.toString(16).padStart(2,'0')).join('');
    const f=c.closest('form');f.elements.swatch.value=f.elements.color.value=value;
  });
  async function localPhoto(file){
    if(!file?.size)return '';if(file.size>18*1024*1024||!file.type.startsWith('image/'))throw Error('Обери зображення до 18 МБ.');
    const ref=URL.createObjectURL(file);try{const img=new Image();img.src=ref;await img.decode();const scale=Math.min(1,1080/Math.max(img.naturalWidth,img.naturalHeight)),c=document.createElement('canvas');
      c.width=Math.max(1,Math.round(img.naturalWidth*scale));c.height=Math.max(1,Math.round(img.naturalHeight*scale));const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);ctx.drawImage(img,0,0,c.width,c.height);return c.toDataURL('image/jpeg',.83);
    }finally{URL.revokeObjectURL(ref);}
  }
  async function addToSet(id,ctx=scope()){
    if(!ctx.profile)return;
    const draft=await load(ctx.profile);
    const p=await lookup(id,ctx.profile);
    if(!p||!current(ctx))return false;
    await change(d=>{
      const list=d.outfit.sets[targetSide(d)];
      if(list.some(x=>x.id===id))throw Error('Ця річ уже є в цьому варіанті.');
      list.push(slim(p));
    },ctx.profile,draft);
    if(current(ctx)){R.close();await compose(ctx);}
  }
  async function compareUse(id,side,ctx){
    const p=await lookup(id,ctx.profile);if(!p||!current(ctx))return;
    await change(d=>{
      const second=side==='right'?'left':'right';
      if(d.compare[second]?.id===id)d.compare[second]=null;
      const own=ctx.screen==='wardrobe'||!!confirmedComparisonOwn(d,p.id,ownComparisonInstance(p));
      d.compare[side]={...slim(own?p:{...p,price:цінаПропозиції(p.price)}),
        comparisonSource:own?'closet':'catalogue',...(p.instanceId?{instanceId:p.instanceId}:{})};
      d.compare.decision=comparisonSide(d,d.compare.left)?.own?'Беру':'';
    },ctx.profile);if(current(ctx))await buy(ctx);}
  function compareHalf(p,side,owned=false){
    const options=side==='left'?b('rack-left',p?'Змінити':'Обрати в каталозі','пошук'):b('rack-right',p?'Змінити':'Обрати річ','плюс');
    return '<section><h2>'+(side==='left'?'У крамниці':'Для порівняння')+'</h2>'+(p?photo(p)+'<h3>'+e(p.name)+'</h3><small>'+e([p.shop||'Моя річ',підписБарвиП(p.hue)].filter(Boolean).join(' · '))+'</small><b>'+e(owned?'Є в гардеробі':cash(p))+'</b>':'<div class="rack-outline">'+ik(side==='left'?'сумка':'вішак',34)+'</div>')+options+'</section>';
  }
  async function buy(ctx=scope()){
    const d=await load(ctx.profile);if(!current(ctx))return;picker='';
    const sides=comparisonSides(d);
    const [left,right]=sides.map(side=>каталожна(d,side?.p)
      ?{...side.p,price:цінаПропозиції(side.p.price)}:side?.p);
    const changes=await Promise.all(sides.map(async side=>side&&(side.own?!side.match:
      каталожна(d,side.p)&&!(await звіритиКаталожнуСторону({...side.p,catalogue_id:side.p.id})).чинна)));
    if(!current(ctx))return;
    shownComparison={profile:ctx.profile,revision:d.revision,sides};
    const taken=sides[0]?.own,decision=taken?'Беру':d.compare.decision==='Відкласти'?'Відкласти':'';
    const own=sides[1]?.own;let note='';
    if(left&&right){
      if(!taken&&own&&!changes[1]&&typeof left.price==='number')note='Своя річ заощадить '+cash(left)+'.';
      else if(!taken&&!own&&typeof left.price==='number'&&typeof right.price==='number'){const diff=left.price-right.price;note=diff>0?'Перша дорожча на '+R.money(diff)+'.':diff<0?'Перша дешевша на '+R.money(-diff)+'.':'Ціна однакова.';}
    }
    const intro='<div class="rack-pair"'+(left&&right?' data-relation="чи"':'')+'>'+compareHalf(left,'left',taken)+compareHalf(right,'right',own)+'</div>';
    let info='';
    if(left&&right)info='<div class="rack-summary">'+(note?'<b>'+e(note)+'</b>':'')+(left.slotLabel&&right.slotLabel?'<span>'+e(left.slotLabel+' · '+right.slotLabel)+'</span>':'')+'</div>';
    changes.forEach((changed,i)=>{if(changed)info+='<p>'+e((i?'Права річ. ':'Ліва річ. ')+
      (sides[i].own?'Порівняння змінилося. Обери актуальні варіанти.':переобрати))+'</p>';});
    if(left){
      const дія=вибір=>JSON.stringify({вибір,id:left.id,url:left.url,price:left.price,hue:left.hue,color:left.color,colour_evidence:доказБарви(left),revision:d.revision});
      const actions=taken?[b('closet','У гардеробі','так')]:changes[0]?[]:[b('rack-decide','Беру','так',дія('Беру'),'studio-primary')];
      if(!taken)actions.push(decision==='Відкласти'?'<span>Відкладено</span>':b('rack-decide','Відкласти','зберегти',дія('Відкласти')));
      if(right&&!taken&&!changes[0])info+='<p>«Беру» додасть ліву річ у гардероб.</p>';
      info+=toolsLine([...actions,b('rack-advice','Спитати стилістку','розмова')]);
    }
    R.showExtra('buy','Купити чи ні?',intro+info,'',left?['Спитати про покупку','Чи варто купити «'+left.name+'»'+(right?', якщо є «'+right.name+'»':'')+'?']:null);
  }
  function compareOptions(){R.dialog('З чим порівняти?','<div class="studio-menu">'+b('rack-compare-own','З моєю річчю','вішак')+b('rack-compare-store','З річчю з каталогу','пошук')+'</div>');}
  function composePart(list,side,d){
    const items=list.map((p,i)=>'<button type="button" class="'+(i===0?'pair-variant-lead':'rack-mini')+'" data-ux="rack-edit" data-value="'+side+'|'+e(p.id)+'">'+photo(p)+'<span><b>'+e(p.name)+'</b><small>'+e(owned(d,p)?'Своя річ':cash(p))+'</small></span></button>').join('');
    const choose=list.length?'<div class="rack-side-total">'+e(receipt(list,d))+'</div>'+b('rack-choose','Обрати цей','',side,'studio-primary'):'';
    return '<section><div class="rack-side-label"><h2>Варіант '+(side+1)+'</h2>'+M.seal(list.map(v=>v.color),false,37)+'</div>'+(items||'<div class="rack-outline">'+ik('вішак')+'</div>')+
      b('rack-add-side','Додати річ','плюс',side)+choose+'</section>';
  }
  async function compose(ctx=scope()){
    const d=await load(ctx.profile);if(!current(ctx))return;
    picker='';replace=null;chosenSide=null;const outfit=d.outfit;
    const grid='<div class="rack-pair rack-sets"'+(outfit.sets.every(items=>items.length)?' data-relation="чи"':'')+'>'+outfit.sets.map((list,i)=>composePart(list,i,d)).join('')+'</div>';
    const acts=outfit.sets.some(x=>x.length)?toolsLine([b('rack-save-outfit','Зберегти образ','зберегти','','studio-primary')]):'';
    R.showExtra('compose',outfit.name||'Мій комплект',grid+acts+future('two','Два образи від стилістки'),b('library','Мої образи','збірка'));
  }
  function details(items,d,side){
    return items.map(p=>{
      const own=owned(d,p),v=side+'|'+p.id;
      const shop=p.url?'<a class="studio-link" href="'+e(safeLink(p.url))+'" target="_blank" rel="noopener noreferrer">До крамниці</a>':'';
      return '<details class="pair-item-details"><summary>'+e(p.name)+'</summary><div class="rack-detail">'+photo(p)+'<div><b>'+e(own?'Моя річ':cash(p))+'</b><small>'+e(p.shop||p.slotLabel)+'</small><p>'+e([p.hue,p.material].filter(Boolean).join(' · '))+'</p>'+shop+'</div></div>'+
        (side!==null?toolsLine([b('rack-replace','Не ця · замінити','оберт',v),b('rack-own-instead','Маю свою','вішак',v)]):'')+'</details>';
    }).join('');
  }
  function shelf(items){return '<div class="pair-piece-shelf" aria-label="Речі образу">'+items.map(p=>'<button type="button" data-ux="rack-item" data-value="'+e(p.id)+'" aria-label="'+e(p.name)+'">'+photo(p)+'</button>').join('')+'</div>';}
  function reverse(record,d){
    return M.seal(record.things.map(t=>t.color),record.worn,76)+'<p><strong>'+e(record.name)+'</strong></p><small>'+e([record.occasion,record.date?new Intl.DateTimeFormat('uk-UA',{day:'numeric',month:'long',year:'numeric'}).format(record.date):''].filter(Boolean).join(' · '))+'</small><p>'+e(receipt(record.things,d))+' до придбання</p>'+(record.worn?'<strong>Вдягала</strong>':'');
  }
  async function chosen(side,ctx=scope()){
    if(![0,1].includes(side))return;
    const d=await load(ctx.profile);if(!current(ctx))return;const list=d.outfit.sets[side];if(!list.length)return compose(ctx);
    chosenSide=side;picker='';
    R.showExtra('manual-look','Варіант '+(side+1),R.pair.relation('<div class="pair-eyebrow">Ти</div>'+R.pair.person(),'','<div class="pair-eyebrow">Комплект</div>'+photo(list[0]),'pair-outfit')+
      shelf(list)+details(list,d,side)+toolsLine([b('rack-save-chosen','Зберегти образ','зберегти',side,'studio-primary'),b('compose','Обидва варіанти')]),b('compose','До варіантів','назад'),['Спитати про цей образ','Як носити разом '+list.map(p=>'«'+p.name+'»').join(', ')+'?']);
  }
  async function editPiece(value){
    const ctx=scope(),p=await lookup(value.slice(value.indexOf('|')+1),ctx.profile);if(!p||!current(ctx))return;
    const side=Number(value.slice(0,value.indexOf('|')));
    R.dialog(p.name,'<div class="rack-detail">'+photo(p)+'<div><b>'+e(cash(p))+'</b><p>'+e(p.shop)+'</p></div></div>'+toolsLine([b('rack-replace','Замінити','оберт',value,'studio-primary'),b('rack-drop','Прибрати з варіанта '+(side+1),'',value)]));
  }
  let replace=null;
  // І вибір комплекту, і вибір джерела задають той самий варіант для наступної речі.
  async function selectSide(side,ctx){
    if(![0,1].includes(side)||!current(ctx))return false;
    const draft=await load(ctx.profile);
    if(!current(ctx))return false;
    if(targetSide(draft)!==side)await change(d=>{d.outfit.side=side;},ctx.profile,draft);
    return current(ctx);
  }
  async function setPicker(side,old='',ctx=scope(),source=''){
    const back=chosenSide;
    if(!await selectSide(side,ctx))return false;
    replace=old?{side,id:old,profile:ctx.profile,back}:null;
    if(source==='closet')return closet('set',ctx);
    if(source==='catalog')return searchPage('set');
    R.dialog('Річ до образу','<div class="studio-menu">'+b('rack-set-store','З каталогу','пошук')+b('rack-set-own','З гардероба','вішак')+'</div>');
  }
  async function chooseSetItem(id){
    const ctx=scope(),pending=replace;
    if(picker!=='set'||!pending)return addToSet(id,ctx);
    if(pending.profile!==ctx.profile)return;
    const p=await lookup(id,ctx.profile),d=await load(ctx.profile);if(!p||pending!==replace||!current(ctx))return;
    const list=pending.native||d.outfit.sets[pending.side];
    const old=list.find(it=>it.id===pending.id);if(!old)return compose();
    if(id===old.id||list.some(it=>it.id===id))throw Error('Ця річ уже є в цьому варіанті.');
    pending.candidate=slim(p);picker='';
    const half=(label,p)=>'<div class="pair-eyebrow">'+label+'</div>'+photo(p)+'<strong>'+e(p.name)+'</strong><small>'+e(owned(d,p)?'Моя річ':cash(p))+'</small>';
    R.showExtra('replacement','Замінити річ?',R.pair.relation(half('Була',old),'→',half('Натомість',p),'pair-replacement')+
      toolsLine([b('rack-accept-replacement','Взяти цю','так','','studio-primary'),b('rack-keep-piece','Залишити попередню'),b('rack-another','Ще варіант','оберт')]),b('rack-keep-piece','Назад','назад'),['Спитати про заміну','Чи підійде «'+p.name+'» замість «'+old.name+'»?']);
  }
  async function finishReplacement(accept){
    const ctx=scope(),old=replace;if(!old||old.profile!==ctx.profile)return;
    if(accept){await change(d=>{
      if(old.native){
        if(JSON.stringify(d.outfit)!==old.draft)throw Error('Комплект змінився. Обери заміну ще раз.');
        d.outfit={...blank().outfit,sets:[old.native,d.outfit.sets[1]]};
      }
      const list=d.outfit.sets[old.side],idx=list.findIndex(it=>it.id===old.id);
      if(idx<0||!old.candidate||list.some(it=>it.id===old.candidate.id))throw Error('Комплект змінився. Обери заміну ще раз.');
      list[idx]=old.candidate;
    },old.profile);}
    if(!current(ctx)||old!==replace)return;
    if(!accept&&pendingCard?.replacement===old)finishCard(pendingCard,false,true);
    replace=null;
    if(old.native&&!accept){R.route('образи');return;}
    return [0,1].includes(old.back)?chosen(old.side,ctx):compose(ctx);
  }
  const saveTargets=new WeakMap();
  async function saveForm(selected){
    const ctx=scope(),d=await load(ctx.profile);if(!current(ctx))return;
    const s=d.outfit,side=[0,1].includes(selected)?selected:targetSide(d);
    let choices=s.sets.map((z,i)=>z.length?'<label><input type="radio" name="side" value="'+i+'" '+(side===i||!s.sets[side].length?'checked':'')+'>Варіант '+(i+1)+'</label>':'').join('');
    R.dialog('Зберегти образ','<form id="rack-save-form"><label>Назва<input name="name" maxlength="90" value="'+e(s.name)+'" required></label><div class="rack-which">'+choices+'</div><button class="studio-primary">Зберегти</button></form>');
    saveTargets.set($('rack-save-form'),{ctx,d});
  }
  function library(){
    const p=R.activeProfile(),el=$('mirror-saved-manual');if(!p||!el)return;
    load(p).then(d=>{
      if(p!==R.activeProfile()||!el.isConnected)return;
      const nativeCount=БІБЛІОТЕКА_П.плитки.length,emptyShelf=БІБЛІОТЕКА_П.стан==='порожньо'&&!nativeCount&&!d.saved.length;
      const signature=JSON.stringify([p,M.get(),nativeCount,emptyShelf,d.saved.map(r=>[r.id,r.name,r.worn,r.things.map(t=>[t.id,t.color]),receipt(r.things,d)])]);
      if(el.dataset.revision!==signature){
        const cards=d.saved.map(v=>'<button type="button" class="rack-saved-card" data-ux="rack-saved" data-value="'+e(v.id)+'">'+M.seal(v.things.map(t=>t.color),v.worn,77)+'<span><b>'+e(v.name)+'</b><small>'+e(v.worn?'Вдягала':receipt(v.things,d))+'</small></span></button>');
        const start=emptyShelf?'<button type="button" class="rack-first-look" data-ux="compose"><span class="rack-first-print" aria-hidden="true">'+Hand.art(M.get(),'welcome')+'</span><span>Зібрати перший образ '+ik('рух',18)+'</span></button>':toolsLine([b('compose','Зібрати вручну','плюс','','studio-primary')]);
        el.innerHTML=start+toolsLine([b('cases','Мої нагоди','зберегти'),b('closet','Мої речі','вішак')])+(cards.length?'<div class="rack-saved">'+cards.join('')+'</div>':'');
        el.dataset.revision=signature;
      }
      const empty=$('біб-стан');
      if(empty)empty.hidden=БІБЛІОТЕКА_П.стан==='порожньо'&&(emptyShelf||d.saved.length>0);
    }).catch(()=>{el.textContent='Пам’ять браузера недоступна.';});
  }
  let editConfirmation=null;
  async function editSaved(id,ctx,expectedDraft){
    if(!ctx.profile)return;
    if(expectedDraft===undefined){
      // Інша вкладка може змінити чернетку після того, як load() заповнив кеш.
      const state=await читатиКв(key(ctx.profile));
      const outfit=state?.version===1?state.outfit:blank().outfit;
      expectedDraft=JSON.stringify(outfit);
      if(outfit.sets.some(list=>list.length)){
        if(!current(ctx))return;
        const token=makeId();
        editConfirmation={id,ctx,token,expectedDraft};
        R.dialog('Замінити чернетку комплекту?',toolsLine([b('rack-confirm-edit','Замінити','',token,'studio-primary'),b('close-sheet','Залишити чернетку')]));
        return;
      }
    }
    await change(d=>{
      const record=d.saved.find(v=>v.id===id);
      if(!record)return;
      if(JSON.stringify(d.outfit)!==expectedDraft)throw Error('Чернетка змінилася. Відкрий редагування ще раз, щоб підтвердити заміну.');
      d.outfit={name:record.name,id:record.id,editSide:0,side:0,sets:[record.things.map(thing=>({...thing})),[]]};
    },ctx.profile);
    if(current(ctx))await compose(ctx);
  }
  // Простір ідентифікаторів ручних образів не перетинається з ключами «прогін#номер».
  async function manualLooks(){
    const profile=R.activeProfile();
    if(!profile)return [];
    const d=cache.get(profile)||await читатиКв(key(profile));
    if(profile!==R.activeProfile()||d?.version!==1)return [];
    return d.saved.map(v=>({ід:'manual:'+v.id,назва:v.name,вдягала:!!v.worn,
      відкрито:R.currentExtra()==='saved'&&selectedRecord===v.id}));
  }
  async function openManual(id){
    const ctx=scope();
    const record=(await manualLooks()).find(v=>v.ід===id);
    if(!record||!current(ctx))return null;
    await saved(id.slice('manual:'.length),ctx);
    return R.activeProfile()===ctx.profile&&R.currentExtra()==='saved'&&'manual:'+selectedRecord===id?record:null;
  }
  async function saved(id,ctx=scope()){
    const d=await load(ctx.profile);if(!current(ctx))return;
    const v=d.saved.find(r=>r.id===id);if(!v)return;selectedRecord=id;picker='';
    const first=v.things.find(t=>imageUrl(t.image))||v.things[0];
    R.showExtra('saved',v.name,R.pair.relation('<div class="pair-eyebrow">Образ</div>'+(first?photo(first):''),'','<div class="pair-eyebrow">Зворот</div>'+reverse(v,d),'pair-record')+
      shelf(v.things)+details(v.things,d,null)+toolsLine([b('rack-worn',v.worn?'Зняти позначку «Вдягала»':'Позначити «Вдягала»','так',v.id),b('rack-edit-saved','Редагувати','',v.id)]),b('library','Мої образи','назад'),['Спитати про збережений образ','Що можна змінити в образі «'+v.name+'» з речами '+v.things.map(p=>'«'+p.name+'»').join(', ')+'?']);
  }
  async function звіритиКаталожнуСторону({catalogue_id:id,url,price,hue,color,catalogue_colour_label,colour_evidence}){
    const товар=await I.get(id).catch(()=>null);
    const changed=!!товар&&(товар.id!==id||safeLink(товар.url)!==safeLink(url)||!таСамаЦіна(товар.price,price)||
      товар.available===false||!таСамаБарва(colour_evidence,доказБарви(товар))||
      (hue!==undefined&&hue!==colour_evidence[0])||
      (color!==undefined&&color!==R.tone(colour_evidence[1]))||
      (catalogue_colour_label!==undefined&&catalogue_colour_label!==підписБарвиП(colour_evidence[0])));
    return {чинна:!!товар&&!changed, limitation:changed?'catalogue_variant_changed':
      товар?.inEngine===false||!товар?'not_in_catalogue':undefined};
  }
  function liveOwn(d,p){
    const current=confirmedComparisonOwn(d,p.own_id,p.own_instance);
    return current&&current.name===p.name&&
      JSON.stringify(current.мітки_речі)===JSON.stringify(p.record);
  }
  async function звіритиПару(пара,дані){
    const перевірки=await Promise.all(Object.entries(пара).map(async ([бік,р])=>{
      if(р?.owned===true)return liveOwn(дані,р)?[бік,р]:null;
      if(!р?.catalogue_id||!даніБарви(р.colour_evidence)||
        р.catalogue_colour_label!==підписБарвиП(р.colour_evidence[0]))return null;
      const {чинна,limitation}=await звіритиКаталожнуСторону(р);
      return чинна?[бік,{...р,price:цінаПропозиції(р.price),limitation}]:null;
    }));
    return перевірки.every(Boolean)?Object.fromEntries(перевірки):null;
  }
  // Читаємо чинну редакцію до і після асинхронної перевірки крамниці.
  async function checkedComparison(profile,pair,alive){
    if(!alive())return null;
    const before=await читатиКв(key(profile));
    if(before?.version!==1||!alive(before))return null;
    const checked=await звіритиПару(pair,before);
    if(!checked||!alive())return null;
    const after=await читатиКв(key(profile));
    return after?.version===1&&after.revision===before.revision&&alive(after)&&
      Object.values(checked).every(p=>!p.owned||liveOwn(after,p))?{variants:checked,revision:after.revision}:null;
  }
  async function repeatComparison(репліка){
    const профіль=R.activeProfile(), ввід=ВВІД_РОЗМОВИ_П;
    const пара=репліка.порівняння;
    if(!профіль||!пара||!ЧАТ_П.includes(репліка))return;
    const чинне=()=>профіль===R.activeProfile()&&ЧАТ_П.includes(репліка)&&ввід===ВВІД_РОЗМОВИ_П;
    const актуальна=await checkedComparison(профіль,пара,чинне);
    if(!чинне())return;
    if(!актуальна){написРозмовиП('застаріле_порівняння');return;}
    R.startWords(репліка.текст);
    додатиПорівнянняП(актуальна.variants,()=>checkedComparison(профіль,пара,
      d=>чинне()&&(!d||d.revision===актуальна.revision)));
  }

  const registrations={
    'rack-found':()=>showFound(),catalog:()=>searchPage(),anchor:()=>closet('anchor'),buy:()=>buy(),closet:()=>closet(),compose:()=>compose(),
    'rack-scan':()=>searchPage(picker||''),'rack-more':()=>find(true),'rack-retry':()=>find(false),'rack-item':item,'rack-new-own':ownForm,'rack-import':importOwn,'rack-describe':describeOwn,
    'rack-use':id=>compareUse(id,picker==='right'?'right':'left',scope()),
    'rack-candidate':async id=>{
      const ctx=scope(),d=await load(ctx.profile);
      if(current(ctx))return compareUse(id,d.closet.some(it=>it.id===id)?'right':'left',ctx);
    },
    'rack-left':()=>searchPage('left'),'rack-right':compareOptions,'rack-compare-own':()=>closet('right'),'rack-compare-store':()=>searchPage('right'),
    'rack-decide':async значення=>{
      const ctx=scope(), показано=JSON.parse(значення), v=показано.вибір;
      if(v==='Беру'&&(показано.url||показано.id.includes('@')||показано.colour_evidence)){
        const {чинна}=await звіритиКаталожнуСторону({...показано,catalogue_id:показано.id});
        if(!current(ctx))return false;
        if(!чинна)
          throw Object.assign(Error('Вибери ліву річ у каталозі ще раз, щоб підтвердити її актуальні дані.'),{stale:true});
      }
      await change(d=>{
        const {left}=d.compare;
        if(d.revision!==показано.revision||left?.id!==показано.id||left?.url!==показано.url||!таСамаЦіна(left?.price,показано.price)||left?.hue!==показано.hue||left?.color!==показано.color||JSON.stringify(доказБарви(left))!==JSON.stringify(показано.colour_evidence))
          throw Object.assign(Error('Покупка змінилася. Відкрий її ще раз.'),{stale:true});
        const p=d.compare.left;
        if(!p||comparisonSide(d,p).own||d.closet.some(q=>q.id===p.id)||!['Беру','Відкласти'].includes(v))throw Error('Перевір вибір покупки.');
        if(v==='Беру'){
          const {comparisonSource,...piece}=p;
          d.closet.unshift(каталожна(d,p)?{...piece,price:цінаПропозиції(p.price)}:piece);
        }
        d.compare.decision=v;
      },ctx.profile);
      if(current(ctx))await buy(ctx);
    },
    'rack-advice':async()=>{
      const ctx=scope(), shown=shownComparison, ввід=ВВІД_РОЗМОВИ_П;
      if(ctx.screen!=='buy'||shown?.profile!==ctx.profile)return false;
      const [left,right]=shown.sides.map(side=>side?.p);
      if(!left)return false;
      const signatures=shown.sides.map(sideSignature);
      const stillHere=()=>current(ctx)&&shown===shownComparison&&ввід===ВВІД_РОЗМОВИ_П;
      const alive=d=>ctx.profile===R.activeProfile()&&ввід===ВВІД_РОЗМОВИ_П&&(!d||
        d.revision===shown.revision&&d.compare&&comparisonSides(d).every((side,i)=>sideSignature(side)===signatures[i]));
      const pair=Object.fromEntries(shown.sides.flatMap((side,i)=>{
        if(!side)return [];
        const {p,own,signature}=side;
        return [[i?'right':'left',{name:p.name,owned:own,price:own?null:цінаПропозиції(p.price),
          ...(own?{record:p.мітки_речі,own_id:p.id,own_instance:signature}:
            {shop:p.shop,catalogue_id:p.id,url:safeLink(p.url),
              colour_evidence:доказБарви(p),catalogue_colour_label:підписБарвиП(p.hue)})}]];
      }));
      const звірити=()=>checkedComparison(ctx.profile,pair,alive);
      const visible=shown.sides.every(side=>{
        if(!side||side.own)return true;
        const {p}=side,evidence=доказБарви(p);
        return даніБарви(evidence)&&(p.hue??'')===evidence[0]&&R.tone(p.color)===R.tone(evidence[1]);
      });
      const актуальна=visible&&await звірити();
      if(!stillHere())return false;
      if(!актуальна){написРозмовиП('застаріле_порівняння');return false;}
      R.startWords('Чи варто купити «'+left.name+'»'+(!shown.sides[0].own&&цінаПропозиції(left.price)!==null?' за '+cash(left):'')+
        (right?', якщо маю на вибір «'+right.name+'»':'')+'?');
      додатиПорівнянняП(актуальна.variants,звірити);
    },
    'rack-own':async id=>{const ctx=scope(),use=picker;if(!ctx.profile)return;
      const p=await lookup(id,ctx.profile);if(!p)return;
      await change(d=>{if(!d.closet.some(q=>q.id===id))d.closet.unshift(slim(p));},ctx.profile);
      if(!current(ctx))return;
      R.close();
      if(ctx.screen==='wardrobe')await closet(use,ctx);
      else if(ctx.screen==='manual-look')await chosen(chosenSide,ctx);
      else if(ctx.screen==='saved')await saved(selectedRecord,ctx);
      else R.say('Річ у гардеробі.');},
    'rack-remove-own':id=>{
      const item=cache.get(R.activeProfile())?.closet.find(v=>v.id===id);
      if(!item)return false;
      R.dialog('Прибрати річ із гардероба?','<p>'+e(item.name)+'</p>'+toolsLine([
        b('rack-delete-own','Прибрати','',id,'studio-primary'),b('close-sheet','Залишити')]));
    },
    'rack-delete-own':async id=>{const ctx=scope(),use=picker;await change(d=>{d.closet=d.closet.filter(q=>q.id!==id);
      if(d.compare.left?.id===id)d.compare.decision='';
      if(d.compare.right?.id===id&&!d.compare.right.shop)d.compare.right=null;},ctx.profile);if(current(ctx))await closet(use,ctx);},
    'rack-anchor':async id=>{const ctx=scope(),p=await lookup(id,ctx.profile);if(!p||!current(ctx))return;
      await change(d=>{d.outfit.sets.forEach(list=>{if(!list.some(q=>q.id===id))list.unshift(slim(p));});},ctx.profile);
      if(current(ctx))await compose(ctx);},
    'rack-add-side':side=>setPicker(Number(side)), 'rack-set-store':()=>searchPage('set'),'rack-set-own':()=>closet('set'),'rack-add':chooseSetItem,'rack-edit':editPiece,
    'rack-choose':async v=>{const ctx=scope(),side=Number(v);if(await selectSide(side,ctx))return chosen(side,ctx);},'rack-save-chosen':v=>saveForm(Number(v)),
    'rack-another':()=>{
      leaveReplacement();
      return replace?.native?closet('set'):replace&&setPicker(replace.side,replace.id);
    },'rack-accept-replacement':()=>finishReplacement(true),'rack-keep-piece':()=>finishReplacement(false),
    'rack-own-instead':async v=>{const ctx=scope(),i=v.indexOf('|');return setPicker(Number(v.slice(0,i)),v.slice(i+1),ctx,'closet');},
    'rack-replace':v=>{const j=v.indexOf('|');return setPicker(Number(v.slice(0,j)),v.slice(j+1));},
    'rack-drop':async v=>{const ctx=scope(),j=v.indexOf('|'),side=Number(v.slice(0,j)),id=v.slice(j+1);await change(d=>{d.outfit.sets[side]=d.outfit.sets[side].filter(p=>p.id!==id);
      if(!d.outfit.sets[side].length&&side===(d.outfit.editSide??0)){
        d.outfit.id='';d.outfit.name='';delete d.outfit.editSide;
      }},ctx.profile);if(current(ctx))await compose(ctx);},
    'rack-save-outfit':saveForm,'rack-saved':id=>saved(id),
    'rack-worn':async id=>{const ctx=scope();await change(d=>{const r=d.saved.find(v=>v.id===id);if(r)r.worn=!r.worn;},ctx.profile);if(current(ctx))await saved(id,ctx);},
    'rack-edit-saved':id=>{editConfirmation=null;return editSaved(id,scope());},
    'rack-confirm-edit':token=>{const pending=editConfirmation;
      if(!pending||pending.token!==token||!current(pending.ctx))return;
      editConfirmation=null;return editSaved(pending.id,pending.ctx,pending.expectedDraft);}
  };
  Object.entries(registrations).forEach(([name,fn])=>set(name,fn));
  document.addEventListener('submit',ev=>{
    if(!['rack-own-form','rack-save-form'].includes(ev.target.id))return;ev.preventDefault();const form=ev.target,fd=new FormData(form),ctx=scope(),pid=ctx.profile,use=picker,occasion=R.pair.occasionLabel();
    const name=String(fd.get('name')).trim();
    if(!name){formError(form.elements.namedItem('name'),'Введи назву.');return;}
    const submit=form.querySelector('button[type=submit],button:not([type])');if(submit)submit.disabled=true;
    once(async()=>{
      if(form.id==='rack-own-form'){
        let image;
        try{image=await localPhoto(fd.get('image'));}
        catch(err){
          console.warn('Фото гардероба не прочиталося',err);
          if(current(ctx)&&form.isConnected)formError(form.elements.image,'Фото не прочиталось. Спробуй інше.');
          return;
        }
        if(!current(ctx)||!form.isConnected||!$('mirror-sheet').open)return;
        const p={id:'own-'+makeId(),name,image,shop:'',price:null,slot:fd.get('slot'),slotLabel:catalogOptions[fd.get('slot')],color:fd.get('color'),hue:String(fd.get('hue')||'').trim(),url:'',material:''};
        await change(d=>d.closet.unshift(p),pid);if(!current(ctx))return;await closet(use,ctx);return;}
      const target=saveTargets.get(form);
      if(!target||!current(target.ctx))return;
      const side=Number(fd.get('side'));if(![0,1].includes(side))return;
      await change(d=>{const things=d.outfit.sets[side];if(!things.length)throw Error('Спершу додай річ до образу.');
        const old=(d.outfit.editSide??0)===side?d.saved.find(v=>v.id===d.outfit.id):null,entry={id:old?.id||makeId(),name,things:[...things],worn:old?.worn||false,date:old?.date||Date.now(),occasion:old?.occasion||occasion};if(old)Object.assign(old,entry);else d.saved.unshift(entry);
        d.outfit.sets[side]=[];d.outfit.side=1-side;
        if(old||!d.outfit.sets[1-side].length){d.outfit.name='';d.outfit.id='';}
      },pid,target.d);
      if(current(ctx)){R.route('бібліотека');library();}
    })().finally(()=>{if(submit?.isConnected)submit.disabled=false;});
  });
  function repaintArtwork(){if(R.currentExtra()==='compose')compose();else if(R.currentExtra()==='manual-look')chosen(chosenSide);else if(R.currentExtra()==='saved'&&selectedRecord)saved(selectedRecord);else if(режимЕкрана()==='бібліотека')library();}
  function nativeWorn(id){
    const p=R.activeProfile();
    if(p&&!cache.has(p)&&!handles.has(p))load(p).then(()=>{if(R.activeProfile()===p)R.refresh();}).catch(()=>{});
    return !!cache.get(p)?.wornCards?.includes(id);
  }
  async function toggleNativeWorn(id){
    const profile=R.activeProfile();
    if(!id||typeof П==='undefined'||!П?.картки?.some((_,i)=>ключЗаписуОбразуП(П)+'#'+i===id))return;
    await change(d=>{const ids=new Set(d.wornCards||[]);if(ids.has(id))ids.delete(id);else ids.add(id);d.wornCards=[...ids];},profile);
  }
  // Переносимо образ стилістки в ручний комплект лише після вибору й прийняття заміни.
  async function substituteNative(value){
    const [pos,j]=value.split('|').map(Number),card=typeof П!=='undefined'&&П?.картки?.[pos];
    if(!card?.речі?.[j]||режимЕкрана()!=='образи')return false;
    const ctx=scope(),d=await load(ctx.profile);
    if(!current(ctx)||card!==П?.картки?.[pos]||document.documentElement.dataset.pairLooks==='blind')return false;
    const native=речіДляПоказуП(card).map((p,i)=>slim({
      id:p.id||'piece-'+i,name:p.назва||'Річ',price:p.ціна,shop:p.id?.includes('@')?крамниця(p.id):'',
      slot:p.слот,owned:p.власна,image:кадриРечі(p)[0]||'',color:p.hex,url:p.урл}));
    replace={side:0,id:native[j].id,profile:ctx.profile,back:0,native,draft:JSON.stringify(d.outfit)};
    if(d.outfit.sets[0].length){
      replace.token=makeId();
      R.dialog('Замінити перший ручний варіант?',toolsLine([
        b('rack-copy-native','Обрати заміну','',replace.token,'studio-primary'),b('close-sheet','Залишити чернетку')]));
      return;
    }
    return closet('set',ctx);
  }
  set('rack-copy-native',token=>{
    if(replace?.token===token&&replace.profile===R.activeProfile()){
      delete replace.token;
      return closet('set');
    }
  });
  // Кожен ід живе один хід. Назва кнопки, номер варіанта й річ походять з екрана,
  // ані назву обробника, ані аргумент для нього з відповіді моделі не беремо.
  const offered=new Map();
  let ticket=0;
  const controls=new Set([
    'rack-import','rack-scan','rack-more','rack-retry','rack-new-own','rack-left','rack-right','rack-decide',
    'rack-add-side','rack-choose','rack-save-chosen','rack-save-outfit','rack-saved','rack-worn',
    'rack-replace','rack-own-instead','rack-edit-saved','rack-another','rack-keep-piece'
  ]);
  function surface(){
    if(!R.available()||$('mirror-sheet').open||Екран.стан.аркуш)return null;
    if(R.currentExtra())return $('mirror-extras');
    if(режимЕкрана()==='бібліотека'&&!R.pair.blindShelf())return $('mirror-saved-manual');
    if(режимЕкрана()==='образи')return $('е-образи');
    if(режимЕкрана()==='оцінка')return $('е-оцінка');
    if(режимЕкрана()==='профіль'&&$('журнал').open)return $('журнал');
    if(режимЕкрана()==='сценарій'){
      const page=екранЖінки();
      if(page==='understood')return $('pair-scene');
      if(page==='occasion')return $('mirror-occasions');
    }
    return null;
  }
  async function chatActions(words=''){
    offered.clear();
    const ctx=scope(),host=surface(),turn=++ticket;
    if(!ctx.profile||!host)return [];
    const native=!ctx.screen&&['образи','оцінка','сценарій','профіль'].includes(ctx.mode);
    const card=native&&ctx.mode==='образи'&&П?.картки?.[Екран.стан.образ.поз];
    let d;
    try{if(!native||card)d=await load(ctx.profile);}catch{return 'rack_actions_unreadable';}
    if(!current(ctx)||host!==surface()||turn!==ticket)return [];
    const menu=[];
    function offer(button,action,value,label,run,kind,valid){
      const ід=turn+'-'+(menu.length+1);
      const назва=label.trim();
      menu.push({ід,назва});
      offered.set(ід,{ctx,d,host,button,action,назва,value,card,kind,valid,run:run||(()=>registrations[action](value))});
    }
    if(native){
      R.pair.controls(host,(el,name,run,kind,valid)=>offer(el,'screen','',name,run,kind,valid));
      if(!card)return menu;
    }
    if(ctx.screen==='catalog'&&words.trim()){
      offer($('rack-query'),'rack-search','','Шукати в каталозі за цим повідомленням',()=>search(words));
    }
    function sources(button,value,label){
      const side=Number(value[0]),old=value.slice(2);
      for(const [source,from] of [['closet','з гардероба'],['catalog','з каталогу']]){
        offer(button,'rack-source',value,label+' · '+from,()=>setPicker(side,old,ctx,source));
      }
    }
    const items=new Map([...d.closet,...d.outfit.sets.flat(),
      ...(ctx.screen==='saved'?d.saved.find(v=>v.id===selectedRecord)?.things||[]:[]),
      ...(['found','catalog'].includes(ctx.screen)?shown:[])].map(p=>[p.id,p]));
    for(const button of host.querySelectorAll('button[data-ux]:not(:disabled)')){
      const {ux:key,value=''}=button.dataset;
      if(button.closest('[hidden]'))continue;
      if(key==='take-photo'||key==='rack-advice'){
        const label=key==='take-photo'?'Підготувати питання про мою річ із фото':'Підготувати питання про покупку';
        offer(button,key,value,label,async()=>{
          if(key==='take-photo')R.startWords('Збери образ під мою річ.');
          else return (await registrations[key]())!==false&&!!чернеткаПорівнянняП();
          return !!$('чат-поле').value.trim();
        },'чернетка');
      }else if(key==='rack-item'){
        const p=items.get(value);if(!p)continue;
        const title=[ctx.screen==='found'?'Варіант '+(shown.findIndex(it=>it.id===value)+1):'',p.name,p.shop,p.hue,owned(d,p)?'Моя річ':cash(p)].filter(Boolean).join(' · ');
        offer(button,key,value,'Переглянути · '+title);
        for(const [action,label] of itemActions(p,d)){
          // Надсилання фото потребує окремого дотику на картці.
          if(action==='rack-describe')offer(button,'rack-item',value,'Відкрити картку для опису · '+title);
          else offer(button,action,value,label+' · '+title);
        }
      }else if(key==='rack-edit'){
        const side=Number(value[0]),p=d.outfit.sets[side]?.find(it=>it.id===value.slice(2));
        if(!p)continue;
        const title=' · Варіант '+(side+1)+' · '+p.name;
        offer(button,key,value,'Переглянути'+title);
        sources(button,value,'Замінити'+title);
        offer(button,'rack-drop',value,'Прибрати з комплекту'+title);
      }else if(controls.has(key)){
        let label=button.textContent.trim();
        if(['rack-add-side','rack-choose','rack-save-chosen'].includes(key))label+=' · Варіант '+(Number(value)+1);
        if(key==='rack-replace'||key==='rack-own-instead')label+=' · '+(items.get(value.slice(2))?.name||'');
        if(key==='rack-left')label+=' · У крамниці';
        if(key==='rack-right')label+=' · Для порівняння';
        if(key==='rack-decide')label+=' · '+d.compare.left.name+' · '+cash(d.compare.left);
        if(key==='rack-saved')label='Відкрити образ · '+d.saved.find(v=>v.id===value)?.name;
        if(key==='rack-worn'||key==='rack-edit-saved')label+=' · '+d.saved.find(v=>v.id===value)?.name;
        if(key==='rack-add-side'||key==='rack-replace')sources(button,value,label);
        else offer(button,key,value,label);
        if(key==='rack-right'){
          offer(button,'rack-compare-own','','Порівняти з моєю річчю');
          offer(button,'rack-compare-store','','Порівняти з річчю з каталогу');
        }
      }else if(['pair-piece','pair-reverse','pair-worn'].includes(key)){
        const label=key==='pair-piece'?'Переглянути · '+button.getAttribute('aria-label'):button.textContent;
        if(key==='pair-worn')offer(button,key,value,label,async()=>{await toggleNativeWorn(value);R.refresh();});
        else offer(button,key,value,label,()=>R.pair.handlers[key](value));
        if(key==='pair-piece'&&document.documentElement.dataset.pairLooks==='product')
          offer(button,'pair-own-piece',value,'Маю свою замість · '+button.getAttribute('aria-label'),()=>substituteNative(value));
      }
    }
    return menu;
  }
  async function runAction(id){
    const op=offered.get(id);
    offered.clear();
    if(!op||!current(op.ctx)||op.host!==surface()||!op.host.contains(op.button)||op.button.disabled||op.button.closest('[hidden]')||
       (op.d&&op.d!==cache.get(op.ctx.profile))||
       (op.card&&op.card!==П?.картки?.[Екран.стан.образ.поз])||(op.valid&&!op.valid()))return null;
    try{
      const outcome=await op.run();
      if(outcome===false||(op.kind!==undefined&&!outcome))return null;
    }catch(err){
      if(err.stale)reportFailure(op.ctx,err);
      throw err;
    }
    if(op.ctx.profile!==R.activeProfile())return null;
    if(op.kind!==undefined)return {done:true,name:op.назва,...(op.kind?{[op.kind]:true}:{})};
    const sheet=$('mirror-sheet').open;
    const after=cache.get(op.ctx.profile);
    if(!sheet&&after===op.d&&current(op.ctx)&&op.host.contains(op.button)
      &&!['pair-reverse','rack-search','rack-more','rack-retry'].includes(op.action))return null;
    if(['rack-retry','rack-more'].includes(op.action)&&$('rack-results')?.querySelector('[data-ux="rack-retry"]'))return null;
    const pending=sheet&&$('mirror-sheet-content').querySelector('[data-ux="rack-delete-own"],[data-ux="rack-confirm-edit"],[data-ux="rack-copy-native"]');
    const form=sheet&&!!$('mirror-sheet-content').querySelector('form');
    const review=R.currentExtra()==='replacement'&&op.action==='rack-add';
    const result={done:!pending&&!review,name:op.назва,...(form?{форма:true}:{})};
    if(op.action==='pair-own-piece')result.вибір_заміни=true;
    if(pending||review){
      result.чекає_підтвердження=true;
      pendingCard={result,live:живийХідП(),modal:!!pending,replacement:review?replace:null,
        button:review?$('mirror-extras').querySelector('[data-ux="rack-accept-replacement"]'):pending,
        accept:review?'rack-accept-replacement':pending.dataset.ux};
    }
    return result;
  }
  window.Rack={repeatComparison,found,showFound,leaveReplacement,manualLooks,openManual,purpose:()=>picker,resetScreen,chatActions,runAction,library,repaintArtwork,nativeWorn,toggleNativeWorn:once(toggleNativeWorn),substituteNative:once(substituteNative)};

})();
