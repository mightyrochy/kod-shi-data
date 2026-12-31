"use strict";

// Одна послідовність для збору й запису. Відлік і анімації не перемикають етапів.
window.MirrorAssembly = (() => {
  const reasons = new Map([
    ['not_in_her_size','Не твій розмір'], ['size_now_out','Твій розмір розкупили'],
    ['not_protected_from_wet','Промокне'], ['warmth_off_temperature','Не для цієї температури'],
    ['smooth_sole_on_ice','Слизька підошва'], ['mesh_pair_in_frost','Сітка на морозі'],
    ['low_warm_pair_in_frost','Закоротке для морозу'], ['pile_on_wet_road','Ворс на мокрій дорозі'],
    ['її_розмір','Розмір'], ['її_відмова','Твої обмеження'],
    ['K-OCC-01','Нагода'], ['K-WEA-01','Утеплення'],
    ['K-WEA-04','Температура'], ['K-WEA-05','Погода'],
    ['K-WEA-06','Погода'], ['K-WEA-08','Погода'], ['K-OUT-20','Погода']
  ]);
  const element = (tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  function picture(url, title) {
    const frame = element('span','assembly-photo');
    if (typeof url === 'string' && /^(?:https?:|blob:|data:image\/)/i.test(url)) {
      const img = element('img','');
      img.alt = title || ''; img.decoding = 'async'; img.fetchPriority = 'low';
      img.addEventListener('error', () => frame.replaceChildren(title || ''), {once:true});
      img.src = url; frame.append(img);
    } else frame.textContent = title || '';
    return frame;
  }
  function swatches(colors) {
    const row = element('div','assembly-tones');
    for (const value of colors.filter(Boolean)) {
      const dot = element('i','');
      dot.style.backgroundColor = value;
      if (dot.style.backgroundColor) row.append(dot);
    }
    return row;
  }
  function outfit(look) {
    const group = element('div','assembly-look');
    for (const item of look.речі) group.append(picture(item.фото,item.назва));
    return group;
  }
  function cascade(row, duration) {
    if (!row) return;
    Array.from(row.children).forEach((tile,i) => tile.style.setProperty('--arrive',duration*i/Math.max(1,row.childElementCount-1)+'ms'));
  }
  function phase(event) {
    const stage = element('div','assembly-stage');
    stage.dataset.phase = event.крок;
    if (event.крок === 'відсів') {
      const number = n => n.toLocaleString('uk-UA');
      const counts = element('div','assembly-counts');
      for (const [label,n] of [['У каталозі',event.каталог],['Підходить сьогодні',event.залишено],['Дивиться стилістка',event.розглядає]]) {
        if (!Number.isFinite(n)) continue;
        const cell = element('div','',label);
        cell.append(element('strong','',number(n)));
        counts.append(cell);
      }
      stage.append(counts);
      const samples = element('div','assembly-rejected');
      const captions = new Set();
      for (const item of event.приклади) {
        const label = reasons.get(item.причина) || reasons.get(item.межа);
        if (!label || captions.has(label)) continue;
        captions.add(label);
        const tile = element('figure','');
        tile.append(picture(item.фото,item.назва),element('figcaption','',label));
        samples.append(tile);
      }
      if (samples.childElementCount) stage.append(element('h3','','Відсіяно'),samples);
    }
    if (event.крок === 'начерки') {
      stage.append(element('h3','','Начерки · '+event.образи.length));
      const drafts = element('div','assembly-drafts');
      for (const look of event.образи) drafts.append(outfit(look));
      stage.append(drafts);
    }
    if (event.крок === 'вибір') stage.append(element('h3','','Вибір стилістки'),outfit(event.образ));
    if (event.крок === 'збій') stage.append(element('strong','',event.текст));
    else if (event.текст) stage.append(element('p','assembly-words',event.текст));
    cascade(stage.querySelector('.assembly-rejected'),1250);
    cascade(stage.querySelector('.assembly-drafts'),1100);
    cascade(stage.querySelector(':scope > .assembly-look'),2050);
    return stage;
  }
  function mount(host, info) {
    const root = element('section','assembly');
    const title = element('div','assembly-day',info.day);
    if (info.weather) title.append(element('small','',info.weather));
    const face = element('div','assembly-face');
    if (info.portrait) face.append(picture(info.portrait,'Портрет'));
    face.append(swatches(info.tones));
    const palette = element('div','assembly-palette');
    const scene = element('div','assembly-scene');
    scene.setAttribute('aria-live','polite');
    const hide = element('button','studio-text','Згорнути');
    hide.type = 'button'; hide.setAttribute('aria-expanded','true');
    const body = element('div','assembly-body');
    body.append(face,palette,scene);
    hide.onclick = () => {
      body.hidden = !body.hidden;
      hide.textContent = body.hidden ? 'Розгорнути' : 'Згорнути';
      hide.setAttribute('aria-expanded',String(!body.hidden));
    };
    root.append(title,body,hide);
    host.replaceChildren(root);
    return event => {
      if (!root.isConnected || !event) return;
      if (event.кольори?.length) palette.replaceChildren(swatches(event.кольори));
      if (event.крок === 'збій') {
        body.hidden = false; hide.hidden = true;
        scene.setAttribute('role','alert');
      }
      root.dataset.step = event.крок;
      scene.replaceChildren(phase(event));
    };
  }
  function render(host, run, info) {
    if (host._assembly !== run || !host.querySelector('.assembly')) {
      host._assembly = run;
      host._next = mount(host,info);
      host._read = 0;
    }
    const title = host.querySelector('.assembly-day');
    if (run.умови?.length && !title.dataset.ready) {
      title.dataset.ready = '1';
      title.replaceChildren(run.умови[0].текст);
      if (run.умови.length>1) title.append(element('small','',run.умови.slice(1).map(x=>x.текст).join(' · ')));
    }
    const events = run.хід_збору || [];
    while (host._read < events.length) host._next(events[host._read++]);
  }
  return {mount,render,cascade};
})();
