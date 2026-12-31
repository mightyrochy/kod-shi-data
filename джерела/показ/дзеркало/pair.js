"use strict";

// The object in the centre stays in place while the conversation opens below it.
window.createMirrorPair = function(R) {
  const {node,button:b,escape:e,ik,money,tone}=R, M=window.MirrorMaterial;
  /* Сторінка сценарію живе в стані екрана (`Екран.стан.сторінка`); тут лише слід: який режим рендер бачив і чи сторінку
     щойно задано переходом (тоді вхід у режим її не скидає на типову). */
  let modeSeen='', testing=false, caseIdentity='', forced=false;
  const page=()=>Екран.стан.сторінка;
  const setPage=name=>Екран.змінити({сторінка:name});
  const stages=new Set(['mirror','occasion','understood']);
  const host=node('pair-scene'), choices=node('mirror-occasions');
  const byText=id=>node(id)?.textContent.trim()||'';
  const photoURL=value=>typeof value==='string'&&/^(?:blob:|data:image\/|https?:)/i.test(value)?value:'';
  const bodyPhoto=()=>photoURL(node('ф-зріст')?.querySelector('img')?.getAttribute('src'));
  const image=(url,label,cls='')=>photoURL(url)?'<img class="'+cls+'" src="'+e(url)+'" alt="'+e(label)+'">':'';
  const action=(key,name,val='',primary=false)=>b(key,name,'',val,primary?'studio-primary':'studio-text');
  /* Та сама розмітка лишається на місці, лише поки в елементі стоять вузли, які сюди поклали: вміст могли забрати
     (малюнок збору переходить на картку) чи змінити повз `place` — тоді він малюється наново. */
  function place(el,html){
    const now=[...el.childNodes],own=el._pairNodes;
    if(el._pairMarkup===html&&own?.length===now.length&&now.every((n,i)=>n===own[i]))return;
    el._pairMarkup=html;el.innerHTML=html;el._pairNodes=[...el.childNodes];
  }
  function relation(left,sign,right,cls='',name=''){
    return '<div class="pair-spread '+cls+'"><section class="pair-left">'+left+'</section><span class="pair-axis" aria-label="'+e(name||sign)+'">'+e(sign)+'</span><section class="pair-right">'+right+'</section></div>';
  }
  function person(){
    const pic=bodyPhoto();
    return '<button type="button" class="pair-image pair-person-photo" data-ux="pair-photo" aria-label="'+(pic?'Змінити фото на повний зріст':'Додати фото на повний зріст')+'">'+(pic?image(pic,'Твоє фото'):'<span class="pair-photo-add">'+ik('камера',27)+'<strong>Додати фото</strong></span>')+'</button>';
  }
  const label=(name,value)=>'<div class="pair-eyebrow">'+e(name)+'</div>'+value;
  const family=()=>[['шкіра','Шкіра'],['волосся','Волосся'],['очі','Очі'],
    ...(чоловікП()&&КОЛІР.борода?[['борода',назваБородиП(КОЛІР)]]:[])].map(([key,name])=>[tone(КОЛІР[key]),name]);
  function swatches(colors){
    return '<div class="pair-swatches">'+colors.map(([c,name])=>'<div><i'+(c?' style="background:'+c+'"':'')+'></i><span>'+e(name)+'</span></div>').join('')+'</div>';
  }
  const homeArt=new Map(), seenGarments=new Map();
  let reverseKey='',failureEvent='',testingShelf=false,openingBlind=false;
  const cardKey=адресаОбразуП;
  const measurements=()=>[['мр-зріст','Зріст'],['мр-талія','Талія']].filter(([id])=>Number(node(id)?.value)>0).map(([id,name])=>'<small>'+name+' · '+e(node(id).value)+' см</small>').join('');
  function home(){
    return '<div class="pair-start-actions">'+action(R.hasCase()?'pair-summary':'pair-occasion','Зібрати образ','',true)+action('assess','Оцінити вбрання')+'</div>'+
      '<div class="pair-shortcuts">'+b('library','Мої образи','збірка')+b('anchor','Під мою річ','вішак')+b('buy','Купити чи ні?','сумка')+b('catalog','Знайти річ','пошук')+b('closet','Мої речі','шафа')+b('compose','Зібрати вручну','плюс')+'</div>'+
      '<div class="pair-future-link">'+action('features','Можливості')+' · '+action('pair-plans','У планах')+'</div>';
  }

  function row(left,sign,right,css='',дія='',значення=''){
    const атрибути=дія?' data-ux="'+e(дія)+'" data-value="'+e(значення)+'"':'';
    return '<div class="pair-fact '+css+'"'+атрибути+'><div>'+left+'</div><i aria-hidden="true">'+e(sign)+'</i><div>'+right+'</div></div>';
  }
  const fields=[['нагода','Нагода','сц-нагода'],['місце','Місце','сц-місце'],['дрес','Ошатність','сц-дрес'],['коли','Коли й погода',''],['макіяж','Макіяж','сц-макіяж'],['прикраси','Прикраси','сц-прикраси'],['мета','Мета','сц-мета']];
  /* «Люстерко зрозуміло» показує Ситуацію: її уривок
     ліворуч, назва поля й значення праворуч; виведене Люстерком (ошатність, рух, пора дня) так і підписане. Кожен рядок
     можна виправити («Змінити» — редактор того поля, а запису без поля — її слова в чат для правки) чи прибрати («Прибрати» — `правкаЯдромП(поле, null)`): правка
     пише лише це поле з джерелом «форма» (наряд Розмова-одне-розуміння). «Твоїми словами» — сказане поза полями. */
  const coreEditor={подія:'нагода',місце:'місце',ошатність:'дрес',частина_дня:'коли',смуга_погоди:'коли',опади:'коли',температура:'коли'};
  /* виведене без її слів — з того, що вона обрала: щабель ошатності з нагоди на картці (наряд #5651) */
  const coreFrom={подія:'твоєї нагоди'};
  function coreFacts(card){
    const rows=[];
    for(const r of рядкиЯдраСловамиП(card)){
      const said=r.уривок?'«'+e(r.уривок)+'»':null;
      const from=r.виведено&&!said?(r.з_чого||[]).map(п=>coreFrom[п]).filter(Boolean).join(', '):'';
      const left=r.виведено&&(said||from)?'<small>Люстерко вивело з</small> '+(said||e(from)):said||(r.форма?'Твій вибір':null);
      if(!left)continue;
      const edit=coreEditor[r.поле]?action('pair-edit','Змінити',coreEditor[r.поле]):r.уривок?action('pair-correct-words','Змінити',r.уривок):'';
      const ops='<div class="pair-inline">'+edit+action('pair-core-remove','Прибрати',r.поля.join('\n'))+'</div>';
      rows.push(row(left,r.виведено?'≈':'=','<small>'+e(r.назва)+'</small>'+(r.значення?'<strong>'+e(r.значення)+'</strong>':'')+ops,r.виведено?'derived':''));
    }
    /* етап дня без свого рядка поля: редактора нема, тож правка — її словами в чат */
    for(const r of етапиЯдраСловамиП(card))
      rows.push(row('«'+e(r.уривок)+'»','=','<small>'+e(r.назва)+'</small>'+(r.значення?'<strong>'+e(r.значення)+'</strong>':'')+
        '<div class="pair-inline">'+action('pair-correct-words','Змінити',r.уривок)+'</div>'));
    /* сказане поза полями — її словами окремим рядком: воно лишається в ситуації, уточнювати тут нічого */
    const said=[...new Set(card.не_записано||[])];
    if(said.length)rows.push(row(said.map(p=>'«'+e(p)+'»').join(' · '),'=','<small>Твоїми словами</small>','unplaced'));
    const rejected=card.не_прийнято||[];
    if(rejected.length){
      const слова=rejected.join('\n');
      rows.push(row(rejected.map(p=>'«'+e(p)+'»').join(' · '),'?',
        '<small>Не записано</small>'+action('pair-correct-words','Змінити',слова),'unplaced','pair-correct-words',слова));
    }
    return rows;
  }
  function occasionLabel(){
    const value=полеВипадкуП('сц-нагода');
    return знайти(ДОВІДНИК.нагоди,value)?.підпис||'';
  }
  function understood(){
    const utterances=ЧАТ_П.filter(n=>n.хто==='людина'&&n.текст&&(n.тема==='сценарій'||!n.тема));
    const card=картаСценаріюЯдраП();
    const nativeFacts=card?coreFacts(card):[];
    const selected=occasionLabel();
    let content='<div class="pair-column-titles"><span>'+заСтаттюП('Ти сказала')+'</span><span>Люстерко зрозуміло</span></div>';
    if(selected&&!nativeFacts.length)content+=row('<strong>'+e(selected)+'</strong>','=',b('pair-edit',selected,'','нагода','studio-text pair-confirmed'),'key');
    if(nativeFacts.length)content+=nativeFacts.join('');
    /* сказане, якого модель не читала, стоїть поруч із фактами; прочитане — лише фактами, а поки картка їх не має
       (хід триває чи нічого не записав) — останньою реплікою */
    const unread=utterances.filter(неПрочитанаП);
    for(const note of unread)content+=row('«'+e(note.текст)+'»','·','Збережено в нагоді','unread');
    if(utterances.length&&!unread.length&&!nativeFacts.length)content+=row('«'+e(utterances.at(-1).текст)+'»','…','Очікує уточнення');
    if(!selected&&!utterances.length&&!nativeFacts.length)content+=row(action('pair-occasion','Обрати нагоду'),'?','Куди збираєшся?');
    const more=fields.filter(([key])=>key!=='нагода'&&(key!=='макіяж'||макіяжПропонуємоП())).map(([key,title])=>{
      const val=byText('зн-'+key);
      const filled=val&&!/^(—|не (обрано|вказано)|не задано|за нагодою)$/i.test(val);
      return '<button type="button" data-ux="pair-edit" data-value="'+key+'"><span>'+title+'</span><strong>'+e(filled?val:'Додати')+'</strong></button>';
    }).join('');
    const intent=[['приховати','Тихо'],['лестити','Звично'],['експресія','Помітно']].map(([key,name])=>'<button type="button" data-ux="pair-goal" data-value="'+key+'" aria-pressed="'+(полеВипадкуП('сц-мета')===key)+'">'+name+'</button>').join('');
    const status=зрізЗбиранняП().статус?.код,failed=['збій','збій_каталогу'].includes(status);
    const retry=failed?relation('Моя нагода','×','<strong>Образ не зібрано</strong>'+action('pair-build','Повторити'),'pair-failure'):'';
    return retry+'<div class="pair-understanding">'+content+'</div><p class="pair-intent-title" id="pair-intent-title">Скільки уваги</p><div class="pair-intent" role="group" aria-labelledby="pair-intent-title">'+intent+'</div><details class="pair-conditions"><summary>Уточнити умови</summary><div>'+more+'</div>'+action('pair-future','Прогноз погоди · у планах','weather')+'</details>'+
      '<div class="pair-links">'+action('pair-palette','Барви образу')+action('pair-save-case','Зберегти нагоду')+'</div>'+
      '<div class="pair-actions">'+action('pair-build','Так, збирай','',true)+action('compose','Зібрати вручну')+'</div>';
  }
  /* Сторінку сценарію задає перехід: стан міняється до малювання, а не після. */
  function enter(name){forced=true;modeSeen='сценарій';setPage(name);}
  function stage(name){
    if(!stages.has(name))return;
    /* доки знайомство триває, «до люстерка» — це назад у нього */
    R.go(name==='mirror'?{mode:домашнійРежим(),page:name,top:true}:{mode:'сценарій',page:name,top:true});
  }
  function openEdit(key){
    if(!fields.some(([k])=>k===key))return;
    перемкнутиРедактор('ред-'+key);
  }
  function nativePalette(){
    const host=node('mirror-my-colors');if(!host)return;
    const palette=чинніБарвиП()?ПАЛІТРА:null;
    /* її білий і метал ядро каже раз для всіх палітр; метал — словом, без вигаданого кольору */
    const {кольори=[]}=palette?.її_білий_і_метал||{},чому=кольори.length&&ПАЛ_ТЕКСТИ[КЛЮЧ_БІЛОГО_Й_МЕТАЛУ_П];
    const own=[...family(),...кольори.map(к=>[к.hex&&tone(к.hex),к.роль==='метал'?'Метал — '+к.назва:'Білий'])];
    /* одна дія про її барви на стан: є — «Виправити» під ними, бракує — «Додати барви» */
    const є=кольориЄП();
    place(host,label('Обличчя, білий і метал',swatches(own)+(чому?'<p>'+e(чому)+'</p>':''))+
      '<div class="pair-actions">'+action('my-colors',є?'Виправити':'Додати барви')+action('pair-summary','Моя нагода')+'</div>');
  }
  let reveal=null, pendingBuild=null, buildStarted=0, freshPack=null, freshProfile='';
  const buildingCards=new WeakSet(),decodedImages=new WeakMap();
  const fittingAttempts=new WeakMap();
  const automaticFittingCard=c=>c&&!c.збій&&c.речі?.length;
  // Щойно зібрана пачка цього профілю: вихід у профіль чи на інший екран її не старить, новий збір — замінює.
  // Збережений запис відкривається копією, тож свіжим не стає.
  const freshLooks=()=>!testing&&(pendingBuild||freshPack===П&&freshProfile===АКТИВНИЙ);
  // Чи чекає образ свіжої пачки на самочинну примірку. «Нема фото» спробою не є: доки фото нема, про це каже стан
  // примірки, а коли фото з'явилось (змінився слот) — образ приміряється сам.
  const awaitsFitting=(card,index)=>{
    const {іде,код}=показПриміркиП(index),state=показПриміркиП_стан(card),attempt=fittingAttempts.get(card);
    // Почала примірку сама — самочинної для цього складу вже не треба.
    const tried=attempt?.речі===card.речі||state.речі===card.речі;
    return automaticFittingCard(card)&&!кадрПоказуП(card)&&!іде&&код!=='нема_фото'&&
      (!tried||state.код==='нема_фото'&&attempt?.фото!==ЗМІНА_ФОТО_П);
  };
  // Образ, який вона змінила, приміряється сам — хоч би звідки його відкрито. Міняє кілька речей підряд — примірка одна,
  // після останньої: чекаємо, доки йде заміна, відкрита річ і ще трохи після них.
  const FITTING_PAUSE=5000;
  let pauseTimer=0,sheetClosed=0;
  node('mirror-sheet').addEventListener('close',()=>{sheetClosed=Date.now();R.refresh();});
  const fitsItself=card=>!testing&&(freshLooks()||СКЛАД_ЗМІНЕНО_П.has(card));
  function stillChanging(card,index){
    const changed=СКЛАД_ЗМІНЕНО_П.get(card);
    if(показЗаміниП(index).іде)return true;
    if(!changed)return false;
    if(node('mirror-sheet').open)return true;
    const left=Math.max(changed,sheetClosed)+FITTING_PAUSE-Date.now();
    if(left<=0)return false;
    clearTimeout(pauseTimer);pauseTimer=setTimeout(()=>R.refresh(),left);
    return true;
  }
  function waitView(){
    const s=зрізЗбиранняП(),failed=s.готово&&!s.успіх;
    const target=node('mirror-making');if(!target)return;
    if(!failed && ЗБ?.хід_збору){
      if(target.querySelector('.assembly-host')?._assembly!==ЗБ) {
        MirrorAssembly.stop(target.querySelector('.assembly-host'));
        target.innerHTML='<div class="assembly-host"></div>';
      }
      const host=target.querySelector('.assembly-host');
      MirrorAssembly.render(host,ЗБ,{day:occasionLabel(),portrait:photoURL(node('ф-портрет')?.querySelector('img')?.src),
        tones:family().map(([color])=>color)});
      return;
    }
    MirrorAssembly.stop(target.querySelector('.assembly-host'));
    place(target,failed?'<div class="pair-making-art">'+M.error()+'</div>':'<div class="pair-making-art" data-reveal-art aria-label="Збираю образ"></div>');
  }
  // Сама приміряється лише відкрита картка, кожен її склад — один раз: зі свіжого збору або змінена. Збережений запис, якого
  // вона не міняла, і сліпий перегляд — без автозапуску.
  function advance(mode,extra){
    if (extra || mode!=='очікування') MirrorAssembly.stop(node('mirror-making')?.querySelector('.assembly-host'));
    const s=зрізЗбиранняП();
    if(mode==='очікування'&&s.є&&!s.готово){
      pendingBuild=Number(s.почато)||Date.now();buildStarted=pendingBuild;freshPack=null;
    }
    const pack=mode==='образи'&&!extra&&typeof П!=='undefined'?П:null;
    const index=Number(Екран.стан.образ?.поз||0),card=pack?.картки?.[index];
    if(mode==='образи'&&!extra&&(freshLooks()||card&&fitsItself(card))){
      if(automaticFittingCard(card)){
        if(freshLooks()){freshPack=pack;freshProfile=АКТИВНИЙ;pendingBuild=null;}
        if(awaitsFitting(card,index)&&!stillChanging(card,index)){
          buildingCards.add(card);fittingAttempts.set(card,{речі:card.речі,фото:ЗМІНА_ФОТО_П});void приміряти(index,{автоматично:true});
        }
      }
    }else if(!['очікування','образи'].includes(mode))pendingBuild=null;
    const art=!extra&&(mode==='очікування'?node('mirror-making'):mode==='образи'?node('mirror-look-sides'):null)?.querySelector('[data-reveal-art]');
    if(reveal&&(reveal.host!==art||reveal.theme!==M.get())){reveal.stop();reveal=null;}
    if(art&&!reveal){
      const start=Number(art.dataset.started)||buildStarted||Date.now();
      reveal=M.reveal(art,{startedAt:start,stage:workStage(mode)});
      if(mode==='образи')R.refresh();
    }
    reveal?.setStage(workStage(mode));
  }
  function workStage(mode){
    if(mode==='очікування')return зрізЗбиранняП().стадія||0;
    const state=показПриміркиП(Number(Екран.стан.образ?.поз||0));
    if(['повернення','мова','підпис','не_повернуто'].includes(state.код)||!state.іде)return 5;
    return state.малює||['за_фото','за_описом','повтор'].includes(state.код)?4:3;
  }
  function imageState(card,url){
    let entry=decodedImages.get(card);if(entry?.url===url)return entry.state;
    entry={url,state:'loading'};decodedImages.set(card,entry);
    const img=new Image();
    const settle=state=>{if(decodedImages.get(card)!==entry)return;entry.state=state;R.refresh();};
    img.onload=()=>{Promise.resolve(img.decode?.()).then(()=>settle('ready'),()=>settle('error'));};
    img.onerror=()=>settle('error');img.src=url;
    return entry.state;
  }
  function fittingPicture(card,index,fitted,fitting,fitState,continuing){
    const track=!testing&&buildingCards.has(card);
    const frame=track&&fitted&&!fitting?imageState(card,fitted):null;
    const art=reveal?.host;
    const finishing=continuing&&frame==='ready'&&art?.isConnected&&!reveal.done;
    if(finishing)reveal.finish(()=>R.refresh());
    if(fitting||frame==='loading'||finishing){
      const start=buildStarted||fitState.почато||Date.now();
      return '<div class="pair-fitting-placeholder"><div class="pair-making-art" data-reveal-art data-started="'+start+
        '" aria-label="Приміряю образ"></div><p role="status">Приміряю образ…</p></div>';
    }
    if(fitted&&(!track||frame==='ready')){
      buildingCards.delete(card);
      return '<button type="button" class="pair-image pair-fitted'+(track?' assembly-fitting':'')+'" data-ux="pair-full" data-value="'+index+'" aria-label="Приміряний образ, на весь екран">'+image(fitted,'Приміряний образ')+'</button>'+(testing?'':underFrame(card,index));
    }
    const next=діяПриміркиП(index,false);
    const retry=frame==='error'?action('pair-reload-image','Спробувати ще раз',String(index),true):
      action(next.ux,next.напис,String(index),true);
    // Примірки не починали — слів нема, стоїть лише кнопка.
    const words=frame==='error'?'Не вдалося відкрити зображення.':словаПриміркиП(index);
    return '<div class="pair-fitting-placeholder">'+(words?'<p'+(track?' role="alert"':'')+'>'+e(words)+'</p>':'')+retry+'</div>';
  }
  /* Усе про показаний кадр — одразу під ним: слова стану, «та сама річ?» і дія. Ті самі вузли картки в продукті
     сховані (`показ.css`); сліпий перегляд читає картку цілою. */
  function underFrame(card,index){
    const words=словаПриміркиП(index),next=діяПриміркиП(index,true);
    return '<div class="pair-under-frame">'+(words?'<div class="статус" role="status">'+e(words)+'</div>':'')+
      (card.примірка?.режим==='за фото'?'<div data-pair-same-piece="'+index+'"></div>':'')+
      action(next.ux,next.напис,String(index))+'</div>';
  }
  /* Назва стоїть поруч із кадром завжди — підписом плитки чи заголовком діалогу, — тож `alt` порожній, а знімок, що не
     відкрився, каже лише «Фото недоступне». Її річ, названа словами, і порада без товару (колготки, парасоля) фото й не мали — «Без фото». */
  /* У вигаданої речі (руки 3–4) фото не буває: замість кадру — деталі з її запису, без рамки. */
  const безФото=p=>p.вигадана===true&&!p.власна&&!кадриРечі(p).length;
  const деталіРечі=(p,tag,cls)=>p.деталі_жінці?'<'+tag+(cls?' class="'+cls+'"':'')+'>'+e(p.деталі_жінці)+'</'+tag+'>':'';
  function pieceImage(j,cls=''){
    return '<img class="'+cls+'" data-pair-piece-photo="'+j+'" alt="">';
  }
  function bindPiecePhotos(root,pieces){
    root.querySelectorAll('[data-pair-piece-photo]').forEach(img=>{
      const p=pieces[Number(img.dataset.pairPiecePhoto)];if(!p)return;
      // Поки кадр вантажиться, місце порожнє; напис стає на ньому лише коли ряд кадрів вичерпано.
      підставитиКадр(img,p,()=>{const none=document.createElement('div');none.textContent=(p.власна||p.доповнення)&&!p.фото_ід&&!кадриРечі(p).length?'Без фото':'Фото недоступне';img.replaceWith(none);});
    });
  }
  /* Назва речі в рядку діалогу вже є в його заголовку: з розмітки картки лишаються ціна, крамниця й пояснення; посилання
     з назвою стає посиланням «До крамниці». */
  function withoutName(html){
    if(!html)return html;
    const box=document.createElement('template');box.innerHTML=html;
    const first=box.content.firstElementChild;
    if(first?.matches('.назва'))first.remove();
    else if(first?.matches('a'))first.textContent='До крамниці';
    return box.innerHTML;
  }
  function nativeVariants(){
    const target=node('mirror-look-sides');
    if(!target)return;
    const i=Екран.стан.образ.поз,c=П?.картки?.[i];
    document.documentElement.dataset.pairLooks=testing?'blind':'product';
    // Відмова вже має напис на цій позиції в горталці.
    target.hidden=!c||!!c.збій;
    if(target.hidden)return;
    const fitted=photoURL(кадрПоказуП(c)),pieces=речіДляПоказуП(c),key=cardKey(П,i);
    const кадрРечі=p=>кадриРечі(p).find(photoURL);
    // Та сама умова, що в «твоя річ» картки (`картка.js`): «річ з фото», яка не її, підпису не дістає.
    const її=p=>p.власна&&p.чия==='моя';
    // Плитка, якої вона торкнулась, сама каже, що робота йде, а потім — чим скінчилась.
    const work=p=>testing?null:станРечіЗаміниП(i,p.id);
    const price=p=>!її(p)&&typeof p.ціна==='number'?money(p.ціна):'';
    const tiles=pieces.map((p,j)=>{
      const мітки=купівельна(p)?написиКрамниціП(річОбразуП(p)):міткиКрамниціП(null);
      const стан=work(p),ціна=її(p)?'твоя річ':p.без_каталогу?'Не знайшла в каталозі':price(p);
      const підпис=[p.назва||'Річ',ціна,...мітки.слова,p.розмір_нема&&словоПроРозмірП(p.розмір_нема),стан?.слова]
        .filter(Boolean).join(', ');
      return '<button type="button" data-ux="pair-piece" data-value="'+i+'|'+j+'"'+(стан?.іде?' data-іде':'')+
        ' aria-label="'+e(підпис)+'">'+(безФото(p)?'':'<div>'+pieceImage(j)+'</div>')+'<span>'+e(p.назва||'Річ')+'</span>'+
        (ціна?'<small>'+e(ціна)+'</small>':'')+мітки.розмітка+написРозміруНемаП(p.розмір_нема)+
        (стан?'<small class="pair-work" role="status">'+e(стан.слова)+'</small>':'')+
        (безФото(p)?деталіРечі(p,'span','підказка'):'')+'</button>';
    });
    // Знята річ лишає своє місце: дотик її повертає.
    const off=testing?[]:знятоЗОбразуП(c);
    off.forEach(({річ:p,місце},j)=>tiles.splice(місце,0,'<button type="button" class="pair-off" data-ux="pair-undo" data-value="'+i+'" aria-label="Повернути · '+e(p.назва||'Річ')+'">'+(безФото(p)?'':'<div>'+pieceImage(pieces.length+j)+'</div>')+'<span>'+e(p.назва||'Річ')+'</span><small class="pair-work">знято · повернути</small></button>'));
    const fitState=показПриміркиП(i);
    const fitting=fitState.іде||(fitsItself(c)&&!fitted&&awaitsFitting(c,i)&&!stillChanging(c,i));
    if(fitting)buildingCards.add(c);
    const picture=fittingPicture(c,i,fitted,fitting,fitState,target._card===c);
    const colors=pieces.map(x=>tone(x.hex)).filter(Boolean),worn=!!window.Rack?.nativeWorn(key);
    const entry=БІБЛІОТЕКА_П.плитки.find(x=>x.ід===key),group=entry&&БІБЛІОТЕКА_П.групи.find(g=>g.плитки?.some(x=>x.ід===key));
    const відмоваПродукту=!testing&&П.картки.find(card=>String(card?.рука)==='1'&&card.збій)?.збій;
    // Напис відмови каже «цей образ» — над іншим образом стоїть лише те, що можна повторити.
    const відмова=відмоваПродукту&&відмоваРукиДляЕкранаП(відмоваПродукту);
    const попередження=відмова?.можнаПовторити?'<section class="pair-actions"><p class="не-вийшло" role="status">'+
      'Один з образів не склався.</p>'+action('pair-retry-hand',ДІЯ_ПОВТОРИТИ_РУКУ_П,'',true)+'</section>':'';
    let spread='<section class="pair-result-hero">'+picture+'</section>';
    if(reverseKey===key){
      const keyArt=[M.get(),key,colors,worn].join('/');
      if(target._stampKey!==keyArt){target._stampKey=keyArt;target._stamp=M.seal(colors,worn,76);}
      const meta=[group?.нагода,entry?.дата].filter(Boolean).map(t=>'<small>'+e(t)+'</small>').join('');
      spread='<section class="pair-result-record">'+target._stamp+meta+(worn?'<strong>'+заСтаттюП('Вдягала')+'</strong>':'')+action('pair-worn',worn?'Зняти позначку':заСтаттюП('Вдягала'),key)+'</section>';
    }
    const stampButton=action('pair-reverse',reverseKey===key?'До образу':заСтаттюП(worn?'Вдягала':'Вдягала цей образ?'),String(i));
    let recent='';
    const уЗаміні=[];
    const cacheKey=АКТИВНИЙ+'/'+key+'/',saved=seenGarments;
    pieces.forEach(p=>saved.set(cacheKey+p.id,{...p}));
    /* Заміна сукні на штани додає й верх, назад — знімає: з кожного боку стільки речей, скільки змінилось. Картка,
       збережена раніше, тримає одну нову річ (`нова`). */
    const swap=(c.етапи?.заміни||[]).filter(x=>x.нові?.length||x.нова).at(-1);
    if(swap){
      const gone=swap.зняті||[swap.ід],came=swap.нові||[swap.нова];
      gone.filter(id=>saved.get(cacheKey+id)===undefined&&String(id).includes('@')).forEach(id=>{
        saved.set(cacheKey+id,null);
        MirrorIndex.get(id).then(p=>{if(p){saved.set(cacheKey+id,{id,назва:p.name,фото:p.image,ціна:p.price});R.refresh();}}).catch(()=>{});
      });
      const old=gone.map(id=>saved.get(cacheKey+id)).filter(Boolean),next=pieces.filter(p=>came.includes(p.id));
      if(next.length&&old.length)recent=relation(label(old.length>1?'Були':'Була',old.map(itemPreview).join('')),'→',
        label('Тепер',next.map(itemPreview).join('')),'pair-replacement');
    }
    function itemPreview(p){return (кадрРечі(p)?pieceImage(pieces.length+off.length+уЗаміні.push(p)-1,'pair-swap-photo'):'')+'<strong>'+e(p.назва||'Річ')+'</strong>'+(typeof p.ціна==='number'?'<small>'+e(money(p.ціна))+'</small>':'');}
    const itemRows=pieces.map((p,j)=>{
      const shop=/^https?:\/\//i.test(p.урл||'')?'<a class="studio-link" href="'+e(p.урл)+'" target="_blank" rel="noopener noreferrer">До крамниці</a>':'';
      const replace=!testing&&замінюванаРічП(p);
      const native=node('к-'+i)?.querySelectorAll('.список>.річ .н')[j]?.innerHTML;
      return (безФото(p)?деталіРечі(p,'p'):pieceImage(j,'pair-swap-photo'))+(withoutName(native)||((typeof p.ціна==='number'?'<small>'+e(money(p.ціна))+'</small>':'')+shop))+(!testing?'<div class="pair-inline">'+(replace?action('pair-native-replace',p.розмір_нема?.мала?'Показати схожу':'Не ця · замінити',i+'|'+j)
        :p.розмір_нема?.мала?action('pair-similar','Показати схожу',i+'|'+j):'')+(знімнаРічП(c,p)?action('pair-take-off','Зняти',i+'|'+j):'')+(її(p)?'':action('pair-own-piece','Маю свою',i+'|'+j))+'</div>':'');
    });
    const oldArt=reveal?.host;
    const carryArt=oldArt?.isConnected&&(target._card===c||node('mirror-making')?.contains(oldArt));
    const sameCard=target._card===c;
    target._itemDetails=itemRows;target._pieces=pieces;target._card=c;
    const бракує=(c.ядро?.поза||[]).filter(з=>з.не_дібрано).map(з=>з.що);
    const нестача=бракує.length?'<p class="статус">Не вдалося підібрати до образу — '+e(бракує.join(', '))+'.</p>':'';
    const signature=[key,testing,M.get(),worn,reverseKey,recent,itemRows,picture,tiles.join(''),попередження,нестача,JSON.stringify([...pieces,...уЗаміні].map(p=>кадриРечі(p))),bodyPhoto(),entry?.дата,group?.нагода].join('·');
    if(target._renderKey===signature)return;target._renderKey=signature;
    // Та сама картка перемальовується під її рукою: плитка, на яку вона дивиться, лишається на місці.
    const scroll=node('mirror-work'),tilesNow=()=>target.querySelectorAll('.pair-reverse-pieces>button'),seen=sameCard&&[...tilesNow()].findIndex(x=>{
      const r=x.getBoundingClientRect(),box=scroll.getBoundingClientRect();return r.height&&r.top>=box.top&&r.bottom<=box.bottom;});
    const tileTop=()=>tilesNow()[seen]?.getBoundingClientRect().top;
    const before=seen>=0?tileTop():null;
    const below=fitState.код==='нема_фото'&&!fitted&&!fitting&&reverseKey!==key;
    const note=spread+stampButton;
    place(target,попередження+(below?'':note)+recent+нестача+'<div class="pair-outfit-grid pair-reverse-pieces" aria-label="Речі образу">'+tiles.join('')+'</div>'+(below?note:'')+
      (testing?action('pair-result','До мого образу'):''));
    if(freshLooks()&&ЗБ?.хід_збору?.length){
      MirrorAssembly.open(ЗБ,i,target.querySelector('.pair-reverse-pieces'));
    }
    const nextArt=target.querySelector('[data-reveal-art]');
    if(carryArt&&nextArt&&oldArt!==nextArt)nextArt.replaceWith(oldArt);
    if(before!=null&&tileTop()!=null)scroll.scrollTop+=tileTop()-before;
    bindPiecePhotos(target,[...pieces,...off.map(x=>x.річ),...уЗаміні]);
    const question=target.querySelector('[data-pair-same-piece]');
    if(question)question.replaceChildren(...питанняТієїСамоїРечі(i,''));
  }
  /* Подробиці відкриті, а каталог відповідає згодом: рядок лягає лише в той самий вміст вікна (закрила й відкрила іншу —
     старий вузол уже не в документі). Каталог читається щоразу під час відкриття; нічого не пишеться. `same` — чи
     рядок каталогу досі той самий товар, що на екрані; `before` — вузол вікна, над яким стає рядок (нема — у кінець). */
  function catalogNotes(id,before='.pair-inline',same=()=>true){
    const detail=node('mirror-sheet-content').firstElementChild;
    MirrorIndex.get(id).then(x=>{
      показатиНаписиКрамниціП();
      // Без `id===` індекс віддав би за базовим ідом чужий варіант тієї самої пропозиції.
      if(!detail.isConnected||x?.id!==id||!same(x))return;
      const {розмітка}=міткиКрамниціП(x);
      if(!розмітка)return;
      const line=document.createElement('div'),place=detail.querySelector(before);
      line.innerHTML=розмітка;
      if(place)place.before(line);else detail.append(line);
    }).catch(err=>збійЖінціП(null,'piece_stock_unknown',err));
  }
  function showProduct(){
    testing=false;R.route('образи');
  }
  function blind(){
    if(режимЕкрана()==='очікування'&&зрізЗбиранняП().зайнято){openingBlind=true;R.closeExtras();R.refresh();return;}
    if(typeof П!=='undefined'&&П?.картки?.length){testing=true;R.route('образи');nativeVariants();return;}
    R.route('бібліотека');testingShelf=true;R.refresh();
  }
  function render(mode,extra){
    if(modeSeen!==mode){if(mode==='сценарій'&&!forced)setPage(R.hasCase()?'understood':'mirror');modeSeen=mode;}
    const identity=(typeof АКТИВНИЙ==='string'?АКТИВНИЙ:'')+'/'+(СЦ?.ід||'');
    if(identity!==caseIdentity){caseIdentity=identity;if(!forced&&mode==='сценарій')setPage(R.hasCase()?'understood':'mirror');}
    const status=зрізЗбиранняП().статус||{};
    if(mode==='сценарій'&&!forced&&['збій','збій_каталогу'].includes(status.код)){
      const sig=status.код+'/'+status.подій;if(failureEvent!==sig){failureEvent=sig;setPage('understood');}
    }
    forced=false;
    if(mode==='образи'&&openingBlind){testing=true;openingBlind=false;}
    if(mode!=='образи'){testing=false;reverseKey='';if(mode!=='очікування')openingBlind=false;}
    if(mode!=='бібліотека')testingShelf=false;
    const inCase=mode==='сценарій'&&!extra;
    const here=page();
    document.documentElement.dataset.pairPage=екранЖінки();
    choices.hidden=!inCase||here!=='occasion';host.hidden=!inCase;
    node('pair-chat-welcome').hidden=ЧАТ_П.length>0;
    if(inCase){
      const title=here==='understood'?'Моя нагода':here==='occasion'?'Куди збираємось?':'';
      node('mirror-heading').hidden=!title;
      if(title)R.heading(title,action('pair-home','До люстерка'));
      place(host,here==='mirror'?home():here==='understood'?understood():'');
      if(here==='occasion')place(node('pair-case-next'),action('pair-summary','До умов нагоди','',true)+action('write','Сказати своїми словами'));
    }else {
      node('mirror-heading').hidden=false;
      if(mode==='бібліотека'&&testingShelf&&!extra){
        R.heading('Сліпий перегляд',action('library','Мої образи'));host.hidden=false;
        place(host,action('pair-occasion','Зібрати для нагоди')+' '+action('pair-future',заСтаттюП('Кабінет тестувальниці · у планах'),'tester'));
      }
    }
    if(!extra&&mode==='образи')nativeVariants();else delete document.documentElement.dataset.pairLooks;
    if(!extra&&mode==='палітра')nativePalette();
    if(!extra&&mode==='очікування')waitView();
    node('mirror-native').hidden=!!extra;
    node('pair-latest').textContent='Запитай';
  }
  // Лише переходи з відомим екраном призначення доступні з чату. Решта дій лишається на кнопках.
  const live=[
    ['Образ',[['pair-occasion','Зібрати для нагоди','occasion'],['pair-summary','Умови нагоди','understood'],['pair-palette','Барви образу','палітра'],['compose','Два варіанти вручну','compose'],['assess','Оцінити моє вбрання','оцінка'],['anchor','Підібрати під мою річ','anchor']]],
    ['Речі',[['catalog','Знайти річ у крамницях','catalog'],['buy','Купити чи ні?','buy'],['closet','Мої речі','wardrobe']]],
    ['Моє',[['library','Мої образи та приміряння','бібліотека'],['cases','Мої нагоди','сценарії'],['profile','Профіль і фото','профіль'],['pair-measures','Мої мірки'],['my-colors','Мої барви'],['pair-drape','Що мені до лиця']]],
    ['Розмова',[['write','Написати або надиктувати'],['access','Доступ до стилістки']]],
    ['Тестування',[['pair-test','Сліпий перегляд і відгуки']]]
  ];
  const sheets={
    'pair-name':'проф-блок','pair-photos':'ф-блок','pair-measures':'мір-блок',
    'my-colors':'кол-блок','pair-drape':'др-блок','pair-extended':'мр-розширені','pair-settings':'пф-блок'
  };
  const profileActions=Object.fromEntries(Object.entries(sheets).filter(([key])=>key!=='my-colors').map(([key,block])=>[key,()=>{
    R.route('профіль',false);відкритиАркушПрофілю(block);
  }]));
  const destinations=[['face','Люстерко','mirror'],...live.flatMap(([,items])=>items),
    ['features','Можливості','features'],['pair-plans','Майбутні можливості','plans'],
    ['pair-name','Як до мене звертатися'],['pair-photos','Фото профілю'],['pair-extended','Розширені мірки'],
    ['pair-settings','Налаштування профілів'],['journal','Журнал'],['themes','Оформлення']];
  function screens(){
    const picking=['wardrobe','catalog'].includes(R.currentExtra()) && window.Rack?.purpose();
    const current=picking ? (picking==='anchor' && R.currentExtra()==='wardrobe' ? 'anchor' : '') : екранЖінки();
    const blind=(testingShelf&&current==='бібліотека')||(testing&&current==='образи');
    const sheet=Екран.стан.аркуш?.вузол?.id;
    const dialog=node('mirror-sheet').open && node('mirror-sheet-title').textContent;
    function reached(key,page){
      if(dialog)return (key==='access'&&dialog==='Доступ до стилістки')||(key==='themes'&&dialog==='Оформлення');
      if(sheet)return sheets[key]===sheet;
      if(key==='write')return node('pair-handle').getAttribute('aria-expanded')==='true';
      if(key==='journal')return current==='профіль'&&node('журнал').open;
      if(key==='pair-test')return !!blind&&!R.currentExtra();
      return !!page&&page===current&&!(key==='library'&&blind);
    }
    return destinations.map(([ід,назва,page])=>({ід,назва,тут:reached(ід,page)}));
  }
  const planned=[
    ['wardrobe','Виділити речі з фото','Моє фото','Речі до гардероба','Підтвердити окремі речі з фотографії перед додаванням.'],
    ['closet-search','Пошук у моїх речах','Мій опис','Річ із гардероба','Знайти власну річ за описом у розмові.'],
    ['two','Два образи від стилістки','Як просила','На крок сміливіше','Порівняти два добори від стилістки для однієї нагоди.'],
    ['weather','Прогноз для нагоди','Де й коли','Прогноз','Підставити прогноз для місця події та уточнити його.'],
    ['tester','Кабінет тестувальниці','Анонімні образи','Звіт','Зібрати сліпі оцінки та звіти в окремому кабінеті.'],
    ['stores','Точніші дані крамниць','Варіант товару','Його фото й характеристики','Показувати фото та відомості саме про вибраний варіант, коли їх передає крамниця.'],
    ['offline','Застосунок без мережі','Мої дані','На пристрої','Окремий застосунок для телефона й комп’ютера.']
  ];
  function tools(plansOnly=false){
    let all='';
    if(!plansOnly)all=live.map(([name,items])=>'<section class="pair-feature-group"><h2>'+name+'</h2>'+items.map(([key,title])=>action(key,title)).join('')+'</section>').join('');
    const next='<section class="pair-feature-group planned"><h2>У планах</h2>'+planned.map(([key,name])=>b('pair-future',заСтаттюП(name),'',key,'studio-text')).join('')+'</section>';
    R.showExtra(plansOnly?'plans':'features',plansOnly?'Майбутні можливості':'Можливості',all+next,action('pair-home','До люстерка'));
  }
  function future(key){
    const f=planned.find(t=>t[0]===key);if(!f)return;
    R.dialog(заСтаттюП(f[1]),'<p class="pair-plan-status">У планах</p>'+relation(e(заСтаттюП(f[2])),'·',e(f[3]),'pair-plan')+'<p>'+e(f[4])+'</p>');
  }
  function photo(){const field=node('ф-зріст')?.querySelector('input[type=file]');if(field)field.click();else{R.route('профіль',false);відкритиАркушПрофілю('ф-блок');}}
  function afterOccasion(key){if(!key)R.openDrawer(true);}
  function chatLook(add){
    const i=Екран.стан.образ.поз,c=П?.картки?.[i];
    if(testing||openingBlind||!c?.речі?.length||c.збій)return;
    if(!показПриміркиП(i).іде)add('chat-fit','Приміряти',i);
    if(!чиннаДіяП(c)&&речіДляПоказуП(c).some(замінюванаРічП))add('chat-replace','Замінити річ',i);
    add('chat-colours','Інші кольори');
  }
  function choosePiece(value){
    const i=Number(value),card=П?.картки?.[i];
    if(testing||!card||чиннаДіяП(card)||i!==Екран.стан.образ.поз)return;
    const pieces=речіДляПоказуП(card).filter(замінюванаРічП);
    if(!pieces.length)return;
    R.closeDrawer();
    R.dialog('Яку річ замінити?', '<div class="pair-actions"></div>');
    const list=node('mirror-sheet-content').firstElementChild;
    for(const p of pieces){
      const button=елЖінціП('button','studio-text',p.назва||'Річ');
      button.type='button';
      button.onclick=()=>{
        R.close();
        if(П?.картки?.[i]===card&&i===Екран.стан.образ.поз&&card.речі.some(x=>x.id===p.id))replacePiece(i,p);
      };
      list.append(button);
    }
  }
  function changePiece(value,ask){
    R.close();const [i,j]=value.split('|').map(Number),host=node('mirror-look-sides'),p=host._pieces?.[j];
    if(!p||П?.картки?.[i]!==host._card)return;
    replacePiece(i,p,ask);
  }
  function replacePiece(i,p,ask){
    замінитиРічП(i,p.id,ask).catch(err=>збійЖінціП(null,'card_controls_failed',err));
  }
  const handlers={...profileActions,'pair-home':()=>stage('mirror'),'pair-occasion':()=>stage('occasion'),'pair-summary':()=>stage('understood'),'pair-photo':photo,'pair-edit':openEdit,'pair-save-case':()=>Екран.відЖінки('збереження-відкрити'),
    'chat-about':()=>{R.route('профіль');Екран.відЖінки('уподобання-ввід');},
    'chat-fit':value=>{
      const i=Number(value);
      if(testing||i!==Екран.стан.образ.поз||показПриміркиП(i).іде)return;
      R.closeDrawer();
      handlers[діяПриміркиП(i,false).ux](value);
    },
    'chat-replace':choosePiece,
    'chat-colours':відкритиВибірБарвП,
    'chat-assess':async()=>{
      const {фото,репліка}=фотоХодуП();
      if(!фото.length||СТАН_РОЗМОВИ_П.хід||ОЦ.іде||читаютьсяФотоОцінкиП()||R.guard('chat-assess'))return;
      if(фото.length===1)R.closeDrawer();
      const дія=почитиДіюП('чат','чат');
      дія.обіцянка=провестиХідП(репліка,фото,{},true);
      try{await дія.обіцянка;}finally{дія.завершити();}
    },
    'pair-chat-build':()=>зібратиЗРозмови(),
    'pair-build':()=>{if(режимЕкрана()!=='сценарій')stage('understood');Екран.відЖінки('розуміння-так');if(!R.guard('зб-зібрати'))Екран.відЖінки('зібрати');},'pair-palette':()=>R.route('палітра'),'pair-core-remove':k=>{
      /* записи рядка прибирають з кінця: номер `бажання.<n>`/`названі_речі.<n>` зсуває лише наступні */
      return Promise.all(k.split('\n').reverse().map(поле=>правкаЯдромП(поле,null))).then(()=>R.refresh());},
    'palette-build':async()=>{
      const п=поточнаПалітраП();
      if(п?.ід)запамʼятатиСмужкуП(п,ПАЛІТРА);
      await ЧЕРГА_РОЗМОВИ_ЯДРА_П;
      if(режимЕкрана()==='палітра')handlers['pair-build']();
    },
    'pair-correct-words':слова=>Екран.відЖінки('розуміння-поправити',слова),
    'pair-result':showProduct,'pair-retry-hand':()=>Екран.відЖінки('зібрати-ще'),
    'pair-reverse':pos=>{if(!П?.картки?.[Number(pos)])return;const key=cardKey(П,Number(pos));reverseKey=reverseKey===key?'':key;nativeVariants();},
    'pair-worn':async key=>{if(window.Rack)await Rack.toggleNativeWorn(key);R.refresh();},
    'pair-reload-image':value=>{const c=П?.картки?.[Number(value)];if(c){decodedImages.delete(c);R.refresh();}},
    'pair-fit':value=>{const i=Number(value),card=П?.картки?.[i];if(card)void приміряти(i);},
    'pair-piece':value=>{const [i,j]=value.split('|').map(Number),host=node('mirror-look-sides'),p=host._pieces?.[j],html=host._itemDetails?.[j];if(П?.картки?.[i]!==host._card||!p||!html)return;R.dialog(p.назва||'Річ','<div class="pair-piece-detail">'+html+'</div>');bindPiecePhotos(node('mirror-sheet-content'),host._pieces);if(купівельна(p))catalogNotes(p.id,undefined,x=>таСамаРічКаталогуП(річОбразуП(p),x));},
    'pair-native-replace':value=>changePiece(value),
    // Замалу річ вона обрала сама, тож образ її не міняє: схожі за її розміром шукає розмова.
    'pair-similar':value=>{
      const [i,j]=value.split('|').map(Number),host=node('mirror-look-sides'),p=host._pieces?.[j];
      if(!p||П?.картки?.[i]!==host._card||СТАН_РОЗМОВИ_П.хід)return;
      R.close();R.openDrawer();слатиРеплікуП('Знайди схожу річ, що на мене сяде: '+p.назва).catch(err=>збійЖінціП(null,'chat_reply_failed',err));
    },
    // Картка тримає кадр не вищим за екран; тут він — на весь екран, дотик по ньому закриває.
    'pair-full':pos=>{
      const card=П?.картки?.[Number(pos)],url=photoURL(кадрПоказуП(card)),words=заОписомП(card);
      if(url)R.dialog('Примірка','<button type="button" class="pair-full" data-ux="close-sheet" aria-label="Закрити">'+
        image(url,'Приміряний образ')+'</button>'+(words?'<p class="pair-from-words">'+e(words)+'</p>':''));
    },
    'pair-take-off':value=>changePiece(value,{зняти:true}),
    'pair-undo':pos=>{повернутиОбразП(Number(pos)).catch(err=>збійЖінціП(null,'card_controls_failed',err));},
    'pair-own-piece':value=>{R.close();window.Rack?.substituteNative(value);},'pair-test':blind,'pair-goal':key=>{Екран.відЖінки('мета-обрати',key);R.refresh();},
    journal:()=>{R.route('профіль',false);node('журнал').open=true;node('журнал').scrollIntoView?.();},features:()=>tools(false),'pair-plans':()=>tools(true),'pair-future':future};
  // Команди мають посилання на конкретні вузли й перевіряють результат на тому самому екрані.
  function controls(host,add){
    const mode=режимЕкрана();
    const visible=el=>el&&host.contains(el)&&!el.disabled&&!el.closest('[hidden]')&&
      !el.closest('[style*="display: none"],[style*="display:none"]');
    function control(el,name,run,kind=''){
      if(visible(el))add(el,name,()=>{
        if(kind!=='чернетка')R.closeDrawer();
        return run();
      },kind,()=>visible(el));
    }
    function field(el,name){
      control(el,name,()=>{
        const parent=el.closest('details');
        if(parent)parent.open=true;
        el.focus();el.scrollIntoView?.({block:'center'});
        return document.activeElement===el;
      },'форма');
    }
    if(mode==='профіль'){
      // Імена, коментарі й самі файли журналу залишаються на пристрої.
      const picker=node('ж-вибір');
      if(!picker.open){
        control(picker,'Вибрати вердикти для вивантаження',()=>{picker.open=true;return picker.open;});
        return;
      }
      const rows=ВИБІР_ВИВАНТАЖЕННЯ_П;
      if(!rows?.length)return;
      for(const id of ['жв-нові','жв-всі','жв-жодного']){
        const button=node(id);
        control(button,button.textContent+' · вердикти',()=>{
          if(!picker.open||rows!==ВИБІР_ВИВАНТАЖЕННЯ_П)return false;
          button.click();
          return rows.every(row=>row.обрано===(id==='жв-всі'||id==='жв-нові'&&!row.вивантажений));
        });
      }
      for(const [prefix,title] of [['д','День'],['п','Прогін'],['о','Образ']]){
        const inputs=picker.querySelectorAll('input[id^="жв-'+prefix+'-"]');
        inputs.forEach((box,n)=>{
          const checked=box.checked;
          control(box,(checked?'Зняти позначку':'Позначити')+' · '+title+' '+(n+1),()=>{
            if(!picker.open||checked!==box.checked)return false;
            box.click();return box.checked!==checked;
          });
        });
      }
      return;
    }
    if(mode==='оцінка'){
      field(node('оц-фото').querySelector('.оц-плюс'),'Додати фото для оцінки');
      field(node('оц-питання'),'Змінити питання про вбрання');
      field(node('оц-нагода'),'Нагода й погода для оцінки');
      for(const id of ['оц-нагода','оц-смуга']){
        const select=node(id),title=id==='оц-нагода'?'Нагода':'Надворі';
        for(const option of select.options){
          if(option.selected||option.disabled)continue;
          control(option,title+' для оцінки · '+option.textContent,()=>{
            select.value=option.value;
            select.dispatchEvent(new Event('change',{bubbles:true}));
            return (id==='оц-нагода'?ОЦ.нагода:ОЦ.смуга)===option.value;
          });
        }
      }
      for(const chip of node('оц-опади').querySelectorAll('.чип')){
        const before=ОЦ.опади;
        control(chip,(chip.classList.contains('вибр')?'Зняти':'Опади для оцінки')+' · '+chip.textContent,()=>{
          chip.click();return before!==ОЦ.опади;
        });
      }
      const photos=ОЦ.фото.slice(),question=ОЦ.питання;
      photos.forEach((photo,index)=>{
        const button=node('оц-фото').querySelectorAll('button')[index];
        control(button,'Прибрати фото '+(index+1)+' з оцінки',()=>{
          if(ОЦ.фото[index]!==photo)return false;
          button.click();return ОЦ.фото.length===photos.length-1;
        });
      });
      if(photos.length&&!ОЦ.іде)control(node('оц-оцінити'),'Оцінити фото з форми',()=>{
        if(ОЦ.іде||question!==ОЦ.питання||photos.length!==ОЦ.фото.length||photos.some((p,i)=>p!==ОЦ.фото[i]))return false;
        if(!R.guard('оц-оцінити'))Екран.відЖінки('оцінка-оцінити');
        return ОЦ.іде;
      },'запущено');
      return;
    }
    if(mode==='сценарій'){
      for(const el of host.querySelectorAll('button[data-ux]')){
        const {ux:key,value=''}=el.dataset;
        const invoke=()=>handlers[key](value);
        if(key==='occasion')control(el,'Нагода · '+el.textContent,()=>{
          R.chooseOccasion(value);return полеВипадкуП('сц-нагода')===value;
        });
        if(key==='pair-correct-words')control(el,'Уточнити незаписані слова · '+value,()=>{
          R.startWords(value);return node('чат-поле').value.includes(value);
        },'чернетка');
        if(key==='pair-edit'){
          const title=fields.find(([k])=>k===value)?.[1];
          if(title)control(el,'Змінити · '+title,()=>{invoke();return Екран.стан.аркуш?.вузол?.id==='ред-'+value;},'форма');
        }
        if(key==='pair-save-case')control(el,'Назвати й зберегти нагоду',()=>{
          invoke();return Екран.стан.аркуш?.вузол?.id==='сц-збер-форма';
        },'форма');
        if(key==='pair-goal')control(el,'Бажана увага · '+el.textContent,()=>{
          invoke();return полеВипадкуП('сц-мета')===value;
        });
        if(key==='pair-core-remove')control(el,'Прибрати умову · '+value.split('\n').join(', '),async()=>{
          await invoke();const поля=value.split('\n');
          return !рядкиЯдраСловамиП(картаСценаріюЯдраП()||{}).some(r=>r.поля.some(поле=>поля.includes(поле)));
        });
      }
      return;
    }
    if(mode!=='образи')return;
    const i=Екран.стан.образ.поз,card=П?.картки?.[i];
    if(!card)return;
    const panel=node('mirror-look-sides');
    const retry=card.збій?node('к-'+i)?.querySelector(':scope > button.studio-primary'):panel.querySelector('[data-ux="pair-retry-hand"]');
    if(retry&&!зрізЗбиранняП().зайнято)control(retry,ДІЯ_ПОВТОРИТИ_РУКУ_П,async()=>{
      const before=зрізЗбиранняП().почато;
      await handlers['pair-retry-hand']();
      const after=зрізЗбиранняП();
      return after.зайнято||after.почато!==before&&after.успіх;
    },'запущено');
    for(const key of ['pair-result','pair-reload-image','pair-photo','pair-fit']){
      const el=panel.querySelector('[data-ux="'+key+'"]');
      if(!el)continue;
      control(el,el.textContent.trim()||'Фото на повний зріст',async()=>{
        if(key==='pair-photo'){handlers['pair-photos']();return Екран.стан.аркуш?.вузол?.id==='ф-блок';}
        await handlers[key](el.dataset.value);
        if(key==='pair-fit')return показПриміркиП(i).іде;
        if(key==='pair-result')return !testing;
        return !el.isConnected;
      },key==='pair-photo'?'форма':key==='pair-fit'?'запущено':'');
    }
    if(!card.збій&&(testing||panel.querySelector('.pair-fitted'))&&
       !panel.querySelector('[data-ux="pair-fit"]')&&!показПриміркиП(i).іде){
      const fit=node('прмк-'+i);
      control(fit,'Приміряти на себе',()=>{fit.click();return показПриміркиП(i).іде;},'запущено');
    }
    for(const id of ['пж-назад','пж-далі']){
      const el=node(id);
      control(el,el?.getAttribute('aria-label'),()=>{el.click();return Екран.стан.образ.поз!==i;});
    }
    const reset=node('обр-не-ця-повернути');
    if(НЕ_ЦЯ_П.size)control(reset,'Повернути всі відхилені речі',()=>{reset.click();return !НЕ_ЦЯ_П.size;});
    field(node('ком-'+i),'Залишити коментар про образ');
    field(node('ку-'+i),'Додати зображення з файла чи за посиланням');
    const questions=node('пит-картки-'+i);
    if(questions&&!questions.open)control(questions,'Переглянути питання до образу',()=>{questions.open=true;return questions.open;});
    const titles={верд:'Вдягнеш?',для_мене:'Для мене',аспекти:'Оцінка',чому:'Причина',річ:'Та сама річ на фото?'};
    for(const el of host.querySelectorAll('#к-'+i+' .ряд[data-поле] .чип')){
      const row=el.closest('[data-поле]'),title=titles[row.dataset.поле];
      if(!title||row.dataset.поз!==String(i))continue;
      const selected=el.classList.contains('вибр');
      if(selected&&!['аспекти','чому'].includes(row.dataset.поле))continue;
      control(el,(selected?'Зняти · ':'')+title+' · '+el.textContent,async()=>{
        if(selected!==el.classList.contains('вибр'))return false;
        const v=відповідь(i),version=v.зміна;
        el.click();await v.пише;
        return v.зміна!==version&&(!єЩоЗаписатиП(v)||v.записана_зміна===v.зміна);
      });
    }
    const v=відповідь(i);
    if(єЩоЗаписатиП(v))control(node('зап-'+i),'Записати вердикт',async()=>{
      await готоваКарткаП(i);return v.записано&&v.записана_зміна===v.зміна;
    });
  }
  const dailyShelf=()=>{testingShelf=false;R.route('бібліотека');};
  document.addEventListener('click',event=>{if(event.target.closest('.біб-образ'))openingBlind=testingShelf;},true);
  return {render,chatLook,screens,controls,advance,dailyShelf,blindShelf:()=>testingShelf,afterOccasion,stage,enter,handlers,person,relation,bodyPhoto,occasionLabel,swatches,tools,catalogNotes};
};
