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
  const star = '<path d="M0-18L5-6L13-13L7-4L18 0L7 4L13 13L4 7L0 18L-4 7L-13 13L-7 4L-18 0L-7-4L-13-13L-5-6Z"/>';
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
    for(let i=0;i<5;i++)put(97+i*9,150+i*11,49+i*9,.32+i*.046,'ink',grain);
    for(let i=0;i<9;i++)put(39+i*12,372+23*Math.sin(i*.47),114-i*4,.62-i*.024,i%2?'stem':'accent',grain);
    for(let i=0;i<6;i++)put(32+i*15,74-i*6,41+i*7,.46+i*.03,i%2?'ink':'stem',grain);
    put(97,60,0,.65,'accent',star);
    put(68,31,12,.43,'ink',star);
    put(150,93,0,.51,'accent',star);
    put(142,362,0,.68,'ink',star);
    const flower = '<g fill="var(--accent)">'+turn(8,()=>'<g transform="translate(0 -9) scale(.51)">'+grain+'</g>')+
      '<circle r="7"/></g>';
    put(0,39,0,.93,'accent',flower);
    put(119,149,0,.47,'accent',flower);
    put(112,334,0,.72,'ink',flower);
    return '<svg viewBox="0 0 360 438" aria-hidden="true"><defs>'+
      '<clipPath id="pane'+id+'"><rect x="-2" y="0" width="182" height="438"/></clipPath>'+
      '<clipPath id="petals'+id+'"><path class="paper-opening"/></clipPath>'+
      '<clipPath id="portrait'+id+'"><ellipse rx="86" ry="111"/></clipPath>'+
      '<g id="half'+id+'" clip-path="url(#pane'+id+')">'+
      '<path fill="none" stroke="var(--ink)" stroke-width="5" d="M0 393Q0 355 62 341C190 312 136 134 34 107L0 86M70 339Q104 340 148 309"/>'+
      pieces.join('')+'</g></defs><g transform="translate(180 0)">'+
      '<g class="paper-wings"><use href="#half'+id+'"/><use href="#half'+id+'" transform="scale(-1 1)"/></g>'+
      '<g transform="translate(0 224)"><ellipse rx="102" ry="126" fill="var(--ink)"/>'+
      '<g stroke="var(--grain,var(--paper))" stroke-width="4" fill="none">'+
      [1,-1].map(x=>'<path class="paper-seam" transform="scale('+x+' 1)" d="M0 -119A94 119 0 0 1 0 119" pathLength="100"/>').join('')+'</g>'+
      '<ellipse rx="86" ry="111" fill="var(--paper)"/><g clip-path="url(#portrait'+id+')">'+
      '<image clip-path="url(#petals'+id+')" x="-86" y="-111" width="172" height="222" preserveAspectRatio="xMidYMid slice"/>'+
      '<g class="paper-heart" fill="var(--accent)">'+turn(8,()=>'<g transform="translate(0 -19) scale(1.24)">'+leaf+'</g>')+
      '<circle r="15"/><circle fill="var(--paper)" r="6"/></g></g></g></g></svg>';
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
  // Дві половини аркуша вирізано разом. Проріз розкривається від середини до країв.
  function opening(t){
    const edge = [];
    for (let i=0;i<96;i++){
      const a=i*Math.PI/48;
      const petal=.5-.5*Math.cos(12*a);
      const r=t*(1.02+(1-t)*(.9*petal-.32));
      edge.push((86*r*Math.cos(a)).toFixed(2)+','+(111*r*Math.sin(a)).toFixed(2));
    }
    return 'M'+edge.join('L')+'Z';
  }
  const records = new WeakMap();
  function record(run){
    if (records.has(run)) return records.get(run);
    const strip = ВИБІР.готова || поточнаПалітраП();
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
    const aperture = host.querySelector('.paper-opening');
    const seams = host.querySelectorAll('.paper-seam');
    const caption = host.querySelector('p'), wings=host.querySelector('.paper-wings');
    const reduced = window.matchMedia?.('(prefers-reduced-motion:reduce)');
    let frame,controller,previous=null,sheet,stopped=false,last=-Infinity,phase=stage,opened=-1;
    const start = run => {
      controller?.abort();
      controller = new AbortController();
      previous=run;
      sheet=recording||record(run);
      const {colors,portrait,day,lines}=sheet;
      if (portrait) image.setAttribute('href',portrait);
      else image.removeAttribute('href');
      const role = name => colors.find(c=>c.роль===name)?.hex;
      for (const [key,color] of [['ink',role('основа')],['accent',role('акцент')],['stem',role('темне')||role('світле')||sheet.eyes]]){
        host.style.removeProperty('--'+key);
        if (/^#[a-f\d]{6}$/i.test(color)) host.style.setProperty('--'+key,color);
      }
      if (sheet.hair && /^#[a-f\d]{6}$/i.test(sheet.hair)) host.style.setProperty('--grain',sheet.hair);
      else host.style.removeProperty('--grain');
      if (!recording && !sheet.spoken && colors.length && day && !run.готово){
        sheet.spoken=true;
        void speak(['colours','sketches'],{day,colours:colors.map(c=>c.назва).filter(Boolean)},
          (key,line)=>{lines[key]=line;},controller.signal);
      }
    };
    function draw(now){
      if (stopped || !host.isConnected){controller?.abort();return;}
      if (now-last>=48 || now===0){
        last=now;
        const run=recording||ЗБ;
        if (run && previous!==run) start(run);
        const time=Math.max(0,Date.now()-(run?.почато || startedAt))/1000;
        const progress=.14+.86*(1-Math.exp(-time/42));
        const advance=Math.max(progress,.15*phase);
        host.dataset.reveal=String(advance);
        const stitches = reduced?.matches?32:Math.floor(32*(1-Math.exp(-time/38)));
        for (const seam of seams) seam.setAttribute('stroke-dasharray','1 2.125 '.repeat(stitches)+'0 101');
        const open=reduced?.matches?1:ease(clamp(time/4));
        wings.setAttribute('transform','scale('+(.62+.38*open)+' 1)');
        for(let i=0;i<parts.length;i++){
          const amount=reduced?.matches?1:ease(clamp((advance*parts.length-i)/2.8));
          parts[i].setAttribute('transform','scale('+(0.1+.9*amount)+' '+amount+')');
        }
        const show=sheet?.portrait?(reduced?.matches?1:ease(clamp((time-3)/22))):0;
        if (opened!==show){
          // Спочатку розкривається квітка. Риси зʼявляються лише в цілому віконці.
          image.style.opacity=ease(clamp((show-.72)/.24));
          aperture.setAttribute('d',opening(show));
          opened=show;
        }
        heart.setAttribute('transform','rotate('+(reduced?.matches?0:time*4)+') scale('+(1-show)+')');
        const words=time<16?sheet?.lines.colours:time<36?sheet?.lines.sketches:'';
        if (caption.textContent!==(words||'')) caption.textContent=words||'';
      }
      frame=requestAnimationFrame(draw);
    }
    draw(0);
    return {host,theme,startedAt,done:true,setStage(next){phase=next;},stop(){
      stopped=true;cancelAnimationFrame(frame);controller?.abort();host.classList.remove('paper-stage');
    }};
  }
  return Object.freeze({paper,record,speak});
})();
