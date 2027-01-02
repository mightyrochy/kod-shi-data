"use strict";
(() => {
  const R=window.MirrorRoom,M=window.MirrorMaterial,I=window.MirrorIndex;
  const e=R.escape,b=R.button,ik=R.ik,$=id=>document.getElementById(id);
  const catalogOptions={top:'Верх',bottom:'Низ',dress:'Сукня',coat:'Верхній шар',shoes:'Взуття',bag:'Сумка',jewels:'Прикраси',other:'Інше'};
  // Її слово про свою річ: `fit:'no'` — не сидить, `wear` — що з нею сталося, `said` — що запис каже не так: `colour` —
  // колір її словом, `record` — інші відповіді запису. Мовчить — не знаємо, і поля нема. Сам запис і дані крамниці
  // лишаються, як були: її слово накладає ядро (`річ_гардероба._виправлена`), тож новий опис з фото його не стирає.
  const WEAR={pilling:'Катишки',stretched:'Витягнулось',worn_heels:'Стоптані підбори',scuffed:'Потертості'};
  const wearOf=slot=>({shoes:['worn_heels','scuffed'],bag:['scuffed'],jewels:[],other:['pilling','stretched','scuffed']})[slot]||['pilling','stretched'];
  const herWord=p=>({...(p.fit==='no'?{fit:'no'}:{}),...(p.wear?.length?{wear:[...p.wear]}:{}),...(p.said?{said:p.said}:{})});
  const hueOf=p=>p.said?.colour||p.hue||'';
  // Записати її слово: сказане замінює давніше, про що не казала — лишається. Слідів, яких у такої речі не буває, не пишемо.
  function setHerWord(p,{fit,wear,colour,record}){
    if(fit==='no')p.fit='no';else if(fit==='yes')delete p.fit;
    if(colour)p.said={...p.said,colour};else if(colour===''){p.hue='';if(p.said)delete p.said.colour;}
    if(record)p.said={...p.said,record:{...p.said?.record,...record}};
    if(!wear)return;
    const signs=wearOf(p.slot).filter(k=>wear.includes(k));
    if(signs.length)p.wear=signs;else delete p.wear;
  }
  const herWordLine=p=>[p.fit==='no'?'Не сидить':'',...(p.wear||[]).map(k=>WEAR[k])].filter(Boolean).join(' · ');
  /* Щоб додати річ, досить фото: чого вона не сказала (`unsaid` — 'name', 'slot'), те дає запис (`own-record.js`), а вона
     потім править. Копії речі в чернетці, порівнянні й збережених образах звуться так само. */
  const NAMELESS='Нова річ';
  const PLACE_KIND={верх:'top',низ:'bottom',сукня:'dress',верхній_шар:'coat',взуття:'shoes',сумка:'bag',
    сережки:'jewels',кольє:'jewels',браслет:'jewels',каблучка:'jewels',брошка:'jewels',
    костюмний_жилет:'top',запонки:'jewels',затискач_краватки:'jewels'};
  function describe(d,p,said){
    Object.assign(p,said);
    for(const copy of [...d.outfit.sets.flat(),...d.saved.flatMap(v=>v.things),d.compare.left,d.compare.right])
      if(copy&&copy!==p&&copy.id===p.id)Object.assign(copy,said);
  }
  // Що вона вже сказала сама, запис більше не дає. Що дав запис (`fromRecord`), те новий запис може виправити.
  function saidNow(p,said){
    for(const list of ['unsaid','fromRecord']){
      const left=(p[list]||[]).filter(k=>!said[k]);
      if(left.length)p[list]=left;else delete p[list];
    }
  }
  // Її нова назва чи вид: запис — наново. Де на фото речі не видно, старий робився без її слова й нічого не вартий.
  function renamed(p){
    if(!wardrobeId(p))return;
    if(p.photoUnseen)for(const k of ['запис','photoUnseen'])delete p[k];
    MirrorOwnRecord.rewrite(p);
  }
  function setKind(kind){return {slot:kind||'other',slotLabel:заСтаттюП(catalogOptions[kind]||'')};}
  function nameFromRecord(d,p,name,place){
    const free=[...(p.unsaid||[]),...(p.fromRecord||[])],said={};
    if(free.includes('name')&&name)said.name=name.charAt(0).toUpperCase()+name.slice(1);
    if(free.includes('slot')&&place)Object.assign(said,setKind(PLACE_KIND[place]||'other'));
    describe(d,p,said);
    saidNow(p,said);
    const given=['name','slot'].filter(k=>said[k]||p.fromRecord?.includes(k));
    if(given.length)p.fromRecord=given;
  }
  // Порівняння й образи, збережені з кодом місця замість слова, читаються тією самою таблицею показу.
  const kindWord=p=>{const w=назваСлотаП(p.slotLabel)||p.slotLabel||'';return w.charAt(0).toUpperCase()+w.slice(1);};
  const makeId=()=>globalThis.crypto?.randomUUID?.()||Date.now().toString(36)+Math.random().toString(36).slice(2);
  const safeLink=s=>{try{const u=new URL(s);return ['https:','http:'].includes(u.protocol)?u.href:'';}catch{return '';}};
  const imageUrl=s=>typeof s==='string'&&s.startsWith('data:image/jpeg;base64,')?s:safeLink(s);
  const cash=p=>p?.без_каталогу===true?'Порада стилістки':typeof p?.price==='number'&&Number.isFinite(p.price)?R.money(p.price):'Ціну не вказано';
  const blank=()=>({version:1,closet:[],saved:[],outfit:{name:'',side:0,sets:[[],[]],id:''},compare:{left:null,right:null,decision:''}});
  const key=p=>'дзеркало:речі:1:'+p;
  const cache=new Map(),handles=new Map(),products=new Map();
  let picker='',query='',offset=0,seq=0,shown=[],total=0,selectedRecord=null,chosenSide=null,actionSeq=0;
  const future=(key,name)=>b('pair-future',name+' · у планах','',key,'studio-text pair-planned');
  const absent=new WeakSet();
  const unreadable=()=>Object.assign(Error('Не вдалося прочитати гардероб і ручні образи. Нічого не змінено. Спробуй відкрити розділ ще раз.'),{rackStorage:true});
  // Читаємо і значення, і наявність ключа в одній транзакції. Запис у тлі (`quiet`) редакції не міняє: показані позиції й
  // запропонована дія лишаються чинними. `edit` повернув false — писати нема чого.
  async function storage(p,edit,quiet=false,pack=null){
    const id=key(p);
    try{
      const db=await дб();
      return await new Promise((ok,no)=>{
        const tx=db.transaction(pack?['кв','образи']:'кв',edit?'readwrite':'readonly');
        let state;
        tx.oncomplete=()=>ok(state);
        tx.onabort=()=>no(unreadable());
        const store=tx.objectStore('кв');
        if(edit){
          const profiles=store.get('профілі');
          profiles.onsuccess=()=>{if(!profiles.result?.some(item=>item.ід===p))tx.abort();};
        }
        // У другій вкладці могли видалити образ, поки тут ще відкрита його картка.
        if(pack){
          const look=tx.objectStore('образи').get(ключЗаписуОбразуП(pack));
          look.onsuccess=()=>{if(!чиннийПрогінП(pack,look.result))tx.abort();};
        }
        const get=store.get(id);
        function use(value,missing){
          try{
            if(missing){
              state=blank();
              absent.add(state);
            }else{
              if(value?.version!==1||!Array.isArray(value.closet)||!Array.isArray(value.saved)||
                !Array.isArray(value.outfit?.sets?.[0])||!Array.isArray(value.outfit.sets[1])||!value.compare)
                throw unreadable();
              state=value;
            }
            if(edit){
              if(edit(state,store)===false)return;
              if(!quiet)state.revision=makeId();
              store.put(state,id);
              absent.delete(state);
            }
          }catch(err){no(err);tx.abort();}
        }
        get.onsuccess=()=>{
          if(get.result!==undefined)use(get.result,false);
          else{
            try{
              const exists=store.getKey(id);
              exists.onsuccess=()=>use(undefined,exists.result===undefined);
            }catch{no(unreadable());tx.abort();}
          }
        };
      });
    }catch(err){
      cache.delete(p);
      throw err?.rackStorage||err?.stale ? err : err instanceof Error ? err : unreadable();
    }
  }
  async function load(p){
    if(!p)throw Error('Профіль ще завантажується.');
    if(!cache.has(p)&&!handles.has(p)){
      const promise=storage(p).then(v=>{
        if(!cache.has(p))cache.set(p,v);
        return cache.get(p);
      }).finally(()=>handles.delete(p));
      handles.set(p,promise);
    }
    return cache.get(p)||handles.get(p);
  }
  // Звіряємо показаний стан і змінюємо запис лише після успішного читання в транзакції.
  // Те, з чого рахують набори кольорів (`палітра.js`, `вхідНаборівП`): змінилось — смужку рахуємо наново.
  const forPalette=d=>JSON.stringify(d.closet.map(p=>wardrobeId(p)?attachedOwn(p):{id:p.id,...herWord(p)}));
  async function change(edit,p,expected=cache.get(p),pack=null){
    if(!p)throw Error('Профіль ще завантажується.');
    expected ||= await load(p);
    const before=forPalette(expected);
    const updated=await storage(p,(state,store)=>{
      if(p!==R.activeProfile())throw Error('Профіль змінився.');
      if(state.revision!==expected.revision||absent.has(state)!==absent.has(expected))
        throw Object.assign(Error('Дані змінилися. Відкрий розділ ще раз.'),{stale:true});
      edit(state,store);
    },false,pack);
    cache.set(p,updated);
    if(before!==forPalette(updated))моїРечіЗмінилисьП(p);
    return updated;
  }
  // Запис речі робить `own-record.js`; показаний стан дістає його на місці.
  // Опису чекають її речі й речі з фото, про які вона питає в «Купити чи ні?»: читання й запис — ті самі.
  const readable=d=>[...d.closet.filter(wardrobeId),...[d.compare.left,d.compare.right].filter(shopPhoto)];
  function takeRecords(p,state){
    const shown=cache.get(p),fresh=readable(state),before=shown&&forPalette(shown);
    for(const it of shown?readable(shown):[]){
      const saved=fresh.find(q=>q.id===it.id);
      if(!saved)continue;
      for(const field of ['запис','recordTry','recordAgain','photoUnseen','unsaid','fromRecord','image2','answer'])
        if(saved[field])it[field]=saved[field];else delete it[field];
      const {name,slot,slotLabel}=saved;
      describe(cache.get(p),it,{name,slot,slotLabel});
    }
    if(shown&&before!==forPalette(shown))моїРечіЗмінилисьП(p);
    return state;
  }
  function showRecords(){
    const d=cache.get(R.activeProfile());
    if(d)for(const line of document.querySelectorAll('[data-own-record]')){
      const it=readable(d).find(p=>p.id===line.dataset.ownRecord);
      if(it){
        const tile=line.closest('.rack-tile,.rack-pair>section');
        if(tile){tile.querySelector(':scope>b,:scope>h3').textContent=it.name;tile.querySelector(':scope>small').textContent=kindWord(it)||(shopPhoto(it)?'Річ на фото':'Своя річ');}
        line.textContent=MirrorOwnRecord.status(it,d)||line.dataset.ready;станРоботи(line,MirrorOwnRecord.writing(it,d));}
    }
    if(d)for(const form of document.querySelectorAll('.rack-own>[data-own-ask]')){
      const it=d.closet.find(p=>p.id===form.dataset.ownAsk),now=it?MirrorOwnRecord.ask(it):'';
      if(form.dataset.ask!==now)form.outerHTML=askForm(it||{id:form.dataset.ownAsk});
    }
  }
  const scope=()=>({profile:R.activeProfile(),screen:R.currentExtra(),mode:режимЕкрана()});
  const current=ctx=>!!ctx.profile&&ctx.profile===R.activeProfile()&&ctx.screen===R.currentExtra()&&ctx.mode===режимЕкрана();
  function reportFailure(ctx,err){
    if(!current(ctx))return;
    if(err?.stale)R.route('бібліотека');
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
    selectedRecord=null;chosenSide=null;shownSearch=null;offered.clear();pendingCard=null;
    void MirrorOwnRecord.wake();
  }
  // Номери частин картки діють лише в ній. Товар і запис гардероба мають постійні іди.
  const catalogId=p=>p.без_каталогу!==true&&(p.catalog===true||!!p.shop||p.id.includes('@'));
  const wardrobeId=p=>p.без_каталогу!==true&&!catalogId(p)&&(p.id.startsWith('own-')||p.id.startsWith('legacy-'));
  // Річ із крамниці на її фото (`shopForm`): живе лише в порівнянні, доки вона не скаже «Беру».
  const shopPhoto=p=>!!p?.id?.startsWith('shop-');
  // Частину картки без постійного іда впізнаємо лише за зв'язком копії, товар каталогу — за `та_сама_річ.js`.
  function sameThing(a,b){
    if(!a||!b)return false;
    if(a===b)return true;
    if(a.instanceId||b.instanceId)return !!a.instanceId&&a.instanceId===b.instanceId;
    if(wardrobeId(a)||wardrobeId(b))return a.id===b.id&&wardrobeId(a)&&wardrobeId(b);
    return catalogId(a)&&catalogId(b)&&таСамаРічКаталогуП(a,b);
  }
  // Річ іде з гардероба разом із виправленнями; порівняння, де вона стояла, лишається без неї.
  function takeOut(d,index){
    const [p]=d.closet.splice(index,1);
    if(sameThing(d.compare.left,p))d.compare.decision='';
    if(sameThing(d.compare.right,p)&&!d.compare.right.shop)d.compare.right=null;
  }
  const closetItem=(d,p)=>d.closet.find(it=>sameThing(it,p));
  const owned=(d,p)=>!!p&&(p.owned===true||!!closetItem(d,p));
  /* Її річ, яку вона прибрала з гардероба, не купують: ціни в неї не бракує, її вже нема. */
  function amount(items,d){return items.reduce((s,p)=>{if(owned(d,p)||p.без_каталогу===true)return s;if(typeof p.price==='number')s.sum+=p.price;else if(!p.url&&String(p.id).startsWith('own-'))s.gone++;else s.unknown++;return s;},{sum:0,unknown:0,gone:0});}
  function receipt(items,d){const a=amount(items,d);return R.money(a.sum)+(a.unknown?' · без ціни '+a.unknown:'')+(a.gone?' · уже нема в гардеробі: '+a.gone:'');}
  function photo(p){const src=imageUrl(p?.image);return '<span class="rack-photo">'+(src?'<img alt="'+e(p.name)+'" src="'+e(src)+'" loading="lazy" referrerpolicy="no-referrer">':'')+'<span class="rack-noimage">'+ik('вішак')+'<small>Фото недоступне</small></span></span>';}
  document.addEventListener('error',ev=>{const im=ev.target;if(im?.tagName==='IMG'&&im.closest('.rack-photo'))im.hidden=true;},true);
  // Чи запис її речі готовий: `own-record.js` міняє цей рядок на місці, коли він готовий.
  function recordLine(p,d,ready){
    const it=shopPhoto(p)?p:d&&closetItem(d,p);
    return it&&(shopPhoto(it)||wardrobeId(it))?'<span'+(MirrorOwnRecord.writing(it,d)?' data-іде':'')+' data-own-record="'+e(it.id)+'" data-ready="'+e(ready)+'">'+e(MirrorOwnRecord.status(it,d)||ready)+'</span>':'<span>'+e(ready)+'</span>';
  }
  // Чого стилістці бракує на фото — її словами; відповідь — ще одне фото чи коротке слово (`MirrorOwnRecord.answer`).
  function askForm(p,open=false){
    const asked=MirrorOwnRecord.ask(p);
    return '<form class="rack-ask" novalidate data-own-ask="'+e(p.id)+'" data-ask="'+e(asked)+'"'+(asked?'':' hidden')+'>'+(asked?'<p>'+e(asked)+'</p><label><span class="rack-file">'+ik('камера')+'Додати фото</span><input class="лише-читач" type="file" name="image" accept="image/*"></label>'+
      (open?'<label>Або коротко словом<input name="word" maxlength="110" autocomplete="off"></label><button class="studio-text" type="submit">Відповісти</button>':b('rack-ask-word','Відповісти словом','',p.id,'studio-text')):'')+'</form>';
  }
  function slim(p){return {id:p.id,name:p.name,...(p.owned?{owned:true}:{}),...(p.instanceId?{instanceId:p.instanceId}:{}),...(p.catalog?{catalog:true}:{}),...(p.без_каталогу===true?{без_каталогу:true}:{}),price:p.price??null,shop:p.без_каталогу===true?'':p.shop||'',slot:p.slot||'other',slotLabel:p.slotLabel||'',color:R.tone(p.color),hue:p.hue||'',image:p.image||'',url:p.без_каталогу===true?'':safeLink(p.url),material:p.material||'',...(p.мітки_речі?{мітки_речі:p.мітки_речі}:{})};}
  // Плитка позначає позицію в показаній редакції даних профілю.
  const pieceValue=(d,source,record,index)=>'piece:'+JSON.stringify([R.activeProfile(),d.revision??null,source,record,index]);
  function position(d,value){
    if(!value.startsWith('piece:'))return null;
    const [profile,revision,source,record,index]=JSON.parse(value.slice(6));
    if(profile!==R.activeProfile()||revision!==(d.revision??null))return null;
    const list=source==='draft'?d.outfit.sets[record]:
      source==='saved'?d.saved.find(r=>r.id===record)?.things:source==='closet'?d.closet:null;
    const piece=list?.[index];
    return piece?{source,record,index,piece}:null;
  }
  function visiblePosition(d,value){
    const screen=R.currentExtra(),pos=position(d,value);
    if(pos?.source==='saved'&&screen==='saved'&&pos.record===selectedRecord)return pos;
    if(pos?.source==='draft'&&(screen==='compose'||(screen==='manual-look'&&pos.record===chosenSide)))return pos;
    if(pos?.source==='closet'&&screen==='wardrobe')return pos;
    return null;
  }
  function visiblePiece(d,value){
    if(value.startsWith('piece:'))return visiblePosition(d,value)?.piece;
    return ['catalog','found'].includes(R.currentExtra())?shown.find(p=>p.id===value):null;
  }
  async function lookup(value,d){
    const choice=visiblePiece(d,value);
    // Плитка знайденого (`foundGrid`) несе лише те, що на картці розмови: решту дає запис каталогу.
    if(!choice||!$('rack-found'))return choice;
    const own=closetItem(d,choice);
    if(own)return own;
    if(wardrobeId(choice))return null;
    const fresh=products.get(value)||await I.get(value).catch(()=>null);
    return sameThing(choice,fresh)?fresh:choice;
  }
  function linkInstance(p){
    if(!p.instanceId&&!wardrobeId(p)&&!catalogId(p))p.instanceId=makeId();
  }
  function copyPiece(p){
    linkInstance(p);
    return slim(p);
  }
  function selectedPiece(d,value,p){
    // change() перевіряє редакцію, на якій розв’язали цей вибір.
    return value.startsWith('piece:')?position(d,value).piece:{...p};
  }
  function tile(p,value=p.id,closet=null){return '<button type="button" class="rack-tile" data-ux="rack-item" data-value="'+e(value)+'">'+photo(p)+'<small>'+e(p.shop||kindWord(p)||'Своя річ')+'</small><b>'+e(p.name)+'</b>'+recordLine(p,closet,closet?herWordLine(p)||'У гардеробі':cash(p))+(!closet&&catalogId(p)?написиКрамниціП(p).розмітка+написРозміруНемаП(p.розмір_нема):'')+'</button>';}
  // Однакові назви в різних крамницях можливі. Зберігаємо порядок і номери відповіді.
  let shownSearch,foundRest=[];
  const lastSearch=()=>ЧАТ_П.findLast(r=>r.інструмент?.tool==='find_item')?.інструмент;
  function found(){
    const result=lastSearch();
    if(!result?.done||!result.варіанти?.length)return null;
    return {ід:'rack-found',назва:'Знайдені в розмові речі',тут:R.currentExtra()==='found'&&
      result===shownSearch};
  }
  // Сітка знайденого пошуком: картки «Варіант N», за ними речі, які стилістка назвала понад них, і «Ще речі».
  const card=p=>({...slim({id:p.id,name:p.назва,shop:крамниця(p.id),price:p.ціна,url:p.урл,image:p.фото}),...(p.розмір_нема?{розмір_нема:p.розмір_нема}:{})});
  function foundGrid(result){
    shownSearch=result;
    const variants=(result.варіанти||[]).map(card),ids=new Set(variants.map(p=>p.id));
    const named=(result.названі||[]).filter(p=>!ids.has(p.id)).map(card);
    shown=[...variants,...named];
    foundRest=(result.решта||[]).filter(id=>!named.some(p=>p.id===id));
    const grid=variants.map((p,i)=>'<div><strong>Варіант '+(i+1)+'</strong>'+tile(p)+'</div>').join('')+named.map(p=>tile(p)).join('');
    return '<div id="rack-found"><div class="rack-grid">'+grid+'</div>'+(foundRest.length?b('rack-more','Ще речі','плюс'):'')+'</div>';
  }
  // Порада прийшла до вже показаної сітки: речі, які стилістка назвала понад неї, стають наприкінці.
  function addNamed(result){
    const div=$('rack-found'),named=(result.названі||[]).filter(p=>!shown.some(s=>s.id===p.id)).map(card);
    if(!named.length)return;
    shown=[...shown,...named];foundRest=foundRest.filter(id=>!named.some(p=>p.id===id));
    div.querySelector('.rack-grid').insertAdjacentHTML('beforeend',named.map(p=>tile(p)).join(''));
    if(!foundRest.length)div.querySelector('[data-ux="rack-more"]')?.remove();
  }
  function showFound(result=lastSearch()){
    if(!result?.done||!result.варіанти?.length||result!==СТАН_РОЗМОВИ_П.знайдене&&!ЧАТ_П.some(r=>r.інструмент===result))return false;
    picker='';
    R.go({top:true,extra:{key:'found',title:'Знайдені в розмові речі',controls:b('catalog','Каталог','пошук'),
      content:foundGrid(result)}});
  }
  // Решта знайденого — частинами, у порядку пошуку. Номера «Варіант» не має: його знає лише розмова про показані картки.
  async function moreFound(){
    const result=shownSearch,div=$('rack-found'),button=div?.querySelector('[data-ux="rack-more"]');
    if(!button||button.disabled)return false;
    const live=()=>result===shownSearch&&div.isConnected;
    button.disabled=true;
    div.querySelector('p')?.remove();
    let fresh;
    try{fresh=(await Promise.all(foundRest.slice(0,18).map(id=>I.get(id)))).filter(Boolean);}
    catch{if(live()){button.disabled=false;button.insertAdjacentHTML('beforebegin','<p>Каталог недоступний.</p>');}return false;}
    if(!live())return false;
    fresh=fresh.map(p=>({...slim({...p,catalog:true}),...(result.без_розміру?.[p.id]?{розмір_нема:result.без_розміру[p.id]}:{})}));
    fresh.forEach(p=>products.set(p.id,p));
    shown=[...shown,...fresh];foundRest=foundRest.slice(18);
    div.querySelector('.rack-grid').insertAdjacentHTML('beforeend',fresh.map(p=>tile(p)).join(''));
    if(foundRest.length)button.disabled=false;else button.remove();
  }
  function catalogTitle(){return ({left:'Річ із крамниці',right:'Друга річ',set:'Річ до образу',anchor:'Під одну річ'})[picker]||'Каталог';}
  function pickerBack(){return picker==='left'||picker==='right'?'buy':picker==='set'?'compose':picker==='anchor'?'anchor':'face';}
  // Полиця — перегляд каталогу без слів: миттєво й без моделі. Слова з поля — прохання до стилістки (`search`).
  let shelfSeed,looking;
  function searchPage(purpose='',words=''){
    shelfSeed=globalThis.crypto.getRandomValues(new Uint32Array(1))[0];
    picker=purpose;query='';offset=0;shown=[];
    R.showExtra('catalog',catalogTitle(),'<form id="rack-search" class="rack-search">'+ik('пошук')+'<label for="rack-query" class="rack-sr">Пошук речі</label><input type="search" enterkeyhint="search" id="rack-query" value="" placeholder="Назва, барва, ціна"><button class="studio-primary" type="submit">Знайти</button></form><div id="rack-results" aria-live="polite"></div>',b(pickerBack(),'Назад','назад'));
    return words?search(words):browseShelf(false);
  }
  async function browseShelf(more){
    const ticket=++seq,div=$('rack-results');if(!div)return;
    if(!more){offset=0;shown=[];div.innerHTML='<p data-іде>Шукаю…</p>';}
    try{
      const result=await I.shelf({offset:more?offset:0,limit:18,seed:shelfSeed});
      if(ticket!==seq||!div.isConnected)return false;
      const fresh=result.results.map(p=>slim({...p,catalog:true}));fresh.forEach(p=>products.set(p.id,p));shown=more?[...shown,...fresh]:fresh;total=result.total;offset=shown.length;
      if(!shown.length){div.innerHTML='<p>Каталог порожній.</p>';return;}
      let grid=div.querySelector('.rack-grid');
      if(!more||!grid){div.innerHTML='<p class="rack-count">'+new Intl.NumberFormat('uk-UA').format(total)+' · ціни каталогу</p><div class="rack-grid"></div>';grid=div.querySelector('.rack-grid');}
      grid.insertAdjacentHTML('beforeend',fresh.map(p=>tile(p)).join(''));div.querySelector('[data-ux="rack-more"]')?.remove();if(offset<total)div.insertAdjacentHTML('beforeend',b('rack-more','Ще речі','плюс'));
    }catch{if(ticket===seq&&div.isConnected)div.innerHTML='<p>Каталог недоступний.</p>'+b('rack-retry','Повторити','оберт');return false;}
  }
  // Чому ходу розмови не було; «Спробувати ще» — коли повтор може вдатись.
  const NO_TURN={без_моста:['Нема доступу до стилістки, тож пошукати нема кому. Відкрий Люстерко з посилання, яке дав власник.',true],
    зайнято:['Стилістка ще відповідає на попереднє.',true],
    вичерпано:['Повідомлення в цій розмові вичерпано. Почни нову розмову.',false]};
  // Її слова з поля йдуть ходом розмови, і модель кличе пошук; на місці сітки — знайдене, щойно воно відоме, а над ним
  // відповідь стилістки, коли вона готова.
  async function search(words){
    query=words.trim();
    $('rack-query').value=words;
    if(!query)return browseShelf(false);
    const div=$('rack-results'),button=$('rack-search').querySelector('button[type=submit]');
    if(looking===div)return false;
    const ticket=++seq;looking=div;button.disabled=true;shown=[];div.innerHTML='<p data-іде>Шукаю…</p>';
    let turn,seen=null;
    const early=result=>{
      if(ticket!==seq||!div.isConnected)return;
      seen=result;div.innerHTML='<p data-іде>Обираю, що тобі порадити…</p>'+foundGrid(result);
    };
    try{turn=await шукатиХодомРозмовиП(query,early);}
    finally{if(looking===div)looking=null;button.disabled=false;}
    if(!turn||ticket!==seq||!div.isConnected)return false;
    const retry=b('rack-retry','Спробувати ще','оберт');
    const result=turn.інструмент,grid=seen&&div.querySelector('#rack-found');
    if(grid)div.firstElementChild.remove();else div.textContent='';
    if(turn.чому){
      const [text,again]=NO_TURN[turn.чому];
      div.innerHTML='<p>'+e(text)+'</p>'+(again?retry:'');
      return false;
    }
    if(String(turn.текст||'').trim())текстЖінціП(div.insertBefore(document.createElement('p'),grid||null),turn.текст,'chat_reply_failed');
    if(grid){if(result)addNamed(result);}
    else if(result?.tool==='find_item'){
      if(result.done&&(result.варіанти?.length||result.названі?.length))div.insertAdjacentHTML('beforeend',foundGrid(result));
    }else if(result){const card=карткаІнструментаП(result);if(card)div.appendChild(card);}
    const failed=turn.не_вийшло||result?.tool==='find_item'&&!result.done;
    if(failed)div.insertAdjacentHTML('beforeend',retry);
    return !failed;
  }
  document.addEventListener('submit',ev=>{if(ev.target.id==='rack-search'){ev.preventDefault();once(search)($('rack-query').value);}});
  // Картка і чат пропонують ті самі дії в поточному режимі вибору.
  function targetSide(d){
    return d.outfit.side ?? 0;
  }
  function itemActions(p,d){
    const inCloset=closetItem(d,p);
    const closetValue=inCloset?pieceValue(d,'closet',null,d.closet.indexOf(inCloset)):null;
    // Образ із цією річчю складає стилістка: своя річ іде до неї готовим записом, річ каталогу — ідом.
    const toAsk=inCloset?.fit!=='no'&&p.без_каталогу!==true&&(catalogId(inCloset||p)||!!inCloset&&wardrobeId(inCloset)&&MirrorOwnRecord.known(inCloset));
    const primary=picker==='left'||picker==='right'?['rack-use','Порівняти']:
      picker==='anchor'?(toAsk?['rack-ask-look','Зібрати образ під цю річ']:[]):['rack-add','Додати до образу'];
    const pending=picker==='set'?replace:null;
    const side=pending?.side??targetSide(d),target=pending?.native||d.outfit.sets[side];
    if(primary[0]==='rack-add')primary[1]+=' · Варіант '+(side+1);
    const list=!primary.length||(primary[0]==='rack-add'&&target.some(q=>sameThing(q,p)))||(primary[0]==='rack-use'&&p.без_каталогу===true)?[]:[primary];
    if(!picker&&p.без_каталогу!==true)list.push(['rack-candidate','Порівняти']);
    if(picker!=='anchor'&&inCloset&&toAsk)list.push(['rack-ask-look','Попросити образ із цією річчю']);
    if(inCloset&&wardrobeId(inCloset))list.push(['rack-edit-own','Змінити назву, вид чи колір',closetValue]);
    if(inCloset)list.push(['rack-state','Посадка й стан',closetValue]);
    list.push(inCloset?['rack-remove-own','Прибрати з гардероба',closetValue]:['rack-own','Маю цю річ']);
    return list;
  }
  async function item(id){
    const ctx=scope(),d=await load(ctx.profile),p=await lookup(id,d);if(!p||!current(ctx))return false;
    const mine=closetItem(d,p),own=owned(d,p),word=herWordLine(mine||{});
    const buttons=itemActions(p,d).map(([key,label,value=id],i)=>b(key,label,'',value,i?'studio-text':'studio-primary'));
    R.dialog(p.name,'<div class="rack-detail">'+photo(p)+'<div><b>'+e(own?'Своя річ':cash(p))+'</b><small>'+e(p.shop||kindWord(p))+'</small>'+(own?recordLine(p,d,''):'')+(word?'<p>'+e(word)+'</p>':'')+(hueOf(closetItem(d,p)||p)?'<p>'+e(hueOf(closetItem(d,p)||p))+'</p>':'')+(p.material?'<p>'+e(p.material)+'</p>':'')+(p.url&&p.без_каталогу!==true?'<a class="studio-link" target="_blank" rel="noopener noreferrer" href="'+e(p.url)+'">До крамниці</a>':'')+(mine?.image2?photo({name:p.name+', друге фото',image:mine.image2}):'')+'</div></div>'+(mine&&MirrorOwnRecord.ask(mine)?askForm(mine,true):'')+toolsLine(buttons));
    if(!own&&catalogId(p))R.pair.catalogNotes(p.id,'.studio-link',x=>sameThing(p,x));
  }
  const attachedOwn=p=>({id:p.id,name:p.name,slot:p.slot,hue:p.hue,...MirrorOwnRecord.row(p),...herWord(p)});
  async function attachedPhoto(p){
    if(!p.image?.startsWith('data:image/jpeg;base64,'))return {};
    const img=new Image();img.src=p.image;await img.decode();
    return {дані:p.image.split(',')[1],ширина:img.naturalWidth,висота:img.naturalHeight};
  }
  // Річ каталогу для розмови: судить її ядро за чинним записом, тож вистачає іда й того, що на картці вкладення.
  const attachedCatalog=(p,own)=>({звідки:'каталог',id:p.id,name:p.name,price:p.price,shop:p.shop,url:p.url,image:imageUrl(p.image),hue:p.hue,...(own?{owned:true}:{})});
  // «Під мою річ» і дія в меню речі — одне прохання до стилістки. Своя річ іде готовим записом: фото вдруге не читають
  // (`речіГардеробаЯдромП`).
  async function askLook(value){
    const ctx=scope(),d=await load(ctx.profile),found=await lookup(value,d),own=found&&closetItem(d,found),p=own||found;
    if(!p||!current(ctx))return false;
    if(catalogId(p)){
      // Товару без чинного запису стилістка в образ не поставить: кажемо одразу, а не після збирання.
      const now=await I.get(p.id).catch(()=>null);
      if(!current(ctx))return false;
      if(!now?.inEngine||!sameThing(p,slim({...now,catalog:true}))){
        R.dialog('Під цю річ образу не зберу','<p>'+e(p.name)+'</p><p>Опису цієї речі в каталозі нема, тож судити її нема з чого. Додай її фото як свою річ — і зберу.</p>'+toolsLine([b('rack-new-own','Додати свою річ','плюс','','studio-primary')]));
        return false;
      }
      вкластиРечіКупівліП([{річ:attachedCatalog(p,!!own)}]);
    }
    else{
      if(!own||!MirrorOwnRecord.known(p))return false;
      const photo=await attachedPhoto(p);
      if(!current(ctx))return false;
      вкластиРічГардеробаП(attachedOwn(p),photo);
    }
    R.close();
    R.startWords(own?'Збери образ під мою річ «'+p.name+'».':'Збери образ із річчю «'+p.name+'».');
    return true;
  }
  function toolsLine(list){return '<div class="rack-actions">'+list.join('')+'</div>';}
  async function closet(purpose='',ctx=scope()){
    if(!current(ctx))return;
    const ticket=++actionSeq,d=await load(ctx.profile),old=await previousCloset(d,ctx.profile);
    if(ticket!==actionSeq||!current(ctx))return;
    picker=purpose;
    const head=purpose==='right'?'З мого гардероба':purpose==='anchor'?'Під мою річ':'Мої речі';
    const content=toolsLine([b('rack-new-own','Додати свою річ','плюс','','studio-primary'),b('rack-scan',purpose==='anchor'?'Знайти в каталозі':'Каталог','пошук')])+
      (d.closet.length?'<div class="rack-grid">'+d.closet.map((it,i)=>'<div class="rack-own">'+tile(it,pieceValue(d,'closet',null,i),d)+(wardrobeId(it)?askForm(it):'')+'</div>').join('')+'</div>':'<p class="rack-empty">У гардеробі ще немає речей.</p>')+
      (purpose==='anchor'?b('take-photo','Додати фото до розмови','камера'):'')+
      toolsLine([future('wardrobe','Виділити речі з фото'),future('closet-search','Пошук у моїх речах')])+
      (old?b('rack-import','Перенести свої речі з попередньої версії','вішак'):'');
    R.showExtra('wardrobe',head,content,b(purpose==='right'?'buy':purpose==='set'?'compose':'face','Назад','назад'));
  }
  // Один старий гардероб переноситься лише в один профіль на цьому пристрої.
  const importKey=pid=>'дзеркало:перенесено:1:'+pid;
  const oldKey='liusterko-mirror-3';
  function previousPhotos(){
    return new Promise((resolve,reject)=>{
      const req=indexedDB.open('liusterko-local-photos');
      req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);
    });
  }
  // Під час видалення міняємо позначку перенесення в тій самій транзакції. Джерело імпорту живе в
  // іншій базі й localStorage. До завершення прибирання інша вкладка не зможе перенести речі знову.
  const pending='erase', importPrefix=importKey('');
  const importsRange=()=>IDBKeyRange.bound(importPrefix,importPrefix+'\uffff');
  // Закрили сторінку між прибиранням у двох базах — на наступному старті завершуємо його.
  async function resumeErase(){
    const imports=new Set();
    await tx(await дб(),'кв','readonly',store=>{
      const scan=store.openCursor(importsRange());
      scan.onsuccess=()=>{
        const row=scan.result;
        if(!row)return;
        if(row.value===pending)imports.add(row.key.slice(importPrefix.length));
        row.continue();
      };
    });
    if(imports.size)await erasePrevious(imports);
  }
  function eraseProfile(store,p,last){
    const imports=new Set(),rack=store.get(key(p));
    // Старий гардероб могли й не перенести: з ідом цього профілю він її, а з останнім профілем зникає весь.
    let old;
    try{old=JSON.parse(localStorage.getItem(oldKey));}catch{}
    for(const pid of [old?.pid,...(old?.closet||[]).map(it=>it.pid)])if(pid&&(last||pid===p))imports.add(pid);
    rack.onsuccess=()=>{
      for(const pid of rack.result?.imports||[])imports.add(pid);
    };
    store.delete(key(p));
    const scan=store.openCursor(importsRange());
    scan.onsuccess=()=>{
      const row=scan.result;
      if(row){
        if(row.value===p)imports.add(row.key.slice(importPrefix.length));
        else imports.delete(row.key.slice(importPrefix.length));
        row.continue();
      }else for(const pid of imports)store.put(pending,importKey(pid));
    };
    return async ()=>{
      cache.delete(p);handles.delete(p);
      for(const [id,op] of offered)if(op.ctx.profile===p)offered.delete(id);
      if(imports.size)await erasePrevious(imports);
    };
  }
  // Видалення й відновлення після переривання в усіх вкладках змінюють одну копію гардероба.
  function erasePrevious(imports){
    const run=()=>eraseSnapshot(imports);
    return navigator.locks?navigator.locks.request(oldKey,run):run();
  }
  // Видаляємо лише перенесені речі й фото, яких не використовує інший гардероб. Тема спільна.
  async function eraseSnapshot(imports){
    const original=localStorage.getItem(oldKey),old=JSON.parse(original);
    let updated=original;
    if(old){
      const rest=[],photos=new Set();
      for(const item of old.closet||[]){
        if(!imports.has(item.pid))rest.push(item);
        else if(item.photo)photos.add(item.photo);
      }
      for(const item of rest)photos.delete(item.photo);
      if(photos.size){
        const db=await previousPhotos();
        try{
          if(db.objectStoreNames.contains('images'))
            await tx(db,'images','readwrite',images=>{for(const id of photos)images.delete(id);});
        }finally{db.close();}
      }
      if(imports.has(old.pid)||rest.length!==old.closet?.length){
        if(imports.has(old.pid))delete old.pid;
        old.closet=rest;
        updated=JSON.stringify(old);
      }
    }
    // І без Web Locks транзакції запису в «кв» ідуть по черзі. Звіряємо копію та пишемо без паузи
    // в останньому обробнику читання. Якщо інша вкладка була першою, заново визначаємо і спільні фото.
    let changed=false;
    await tx(await дб(),'кв','readwrite',store=>{
      const marks=Array.from(imports,pid=>({pid,get:store.get(importKey(pid))}));
      marks.at(-1).get.onsuccess=()=>{
        if(localStorage.getItem(oldKey)!==original){changed=true;return;}
        if(updated!==original)localStorage.setItem(oldKey,updated);
        for(const {pid,get} of marks)if(get.result===pending)store.delete(importKey(pid));
      };
    });
    if(changed)await eraseSnapshot(imports);
  }
  async function previousCloset(d,profile){
    let old;
    try{old=JSON.parse(localStorage.getItem(oldKey));}catch{return null;}
    if(!old?.pid||d.imports?.includes(old.pid))return null;
    const items=(old.closet||[]).filter(it=>it.pid===old.pid&&it.id&&!it.ref&&it.name&&(!it.photo||it.photo.startsWith('photo-')));
    if(!items.length||await читатиКв(importKey(old.pid)))return null;
    // До спільної позначки про перенесення знала тільки шафа, у яку поклали речі.
    for(const {ід} of ПРОФІЛІ)if(ід!==profile&&(ід===old.pid||(await читатиКв(key(ід)))?.imports?.includes(old.pid)))return null;
    return {pid:old.pid,items};
  }
  async function importOwn(){
    const ctx=scope(),profile=ctx.profile,old=await previousCloset(await load(profile),profile);
    if(!old||!current(ctx))return;
    const use=picker;
    const db=old.items.some(it=>it.photo)?await previousPhotos():null;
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
    await change((d,store)=>{
      d.imports ||= [];
      if(d.imports.includes(old.pid))return;
      // add і самі речі — одна транзакція: дві вкладки не перенесуть той самий гардероб двічі.
      store.add(profile,importKey(old.pid));
      for(const it of items)if(!closetItem(d,it))d.closet.push(it);
      d.imports.push(old.pid);
    },profile);
    void MirrorOwnRecord.wake();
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
  // Підказку порожнього поля браузер каже мовою телефона; тут — словами Люстерка.
  document.addEventListener('invalid',ev=>{const f=ev.target;if(f.closest?.('#rack-save-form,#rack-edit-form')&&f.validity.valueMissing)f.setCustomValidity('Напиши назву.');},true);
  for(const kind of ['input','change'])document.addEventListener(kind,ev=>{const f=ev.target;if(f.closest?.('#rack-own-form,#rack-shop-form,#rack-edit-form,#rack-save-form'))f.setCustomValidity?.('');},true);
  function nameFields(p={}){
    return '<label>Назва<input name="name" maxlength="110" autocomplete="off" value="'+e(p.name||'')+'"'+(p.name?' required':'')+'></label><label>Вид речі<select name="slot">'+(p.slot?'':'<option value="">Визначить стилістка</option>')+
      Object.entries(catalogOptions).map(([k,n])=>'<option value="'+k+'"'+(p.slot===k?' selected':'')+'>'+заСтаттюП(n)+'</option>').join('')+'</select></label>';
  }
  function ownForm(){
    R.dialog('Своя річ','<form id="rack-own-form"><label>Фото<span class="rack-file">Обрати фото</span><input class="лише-читач" type="file" name="image" accept="image/*"></label><small>Досить фото: стилістка побачить його, опише річ і назве. Потім назву й вид можна змінити.</small>'+
      '<div class="rack-sampler" hidden><canvas aria-label="Вибрати відтінок на фото"></canvas></div>'+
      '<details class="розкривач rack-own-words"><summary>'+заСтаттюП('Назвати самій')+'</summary>'+nameFields()+'<div class="rack-fields"><label>Барва<input name="hue" maxlength="45"></label><label>Відтінок<input type="color" name="swatch" value="#796e60"><input type="hidden" name="color" value=""></label></div><small>Відтінок можна взяти дотиком до фото.</small></details>'+
      '<button class="studio-primary" type="submit">Додати</button></form>');
  }
  function shopForm(side){
    R.dialog('Річ на фото','<form id="rack-shop-form"><input type="hidden" name="side" value="'+(side==='right'?'right':'left')+'"><label>Фото<span class="rack-file">Обрати фото</span><input class="лише-читач" type="file" name="image" accept="image/*"></label><small>На вішаку чи на тобі в примірочній. Стилістка побачить фото, опише річ і назве.</small>'+
      '<div class="rack-sampler" hidden><canvas role="img" aria-label="Твоє фото"></canvas></div>'+
      '<label>Ціна, ₴<input name="price" inputmode="numeric" maxlength="9" autocomplete="off"></label><label>Яка саме річ<input name="name" maxlength="110" autocomplete="off"></label><small>Назви, якщо на фото їх кілька. Ціна й назва не обов’язкові.</small>'+
      '<button class="studio-primary" type="submit">Додати</button></form>');
  }
  function editOwn(value){
    const ctx=scope(),d=cache.get(ctx.profile),pos=d&&position(d,value),p=pos?.piece;
    if(pos?.source!=='closet'||!wardrobeId(p))return false;
    const unsaid=p.unsaid||[];
    R.dialog('Змінити річ','<form id="rack-edit-form">'+nameFields({name:unsaid.includes('name')?'':p.name,slot:unsaid.includes('slot')?'':p.slot})+
      '<label>Колір<input name="colour" maxlength="45" autocomplete="off" value="'+e(hueOf(p))+'"></label><small>Порожньо — такий, як на фото.</small>'+
      '<button class="studio-primary" type="submit">Зберегти</button></form>');
    editTargets.set($('rack-edit-form'),{ctx,d,index:pos.index,use:picker});
  }
  document.addEventListener('input',ev=>{
    if(ev.target.matches('#rack-own-form [name=swatch]'))ev.target.form.elements.color.value=ev.target.value;
  });
  const chatFiles=new WeakMap();
  function ownFromChat(){
    const {фото:photos}=фотоХодуП();
    if(!photos.length)return;
    function open(photo){
      const bytes=Uint8Array.from(atob(photo.дані),c=>c.charCodeAt(0));
      const file=new File([bytes],'photo.jpg',{type:photo.тип||'image/jpeg'});
      picker='';
      ownForm();
      const form=$('rack-own-form');
      chatFiles.set(form,file);
      preview(form.elements.image);
    }
    if(photos.length===1)return open(photos[0]);
    R.dialog('Яке фото додати?', '<div class="rack-actions"></div>');
    const line=$('mirror-sheet-content').firstElementChild;
    photos.forEach((photo,i)=>{
      const button=document.createElement('button'),img=знакВкладенняП(photo);
      img.alt='Фото '+(i+1);img.width=92;
      button.type='button';button.append(img);button.onclick=()=>open(photo);
      line.append(button);
    });
  }
  document.addEventListener('change',ev=>{
    const input=ev.target;if(!input.matches('#rack-own-form [name=image],#rack-shop-form [name=image]'))return;
    chatFiles.delete(input.form);
    preview(input);
  });
  const chosenPhoto=input=>chatFiles.get(input.form)||input.files[0];
  async function preview(input){
    const box=input.form.querySelector('.rack-sampler'),file=chosenPhoto(input);box.hidden=true;
    input.closest('label').querySelector('.rack-file').textContent=file?'Обрати інше фото':'Обрати фото';
    if(!file)return;
    if(!file.type.startsWith('image/')||file.size>18*1024*1024){
      formError(input,'Обери зображення до 18 МБ.');return;
    }
    const url=URL.createObjectURL(file);
    try{
      const img=new Image();img.src=url;await img.decode();if(chosenPhoto(input)!==file||!box.isConnected)return;
      const c=box.querySelector('canvas'),scale=Math.min(1,650/Math.max(img.width,img.height));
      c.width=Math.max(1,Math.round(img.width*scale));c.height=Math.max(1,Math.round(img.height*scale));
      c.getContext('2d',{willReadFrequently:true}).drawImage(img,0,0,c.width,c.height);box.hidden=false;
     }catch(err){
      if(chosenPhoto(input)!==file||!box.isConnected)return;
      box.hidden=true;
      console.warn('Фото гардероба не прочиталося',err);
      formError(input,'Фото не прочиталось. Спробуй інше.');
    }finally{URL.revokeObjectURL(url);}
  }
  document.addEventListener('click',ev=>{
    const c=ev.target;if(!c.matches('#rack-own-form .rack-sampler canvas'))return;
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
    const p=await lookup(id,draft);
    if(!p||!current(ctx))return false;
    await change(d=>{
      const source=selectedPiece(d,id,p),list=d.outfit.sets[targetSide(d)];
      if(list.some(x=>sameThing(x,source)))throw Error('Ця річ уже є в цьому варіанті.');
      list.push(copyPiece(source));
    },ctx.profile,draft);
    if(current(ctx)){R.close();await compose(ctx);}
  }
  async function compareUse(id,side,ctx){
    const draft=await load(ctx.profile),p=await lookup(id,draft);
    if(!p||p.без_каталогу===true||!current(ctx))return false;
    side ||= closetItem(draft,p)?'right':'left';
    await change(d=>{
      const source=selectedPiece(d,id,p),second=side==='right'?'left':'right';
      if(sameThing(d.compare[second],source))d.compare[second]=null;
      d.compare[side]=copyPiece(source);
      d.compare.decision=owned(d,d.compare.left)?'Беру':'';
    },ctx.profile,draft);if(current(ctx))await buy(ctx);}
  function compareHalf(p,side,d,owned=false){
    const options=side==='right'?b('rack-right',p?'Змінити':'Обрати річ','плюс'):p?b('rack-shop','Змінити','плюс'):b('rack-shop-photo','Додати фото','камера','left')+b('rack-left','Обрати в каталозі','пошук');
    const price=owned?'Є в гардеробі':shopPhoto(p)&&p.price==null?'':cash(p||{});
    return '<section><h2>'+(side==='left'?'У крамниці':'Для порівняння')+'</h2>'+(p?photo(p)+'<h3>'+e(p.name)+'</h3><small>'+e(shopPhoto(p)?kindWord(p)||'Річ на фото':p.shop||'Моя річ')+'</small>'+(price?'<b>'+e(price)+'</b>':'')+(shopPhoto(p)?recordLine(p,d,''):''):'<div class="rack-outline">'+ik(side==='left'?'сумка':'вішак',34)+'</div>')+options+'</section>';
  }
  async function buy(ctx=scope()){
    const d=await load(ctx.profile);if(!current(ctx))return;picker='';const {left,right}=d.compare;
    const taken=owned(d,left),decision=taken?'Беру':d.compare.decision==='Відкласти'?'Відкласти':'';
    const own=closetItem(d,right);let note='';
    if(left&&right){
      if(!taken&&own&&typeof left.price==='number'&&left.slot===right.slot)note='Своя річ заощадить '+cash(left)+'.';
      else if(typeof left.price==='number'&&typeof right.price==='number'){const diff=left.price-right.price;note=diff>0?'Перша дорожча на '+R.money(diff)+'.':diff<0?'Перша дешевша на '+R.money(-diff)+'.':'Ціна однакова.';}
    }
    const intro='<div class="rack-pair"'+(left&&right?' data-relation="чи"':'')+'>'+compareHalf(left,'left',d,taken)+compareHalf(right,'right',d,own)+'</div>';
    let info='';
    if(right&&!left)info='<div class="rack-summary"><span>Тепер обери річ у крамниці — порівняємо їх поруч.</span></div>';
    if(left&&right)info='<div class="rack-summary">'+(note?'<b>'+e(note)+'</b>':'')+(left.slotLabel&&right.slotLabel?'<span>'+e(kindWord(left)+' · '+kindWord(right))+'</span>':'')+'</div>';
    if(left){
      const actions=[taken?b('closet','У гардеробі','так'):b('rack-decide','Беру','так','Беру','studio-primary')];
      if(!taken)actions.push(decision==='Відкласти'?'<span>Відкладено</span>':b('rack-decide','Відкласти','зберегти','Відкласти'));
      info+=toolsLine([...actions,b('rack-advice','Спитати стилістку','розмова')]);
    }
    R.showExtra('buy','Купити чи ні?',intro+info,'',left?['Спитати про покупку',once(askPurchase)]:null);
  }
  // Ціна в крамниці могла змінитися, поки річ лежала в порівнянні. Інший варіант під тим самим ідом ціни не дає.
  async function currentPrices(ctx){
    const d=await load(ctx.profile),sides=['left','right'];
    const fresh=await Promise.all(sides.map(s=>d.compare[s]&&catalogId(d.compare[s])?I.get(d.compare[s].id).catch(()=>null):null));
    const moved=sides.filter((s,i)=>fresh[i]&&sameThing(d.compare[s],slim({...fresh[i],catalog:true}))&&(fresh[i].price??null)!==(d.compare[s].price??null));
    if(!moved.length||!current(ctx))return d;
    const updated=await change(state=>{for(const s of moved)state.compare[s].price=fresh[sides.indexOf(s)].price??null;},ctx.profile,d);
    if(ctx.screen==='buy'&&current(ctx))await buy(ctx);
    return updated;
  }
  // Питання про покупку несе самі речі екрана, а не лише назви: каталожну — ідом, власну — записом із гардероба.
  async function askPurchase(){
    const ctx=scope(),d=await currentPrices(ctx),{left,right}=d.compare;
    if(!left||!current(ctx))return false;
    const things=[];
    for(const side of [left,right].filter(Boolean)){
      const own=closetItem(d,side),p=own||side;
      if(catalogId(p))things.push({річ:attachedCatalog(side,!!own)});
      else if(wardrobeId(p)||shopPhoto(p)){
        // Опису ще нема — їде саме фото, і річ опише розмова.
        const фото=await attachedPhoto(p),recorded=MirrorOwnRecord.recorded(p)&&!p.photoUnseen;
        if(recorded||фото.дані)things.push({фото,...(recorded?{річ:{...attachedOwn(p),звідки:'гардероб',...(shopPhoto(p)?{хоче_купити:true}:{лише_питає:true})}}:{})});
      }
    }
    if(!current(ctx))return false;
    const named=p=>(shopPhoto(p)&&p.unsaid?.includes('name')?'річ на фото':'«'+p.name+'»')+(!owned(d,p)&&typeof p.price==='number'?' за '+cash(p):'');
    вкластиРечіКупівліП(things);
    R.startWords('Чи варто купити '+named(left)+(right?(owned(d,right)?', якщо вже маю ':', якщо маю на вибір ')+named(right):'')+'?');
    return true;
  }
  function compareOptions(){R.dialog('З чим порівняти?','<div class="studio-menu">'+b('rack-compare-own','З моєю річчю','вішак')+b('rack-shop-photo','З річчю на фото','камера','right')+b('rack-compare-store','З річчю з каталогу','пошук')+'</div>');}
  function shopOptions(){R.dialog('Яку річ купуєш?','<div class="studio-menu">'+b('rack-shop-photo','Річ на фото','камера','left')+b('rack-left','Річ із каталогу','пошук')+'</div>');}
  // Її слово про посадку й стан — поруч із «Своя річ» усюди, де річ стоїть в образі.
  const ownLine=(d,p,own)=>[own,herWordLine(closetItem(d,p)||{})].filter(Boolean).join(' · ');
  function composePart(list,side,d){
    const items=list.map((p,i)=>'<button type="button" class="'+(i===0?'pair-variant-lead':'rack-mini')+'" data-ux="rack-edit" data-value="'+e(pieceValue(d,'draft',side,i))+'">'+photo(p)+'<span><b>'+e(p.name)+'</b><small>'+e(owned(d,p)?ownLine(d,p,'Своя річ'):cash(p))+'</small></span></button>').join('');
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
    return items.map((p,i)=>{
      const own=owned(d,p),v=pieceValue(d,'draft',side,i);
      const shop=p.url&&p.без_каталогу!==true?'<a class="studio-link" href="'+e(safeLink(p.url))+'" target="_blank" rel="noopener noreferrer">До крамниці</a>':'';
      return '<details class="pair-item-details"><summary>'+e(p.name)+'</summary><div class="rack-detail">'+photo(p)+'<div><b>'+e(own?ownLine(d,p,'Моя річ'):cash(p))+'</b><small>'+e(p.shop||kindWord(p))+'</small><p>'+e([p.hue,p.material].filter(Boolean).join(' · '))+'</p>'+shop+'</div></div>'+
        (side!==null?toolsLine([b('rack-replace','Не ця · замінити','оберт',v),b('rack-own-instead','Маю свою','вішак',v)]):'')+'</details>';
    }).join('');
  }
  function shelf(items,d,source,record){return '<div class="pair-piece-shelf" aria-label="Речі образу">'+items.map((p,i)=>'<button type="button" data-ux="rack-item" data-value="'+e(pieceValue(d,source,record,i))+'" aria-label="'+e(p.name)+'">'+photo(p)+'</button>').join('')+'</div>';}
  function reverse(record,d){
    return M.seal(record.things.map(t=>t.color),record.worn,76)+'<p><strong>'+e(record.name)+'</strong></p><small>'+e([record.occasion,record.date?new Intl.DateTimeFormat('uk-UA',{day:'numeric',month:'long',year:'numeric'}).format(record.date):''].filter(Boolean).join(' · '))+'</small><p>До придбання: '+e(receipt(record.things,d))+'</p>'+(record.worn?'<strong>'+заСтаттюП('Вдягала')+'</strong>':'');
  }
  async function chosen(side,ctx=scope()){
    if(![0,1].includes(side))return;
    const d=await load(ctx.profile);if(!current(ctx))return;const list=d.outfit.sets[side];if(!list.length)return compose(ctx);
    chosenSide=side;picker='';
    R.showExtra('manual-look','Варіант '+(side+1),R.pair.relation('<div class="pair-eyebrow">Ти</div>'+R.pair.person(),'','<div class="pair-eyebrow">Комплект</div>'+photo(list[0]),'pair-outfit')+
      shelf(list,d,'draft',side)+details(list,d,side)+toolsLine([b('rack-save-chosen','Зберегти образ','зберегти',side,'studio-primary'),b('compose','Обидва варіанти')]),b('compose','До варіантів','назад'),['Спитати про цей образ','Як носити разом '+list.map(p=>'«'+p.name+'»').join(', ')+'?']);
  }
  async function editPiece(value){
    const ctx=scope(),d=await load(ctx.profile),pos=visiblePosition(d,value);
    if(pos?.source!=='draft'||!current(ctx))return false;
    const {piece:p,record:side}=pos;
    R.dialog(p.name,'<div class="rack-detail">'+photo(p)+'<div><b>'+e(owned(d,p)?ownLine(d,p,'Своя річ'):cash(p))+'</b><p>'+e(p.shop)+'</p></div></div>'+toolsLine([b('rack-replace','Замінити','оберт',value,'studio-primary'),b('rack-drop','Прибрати з варіанта '+(side+1),'',value)]));
  }
  let replace=null;
  // І вибір комплекту, і вибір джерела задають той самий варіант для наступної речі.
  async function selectSide(side,ctx){
    if(![0,1].includes(side)||!current(ctx))return false;
    const draft=await load(ctx.profile);
    if(!current(ctx))return false;
    if(targetSide(draft)!==side){
      await change(d=>{d.outfit.side=side;},ctx.profile,draft);
      // Після закриття вибору джерела лишаються плитки поточної редакції.
      if(ctx.screen==='compose'&&current(ctx))await compose(ctx);
    }
    return current(ctx);
  }
  function pickSource(source,ctx){
    if(source==='closet')return closet('set',ctx);
    if(source==='catalog')return searchPage('set');
    R.dialog('Річ до образу','<div class="studio-menu">'+b('rack-set-store','З каталогу','пошук')+b('rack-set-own','З гардероба','вішак')+'</div>');
  }
  async function setPicker(side,ctx=scope(),source=''){
    if(!await selectSide(side,ctx))return false;
    replace=null;
    return pickSource(source,ctx);
  }
  async function replacePiece(value,ctx=scope(),source=''){
    const d=await load(ctx.profile),pos=visiblePosition(d,value);
    if(pos?.source!=='draft'||!current(ctx))return false;
    const back=chosenSide;
    if(!await selectSide(pos.record,ctx))return false;
    replace={side:pos.record,index:pos.index,profile:ctx.profile,back,draft:JSON.stringify(cache.get(ctx.profile).outfit)};
    return pickSource(source,ctx);
  }
  async function chooseSetItem(id){
    const ctx=scope(),pending=replace;
    if(picker!=='set'||!pending)return addToSet(id,ctx);
    if(pending.profile!==ctx.profile)return;
    const d=await load(ctx.profile),p=await lookup(id,d);if(!p||pending!==replace||!current(ctx))return false;
    if(JSON.stringify(d.outfit)!==pending.draft)throw Error('Комплект змінився. Обери заміну ще раз.');
    const list=pending.native||d.outfit.sets[pending.side],old=list[pending.index];
    if(!old)return false;
    if(list.some(it=>sameThing(it,p)))throw Error('Ця річ уже є в цьому варіанті.');
    pending.candidate={value:id,piece:p,expected:d};picker='';
    const half=(label,p)=>'<div class="pair-eyebrow">'+label+'</div>'+photo(p)+'<strong>'+e(p.name)+'</strong><small>'+e(owned(d,p)?'Моя річ':cash(p))+'</small>';
    R.showExtra('replacement','Замінити річ?',R.pair.relation(half('Була',old),'→',half('Натомість',p),'pair-replacement')+
      toolsLine([b('rack-accept-replacement','Взяти цю','так','','studio-primary'),b('rack-keep-piece','Залишити попередню'),b('rack-another','Ще варіант','оберт')]),b('rack-keep-piece','Назад','назад'),['Спитати про заміну','Чи підійде «'+p.name+'» замість «'+old.name+'»?']);
  }
  async function finishReplacement(accept){
    const ctx=scope(),old=replace;if(!old||old.profile!==ctx.profile)return;
    if(accept){
      const candidate=old.candidate;
      if(!candidate)return false;
      await change(d=>{
        if(JSON.stringify(d.outfit)!==old.draft)throw Error('Комплект змінився. Обери заміну ще раз.');
        const source=selectedPiece(d,candidate.value,candidate.piece);
        const list=old.native?[...old.native]:d.outfit.sets[old.side];
        list[old.index]=copyPiece(source);
        if(old.native)d.outfit={...blank().outfit,sets:[list,d.outfit.sets[1]]};
      },old.profile,candidate.expected);
    }
    if(!current(ctx)||old!==replace)return;
    if(!accept&&pendingCard?.replacement===old)finishCard(pendingCard,false,true);
    replace=null;
    if(old.native&&!accept){R.route('образи');return;}
    return [0,1].includes(old.back)?chosen(old.side,ctx):compose(ctx);
  }
  const saveTargets=new WeakMap(),stateTargets=new WeakMap(),editTargets=new WeakMap();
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
        const cards=d.saved.map(v=>'<button type="button" class="rack-saved-card" data-ux="rack-saved" data-value="'+e(v.id)+'">'+(M.seal(v.things.map(t=>t.color),v.worn,77)||photo(v.things.find(t=>imageUrl(t.image))||v.things[0]))+'<span><b>'+e(v.name)+'</b><small>'+e(v.worn?'Вдягала':receipt(v.things,d))+'</small></span></button>');
        const start=emptyShelf?'<button type="button" class="rack-first-look" data-ux="compose"><span class="rack-first-print" aria-hidden="true">'+Hand.art(M.get(),'welcome')+'</span><span>Зібрати перший образ '+ik('рух',18)+'</span></button>':toolsLine([b('compose','Зібрати вручну','плюс','','studio-primary')]);
        el.innerHTML=start+toolsLine([b('cases','Мої нагоди','зберегти')])+(cards.length?'<div class="rack-saved">'+cards.join('')+'</div>':'');
        for(const card of el.querySelectorAll('.rack-saved-card'))
          керуванняОбразомП(card,'manual:'+card.dataset.value,card.querySelector('b').textContent);
        оновитиВибірОбразівП();
        el.dataset.revision=signature;
      }
      const empty=$('біб-стан');
      if(empty)empty.hidden=БІБЛІОТЕКА_П.стан==='порожньо'&&(emptyShelf||d.saved.length>0);
    }).catch(err=>{
      if(p!==R.activeProfile()||!el.isConnected)return;
      delete el.dataset.revision;
      el.textContent=err?.message||unreadable().message;
      const empty=$('біб-стан');
      if(empty&&БІБЛІОТЕКА_П.стан==='порожньо')empty.hidden=true;
    });
  }
  let editConfirmation=null;
  async function editSaved(id,ctx,expectedDraft){
    if(!ctx.profile)return;
    if(expectedDraft===undefined){
      // Інша вкладка може змінити чернетку після того, як load() заповнив кеш.
      const {outfit}=await storage(ctx.profile);
      if(!current(ctx))return;
      expectedDraft=JSON.stringify(outfit);
      if(outfit.sets.some(list=>list.length)){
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
      const things=record.things.map(thing=>{
        linkInstance(thing);
        return {...thing};
      });
      d.outfit={name:record.name,id:record.id,editSide:0,side:0,sets:[things,[]]};
    },ctx.profile);
    if(current(ctx))await compose(ctx);
  }
  // Простір ідентифікаторів ручних образів не перетинається з ключами «прогін#номер».
  async function manualLooks(){
    const profile=R.activeProfile();
    if(!profile)return [];
    const d=await storage(profile);
    if(profile!==R.activeProfile())return [];
    return d.saved.map(v=>({ід:'manual:'+v.id,назва:v.name,вдягала:!!v.worn,
      відкрито:R.currentExtra()==='saved'&&selectedRecord===v.id}));
  }
  // Зміна ручних образів і позначок виконується в тій самій транзакції, що й видалення карток з журналом.
  async function savedForDeletion(p,ids){
    const d=await storage(p);
    return {revision:d.revision,saved:d.saved.filter(v=>ids.has('manual:'+v.id))};
  }
  function changeLooks(d,request,restore){
    const {вибір:ids,ручні:{saved:manual,revision:expected}}=request;
    const selected=v=>ids.has('manual:'+v.id);
    if(restore){
      const before=request.rack;
      if(!before)return null;
      if(!d||d.revision!==before.after||d.saved.some(selected))return false;
      // Фонове читання речей не змінює редакції. Повертаємо тільки вилучені картки на їхні місця.
      const saved=[...d.saved];
      for(const [index,look] of before.removed)saved.splice(index,0,look);
      return {...d,saved,outfit:before.outfit||d.outfit,wornCards:before.wornCards,revision:makeId()};
    }
    if(!d)return manual.length?false:null;
    const wornCards=(d.wornCards||[]).filter(id=>!ids.has(id));
    if(!manual.length&&wornCards.length===(d.wornCards||[]).length)return null;
    if(!Array.isArray(d.saved)||!d.outfit||d.version!==1)return false;
    if(manual.length&&(d.revision!==expected||JSON.stringify(d.saved.filter(selected))!==JSON.stringify(manual)))return false;
    const saved=d.saved.filter(v=>!selected(v)),revision=makeId();
    let outfit=d.outfit;
    if(outfit.id&&selected(outfit)){
      // Якщо це ще точна копія видаленого образу, очистити тільки його бік чернетки. Нові правки лишаються.
      const old=manual.find(v=>v.id===outfit.id),side=outfit.editSide??0,sets=[...outfit.sets];
      if(JSON.stringify(sets[side])===JSON.stringify(old.things))sets[side]=[];
      outfit={...outfit,id:'',name:'',sets};
      delete outfit.editSide;
    }
    const removed=[...d.saved.entries()].filter(([,v])=>selected(v));
    request.rack={removed,outfit:outfit===d.outfit?null:d.outfit,wornCards:d.wornCards,after:revision};
    return {...d,saved,wornCards,outfit,revision};
  }
  function refreshLooks(profile,d){
    cache.set(profile,d);
    if(profile!==R.activeProfile())return;
    if(!d.saved.some(v=>v.id===selectedRecord))selectedRecord=null;
    editConfirmation=null;offered.clear();
    library();
  }
  async function openManual(id){
    const ctx=scope();
    if(!ctx.profile)return null;
    const d=await storage(ctx.profile);
    const record=d.saved.find(v=>'manual:'+v.id===id);
    if(!record||!current(ctx))return null;
    cache.set(ctx.profile,d);
    await saved(record.id,ctx);
    return R.activeProfile()===ctx.profile&&R.currentExtra()==='saved'&&'manual:'+selectedRecord===id
      ?{ід:id,назва:record.name,вдягала:!!record.worn,відкрито:true}:null;
  }
  async function saved(id,ctx=scope()){
    const d=await load(ctx.profile);if(!current(ctx))return;
    const v=d.saved.find(r=>r.id===id);if(!v)return;selectedRecord=id;picker='';
    const first=v.things.find(t=>imageUrl(t.image))||v.things[0];
    R.showExtra('saved',v.name,R.pair.relation('<div class="pair-eyebrow">Образ</div>'+(first?photo(first):''),'','<div class="pair-eyebrow">Про образ</div>'+reverse(v,d),'pair-record')+
      shelf(v.things,d,'saved',id)+details(v.things,d,null)+toolsLine([b('rack-worn',заСтаттюП(v.worn?'Зняти позначку «Вдягала»':'Позначити «Вдягала»'),'так',v.id),b('rack-edit-saved','Редагувати','',v.id),b('look-delete-card','Видалити образ','','manual:'+v.id)]),b('library','Мої образи','назад'),['Спитати про збережений образ','Що можна змінити в образі «'+v.name+'» з речами '+v.things.map(p=>'«'+p.name+'»').join(', ')+'?']);
  }
  set('look-delete-card',id=>{
    const target=id||(П&&адресаОбразуП(П,Екран.стан.образ.поз));
    if(target)return запитатиВидаленняОбразівП([target]);
  });
  const registrations={
    'chat-own':ownFromChat,
    'rack-found':()=>showFound(),catalog:()=>searchPage(),anchor:()=>closet('anchor'),buy:()=>buy(),closet:()=>closet(),compose:()=>compose(),
    'rack-scan':()=>searchPage(picker||''),'rack-more':()=>$('rack-found')?moreFound():browseShelf(true),'rack-retry':()=>search(query),'rack-item':item,'rack-new-own':ownForm,'rack-import':importOwn,'rack-ask-look':askLook,
    'rack-use':id=>compareUse(id,picker==='right'?'right':'left',scope()),
    'rack-candidate':id=>compareUse(id,'',scope()),
    'rack-shop':shopOptions,'rack-shop-photo':shopForm,'rack-left':()=>searchPage('left'),'rack-right':compareOptions,'rack-compare-own':()=>closet('right'),'rack-compare-store':()=>searchPage('right'),
    'rack-decide':async v=>{
      const ctx=scope();
      await change(d=>{
        const p=d.compare.left;
        if(!p||p.без_каталогу===true||owned(d,p)||!['Беру','Відкласти'].includes(v))throw Error('Перевір вибір покупки.');
        if(v==='Беру'){
          // Річ на фото стає її річчю разом з описом: вдруге фото не читаємо.
          if(shopPhoto(p))p.id='own-'+p.id.slice(5);
          linkInstance(p);
          d.closet.unshift({...p});
        }
        d.compare.decision=v;
      },ctx.profile);
      if(current(ctx))await buy(ctx);
    },
    'rack-advice':askPurchase,
    'rack-own':async id=>{const ctx=scope(),use=picker;if(!ctx.profile)return;
      const draft=await load(ctx.profile),p=await lookup(id,draft);if(!p||!current(ctx))return false;
      await change(d=>{
        const source=selectedPiece(d,id,p);
        if(!closetItem(d,source)){
          const personal=copyPiece(source);
          delete personal.без_каталогу;
          d.closet.unshift(personal);
        }
      },ctx.profile,draft);
      if(!current(ctx))return;
      R.close();
      if(ctx.screen==='wardrobe')await closet(use,ctx);
      else if(ctx.screen==='manual-look')await chosen(chosenSide,ctx);
      else if(ctx.screen==='saved')await saved(selectedRecord,ctx);
      else R.say('Річ у гардеробі.');},
    'rack-ask-word':async id=>{const d=cache.get(R.activeProfile()),i=d?d.closet.findIndex(p=>p.id===id):-1;if(i<0)return false;await item(pieceValue(d,'closet',null,i));document.querySelector('#mirror-sheet .rack-ask [name=word]')?.focus();},
    'rack-state':value=>{
      const ctx=scope(),d=cache.get(ctx.profile),pos=d&&position(d,value);
      if(pos?.source!=='closet')return false;
      const p=pos.piece,wear=wearOf(p.slot),tick=(name,key,label,on)=>'<label><input type="checkbox" name="'+name+'" value="'+key+'"'+(on?' checked':'')+'>'+label+'</label>';
      R.dialog('Посадка й стан','<form id="rack-state-form"><p>'+e(p.name)+'</p><div class="rack-which">'+tick('fit','no','Не сидить на мені',p.fit==='no')+'</div><small>Стилістка не пропонуватиме цю річ.'+заСтаттюП(' Додати її до образу сама зможеш.')+'</small>'+
        (wear.length?'<div role="group" aria-label="Сліди носіння"><p>Сліди носіння</p><div class="rack-which">'+wear.map(k=>tick('wear',k,WEAR[k],p.wear?.includes(k))).join('')+'</div></div>':'')+
        '<button class="studio-primary" type="submit">Зберегти</button></form>');
      stateTargets.set($('rack-state-form'),{ctx,d,index:pos.index,use:picker});
    },
    'rack-edit-own':editOwn,
    'rack-remove-own':value=>{
      const d=cache.get(R.activeProfile()),pos=d&&position(d,value);
      if(pos?.source!=='closet')return false;
      R.dialog('Прибрати річ із гардероба?','<p>'+e(pos.piece.name)+'</p>'+toolsLine([
        b('rack-delete-own','Прибрати','',value,'studio-primary'),b('close-sheet','Залишити')]));
    },
    'rack-delete-own':async value=>{
      const ctx=scope(),use=picker,draft=await load(ctx.profile),pos=position(draft,value);
      if(pos?.source!=='closet'||!current(ctx))return false;
      await change(d=>takeOut(d,pos.index),ctx.profile,draft);
      if(current(ctx))await closet(use,ctx);
    },
    'rack-add-side':side=>setPicker(Number(side)), 'rack-set-store':()=>searchPage('set'),'rack-set-own':()=>closet('set'),'rack-add':chooseSetItem,'rack-edit':editPiece,
    'rack-choose':async v=>{const ctx=scope(),side=Number(v);if(await selectSide(side,ctx))return chosen(side,ctx);},'rack-save-chosen':v=>saveForm(Number(v)),
    'rack-another':()=>{
      leaveReplacement();
      return replace&&pickSource(replace.native?'closet':'',scope());
    },'rack-accept-replacement':()=>finishReplacement(true),'rack-keep-piece':()=>finishReplacement(false),
    'rack-own-instead':v=>replacePiece(v,scope(),'closet'),
    'rack-replace':v=>replacePiece(v),
    'rack-drop':async value=>{
      const ctx=scope(),draft=await load(ctx.profile),pos=visiblePosition(draft,value);
      if(pos?.source!=='draft'||!current(ctx))return false;
      await change(d=>{
        const list=d.outfit.sets[pos.record];
        list.splice(pos.index,1);
        if(!list.length&&pos.record===(d.outfit.editSide??0)){
          d.outfit.id='';d.outfit.name='';delete d.outfit.editSide;
        }
      },ctx.profile,draft);
      if(current(ctx))await compose(ctx);
    },
    'rack-save-outfit':saveForm,'rack-saved':id=>saved(id),
    'rack-worn':async id=>{const ctx=scope();await change(d=>{const r=d.saved.find(v=>v.id===id);if(r)r.worn=!r.worn;},ctx.profile);if(current(ctx))await saved(id,ctx);},
    'rack-edit-saved':id=>{editConfirmation=null;return editSaved(id,scope());},
    'rack-confirm-edit':token=>{const pending=editConfirmation;
      if(!pending||pending.token!==token||!current(pending.ctx))return;
      editConfirmation=null;return editSaved(pending.id,pending.ctx,pending.expectedDraft);}
  };
  Object.entries(registrations).forEach(([name,fn])=>set(name,fn));
  document.addEventListener('submit',ev=>{
    if(ev.target.id!=='rack-state-form')return;ev.preventDefault();
    const form=ev.target,fd=new FormData(form),target=stateTargets.get(form);
    once(async()=>{
      if(!target||!current(target.ctx))return;
      await change(d=>{
        setHerWord(d.closet[target.index],{fit:fd.get('fit')==='no'?'no':'yes',wear:fd.getAll('wear')});
      },target.ctx.profile,target.d);
      if(!current(target.ctx)||$('mirror-sheet').open&&!form.isConnected)return;
      R.close();
      if(target.ctx.screen==='wardrobe')await closet(target.use,target.ctx);else R.say('Записано.');
    })();
  });
  // Вибране фото йде одразу, з уже написаним словом; саме слово — після «Відповісти».
  async function answerAsk(form,file){
    const ctx=scope(),field=form.elements.image,word=String(form.elements.word?.value||'').trim();
    if(!file&&!word){formError(form.elements.word,'Додай фото або напиши слово.');return;}
    let image='';
    field.disabled=true;
    try{image=await localPhoto(file);}
    catch(err){
      console.warn('Друге фото речі не прочиталося',err);
      if(current(ctx)&&form.isConnected){field.disabled=false;field.value='';formError(field,'Фото не прочиталось. Спробуй інше.');}
      return;
    }
    if(ctx.profile!==R.activeProfile())return;
    try{await MirrorOwnRecord.answer(form.dataset.ownAsk,{image,word});}
    finally{field.disabled=false;}
    if(current(ctx)&&form.isConnected&&form.closest('#mirror-sheet'))R.close();
  }
  document.addEventListener('change',ev=>{
    const f=ev.target;
    if(f.matches('.rack-ask [name=image]')&&f.files[0])once(answerAsk)(f.form,f.files[0]);
  });
  document.addEventListener('submit',ev=>{
    if(!ev.target.matches('.rack-ask'))return;ev.preventDefault();
    if(ev.target.elements.word)once(answerAsk)(ev.target,null);
  });
  document.addEventListener('submit',ev=>{
    if(ev.target.id!=='rack-edit-form')return;ev.preventDefault();
    const form=ev.target,fd=new FormData(form),target=editTargets.get(form),name=String(fd.get('name')).trim(),slot=fd.get('slot');
    once(async()=>{
      if(!target||!current(target.ctx))return;
      await change(d=>{
        const p=d.closet[target.index];
        const was=p.slot,fresh=(k,v)=>v&&(v!==p[k]||p.unsaid?.includes(k))?{[k]:v}:{};
        const told={...fresh('name',name),...fresh('slot',slot)};
        if(told.name||told.slot)renamed(p);
        describe(d,p,{...(name?{name}:{}),...(slot?setKind(slot):{})});
        // Вид, обраний рукою, новіший за вид, який вона виправила в розмові.
        if(slot&&slot!==was)delete p.said?.record?.kind;
        const colour=String(fd.get('colour')||'').trim();
        setHerWord(p,{wear:p.wear||[],...(colour!==hueOf(p)?{colour}:{})});
        saidNow(p,told);
      },target.ctx.profile,target.d);
      void MirrorOwnRecord.wake();
      if(!current(target.ctx)||$('mirror-sheet').open&&!form.isConnected)return;
      R.close();
      if(target.ctx.screen==='wardrobe')await closet(target.use,target.ctx);else R.say('Записано.');
    })();
  });
  document.addEventListener('submit',ev=>{
    if(ev.target.id!=='rack-shop-form')return;ev.preventDefault();
    const form=ev.target,fd=new FormData(form),ctx=scope(),side=fd.get('side')==='right'?'right':'left';
    const name=String(fd.get('name')).trim(),price=Number(String(fd.get('price')).replace(/[^\d]/g,''));
    if(!fd.get('image')?.size){formError(form.elements.image,'Додай фото речі.');return;}
    const submit=form.querySelector('button[type=submit]');submit.disabled=true;
    once(async()=>{
      let image;
      try{image=await localPhoto(fd.get('image'));}
      catch(err){
        console.warn('Фото речі з крамниці не прочиталося',err);
        if(current(ctx)&&form.isConnected)formError(form.elements.image,'Фото не прочиталось. Спробуй інше.');
        return;
      }
      const p={id:'shop-'+makeId(),name:name||NAMELESS,image,shop:'',price:price||null,...setKind(''),color:'',hue:'',url:'',material:'',unsaid:[...(name?[]:['name']),'slot']};
      await change(d=>{d.compare[side]=p;d.describeNotice=true;d.compare.decision=owned(d,d.compare.left)?'Беру':'';},ctx.profile);
      void MirrorOwnRecord.wake();
      if(!current(ctx)||$('mirror-sheet').open&&!form.isConnected)return;
      R.close();await buy(ctx);
    })().finally(()=>{if(submit.isConnected)submit.disabled=false;});
  });
  document.addEventListener('submit',ev=>{
    if(!['rack-own-form','rack-save-form'].includes(ev.target.id))return;ev.preventDefault();const form=ev.target,fd=new FormData(form),ctx=scope(),pid=ctx.profile,use=picker,occasion=R.pair.occasionLabel();
    if(chatFiles.has(form))fd.set('image',chatFiles.get(form));
    const name=String(fd.get('name')).trim();
    if(!name&&form.id==='rack-save-form'){formError(form.elements.namedItem('name'),'Введи назву.');return;}
    if(!name&&!fd.get('image')?.size){formError(form.elements.image,'Додай фото або назви річ.');return;}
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
        const slot=fd.get('slot'),unsaid=[...(name?[]:['name']),...(slot?[]:['slot'])];
        const p={id:'own-'+makeId(),name:name||NAMELESS,image,shop:'',price:null,...setKind(slot),color:fd.get('color'),hue:String(fd.get('hue')||'').trim(),url:'',material:'',...(unsaid.length?{unsaid}:{})};
        await change(d=>{d.closet.unshift(p);d.describeNotice=true;},pid);
        void MirrorOwnRecord.wake();
        // Поки фото читалось, вона могла закрити форму чи відкрити наступну: річ уже її, а відкритого не чіпаємо.
        if(!current(ctx)||$('mirror-sheet').open&&!form.isConnected)return;await closet(use,ctx);return;}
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
  const repaintArtwork=once(async()=>{if(R.currentExtra()==='compose')await compose();else if(R.currentExtra()==='manual-look')await chosen(chosenSide);else if(R.currentExtra()==='saved'&&selectedRecord)await saved(selectedRecord);else if(режимЕкрана()==='бібліотека')library();});
  // Екран малює одразу: гардероб, якого ще не читали, довантажується, і екран перемальовується.
  function shownRack(){
    const p=R.activeProfile();
    if(p&&!cache.has(p)&&!handles.has(p))load(p).then(()=>{if(R.activeProfile()===p)R.refresh();}).catch(err=>{if(R.activeProfile()===p)R.say(err?.message||unreadable().message);});
    return cache.get(p);
  }
  const nativeWorn=id=>!!shownRack()?.wornCards?.includes(id);
  // Фото речі гардероба за її адресою: в образі ядра стоїть лише адреса.
  const ownImage=id=>shownRack()?.closet.find(p=>p.id===id&&wardrobeId(p))?.image||'';
  // Фото будь-якої речі гардероба, і своєї, і з каталогу: оцінка радить річ за адресою.
  const closetImage=id=>imageUrl(shownRack()?.closet.find(p=>p.id===id)?.image)||'';
  /* Гардероб для добору образів (`річ_гардероба.для_добору`): своя річ — записом без зображення, річ каталогу з позначкою
     «Маю цю річ» — ідом, коли під ним той самий товар. Котра придатна, вирішує ядро. */
  async function wardrobe(){
    const p=R.activeProfile();
    if(!p)return [];
    const rows=await Promise.all((await load(p)).closet.map(async it=>{
      if(wardrobeId(it))return {...attachedOwn(it),photo:!!it.image};
      if(!catalogId(it))return null;
      const now=await I.get(it.id);
      return now?.id===it.id&&sameThing(it,slim({...now,catalog:true}))?{id:it.id,catalog:true,...herWord(it)}:null;
    }));
    return rows.filter(Boolean);
  }
  async function toggleNativeWorn(id){
    const profile=R.activeProfile();
    if(!id||typeof П==='undefined'||!П?.картки?.some((_,i)=>адресаОбразуП(П,i)===id))return;
    await change(d=>{const ids=new Set(d.wornCards||[]);if(ids.has(id))ids.delete(id);else ids.add(id);d.wornCards=[...ids];},profile,cache.get(profile),ЗБЕРЕЖЕНІ_ПРОГОНИ_П.has(П)?П:null);
  }
  // Переносимо образ стилістки в ручний комплект лише після вибору й прийняття заміни.
  async function substituteNative(value){
    const [pos,j]=value.split('|').map(Number),pack=П,card=pack?.картки?.[pos];
    if(!card?.речі?.[j]||режимЕкрана()!=='образи')return false;
    const ctx=scope(),d=await load(ctx.profile);
    if(!current(ctx)||pack!==П||card!==pack.картки?.[pos]||document.documentElement.dataset.pairLooks==='blind')return false;
    const native=речіДляПоказуП(card,pack).map((p,i)=>slim({
      id:p.id||'piece-'+i,name:p.назва||'Річ',price:p.ціна,shop:p.id?.includes('@')?крамниця(p.id):'',
      slot:p.слот,owned:p.власна,без_каталогу:p.без_каталогу,image:кадриРечі(p)[0]||'',color:p.hex,url:p.урл}));
    replace={side:0,index:j,profile:ctx.profile,back:0,native,draft:JSON.stringify(d.outfit)};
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
    'rack-import','rack-scan','rack-more','rack-retry','rack-new-own','rack-shop','rack-shop-photo','rack-left','rack-right','rack-decide',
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
  // Її речі для розмови: ті самі рядки, що для добору (`wardrobe`), з назвою, видом і кодами запису, без фото. Номер `ід`
  // («h1») — для моделі; річ без жодного запису його не має: судити її й поставити в образ ще нема з чого.
  async function ownThings(){
    const p=R.activeProfile();
    if(!p)return [];
    const ready=new Map((await wardrobe()).map(row=>[row.id,row]));
    return (await load(p)).closet.map((it,n)=>{
      const row=ready.get(it.id);
      return {name:it.name,slot:it.slot,hue:hueOf(it),...herWord(it),
        ...(row&&(row.catalog||MirrorOwnRecord.known(it))?{ід:'h'+(n+1),kind:it.slot,запис:row}:{})};
    });
  }
  // «Ця спідниця тисне», сказане в розмові, — те саме, що форми «Посадка й стан» і «Змінити річ». Повертає річ, як її записано, а
  // null — речі за ід уже нема чи нема що записати.
  async function markThing(id,said){
    const ctx=scope(),thing=(await ownThings()).find(p=>p.запис?.id===id);
    if(!thing||!['fit','wear','colour','record','name'].some(k=>said[k]))return null;
    const same=p=>p.id===thing.запис.id;
    const d=await change(d=>{
      const p=d.closet.find(same);
      if(said.name){if(said.name!==p.name)renamed(p);describe(d,p,{name:said.name});saidNow(p,{name:said.name});}
      setHerWord(p,said);
    },ctx.profile);
    void MirrorOwnRecord.wake();
    if(current(ctx)&&ctx.screen==='wardrobe'&&!$('mirror-sheet').open)await closet(picker,ctx);
    const p=d.closet.find(same);
    return {name:p.name,...(said.fit?{fit:p.fit||'yes'}:{}),...(said.wear?{wear:p.wear||[],signs:(p.wear||[]).map(k=>WEAR[k].toLowerCase())}:{}),
      ...(said.colour?{colour:p.said.colour}:{}),...(said.record||said.name?{corrected:true}:{})};
  }
  // «Вже продала» в розмові: дотик під відповіддю прибирає саме ці речі й лишає людину в розмові. → скількох прибрано.
  async function removeThings(ids){
    const ctx=scope(),draft=await load(ctx.profile),there=ids.filter(id=>draft.closet.some(p=>p.id===id));
    if(!there.length)return 0;
    await change(d=>there.forEach(id=>takeOut(d,d.closet.findIndex(p=>p.id===id))),ctx.profile,draft);
    if(current(ctx)&&ctx.screen==='wardrobe'&&!$('mirror-sheet').open)await closet(picker,ctx);
    return there.length;
  }
  const closetPhoto=async id=>{await load(R.activeProfile());return closetImage(id);};
  async function chatActions(){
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
    function sources(button,value,label){
      for(const [source,from] of [['closet','з гардероба'],['catalog','з каталогу']]){
        const run=button.dataset.ux==='rack-add-side'?()=>setPicker(Number(value),ctx,source):()=>replacePiece(value,ctx,source);
        offer(button,'rack-source',value,label+' · '+from,run);
      }
    }
    for(const button of host.querySelectorAll('button[data-ux]:not(:disabled)')){
      const {ux:key,value=''}=button.dataset;
      if(button.closest('[hidden]'))continue;
      /* повтор пошуку словами — новий хід розмови: посеред ходу його не почати, і модель шукає сама (`find_item`) */
      if(key==='rack-retry'&&query)continue;
      if(key==='take-photo'||key==='rack-advice'){
        const label=key==='take-photo'?'Підготувати питання про мою річ із фото':'Підготувати питання про покупку';
        offer(button,key,value,label,async()=>{
          if(key==='take-photo')R.startWords('Збери образ під мою річ.');
          else await registrations[key]();
          return !!$('чат-поле').value.trim();
        },'чернетка');
      }else if(key==='rack-item'){
        const p=visiblePiece(d,value);if(!p)continue;
        const n=$('rack-found')?shown.findIndex(it=>it.id===value)+1:0;
        const title=[n&&n<=shownSearch.варіанти.length?'Варіант '+n:'',p.name,p.shop,p.hue,owned(d,p)?'Моя річ':cash(p)].filter(Boolean).join(' · ');
        offer(button,key,value,'Переглянути · '+title);
        for(const [action,label,target=value] of itemActions(p,d))
          offer(button,action,target,label+' · '+title,null,action==='rack-ask-look'?'чернетка':undefined);
      }else if(key==='rack-edit'){
        const pos=visiblePosition(d,value);
        if(pos?.source!=='draft')continue;
        const title=' · Варіант '+(pos.record+1)+' · '+pos.piece.name;
        offer(button,key,value,'Переглянути'+title);
        sources(button,value,'Замінити'+title);
        offer(button,'rack-drop',value,'Прибрати з комплекту'+title);
      }else if(controls.has(key)){
        let label=button.textContent.trim();
        if(['rack-add-side','rack-choose','rack-save-chosen'].includes(key))label+=' · Варіант '+(Number(value)+1);
        if(key==='rack-replace'||key==='rack-own-instead'){
          const pos=visiblePosition(d,value);
          if(pos?.source!=='draft')continue;
          label+=' · '+pos.piece.name;
        }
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
      if(err?.stale)reportFailure(op.ctx,err);
      throw err;
    }
    if(op.ctx.profile!==R.activeProfile())return null;
    if(op.kind!==undefined)return {done:true,name:op.назва,...(op.kind?{[op.kind]:true}:{})};
    const sheet=$('mirror-sheet').open;
    const after=cache.get(op.ctx.profile);
    if(!sheet&&after===op.d&&current(op.ctx)&&op.host.contains(op.button)
      &&!['pair-reverse','rack-more','rack-retry'].includes(op.action))return null;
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
  window.Rack={searchColour:name=>searchPage('','Знайди речі цього кольору — '+name),eraseProfile,resumeErase,found,showFound,leaveReplacement,manualLooks,openManual,storageKey:key,savedForDeletion,changeLooks,refreshLooks,purpose:()=>picker,resetScreen,ownThings,markThing,removeThings,closetPhoto,chatActions,runAction,library,repaintArtwork,wardrobe,ownImage,closetImage,localPhoto,nativeWorn,toggleNativeWorn:once(toggleNativeWorn),substituteNative:once(substituteNative)};
  MirrorOwnRecord.start({profile:R.activeProfile,ready:R.modelReady,own:p=>wardrobeId(p)||shopPhoto(p),things:readable,show:showRecords,named:nameFromRecord,
    read:p=>storage(p).then(d=>takeRecords(p,d)),write:(p,edit)=>storage(p,edit,true).then(d=>takeRecords(p,d))});

})();
