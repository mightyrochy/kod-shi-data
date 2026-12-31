"use strict";
(() => {
  const node = id => document.getElementById(id);
  const M = window.MirrorMaterial;
  const mobile = window.matchMedia?.("(max-width: 999px)") || {matches:false,addEventListener(){}};
  const low = window.matchMedia?.("(min-width: 1000px) and (max-height: 820px)") || {matches:false};
  const ik = (id, size=22) => '<svg class="мі-ік" width="'+size+'" height="'+size+'" aria-hidden="true"><use href="#мі-'+id+'"/></svg>';
  const escape = text => String(text ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const button = (action, title, symbol='', value='', cls='studio-text') => '<button type="button" class="'+cls+'" data-ux="'+action+'" data-value="'+escape(value)+'">'+(symbol?ik(symbol):'')+'<span>'+escape(title)+'</span></button>';
  const money = amount => new Intl.NumberFormat('uk-UA',{maximumFractionDigits:2}).format(amount)+' ₴';
  const tone = v => typeof v === 'string' && /^#[\da-f]{3}([\da-f]{3})?$/i.test(v) ? v : '';
  const sheet = node('mirror-sheet'), work=node('mirror-work');
  let following=true, lastTurn=null, lastWriting=false, drawerOpen=false, askedFrom='';
  let contextWords='', originator=null, pageMode='', lastScreen='', headerKey='', scheduled=false, other=false;
  const extraKey=()=>Екран.стан.додатковий;
  const titles={'сценарій':'Образ','профіль':'Мій профіль','старт':'Мій профіль','оцінка':'Оцінити вбрання','сценарії':'Мої нагоди','образи':'Образ','бібліотека':'Мої образи','палітра':'Барви','очікування':'Збираю образи'};
  const actions=new Map();
  let screenProfile;
  // Five minutes away is a fresh visit; brief app switches keep the conversation uninterrupted.
  const resumeAfter=5*60*1000;
  let hiddenAt=null,introTimer=null,intro=null,opened=false;
  function playIntro(){
    if(document.hidden||node('міст-доступ')?.open||node('збій-панель')?.dataset.startupFailed)return;
    if(!intro){
      intro=document.createElement('dialog');intro.id='mirror-intro';intro.setAttribute('aria-label','Люстерко');
      document.body.append(intro);
      intro.addEventListener('click',()=>intro.close());
      intro.addEventListener('close',()=>clearTimeout(introTimer));
    }
    clearTimeout(introTimer);
    intro.innerHTML='<div class="pair-intro-art" aria-hidden="true">'+window.Hand.art(M.get(),'welcome')+'</div><div class="pair-intro-wordmark" aria-hidden="true">'+M.mast()+'</div><button type="button" autofocus>Пропустити</button>';
    if(!intro.open)intro.showModal();
    introTimer=setTimeout(()=>intro.close(),window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches?150:2300);
  }
  function resumeIntro(){
    if(hiddenAt!==null&&Date.now()-hiddenAt>=resumeAfter){
      if(available())pair.stage('mirror');
      playIntro();
    }
    hiddenAt=null;
  }
  function activeProfile(){return АКТИВНИЙ;}
  function dialog(title, content){
    if(!sheet.open)originator=document.activeElement;
    node('mirror-sheet-title').textContent=title;node('mirror-sheet-content').innerHTML=content;
    if(!sheet.open)sheet.showModal();sheet.scrollTop=0;node('mirror-sheet-title').tabIndex=-1;node('mirror-sheet-title').focus({preventScroll:true});
  }
  function close(){if(sheet.open)sheet.close();}
  sheet.addEventListener('close',()=>{if(sheet.open)return;if(originator?.isConnected)originator.focus({preventScroll:true});originator=null;});
  sheet.addEventListener('click',ev=>{if(ev.target===sheet){const r=sheet.getBoundingClientRect();if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)close();}});
  function say(text){node('mirror-chat-status').textContent=text;}
  /* Де стояти біля найновішої репліки: відповідь стилістки — з її початку, а коротку, що влазить у вікно, видно разом
     із кінцем стрічки (поле вводу під нею); її репліка — кінець; розмову ще не почато — початок, де
     стоїть вітання. У низькому вікні комп'ютера довша відповідь стоїть так, щоб було видно «Зібрати образ», але смужки
     кольорів над нею не ховає. Вона «тримається кінця» (`following`), поки сама не прокрутила
     стрічку вгору чи в середину довгої відповіді. */
  function latestTop(letter){
    const end=letter.scrollHeight-letter.clientHeight;
    const thread=letter.querySelector('#чат-стрічка'),last=thread.lastElementChild;
    if(!last)return 0;
    if(!last.matches('.репліка.ші'))return end;
    const box=letter.getBoundingClientRect(),place=y=>letter.scrollTop+y-box.top;
    const start=place(last.getBoundingClientRect().top)-8,build=node('чат-зібрати');
    if(!low.matches||build.hidden)return Math.min(end,start);
    const strip=node('чат-барви').hidden?build:node('чат-барви');
    const toBuild=place(build.getBoundingClientRect().bottom)+8-letter.clientHeight;
    return Math.min(end,Math.max(start,Math.min(toBuild,place(strip.getBoundingClientRect().top)-8)));
  }
  function placeLetter(top){
    letter.scrollTop=top;
    placedTop=letter.scrollTop;
    placedHeight=letter.clientHeight;
  }
  function showLatest(){
    requestAnimationFrame(()=>{
      if(letter.clientHeight&&following)placeLetter(latestTop(letter));
    });
  }
  function setDrawer(open,focus=false){
    const wasOpen=drawerOpen;
    const home=екранЖінки()==='mirror';
    drawerOpen=!!open&&!home;const expanded=home||!mobile.matches||drawerOpen;
    document.documentElement.dataset.drawer=expanded?'open':'closed';
    node('pair-handle').setAttribute('aria-expanded',String(expanded));
    node('pair-curtain').hidden=full||!(mobile.matches&&drawerOpen);
    work.inert=full||mobile.matches&&drawerOpen;document.querySelector('.pair-mast').inert=work.inert;
    if(!wasOpen&&drawerOpen&&following)showLatest();
    if(focus)node('чат-поле').focus({preventScroll:true});
  }
  // Шапка завжди перед стрічкою. Змінюємо лише вигляд розмови.
  const chat=node('mirror-conversation'),letter=node('mirror-letter');
  const expand=node('pair-chat-expand'),back=node('pair-chat-back');
  let full=false,returning=false,originalTop=null,placedTop=null,placedHeight=0;
  function sizeChat(open,typing=false){
    const top=letter.getBoundingClientRect().top;
    const anchor=!following&&[...letter.querySelectorAll('.репліка')].find(el=>el.getBoundingClientRect().bottom>top);
    const rect=anchor&&anchor.getBoundingClientRect();
    const offset=rect&&top-rect.top;
    if(open)originalTop=letter.scrollTop;
    full=open;
    chat.toggleAttribute('data-full',full);
    document.documentElement.toggleAttribute('data-full-chat',full);
    document.querySelector('.studio-skip').inert=full;
    if(full){
      chat.setAttribute('role','dialog');chat.setAttribute('aria-modal','true');
    }else{
      chat.removeAttribute('role');chat.removeAttribute('aria-modal');
    }
    expand.hidden=full;back.hidden=!full;
    setDrawer(drawerOpen);
    (typing?node('чат-поле'):full?back:expand).focus({preventScroll:true});
    // Якщо в ширшій стрічці ціла розмова вмістилась, браузер обрізав scrollTop. Повертаємо точне місце.
    if(following)placeLetter(latestTop(letter));
    else if(!full&&originalTop!==null)placeLetter(originalTop);
    else if(anchor){
      const now=anchor.getBoundingClientRect();
      // За іншої ширини довга репліка займає іншу кількість рядків.
      const shift=offset>0?offset*now.height/rect.height:offset;
      placeLetter(letter.scrollTop+now.top-letter.getBoundingClientRect().top+shift);
    }
  }
  // Один запис на час розгортання, без зміни адреси моста. history.back() завершується асинхронно.
  function markChat(){
    if(!returning&&!history.state?.mirrorChat)history.pushState({mirrorChat:true},'');
  }
  function openChat(typing=false){
    if(full)return;
    markChat();sizeChat(true,typing);
  }
  function foldChat(){
    if(!full)return;
    sizeChat(false);
    if(!returning&&history.state?.mirrorChat){returning=true;history.back();}
  }
  function closeDrawer(){foldChat();setDrawer(false);}
  function chatHistory(){
    if(returning){returning=false;if(full)markChat();return;}
    if(history.state?.mirrorChat){if(!full)sizeChat(true);return;}
    if(!full)return;
    const access=node('міст-доступ');
    if(access?.open)access.dispatchEvent(new Event('cancel',{cancelable:true}));
    else if(sheet.open)close();
    else if(!node('перегляд').hidden)Екран.відЖінки('перегляд-закрити');
    else if(Екран.стан.аркуш)закритиАркуш();
    else {sizeChat(false);return;}
    markChat();
  }
  function bindChat(){
    let touch=null;
    letter.addEventListener('pointerdown',ev=>{
      touch={x:ev.clientX,y:ev.clientY,typing:document.activeElement===node('чат-поле')};
    });
    letter.addEventListener('pointermove',ev=>{
      if(touch&&Math.hypot(ev.clientX-touch.x,ev.clientY-touch.y)>8)touch.moved=true;
    });
    letter.addEventListener('pointercancel',()=>{touch=null;});
    letter.addEventListener('click',ev=>{
      const tap=touch;touch=null;
      if(full||tap?.moved||ev.defaultPrevented||window.getSelection()?.isCollapsed===false)return;
      if(ev.target.closest('a,button,input,textarea,select,label,summary,img,video,[contenteditable],[role=button],[data-ux],.картка-інструмента,.фото-репліки'))return;
      openChat(tap?.typing);
    });
    expand.addEventListener('click',()=>openChat());
    back.addEventListener('click',foldChat);
    window.addEventListener('popstate',chatHistory);
    // Після оновлення розмова вже згорнута. Знімаємо її запис так само, як у foldChat.
    if(history.state?.mirrorChat){returning=true;history.back();}
    letter.addEventListener('scroll',()=>{
      if(!letter.clientHeight||letter.scrollTop===placedTop)return;
      // Коли з’являється клавіатура, браузер може посунути стрічку ще до ResizeObserver.
      if(placedHeight&&following&&letter.clientHeight!==placedHeight)return;
      placedTop=originalTop=null;
      following=Math.abs(letter.scrollTop-latestTop(letter))<2;
    },{passive:true});
    function fitLetter(){
      if(following&&letter.clientHeight)placeLetter(latestTop(letter));
    }
    // Під час вимірювання багаторядкового поля висота стрічки змінюється й може
    // повернутися до попередньої за один кадр. Тоді ResizeObserver не спрацює.
    node('чат-поле').addEventListener('input',fitLetter);
    if(window.ResizeObserver){
      const resize=new ResizeObserver(fitLetter);
      resize.observe(letter);
      // Смужка кольорів приходить після відповіді, коли висота самого вікна вже не змінюється.
      resize.observe(node('mirror-thread'));
    }
    document.addEventListener('keydown',ev=>{
      if(ev.defaultPrevented||ev.isComposing||sheet.open||Екран.стан.аркуш||!node('перегляд').hidden)return;
      if(ev.key==='Escape'&&full){ev.preventDefault();foldChat();}
      else if(ev.key==='Escape'&&drawerOpen){setDrawer(false);node('pair-handle').focus({preventScroll:true});}
      if(ev.key!=='Tab'||!full)return;
      const tabs=[...chat.querySelectorAll('button,input,textarea,select,a[href],summary,[tabindex]')]
        .filter(el=>el.tabIndex>=0&&!el.matches(':disabled')&&el.getClientRects().length&&getComputedStyle(el).visibility!=='hidden');
      if(!tabs.includes(document.activeElement)||document.activeElement===(ev.shiftKey?tabs[0]:tabs.at(-1))){
        ev.preventDefault();(ev.shiftKey?tabs.at(-1):tabs[0])?.focus();
      }
    });
  }
  function keyboardSpace(){
    const view=window.visualViewport,root=document.documentElement;
    if(view&&mobile.matches&&view.scale===1){
      root.style.setProperty('--pair-height',Math.round(view.height)+'px');
      root.style.setProperty('--pair-top',Math.round(view.offsetTop||0)+'px');
    }else{
      root.style.removeProperty('--pair-height');
      root.style.removeProperty('--pair-top');
    }
  }
  window.visualViewport?.addEventListener('resize',keyboardSpace);
  window.visualViewport?.addEventListener('scroll',keyboardSpace);
  mobile.addEventListener('change',()=>{keyboardSpace();setDrawer(full&&drawerOpen);schedule();});
  function available(){return !!Екран.стан.запущено;}
  function closeExtras(){
    const was=extraKey();if(!was)return;
    if(was==='replacement')window.Rack?.leaveReplacement();
    Екран.змінити({додатковий:''});offerContext();node('mirror-extras').replaceChildren();node('mirror-extras').hidden=true;delete document.documentElement.dataset.extra;headerKey='';
  }
  /* ПЕРЕХІД — ОДНА ФУНКЦІЯ. Спершу міняється стан екрана (режим, сторінка сценарію, додатковий екран), потім екран
     малюється, потім шухляда розмови стає як належить новому екрану. Ніхто інший не міняє «де жінка зараз»:
     `route` (режим), `pair.stage` (сторінка сценарію) і `showExtra` (додатковий екран) — тонкі виклики цієї функції.
     `mode` — режим логіки (`режим()`), `page` — сторінка сценарію, `extra` — додатковий екран із вмістом, `focus` — на
     початок екрана й фокус на робочу частину, `top` — лише на початок; додатковий екран із `top` відкривається від початку
     й тоді, коли він уже відкритий з іншим вмістом. */
  function go({mode='',page='',extra=null,focus=false,top=false}={}){
    if(!available())return false;
    if(mode&&режимЕкрана()==='очікування'&&зрізЗбиранняП().зайнято){say('Триває збирання образу.');return false;}
    foldChat();
    const was=extraKey();
    if(was==='replacement')window.Rack?.leaveReplacement();
    if(Екран.стан.аркуш)закритиАркуш();close();
    /* «Скажи, що не так» — про картку, з якої вона пішла; на новому екрані воно ні про що */
    if(зрізРозмовиП().напис==='поправити')написРозмовиП('');
    if(extra){
      const changed=was!==extra.key;
      Екран.змінити({додатковий:extra.key});offerContext(...(extra.context||[]));document.documentElement.dataset.extra=extra.key;
      const el=node('mirror-extras');el.hidden=false;el.innerHTML=extra.content;
      headerKey='';setHeading(extra.title,extra.controls||button('face','До люстерка','назад'));
      sync();
      if(changed||top){setDrawer(false);work.scrollTop=0;work.focus({preventScroll:true});}
      lastScreen=екранЖінки();
      return true;
    }
    closeExtras();
    if(page)pair.enter(page);
    if(mode)режим(mode);
    sync();
    setDrawer(false);lastScreen=екранЖінки();
    if(focus||top)наПочатокЕкранаП();
    if(focus)work.focus({preventScroll:true});
    return true;
  }
  const route=(mode,focus=true)=>go({mode,focus});
  // `words` — питання словами або дія, що готує його сама.
  function offerContext(label='',words=''){
    contextWords=words;const host=node('pair-chat-context'),b=host.querySelector('button');
    host.hidden=!words;if(words)b.textContent=label;
  }
  const showExtra=(key,title,content,controls='',context=null)=>go({extra:{key,title,content,controls,context}});
  function setHeading(title,controls){
    const signature=title+controls;if(headerKey===signature)return;headerKey=signature;
    node('mirror-heading').innerHTML='<h1>'+escape(title)+'</h1><div class="studio-heading-actions">'+controls+'</div>';
  }
  function renderPerson(){
    const b=node('mirror-person'),photo=node('ф-портрет')?.querySelector('img')?.getAttribute('src')||'';
    if(b._hand===M.get()&&b._photo===photo)return;b._hand=M.get();b._photo=photo;
    b.textContent='Профіль';b.title='Профіль';
  }
  function themeButtons(){
    const hand=M.get();
    document.documentElement.dataset.hand=hand;
    node('mirror-home').innerHTML=M.mast();
    node('mirror-header-art').innerHTML=Hand.cover(hand);
    node('mirror-style').innerHTML='<span class="studio-hand-name">'+escape(M.label())+'<i aria-hidden="true"></i></span>';
    node('mirror-style').setAttribute('aria-label','Оформлення · '+M.label());
    node('mirror-prompt-mark').innerHTML=Hand.mark(hand);
    const icon=Hand.mark(hand).replace(/style="fill:var\(--tlo\)"/g,'fill="'+(hand==='klyny'?'#e6e0d0':'#faf6ea')+'"');
    document.documentElement.style.setProperty('--speaker-mark','url("data:image/svg+xml,'+encodeURIComponent(icon)+'")');
    const meta=document.querySelector('meta[name=theme-color]');if(meta)meta.content=hand==='klyny'?'#e6e0d0':'#faf6ea';
    renderPerson();
  }
  function showThemes(){
    const choices=Object.entries(M.labels).map(([id,name])=>'<button type="button" data-swatch="'+id+'" data-ux="hand" data-value="'+id+'" aria-pressed="'+(id===M.get())+'"><span class="studio-swatch" aria-hidden="true">'+Hand.art(id,'welcome')+'</span><span class="studio-swatch-name">'+name+(id===M.get()?ik('так',17):'')+'</span></button>').join('');
    dialog('Оформлення','<div class="studio-theme-list">'+choices+'</div>');
  }
  const occasions=[['щоденне','звичайний день'],['робота','робота'],['побачення','побачення'],['свято','свято'],['театр','театр'],['спорт','спорт'],['подорож','подорож'],['','інше']];
  function hasCase(){return !!(єВипадокП()||ЧАТ_П.length||ситуаціяЯдраП()||(Екран.стан.сценарій||{}).рукою);}
  function makeHome(){
    node('mirror-choices').innerHTML=occasions.map(([id,label])=>'<button type="button" data-ux="occasion" data-value="'+id+'" aria-pressed="false"><span>'+label+'</span></button>').join('');
  }
  function bindAssessmentVoice(){
    привʼязатиГолос({кнопка:node('mirror-review-mic'),поле:node('оц-питання'),нота:node('е-оцінка').querySelector('.studio-voice-hint')});
  }
  function decorateChoices(){
    const selectedKey=полеВипадкуП('сц-нагода');
    if(selectedKey)other=false;
    const own=node('mirror-choices').querySelectorAll('button');
    const options=[...own,...document.querySelectorAll('#аркуш .плитка,.pair-intent button,.pair-fact .pair-confirmed')];
    for(const option of options){
      let selected;
      if(option.dataset.ux==='occasion'){
        selected=option.dataset.value?selectedKey===option.dataset.value:other;
        option.setAttribute('aria-pressed',String(selected));
      } else selected=option.classList.contains('pair-confirmed')||option.classList.contains('вибр')||option.getAttribute('aria-pressed')==='true';
      const mark=option.querySelector(':scope > .plama');
      if(!selected){mark?.remove();delete option.dataset.paint;continue;}
      const w=option.offsetWidth,h=option.offsetHeight;
      if(!w||!h)continue;
      const signature=M.get()+'/'+w+'/'+h;
      if(mark&&option.dataset.paint===signature)continue;
      mark?.remove();option.dataset.paint=signature;
      option.insertAdjacentHTML('afterbegin',Hand.impression(M.get(),w,h));
    }
  }
  const indexedColors=new Map(),fetchingColors=new Set();
  function gatherColors(items){
    const missing=(items||[]).map(t=>t.id).filter(id=>id&&id.includes('@')&&!indexedColors.has(id)&&!fetchingColors.has(id));
    if(missing.length){
      missing.forEach(id=>fetchingColors.add(id));
      Promise.all(missing.map(async id=>{
        try{indexedColors.set(id,tone((await MirrorIndex.get(id))?.color));}catch{}finally{fetchingColors.delete(id);}
      })).then(()=>{if(missing.some(id=>indexedColors.get(id)))schedule();});
    }
    return (items||[]).map(t=>tone(t.колір_hex)||tone(t.hex)||tone(t.color)||tone(t.колір)||tone(t.барва?.hex)||tone(t.основний_колір?.hex)||indexedColors.get(t.id)).filter(Boolean);
  }
  function nativeSeals(){
    if(typeof БІБЛІОТЕКА_П==='undefined')return;
    БІБЛІОТЕКА_П.плитки.forEach((entry,i)=>{
      const tile=node('біб-образ-'+i);
      if(!tile)return;
      const colors=gatherColors(entry.картка?.речі),worn=!!window.Rack?.nativeWorn(entry.ід),key=M.get()+colors.join()+worn;
      if(tile.dataset.sealHand===key)return;
      const pattern=M.seal(colors,worn,38);
      tile.querySelector('.studio-native-seal')?.remove();
      if(pattern){const seal=document.createElement('span');seal.className='studio-native-seal';seal.innerHTML=pattern;tile.append(seal);}
      tile.dataset.sealHand=key;tile.classList.toggle('pair-worn-card',worn);
    });
  }
  function sync(){
    scheduled=false;
    if(available()&&!opened){
      opened=true;
      pair.stage('mirror');
      return;
    }
    const mode=режимЕкрана()||'сценарій';document.documentElement.dataset.room=mode;
    if(screenProfile!==undefined&&screenProfile!==activeProfile()){
      foldChat();close();closeExtras();setDrawer(false);say('');
      node('mirror-sheet-content').replaceChildren();
      node('mirror-saved-manual').replaceChildren();
      delete node('mirror-saved-manual').dataset.revision;
      window.Rack?.resetScreen();
    }
    screenProfile=activeProfile();
    if(pageMode&&pageMode!==mode){closeExtras();setDrawer(false);say('');work.scrollTop=0;}
    pageMode=mode;
    const extra=extraKey();   // після закриття вище: інакше новий режим малюється за вже закритим екраном — порожнім
    const feedback=node('pair-feedback'),inCase=mode==='сценарій',review=mode==='оцінка'&&!extra;
    updateSend(inCase);placeNoteEdits();node('чат-ввід').hidden=false;
    node('pair-review-chat').hidden=!review;
    if(!inCase&&!extra)setHeading(titles[mode]||'Люстерко',mode==='бібліотека'?button('closet','Мої речі','вішак'):mode==='профіль'?button('access','Доступ'):button('face','До люстерка','назад'));
    pair.render(mode,extra);
    pair.advance(mode,extra);
    const screen=екранЖінки();
    if(lastScreen!==screen)foldChat();
    if(lastScreen!==screen||screen==='mirror')setDrawer(false);
    // Схована (без висоти) стрічка втрачає прокрутку, і браузер шле про це подію після повернення: це не її рука.
    if(!letter.clientHeight&&placedHeight)placedHeight=-1;
    // Стрічка на головній нижча за шухляду: без цього остання відповідь лишалась під полем.
    if(lastScreen!==screen&&screen==='mirror')showLatest();
    lastScreen=screen;
    /* питання нагоди й статус збирання — на умовах нагоди */
    feedback.hidden=!inCase||screen!=='understood';
    if(mode==='бібліотека'&&!extra){nativeSeals();node('mirror-saved-manual').hidden=pair.blindShelf();if(!pair.blindShelf())window.Rack?.library();}
    // Знайдене пошуком стає в стрічці ще до поради про нього: для місця в стрічці це вже відповідь.
    const found=СТАН_РОЗМОВИ_П.знайдене,last=found||ЧАТ_П.at(-1);
    /* Запитала з поля згорнутої шухляди — відповідь відкриває її сама: інакше «Думаю…» зникає, і на екрані нічого нема.
       Що сталось із заміною, каже рядок під переліком речей картки, тож підводимо до нього; на іншому екрані, куди вона
       вже перейшла, шухляда не вискакує. */
    if(askedFrom&&last!==lastTurn&&(found||last?.хто==='ші')){
      const change=last.інструмент?.tool==='change_look'&&last.інструмент.підсумок?last.інструмент:null;
      const row=change&&screen==='образи'?node('обр-не-ця-текст'):null;
      if(mobile.matches&&row?.textContent.trim())requestAnimationFrame(()=>row.scrollIntoView?.({block:'center'}));
      else if(mobile.matches&&askedFrom===screen)setDrawer(true);
      askedFrom='';
    }
    // Показана до кінця ходу відповідь дістає свої кнопки пізніше: вони теж мають бути видні.
    if((last!==lastTurn||lastWriting&&!last?.пишеться)&&last&&following&&(!mobile.matches||drawerOpen||екранЖінки()==='mirror')){
      showLatest();
    }
    lastTurn=last;lastWriting=!!last?.пишеться;decorateChoices();renderPerson();
  }
  function schedule(){if(!scheduled){scheduled=true;queueMicrotask(sync);}}
  function goTalk(focus=false){if(available())setDrawer(true,focus);}
  function goFace(){pair.stage('mirror');}
  function editWords(voice=false){
    if(!available())return;setDrawer(true,!voice);
    if(voice){const mic=node('чат-мікрофон');if(!mic.disabled)mic.click();}
  }
  function chooseOccasion(k){
    if(!available())return;
    close();
    if(режимЕкрана()!=='сценарій')return;
    other=k==='';
    прапорСценарію('рукою',true);Екран.відЖінки('нагода-обрати',k);показатиРозмову();sync();
    pair.afterOccasion(k);
  }
  function startWords(words,withPhoto=false){
    close();goTalk(false);const field=node('чат-поле');
    const draft=field.value.trim();if(!draft||!draft.includes(words))field.value=draft?draft+'\n'+words:words;field.dispatchEvent(new Event('input',{bubbles:true}));
    if(withPhoto)Екран.виконати('фото-речі-вибрати');else field.focus({preventScroll:true});
  }
  function access(context=''){
    const host=location.hostname;
    const official=host==='mightyrochy.github.io';
    const remote=!!МІСТ_П.адреса && !МІСТ_П.адреса.startsWith('https://lyusterko-mist.mighty-rochy.workers.dev');
    const field=official||remote?'<form data-form="access"><label>Код доступу<input type="password" name="token" autocomplete="off" required maxlength="240"></label><button class="studio-primary">Застосувати</button></form>':
      '<p>Сервіс стилістки дозволяє підключення з офіційної адреси Люстерка.</p><a class="studio-link" href="https://mightyrochy.github.io/kod-shi-data/" target="_blank" rel="noopener noreferrer">Офіційне Люстерко</a>';
    let alternate='';
    if(context==='чат-слати'&&режимЕкрана()==='сценарій')
      alternate=button('save-note','Зберегти в нагоді','зберегти','','studio-primary');
    else if(context==='зб-зібрати'||context==='зб-пуск')
      alternate=button('compose','Зібрати вручну','вішак','','studio-primary');
    dialog('Доступ до стилістки',field+(alternate?'<div class="rack-actions">'+alternate+'</div>':''));
  }
  function localNotes(){
    return location.hostname!=='mightyrochy.github.io'&&!(МІСТ_П.адреса&&МІСТ_П.адреса!==ТИПОВИЙ_МІСТ_П);
  }
  function updateSend(inCase){
    const send=node('чат-слати'),local=localNotes();
    if(send._local===local)return;
    send._local=local;send.classList.toggle('studio-note-action',local);
    send.setAttribute('aria-label',local?'Зберегти в нагоді':'Надіслати');send.title=send.getAttribute('aria-label');
    send.innerHTML=local?ik('зберегти',20):ik('далі');
  }
  function placeNoteEdits(){
    const entries=node('чат-стрічка').children;
    ЧАТ_П.forEach((note,index)=>{
      if(!note.локальна||!entries[index]||entries[index].querySelector('.studio-note-edit'))return;
      entries[index].insertAdjacentHTML('beforeend',button('edit-note','Змінити', '',note.локальна,'studio-note-edit'));
    });
  }
  function editNote(id){
    const note=ЧАТ_П.find(n=>n.локальна===id);if(!note)return;
    dialog('Слова про нагоду','<form data-form="note" data-id="'+escape(id)+'"><textarea name="words" aria-label="Слова про нагоду">'+escape(note.текст)+'</textarea><button type="submit" class="studio-primary">Зберегти</button></form>');
  }
  function finishNote(event){
    const form=event.target;if(!form.matches('[data-form="note"]'))return;
    event.preventDefault();
    const note=ЧАТ_П.find(n=>n.локальна===form.dataset.id);if(!note){close();return;}
    const words=new FormData(form).get('words').trim();
    if(!words&&!note.фото?.length){form.elements.words.focus();return;}
    note.текст=words;delete note.прочитана;позначитиЗміну();показатиРозмову();зберегтиЧернетку();close();schedule();
  }
  function saveNote(){
    const input=node('чат-поле'),text=input.value.trim(),photos=ФОТО_ВКЛАДЕНІ_П.slice();
    if(!text&&!photos.length){close();return;}
    const note={хто:'людина',текст:text,тема:'сценарій',локальна:globalThis.crypto?.randomUUID?.()||Date.now().toString(36)};
    if(photos.length)note.фото=photos;
    if(ЧАТ_ГОЛОСОМ_П)note.голосом=true;
    following=true;ЧАТ_П.push(note);новийВвідРозмовиП();
    позначитиЗміну();показатиРозмову();зберегтиЧернетку();close();say('Збережено в нагоді.');schedule();
  }
  function modelReady(){return !localNotes()&&!!МІСТ_П.токен;}
  /* Захист моделі: без коду доступу й без цілі кроку — не кроку, а діалог. `true` — крок зупинено. */
  function guard(id){
    if(!localNotes())return false;
    if(id==='чат-слати'&&!node('чат-поле').value.trim()&&!node('чат-вкладення').children.length)return false;
    if(id==='оц-оцінити'&&!node('оц-фото')?.querySelector('img'))return false;
    if((id==='зб-зібрати'||id==='зб-пуск')&&чогоБракує().length)return false;
    if(id==='чат-слати'&&localNotes())saveNote();else access(id);
    return true;
  }
  function protectModel(ev){
    const b=ev.target.closest('#чат-слати,#зб-пуск,#оц-оцінити');if(!b||b.disabled)return;
    if(guard(b.id)){ev.preventDefault();ev.stopImmediatePropagation();}
  }
  function personalColors(){route('профіль',false);відкритиАркушПрофілю('кол-блок');}
  function start(){
    makeHome();bindAssessmentVoice();
    node('mirror-home').addEventListener('click',goFace);
    node('mirror-style').addEventListener('click',showThemes);node('mirror-person').addEventListener('click',()=>route('профіль'));
    node('чат-поле').setAttribute('aria-label','Запитай Люстерко про стиль або застосунок');
    node('чат-слати').innerHTML=ik('далі');node('чат-слати').setAttribute('aria-label','Надіслати');
    if(window.ResizeObserver){
      const size=new ResizeObserver(()=>decorateChoices());size.observe(node('mirror-choices'));size.observe(node('аркуш'));size.observe(node('pair-scene'));size.observe(node('пал-картка'));
    }
    const handle=node('pair-handle');
    bindChat();
    node('чат-слати').addEventListener('click',()=>{following=true;askedFrom=mobile.matches&&!drawerOpen?екранЖінки():'';});
    handle.addEventListener('click',()=>{if(mobile.matches)setDrawer(!drawerOpen);});
    node('pair-curtain').addEventListener('click',()=>setDrawer(false));
    let y=null,lastSwipe=0;
    handle.addEventListener('touchstart',ev=>{y=ev.touches[0].clientY;},{passive:true});
    handle.addEventListener('touchend',ev=>{if(y===null)return;const delta=ev.changedTouches[0].clientY-y;y=null;
      if(Math.abs(delta)>25){lastSwipe=Date.now();setDrawer(delta<0);}},{passive:true});
    handle.addEventListener('click',ev=>{if(Date.now()-lastSwipe<400)ev.stopImmediatePropagation();},true);
    for(const id of ['ф-зріст','ф-портрет'])if(node(id))new MutationObserver(schedule).observe(node(id),{subtree:true,childList:true,attributes:true,attributeFilter:['src']});
    document.addEventListener('click',protectModel,true);
    document.addEventListener('submit',finishNote);
    document.addEventListener('keydown',e=>{if(e.target.id==='чат-поле'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&node('чат-поле').value.trim()){const b=node('чат-слати');if(!b.disabled){e.preventDefault();e.stopImmediatePropagation();b.click();}}},true);
    document.addEventListener('click',e=>{const b=e.target.closest('[data-ux]');if(b&&!b.disabled&&actions.has(b.dataset.ux)){actions.get(b.dataset.ux)(b.dataset.value||'',b);}});
    document.addEventListener('submit',async e=>{
      if(!e.target.matches('[data-form="access"]'))return;
      e.preventDefault();
      const submit=e.target.querySelector('button'),token=new FormData(e.target).get('token').trim();
      if(!token||submit.disabled)return;
      submit.disabled=true;
      const accepted=await новийКодП(token,()=>sheet.open&&e.target.isConnected);
      submit.disabled=false;
      if(accepted&&e.target.isConnected){close();say('Код прийнято.');}
    });
    window.addEventListener(M.changeEvent,()=>{themeButtons();schedule();window.Rack?.repaintArtwork();queueMicrotask(playIntro);});
    themeButtons();keyboardSpace();setDrawer(false);sync();
    document.addEventListener('visibilitychange',()=>{
      if(document.hidden){hiddenAt=Date.now();if(intro?.open)intro.close();}
      else resumeIntro();
    });
    window.addEventListener('pagehide',()=>{if(hiddenAt===null)hiddenAt=Date.now();});
    window.addEventListener('pageshow',event=>{if(event.persisted)resumeIntro();});
    playIntro();
    Екран.малювач('дзеркало-робота',['режим','вхід','знайомство','запущено','панель','розмова','випадок','сценарій','профілі','мірки','колір','поля','аркуш','збирання','образ','образи','палітра','фото','бібліотека','кошик','заміна','картка','примірка','полотно_картки','статус_збирання','стан_палітри','оцінка'],schedule);
  }
  const handlers={talk:()=>goTalk(),speak:()=>editWords(true),write:()=>editWords(),face:goFace,cases:()=>route('сценарії'),assess:()=>route('оцінка'),library:()=>pair.dailyShelf(),profile:()=>route('профіль'),access,'edit-note':editNote,'save-note':saveNote,hand:k=>{M.set(k);close();},'close-sheet':close,occasion:chooseOccasion,
    'context-question':()=>typeof contextWords==='function'?contextWords():contextWords&&startWords(contextWords),'my-colors':personalColors, collapse:()=>{setDrawer(false);node('pair-handle').focus({preventScroll:true});},
    'collect-again':()=>{closeDrawer();node('зб-пуск').click();},
    'ask-review':()=>{closeDrawer();node('оц-питання').focus();},
    themes:showThemes,'body-photo':()=>pair.handlers['pair-photo'](),'take-photo':()=>startWords('Збери образ під мою річ.',true)};
  const pair=window.createMirrorPair({chooseOccasion,startWords,guard,go,node,ik,escape,button,money,tone,dialog,close,route,showExtra,closeExtras,
    available,currentExtra:extraKey,hasCase,heading:setHeading,refresh:schedule,closeDrawer,openDrawer:focus=>setDrawer(true,focus)});
  for(const [k,v] of Object.entries({...handlers,...pair.handlers}))actions.set(k,v);
  function screens(){
    if(!available()||режимЕкрана()==='очікування'&&зрізЗбиранняП().зайнято)return [];
    const menu=pair.screens(),found=window.Rack?.found();
    if(found)menu.push(found);
    return menu.filter(s=>actions.has(s.ід));
  }
  async function openScreen(id){
    const screen=screens().find(s=>s.ід===id);
    if(!screen)return null;
    if(!screen.тут||id==='write'){
      close();закритиАркуш();
      if(id!=='write')closeDrawer();
      await actions.get(id)();
    }
    const reached=screens().find(s=>s.ід===id&&s.тут);
    if(!reached)return null;
    if(id!=='write')closeDrawer();
    return reached.назва;
  }
  window.MirrorRoom={go,guard,openChat,screens,openScreen,pair,ik,escape,modelReady,button,money,tone,dialog,close,route,showExtra,startWords,say,currentExtra:extraKey,activeProfile,available,register:(k,fn)=>actions.set(k,fn),refresh:schedule};
  start();
})();
