"use strict";

window.MirrorMaterial = (() => {
  const preferenceKey = "liusterko-material";
  const changeEvent = "mirror-material-change";
  const labels = Object.freeze({
    kahlia: "Кахля",
    vytynanka: "Витинанка",
    klyny: "Клини"
  });
  const hex = /^#(?:[a-f\d]{3,4}|[a-f\d]{6}|[a-f\d]{8})$/i;

  function keyFor(value) {
    const id = value === "kahlja" ? "kahlia" : value;
    return typeof id === "string" && Object.hasOwn(labels, id) ? id : null;
  }

  function read(key, field) {
    try {
      const raw = window.localStorage.getItem(key);
      if (raw == null) return null;
      return keyFor(field ? JSON.parse(raw)?.[field] : raw);
    } catch {
      return null;
    }
  }

  function previousSelection() {
    return read(preferenceKey) ||
      read("liusterko-mirror-3", "hand") ||
      read("liusterko-studio-v2", "theme") ||
      read("liusterko-interface-v1", "theme") ||
      read("люстерко-тема") ||
      "kahlia";
  }

  let active = previousSelection();
  document.documentElement.dataset.mirrorMaterial = active;

  function apply(id) {
    if (id === active) return;
    const previous = active;
    active = id;
    document.documentElement.dataset.mirrorMaterial = id;
    window.dispatchEvent(new CustomEvent(changeEvent, {detail: {theme: id, previous}}));
  }

  function set(value) {
    const id = keyFor(value);
    if (!id) return false;
    try { window.localStorage.setItem(preferenceKey, id); } catch {}
    apply(id);
    return true;
  }

  window.addEventListener("storage", event => {
    if (event.key !== preferenceKey && event.key !== null) return;
    apply(keyFor(event.newValue) || previousSelection());
  });

  function label(theme = active) { return labels[keyFor(theme)] || ""; }
  function get() { return active; }

  function mast() { return window.Hand.wordmark(active); }

  function petal(color, size = 18) {
    return window.Hand.petal(active, typeof color === "string" && hex.test(color) ? color : null, size);
  }

  // Selection is a paper slip, a pool of glaze or a tilted plane underneath the actual control.
  function choice(color, width = 92, height = 32) {
    const pigment = typeof color === "string" && hex.test(color) ? color : undefined;
    return window.Hand.patch(active, pigment, width, height);
  }

  // The host supplies its measured stage. No synthetic stage or timer runs here.
  function waiting(phase) {
    if (!Number.isInteger(phase) || phase < 1 || phase > 5) return "";
    return window.Hand.art(active, "waiting", phase);
  }

  // Стадія роботи відкриває свою частину малюнка; час рухає інструмент тільки в її межах.
  let paintId=0;
  function reveal(host, {startedAt=Date.now(), stage=0, complete=false}={}) {
    const theme=active;
    if (theme==='vytynanka' && host.closest('#mirror-making') && !complete)
      return MirrorAssembly.paper(host, {startedAt,stage,theme});
    host.innerHTML=window.Hand.art(theme,'building');
    const svg=host.querySelector('svg'), reduced=window.matchMedia?.('(prefers-reduced-motion: reduce)');
    const cuts=[...svg.querySelectorAll('.vt-pr')];
    const lines=[...svg.querySelectorAll('.sh')];
    const pigments=[...svg.querySelectorAll('.shar.zhov path,.shar.zel path,.pl,.pol')];
    const planes=[...svg.querySelectorAll('.kl-ch')];
    const ns='http://www.w3.org/2000/svg',defs=document.createElementNS(ns,'defs');svg.prepend(defs);
    const paint= pigment=>{
      const clip=document.createElementNS(ns,'clipPath'),rect=document.createElementNS(ns,'rect');
      clip.id='mirror-paint-'+(++paintId);clip.setAttribute('clipPathUnits','objectBoundingBox');
      rect.setAttribute('height','1');rect.setAttribute('width','0');clip.append(rect);defs.append(clip);
      pigment.setAttribute('clip-path','url(#'+clip.id+')');return rect;
    };
    const strokes=pigments.map(paint);
    const ordered=side=>[...svg.querySelectorAll('.vt-'+side+'-cut')].sort((a,b)=>Number(a.dataset.cutPair)-Number(b.dataset.cutPair));
    const leftCuts=ordered('l'),rightCuts=ordered('p');
    const pairs=Math.max(leftCuts.length,rightCuts.length);
    const clamp=x=>Math.max(0,Math.min(1,x));
    const part=(p,i,n,from=0,to=.88)=>clamp((p-from-i/Math.max(1,n-1)*(to-from))/.12);
    for(const path of lines){path.setAttribute('pathLength','1');path.style.strokeDasharray='1';}
    for(const path of cuts){path.setAttribute('pathLength','1');path.style.stroke='black';path.style.strokeWidth='3';path.style.strokeDasharray='1';}
    const bounds=[0,.12,.3,.48,.62,.9,.97];
    let phase=Math.max(0,Math.min(5,stage)),phaseSince=startedAt;
    let frame=0,last=-Infinity,stopped=false,progress=0,finishing=null,done=complete;
    function draw(now){
      if(stopped||!host.isConnected)return;
      if(now-last>=(finishing?16:50)){
        const since=now-last;last=now;
        const elapsed=Math.max(0,Date.now()-phaseSince);
        const target=bounds[phase]+(bounds[phase+1]-bounds[phase])*(1-Math.exp(-elapsed/45000));
        // Перший кадр стає одразу на своє місце; далі нова стадія доводить малюнок плавно, без стрибка.
        const reached=since===Infinity?target:progress+(target-progress)*(1-Math.exp(-since/900));
        const p=complete||reduced?.matches?1:finishing?finishing.from+(1-finishing.from)*clamp((now-finishing.at)/900):Math.max(progress,reached);
        progress=p;
        if(finishing&&p===1&&finishing.completeAt==null)finishing.completeAt=now;
        host.dataset.reveal=String(p);
        // Проріз обводиться до замикання; папір забирається тільки після завершення контуру.
        for(let i=0;i<pairs;i++){
          const t=clamp(p*pairs-i);
          for(const path of [leftCuts[i],rightCuts[i]])if(path){
            path.style.fill=t===1?'black':'none';path.style.strokeDashoffset=1-t;
          }
        }
        lines.forEach((path,i)=>{path.style.strokeDashoffset=1-part(p,i,lines.length,0,.46);});
        strokes.forEach((rect,i)=>rect.setAttribute('width',String(part(p,i,strokes.length,.58,.88))));
        planes.forEach((path,i)=>{const t=clamp(p*planes.length-i),eased=t*t*(3-2*t);path.style.visibility=t>0?'visible':'hidden';path.style.transform='translate(calc(var(--dx, 80px) * '+(20*(1-eased))+'),calc(var(--dy, -80px) * '+(20*(1-eased))+')) rotate('+(-12*(1-eased))+'deg)';});
      }
      if(finishing&&(reduced?.matches||finishing.completeAt!=null&&now-finishing.completeAt>=200)){
        done=true;const callback=finishing.callback;finishing=null;callback?.();return;
      }
      if(!complete)frame=requestAnimationFrame(draw);
    }
    draw(0);
    return {host,theme,startedAt,get done(){return done;},
      setStage(next){
        next=Math.max(0,Math.min(5,Number(next)||0));
        if(next>phase){phase=next;phaseSince=Date.now();}
      },
      finish(callback){
        if(stopped||finishing||done)return;
        host.classList.add("reveal-finishing");
        finishing={at:performance.now(),from:progress,callback};last=-Infinity;
      },
      stop(){stopped=true;cancelAnimationFrame(frame);finishing=null;}
    };
  }

  function error() { return window.Hand.art(active, "error"); }

  function seal(colors, worn = false, size = 64) {
    const pigments = Array.isArray(colors) ? colors.filter(c => typeof c === "string" && hex.test(c)) : [];
    if (!pigments.length) return "";
    return window.Hand.seal(active, pigments, worn === true, size);
  }

  return Object.freeze({get, set, labels, label, mast, petal, choice, waiting, reveal, error, seal, changeEvent});
})();
