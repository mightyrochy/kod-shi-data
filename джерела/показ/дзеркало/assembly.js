"use strict";

/* Витинанка. Згин по осі вазона. Один надріз дає дві симетричні деталі.
   Розгортання не затримує карток. Для показу із запису достатньо барв, портрета й часу. */
window.MirrorAssembly = (() => {
  let serial = 0;
  const clamp = t => Math.max(0,Math.min(1,t));
  const ease = t => t*t*(3-2*t);
  const turn = (n,draw) => Array.from({length:n},(_,i)=>'<g transform="rotate('+i*360/n+')">'+draw(i)+'</g>').join('');
  const leaf = '<path fill-rule="evenodd" d="M0 0Q-26-20 0-55Q26-20 0 0 M0-8Q-5-24 0-43Q5-24 0-8"/>';
  const grain = '<path d="M0 0Q-12-10 0-23Q12-10 0 0"/>';
  const bud = '<path d="M0 0Q-25-6-19-35L-8-26L0-44L8-26L19-35Q25-6 0 0"/><path fill="var(--paper)" d="M0-6Q-11-12-11-22L0-16L11-22Q11-12 0-6"/>';
  const bird = '<path fill-rule="evenodd" d="M-33-8L-14-15Q-8-32 7-28Q23-24 22-5Q34 24 81-34Q75 0 53 12L79 11Q68 29 43 28L59 39Q24 44 11 26Q-7 23-7 3L-8-8Z M2-19a3 3 0 1 0 .1 0 M3 0Q29 13 52-1Q28 37 3 0"/>'+
    '<path d="M8 6Q29 15 39 9Q23 24 8 6 M-1-26L-5-41L5-34L13-47L14-31L26-36L15-23Z"/>';
  function pattern(id){
    const pieces = [];
    const put = (x,y,r,s,c,shape) => {
      const n=pieces.length;
      pieces.push('<g transform="translate('+x+' '+y+') rotate('+r+') scale('+s+')" fill="var(--'+c+')"><g data-fold="'+n+'">'+shape+'</g></g>');
    };
    put(0,409,0,1,'ink','<path d="M0 5H64L44-9H22L43-45H0Z"/><path fill="var(--paper)" d="M6-36H28L15-16Z"/>');
    put(14,364,60,1.36,'stem',leaf);
    put(64,338,11,1.04,'accent',bud);
    put(27,353,-7,.78,'ink',leaf);
    put(80,328,71,1.2,'ink',leaf);
    put(121,306,42,.76,'stem',leaf);
    put(118,232,-7,.79,'accent',bird);
    put(128,286,102,.78,'stem',leaf);
    put(140,300,68,.68,'accent',bud);
    put(116,197,-13,.85,'ink',bud);
    put(126,187,43,1.07,'stem',leaf);
    put(88,145,-9,.85,'accent',leaf);
    put(112,127,47,.96,'ink',bud);
    put(63,119,5,1.13,'stem',leaf);
    put(42,111,61,1.11,'ink',leaf);
    put(27,108,18,.97,'accent',bud);
    put(0,94,0,1.05,'accent',bud);
    put(92,351,122,.96,'stem',leaf);
    put(69,364,148,.78,'accent',bud);
    put(35,77,40,.74,'stem',leaf);
    put(72,91,44,.62,'accent',leaf);
    put(112,334,29,.65,'ink',flower());
    put(139,272,38,.56,'accent',leaf);
    function flower(){
      return '<g fill="var(--accent)">'+turn(8,()=>'<g transform="translate(0 -6) scale(.6)">'+grain+'</g>')+'<circle r="7"/></g>';
    }
    return '<svg viewBox="0 0 360 438" aria-hidden="true"><defs>'+
      '<clipPath id="pane'+id+'"><rect x="-2" width="182" height="438"/></clipPath>'+
      '<clipPath id="portrait'+id+'"><ellipse class="paper-opening" rx="86" ry="111"/></clipPath>'+
      '<linearGradient id="sun'+id+'"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".48" stop-color="#fff" stop-opacity=".17"/><stop offset=".54" stop-color="#fff" stop-opacity=".25"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'+
      '<g id="half'+id+'" clip-path="url(#pane'+id+')">'+
      '<path fill="none" stroke="var(--ink)" stroke-linecap="round" stroke-width="5" d="M0 393Q0 355 62 341C190 312 136 134 34 107L0 86M57 343Q105 351 148 309M100 323Q110 364 70 367L24 366M35 77Q89 87 116 144L133 192M89 140L115 125M115 190Q138 189 141 158M95 338L115 331M120 231Q145 311 81 332"/>'+
      pieces.join('')+'</g><clipPath id="fold'+id+'"><rect class="paper-fold" width="360" height="438"/></clipPath>'+
      '</defs><g transform="translate(180 0)"><g class="paper-page">'+
      '<path class="paper-sheet" fill="var(--accent)" fill-opacity=".26"/>'+
      '<g class="paper-wings"><use href="#half'+id+'"/><use href="#half'+id+'" transform="scale(-1 1)"/></g>'+
      '<g id="mirrorHalf'+id+'" clip-path="url(#fold'+id+')"><g transform="translate(0 224)"><g class="paper-rim"><ellipse rx="102" ry="126" fill="var(--ink)"/>'+
      '<g stroke="var(--grain,var(--paper))" stroke-width="4" fill="none">'+
      [1,-1].map(x=>'<path class="paper-seam" transform="scale('+x+' 1)" d="M0 -119A94 119 0 0 1 0 119" pathLength="100"/>').join('')+'</g></g>'+
      '<g clip-path="url(#portrait'+id+')"><ellipse rx="146" ry="212" fill="var(--paper)"/>'+
      '<image x="-86" y="-111" width="172" height="222" preserveAspectRatio="xMidYMid slice"/>'+
      '<g class="paper-heart" fill="var(--accent)">'+turn(8,()=>'<g><g transform="translate(0 -12) scale(1.25)">'+leaf+'</g></g>')+
      '<circle r="15"/><circle fill="var(--paper)" r="6"/></g>'+
      '<rect class="paper-light" y="-260" width="56" height="520" fill="url(#sun'+id+')"/></g></g>'+
      '</g><use class="paper-back" href="#mirrorHalf'+id+'"/>'+cutting()+'</g></g></svg>';
  }
  // Зовнішній обрис правої половини, від середини верхнього пуп'янка до основи.
  // Кожен ряд — клаптик до наступного вістря. Пунктир, леза й зріз ідуть однією лінією.
  const cuts = [
    [[0,48],[8,66],[20,57],[20,70],[36,66],[49,70],[40,61],[35,49],[46,53],[54,60],[61,46]],
    [[64,57],[69,57],[74,70],[79,68],[96,66]],
    [[92,80],[97,80],[90,91],[74,94],[87,106],[99,122],[105,108],[124,91],[125,106],[143,98]],
    [[135,115],[149,117],[140,126],[130,131],[114,131],[125,164],[138,154],[150,147],[166,144]],
    [[161,168],[151,180],[135,188],[137,194],[130,196],[136,216],[151,220],[166,211],[179,197]],
    [[176,216],[166,232],[180,233],[172,244],[158,250],[167,257],[154,259],[147,271],[134,273],[135,278],[149,275],[149,281],[157,279],[167,288],[171,295]],
    [[160,299],[167,303],[150,309],[140,320],[120,334],[123,340],[117,341],[116,346],[104,347],[122,355],[137,379]],
    [[114,374],[94,357],[81,362],[86,380],[88,392],[78,386],[72,395],[64,390],[57,377],[39,373],[23,399],[45,400],[64,414]],
    [[0,414]]
  ];
  const lengths = [0], edge=cuts.flat();
  for(let i=1;i<edge.length;i++){
    lengths.push(lengths[i-1]+Math.hypot(edge[i][0]-edge[i-1][0],edge[i][1]-edge[i-1][1]));
  }
  function cutting(){
    return '<g class="paper-cut">'+
      '<path class="paper-crease" stroke="var(--ink)" opacity=".75" stroke-width="1.6" stroke-dasharray="4 5" d="M1 23V415"/>'+
      '<path class="paper-trace" fill="none" stroke="var(--ink)" stroke-width="1.8" stroke-dasharray="3 4"/>'+
      cuts.map(()=>'<path class="paper-scrap" fill="var(--accent)" fill-opacity=".26"/>').join('')+
      '<g class="paper-shears">'+[1,-1].map(x=>'<g transform="scale('+x+' 1)"><g class="paper-blade">'+
      '<path fill="#e4dfca" stroke="#40221a" stroke-width="1.4" d="M0 -2L-4 -27L0 -26L5 9L0 33Z"/>'+
      '<ellipse rx="7" ry="11" cx="-5" cy="-35" fill="none" stroke="#a16a2c" stroke-width="4"/></g></g>').join('')+
      '<circle r="3.6" fill="#40221a"/></g></g>';
  }
  function position(distance){
    distance=Math.max(0,Math.min(lengths.at(-1),distance));
    let index=1;
    while(index<edge.length-1 && lengths[index]<distance)index++;
    const t=(distance-lengths[index-1])/(lengths[index]-lengths[index-1]);
    const [x,y]=edge[index].map((to,j)=>edge[index-1][j]*(1-t)+to*t);
    return {x,y,index};
  }
  function snip(page,time){
    const distance=lengths.at(-1)*time/11;
    const {x,y,index}=position(distance);
    let end=-1,top=22;
    page.querySelectorAll('.paper-scrap').forEach((part,i)=>{
      const start=Math.max(0,end);
      end+=cuts[i].length;
      const fall=clamp((distance-lengths[end])/64);
      if(!fall){part.setAttribute('d','');return;}
      const bottom=i===cuts.length-1?421:edge[end][1];
      const path='M'+edge[start][0]+' '+top+'H180V'+bottom+'L'+edge.slice(start,end+1).reverse().join('L')+'Z';
      part.setAttribute('d',fall===1?'':path);
      part.setAttribute('transform','translate('+(48*fall)+' '+(120*fall*fall)+') rotate('+(fall*56)+' 180 '+top+')');
      part.style.opacity=1-fall;
      top=bottom;
    });
    page.querySelector('.paper-crease').setAttribute('d',top>=415?'':'M1 '+top+'V415');
    page.querySelector('.paper-sheet').setAttribute('d','M0 '+top+'H180V421H0Z');
    page.querySelector('.paper-trace').setAttribute('d','M'+x+' '+y+'L'+edge.slice(index).join('L'));
    const before=position(distance-14),after=position(distance+14);
    const angle=Math.atan2(before.x-after.x,Math.max(6,after.y-before.y))*180/Math.PI;
    page.querySelector('.paper-shears').style.display=time>=11?'none':'';
    page.querySelector('.paper-shears').setAttribute('transform','translate('+x+' '+y+') rotate('+angle+')');
    for(const blade of page.querySelectorAll('.paper-blade'))blade.setAttribute('transform','rotate('+(3+14*Math.abs(Math.sin(time*9)))+')');
  }
  async function speak(steps, facts, receive, signal, access = {}) {
    const alive = () => !signal.aborted;
    const lines = text => {
      if (!alive() || typeof text !== 'string') return;
      text.split(/\r?\n/).slice(0,steps.length).forEach((line,i) => {
        if (line.trim()) receive(steps[i],line.trim());
      });
    };
    try {
      if (!alive()) return;
      const input = {кроки:steps,факти:facts,модель:модельЯдраП(модельРозмовиЯдраП()),...статьПрофіляП()};
      let result = await містП('ядро',{дія:'слово_збирання',вхід:input});
      while (alive() && !result.кінець && result.запити?.length) {
        const request = result.запити[0];
        const reply = await відповідьМоделіЯдруП(request,{живий:alive,доступ:access,наПочаток:lines,сигнал:signal});
        if (!reply || !alive()) return;
        result = await містП('ядро',{дія:'відповідь',сесія:request.сесія,ключ:request.ключ,відповідь:reply});
      }
      if (result.збій) {
        console.warn('core · assembly voice ·',result.збій.вид);
        return;
      }
      lines(result.слово);
    } catch (error) {
      if (alive()) console.warn('core · assembly voice ·',error.message);
    }
  }
  const records = new WeakMap();
  function record(run){
    if (records.has(run)) return records.get(run);
    const strip = ВИБІР.готова;
    const colors = strip?.кольори ? кольориПалітриП(strip).map(({hex,назва,роль})=>({hex,назва,роль})) : [];
    const portrait = ФОТО_Є.портрет && document.querySelector('#ф-портрет img')?.getAttribute('src');
    const day = (картаСценаріюЯдраП()?.рядки || []).map(x=>x.текст || x.уривок || значенняЯдраП(x)).filter(Boolean).join(' · ');
    const sheet = {colors,day,portrait,lines:{},eyes:КОЛІР.очі,hair:КОЛІР.волосся};
    records.set(run,sheet);
    return sheet;
  }
  function paper(host,{startedAt,stage,theme,recording}){
    host.classList.add('paper-stage');
    host.innerHTML=pattern(++serial)+'<p role="status" aria-live="polite"></p>';
    const parts = [...host.querySelectorAll('[data-fold]')];
    const image = host.querySelector('image'), heart = host.querySelector('.paper-heart');
    const svg=host.querySelector('svg');
    const cut=host.querySelector('.paper-cut'), back=host.querySelector('.paper-back'), light=host.querySelector('.paper-light');
    const page=host.querySelector('.paper-page'), fold=host.querySelector('.paper-fold');
    let lastBox;
    const seams = host.querySelectorAll('.paper-seam');
    const caption = host.querySelector('p'), wings=host.querySelector('.paper-wings');
    const reduced = window.matchMedia?.('(prefers-reduced-motion:reduce)');
    let frame,controller,previous=null,sheet,stopped=false,last=-Infinity,phase=stage;
    const start = run => {
      controller?.abort();
      controller = new AbortController();
      previous=run;
      sheet=recording||record(run);
      const {portrait}=sheet;
      if (portrait) image.setAttribute('href',portrait);
      else image.removeAttribute('href');
      paint(run);
    };
    const paint = run => {
      if(!recording && run.барви_збору?.length)sheet.colors=run.барви_збору;
      const {colors,day,lines}=sheet;
      const role = name => colors.find(c=>c.роль===name)?.hex;
      for (const [key,color] of [['ink',role('основа')],['accent',role('акцент')],['stem',role('темне')||role('світле')||sheet.eyes]]){
        host.style.removeProperty('--'+key);
        if (/^#[a-f\d]{6}$/i.test(color)) host.style.setProperty('--'+key,color);
      }
      if (sheet.hair && /^#[a-f\d]{6}$/i.test(sheet.hair)) host.style.setProperty('--grain',sheet.hair);
      else host.style.removeProperty('--grain');
      if (!recording && !sheet.spoken && colors.length && day && !run.готово){
        sheet.spoken=true;
        void speak(['colours','day'],{day,colours:colors.map(c=>c.назва).filter(Boolean)},
          (key,line)=>{lines[key]=line;},controller.signal);
      }
    };
    function draw(now){
      if (stopped || !host.isConnected){controller?.abort();return;}
      if (now-last>=48 || now===0){
        last=now;
        const run=recording||ЗБ;
        if (run && previous!==run) start(run);
        else if (!recording && run?.барви_збору?.length && run.барви_збору!==sheet.colors) paint(run);
        const time=Math.max(0,Date.now()-(run?.почато || startedAt)) * (recording?.speed || 1) / 1000;
        const progress=.14+.86*(1-Math.exp(-time/42));
        const advance=Math.max(progress,.15*phase);
        host.dataset.reveal=String(advance);
        const stitches = reduced?.matches?32:Math.floor(32*(1-Math.exp(-time/38)));
        for (const seam of seams) seam.setAttribute('stroke-dasharray','1 2.125 '.repeat(stitches)+'0 101');
        const still=reduced?.matches, open=still?1:ease(clamp((time-12)/3));
        const cutting=!still && time<11.75;
        cut.style.display=cutting?'':'none';
        if(cutting)snip(page,time);
        else page.querySelector('.paper-sheet').setAttribute('d','');
        page.setAttribute('transform','translate('+(-90*(1-open))+' 0)');
        // До повного розгортання віддзеркалюємо й половину віконця. Портрет далі цілий.
        const flip='scale('+(-open)+' 1)';
        wings.lastElementChild.setAttribute('transform',flip);
        back.setAttribute('transform',flip);
        back.style.display=open===1?'none':'';
        fold.setAttribute('x',open===1?-180:0);
        if(!still && open>0){
          for (const [i,part] of parts.entries()){
            const sway=Math.sin(time*.72+i*1.7)+.54*Math.sin(time*.39+i*.8);
            part.setAttribute('transform','rotate('+((i===0?0:i===6?4:5)*sway*open)+')');
          }
          light.setAttribute('transform','rotate(23) translate('+(-28+110*Math.sin(time*.41)+36*Math.sin(time*.23))+' 0)');
        }else{
          light.setAttribute('transform','translate(-240 0)');
          if(still)for(const part of parts)part.removeAttribute('transform');
        }
        const spread=sheet?.portrait?(still?1:ease(clamp((time-15)/5))):0;
        for(const petal of heart.querySelectorAll(':scope > g > g'))petal.setAttribute('transform','translate(0 '+(-135*spread)+')');
        for(const centre of heart.querySelectorAll('circle'))centre.setAttribute('transform','scale('+(1-spread)+')');
        heart.setAttribute('transform','rotate('+(still?0:Math.max(0,time-15)*3)+')');
        heart.style.display=spread===1?'none':'';
        image.style.opacity=spread===1?(still?1:ease(clamp((time-20)/3))):0;
        const box=svg.getBoundingClientRect();
        if(box.width)lastBox=box;
        const words=time<16?sheet?.lines.colours:time<36?sheet?.lines.day:'';
        if (caption.textContent!==(words||'')) caption.textContent=words||'';
      }
      frame=requestAnimationFrame(draw);
    }
    draw(0);
    return {host,theme,startedAt,done:true,setStage(next){phase=next;},stop(){
      stopped=true;cancelAnimationFrame(frame);controller?.abort();host.classList.remove('paper-stage');
      const fitted=document.querySelector('#mirror-look-sides .pair-fitted');
      if(fitted && document.documentElement.dataset.room==='образи' && document.documentElement.dataset.mirrorMaterial==='vytynanka'){
        finish(fitted,svg,lastBox,reduced?.matches);
      }
    }};
  }
  // Той самий аркуш і те саме віконце переходять на кнопку готової примірки.
  function finish(button,svg,before,still){
    const photo=button.querySelector('img');
    if(!photo || button.querySelector('svg'))return;
    const face=svg.querySelector('image'),rim=svg.querySelector('.paper-rim');
    const wings=svg.querySelector('.paper-wings'), aperture=svg.querySelector('.paper-opening');
    const id='paperLook'+(++serial);
    // Той самий кадр у трьох вікнах. На тло йдуть тільки крайні 4% ліворуч і праворуч.
    const look=document.createElementNS(svg.namespaceURI,'g');
    function softEdge(axis){
      const key=id+axis;
      // Зверху й знизу швидше повертаємо непрозорість, щоб лишилися маківка й ступні.
      const stops=axis==='y'?[[0,0],[.03,.88],[.07,1]]:[[0,0],[.016,.12],[.048,.94],[.07,1]];
      const both=stops.concat(stops.slice().reverse().map(([at,alpha])=>[1-at,alpha]));
      return '<linearGradient id="'+key+'" x2="'+(axis==='x'?1:0)+'" y2="'+(axis==='y'?1:0)+'">'+
        both.map(([at,alpha])=>'<stop offset="'+at+'" stop-color="white" stop-opacity="'+alpha+'"/>').join('')+
        '</linearGradient><mask id="edge'+key+'"><rect width="1000" height="1000" fill="url(#'+key+')"/></mask>';
    }
    const strip=(x,left)=>'<svg x="'+x+'" width="501" height="1000" viewBox="'+left+' 0 40 1000" '+
      'preserveAspectRatio="none" overflow="hidden"><use href="#'+id+'"/></svg>';
    look.innerHTML='<defs><image id="'+id+'" width="1000" height="1000" preserveAspectRatio="none"/>'+
      softEdge('x')+softEdge('y')+'</defs>'+
      '<g style="filter:blur(10px)"><svg class="paper-background" viewBox="0 0 1000 1000" preserveAspectRatio="none">'+
      strip(0,0)+strip(499,960)+'</svg></g>'+
      '<svg class="paper-photo" viewBox="0 0 1000 1000" preserveAspectRatio="none">'+
      '<g mask="url(#edge'+id+'x)"><use href="#'+id+'" mask="url(#edge'+id+'y)"/></g></svg>';
    look.querySelector('image').setAttribute('href',photo.src);
    const background=look.querySelector('.paper-background'), frame=look.querySelector('.paper-photo');
    function size(node,w,h){
      node.setAttribute('x',-w);node.setAttribute('width',w*2);
      node.setAttribute('y',-h);node.setAttribute('height',h*2);
    }
    function fit(){
      const h=Number(aperture.getAttribute('ry'))*.86;
      size(frame,h*photo.naturalWidth/photo.naturalHeight,h);
    }
    photo.addEventListener('load',fit);
    face.after(look);
    svg.setAttribute('viewBox','0 -48 360 544');
    const colors=svg.parentElement.style;
    for(const key of ['ink','accent','stem','grain'])svg.style.setProperty('--'+key,colors.getPropertyValue('--'+key));
    wings.lastElementChild.setAttribute('transform','scale(-1 1)');
    svg.querySelector('.paper-page').removeAttribute('transform');
    svg.querySelector('.paper-fold').setAttribute('x',-180);
    svg.querySelector('.paper-back').remove();
    svg.querySelector('.paper-sheet').remove();
    svg.querySelector('.paper-cut').remove();
    svg.querySelector('.paper-light').remove();
    button.append(svg);
    button.classList.add('paper-result');
    const after=svg.getBoundingClientRect();
    const origin=before?.height?before:after;
    const dx=origin.x+origin.width/2-after.x-after.width/2, dy=origin.y+origin.height/2-after.y-after.height/2;
    const scale=after.width&&after.height?Math.min(origin.width/360,origin.height/438)/Math.min(after.width/360,after.height/544):1;
    const start=performance.now(), visible=Number(face.style.opacity);
    function stretch(now){
      if(!button.isConnected)return;
      const t=still?1:clamp((now-start)/2150), f=ease(t);
      svg.style.transform='translate('+dx*(1-f)+'px,'+dy*(1-f)+'px) scale('+(1+(scale-1)*(1-f))+')';
      const x=86+48*f,y=111+81*f;
      aperture.setAttribute('rx',x);aperture.setAttribute('ry',y);
      rim.setAttribute('transform','scale('+((x+12+4*(1-f))/102)+' '+((y+13+2*(1-f))/126)+')');
      wings.setAttribute('transform','translate(0 224) scale('+(1-f*.02)+' '+(1+f*.39)+') translate(0 -224)');
      const fade=ease(clamp(t/.32)),show=ease(clamp((t-.32)/.43));
      face.style.opacity=visible*(1-fade);
      face.setAttribute('x',-x);face.setAttribute('width',x*2);
      face.setAttribute('y',-y);face.setAttribute('height',y*2);
      svg.querySelector('.paper-heart').style.opacity=1-fade;
      look.style.opacity=show;
      size(background,x+28,y+28);
      if(photo.naturalHeight)fit();
      else size(frame,0,0);
      if(t<1)requestAnimationFrame(stretch);
    }
    stretch(start);
  }
  return Object.freeze({paper,record,speak});
})();
