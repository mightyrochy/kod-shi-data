"use strict";

// Одна послідовність для збору й запису. Кожен етап чекає справжньої події, готові картки не чекають показу.
window.MirrorAssembly = (() => {
  const reasons = new Map([
    ['not_in_her_size','Не твій розмір'], ['size_now_out','Твій розмір розкупили'],
    ['not_protected_from_wet','Промокне'], ['warmth_off_temperature','Не на цю погоду'],
    ['smooth_sole_on_ice','Слизька підошва'], ['mesh_pair_in_frost','Сітка на морозі'],
    ['low_warm_pair_in_frost','Закоротке для морозу'], ['pile_on_wet_road','Зіпсується від вологи'],
    ['outerwear_not_warm','Замерзнеш'], ['outerwear_not_closed','Не застібається'],
    ['swimwear_off_beach','Для пляжу'], ['swim_shorts_out_of_place','Для пляжу'],
    ['shoes_not_warm','Замерзнеш'], ['shoes_not_boots','Замерзнеш'],
    ['її_розмір','Не твій розмір'], ['її_відмова','Ти це виключаєш'],
    ['K-OCC-01','Не пасує до жалоби'], ['K-WEA-01','Не захистить від негоди'],
    ['K-WEA-04','Не на цю погоду'], ['K-WEA-05','Зіпсується від вологи'],
    ['K-WEA-06','Слизька підошва'], ['K-WEA-08','Зіпсується від вологи'], ['K-OUT-20','Не гріє']
  ]);
  function reasonFor(item) {
    if (item.тепло === 'cold') return 'Замерзнеш';
    if (item.тепло === 'hot') return 'Буде спекотно';
    if (item.опади === 'snow') return item.замша ? 'Сніг зіпсує замшу' : 'Зіпсується від снігу';
    if (item.опади === 'rain') return item.замша ? 'Дощ зіпсує замшу' : 'Зіпсується від дощу';
    return reasons.get(item.причина) || reasons.get(item.межа);
  }
  const element = (tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  // У кадр потрапляє саме той вузол, який уже встиг декодуватися.
  function photo(item) {
    const entry = {pending:false};
    if (typeof item.фото !== 'string' || !/^(?:https?:|blob:|data:image\/)/i.test(item.фото)) return entry;
    const img = new Image();
    img.alt = item.назва || '';
    img.decoding = 'async';
    img.fetchPriority = 'low';
    if (!img.decode) return entry;
    img.src = item.фото;
    entry.pending = true;
    img.decode().then(() => { entry.img = img; }, () => {}).finally(() => { entry.pending = false; });
    return entry;
  }
  function swatches(colors, cls, delay) {
    const row = element('div',cls);
    for (const value of colors.filter(Boolean)) {
      const dot = element('i','');
      dot.style.backgroundColor = value;
      dot.style.setProperty('--arrive',delay + row.childElementCount * (cls === 'assembly-tones' ? 1450 : 850) / Math.max(1,colors.length-1) + 'ms');
      if (dot.style.backgroundColor) row.append(dot);
    }
    return row;
  }
  function cascade(row, duration, elapsed = 0) {
    if (!row) return;
    Array.from(row.children).forEach((tile,i) => tile.style.setProperty('--arrive',duration*i/Math.max(1,row.childElementCount-1)-elapsed+'ms'));
  }
  // Ключем є збір і позиція, бо перемальовування може замінити і вузол, і саму картку.
  const opened = new WeakMap();
  function open(run, index, grid) {
    if (!grid || grid.classList.contains('assembly-open')) return;
    if (!opened.has(run)) opened.set(run,{seen:new Set()});
    const state = opened.get(run), now = performance.now();
    if (state.index !== index) {
      state.index = index;
      if (state.seen.has(index)) {
        state.start = null;
        return;
      }
      state.seen.add(index);
      state.start = now;
    }
    if (state.start === null || now - state.start >= 2500) return;
    grid.classList.add('assembly-open');
    cascade(grid,2050,now - state.start);
  }
  // Той самий виклик для збору й запису. Міст дістає запит раніше за «почати»,
  // але відповідь голосу ніколи не входить до черги рук.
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
  const voices = new WeakMap();
  const names = {colours:'кольори',sieve:'відсів',sketches:'начерки'};
  function silence(run) {
    voices.get(run)?.controller.abort();
    voices.delete(run);
  }
  function voice(run, colors, access) {
    silence(run);
    const controller = new AbortController();
    const pending = new Map();
    voices.set(run,{controller,pending});
    const receive = (key,text) => {
      const step = names[key];
      if (shows.has(run)) say(run,step,text);
      else pending.set(step,text);
    };
    const day = run.умови?.map(x=>x.текст).filter(Boolean).join(' · ');
    const facts = {};
    if (day) facts.day = day;
    if (colors.length) facts.colours = colors;
    void speak(['colours'],facts,receive,controller.signal,access);
    let sent = false;
    return events => {
      if (sent || controller.signal.aborted) return;
      const sieve = events.find(x=>x.крок === 'відсів');
      if (!sieve) return;
      sent = true;
      const counts = {};
      if (Number.isFinite(sieve.каталог)) counts.catalogue = sieve.каталог;
      if (Number.isFinite(sieve.залишено)) counts.fits = sieve.залишено;
      if (Number.isFinite(sieve.розглядає)) counts.seen_by_stylist = sieve.розглядає;
      const left_out = [];
      for (const row of sieve.причини || []) {
        const reason = reasonFor(row);
        if (!reason) continue;
        let group = left_out.find(x => x.reason === reason);
        if (!group) left_out.push(group = {reason,count:0});
        group.count += row.кількість;
        if (row.приклад && !group.example) group.example = row.приклад;
      }
      const looks = events.find(x=>x.крок === 'начерки')?.образи;
      const next = {...facts};
      if (Object.keys(counts).length) next.counts = counts;
      if (left_out.length) next.left_out = left_out;
      if (looks) next.sketches = {count:looks.length};
      void speak(['sieve','sketches'],next,receive,controller.signal,access);
    };
  }
  const shows = new WeakMap();
  function say(run, step, text) {
    shows.get(run)?.say(step,text);
  }
  function stop(host) {
    const run = host?._assembly;
    if (!run) return;
    silence(run);
    shows.get(run)?.stop();
    shows.delete(run);
    delete host._assembly;
    host.replaceChildren();
  }
  function mount(host, info, run = {}) {
    stop(host);
    host._assembly = run;
    const root = element('section','assembly');
    const hide = element('button','studio-text','Згорнути');
    hide.type = 'button';
    hide.setAttribute('aria-expanded','true');
    const body = element('div','assembly-body');
    const title = element('div','assembly-day',info.day);
    if (info.weather) title.append(element('small','',info.weather));
    const stage = element('div','assembly-stage');
    const words = element('button','assembly-words');
    words.type = 'button';
    words.onclick = () => MirrorRoom.openChat();
    const live = element('span','assembly-live');
    live.setAttribute('aria-live','polite');
    body.append(title,stage,words,live);
    hide.onclick = () => {
      body.hidden = !body.hidden;
      hide.textContent = body.hidden ? 'Розгорнути' : 'Згорнути';
      hide.setAttribute('aria-expanded',String(!body.hidden));
    };
    root.append(hide,body);
    host.replaceChildren(root);

    const face = element('div','assembly-face');
    const tones = swatches(info.tones || [],'assembly-tones',350);
    const palette = swatches(info.colors || [],'assembly-palette',tones.childElementCount ? 1800 : 450);
    const portrait = info.portrait && photo({фото:info.portrait,назва:'Портрет'});
    face.append(tones,palette);
    body.insertBefore(face,stage);
    const phrases = voices.get(run)?.pending || new Map();
    function change(step, label) {
      root.dataset.step = step;
      live.textContent = label;
      words.textContent = phrases.get(step) || '';
    }
    change('кольори','Кольори');
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const hold = reduced ? 0 : palette.childElementCount || tones.childElementCount ? 4400 : 0;
    const startAt = performance.now() + hold;
    let filter, drafts, choice, cards, playing, read = 0, closing = false;
    const timers = new Map();
    function cancel(fn) {
      clearTimeout(timers.get(fn));
      timers.delete(fn);
    }
    function later(fn, ms) {
      cancel(fn);
      timers.set(fn,setTimeout(() => {
        timers.delete(fn);
        if (root.isConnected) fn();
      },ms));
    }
    function showPortrait() {
      if (portrait.pending) later(showPortrait,80);
      else if (portrait.img) face.prepend(portrait.img);
    }
    if (portrait) showPortrait();

    // Знімки відмов, які не відкрились, не сповільнюють лічбу й не займають кадру.
    function count(done = false) {
      const {каталог,розглядає,залишено} = filter.event;
      const end = розглядає ?? залишено;
      if (!Number.isFinite(end)) return;
      const left = done ? 0 : filter.items.filter(x => x.pending || x.img).length;
      const start = filter.value ?? каталог ?? end;
      filter.value = left ? end + Math.ceil((start-end)*left/(left+1)) : end;
      filter.number.textContent = filter.value.toLocaleString('uk-UA');
      const label = left ? 'Відсів' : розглядає == null ? 'Підходить сьогодні' : 'Дивиться стилістка';
      filter.label.textContent = label;
      live.textContent = left ? label : label + ' · ' + end;
    }
    function nextItem() {
      const i = filter.items.findIndex(x => x.img);
      if (i < 0) {
        if (filter.items.some(x => x.pending)) later(nextItem,100);
        else count(true);
        return;
      }
      const [entry] = filter.items.splice(i,1);
      const tile = element('figure','assembly-rejected');
      tile.append(entry.img,element('figcaption','',entry.reason));
      filter.slot.replaceChildren(tile);
      count();
      later(nextItem,1050);
    }
    function startFilter() {
      if (cards || closing) return;
      change('відсів','Відсів');
      stage.replaceChildren(filter.number,filter.label,filter.slot);
      filter.started = true;
      filter.number.textContent = filter.event.каталог?.toLocaleString('uk-UA') || '';
      filter.label.textContent = 'Відсів';
      nextItem();
    }
    function filtering(event) {
      if (filter) {
        filter.event = event;
        if (root.dataset.step === 'відсів' && !filter.items.some(x => x.pending || x.img)) count(true);
        return;
      }
      const items = [];
      for (const item of event.приклади || []) {
        const reason = reasonFor(item);
        if (reason) items.push(Object.assign(photo(item),{reason}));
      }
      filter = {event,items,number:element('strong','assembly-count'),label:element('div','assembly-label'),
        slot:element('div','assembly-stream')};
      if (performance.now() >= startAt) startFilter();
      else later(startFilter,startAt-performance.now());
    }
    function markCards() {
      if (!cards) return;
      const values = run.картки || [];
      Array.from(cards.children).forEach((card,i) => card.classList.toggle('ready',!!values[i]));
      const label = 'Готово ' + values.filter(Boolean).length + ' з ' + cards.childElementCount;
      if (live.textContent !== label) live.textContent = label;
    }
    function closeLooks() {
      if (closing || cards || !choice || playing) return;
      closing = true;
      cancel(startFilter);
      cancel(nextItem);
      stage.classList.add('assembly-faded');
      later(() => {
        change('вибір','Картки');
        cards = element('div','assembly-cards');
        for (let i=0;i<4;i++) {
          const card = element('i','');
          card.innerHTML = window.Hand.cover(window.MirrorMaterial.get());
          cards.append(card);
        }
        stage.replaceChildren(cards);
        stage.classList.remove('assembly-faded');
        markCards();
      },550);
    }
    function nextLook() {
      if (performance.now() < startAt || (performance.now() < readyBy &&
            drafts.some(look => look.items.some(item => item.photo.pending)))) {
        later(nextLook,60);
        return;
      }
      if (!ordered) {
        // На межі очікування фіксуємо склад кожного кадру. Запізніле фото не пересуває вже видиму річ.
        for (const look of drafts) {
          look.items = look.items.filter(item => item.photo.img);
          look.clothed = look.items.some(item => ['сукня','комплект','верх','низ'].includes(item.slot));
        }
        const clothed = drafts.some(look => look.clothed);
        drafts = drafts.filter(look => look.items.length && (!clothed || look.clothed))
          .sort((a,b) => b.items.length/b.total-a.items.length/a.total || b.items.length-a.items.length);
        ordered = true;
        cancel(startFilter);
        cancel(nextItem);
        if (filter?.started && root.dataset.step === 'відсів') {
          count(true);
          later(nextLook,180);
          return;
        }
      }
      const look = drafts.shift();
      if (!look) {
        playing = false;
        closeLooks();
        return;
      }
      if (root.dataset.step !== 'начерки') {
        change('начерки','Начерки');
        stage.replaceChildren(element('div','assembly-history'));
      }
      const previous = stage.querySelector(':scope > .assembly-look');
      if (previous) stage.firstChild.append(previous);
      const group = element('div','assembly-look');
      group.dataset.look = look.id;
      for (const item of look.items) {
        item.photo.img.dataset.slot = item.slot;
        group.append(item.photo.img);
      }
      stage.append(group);
      later(nextLook,1950);
    }
    let readyBy, ordered;
    function receive(event) {
      if (!event || !root.isConnected) return;
      if (event.крок === 'відсів') filtering(event);
      if (event.крок === 'начерки') {
        const main = ['сукня','комплект','верх','низ','верхній_шар','взуття','сумка'];
        playing = true;
        ordered = false;
        readyBy = performance.now()+2500;
        drafts = event.образи.map(look => {
          const pieces = main.map(slot => look.речі.find(item => item.слот === slot)).filter(Boolean);
          const items = pieces.map(item => ({slot:item.слот, photo:photo(item)}));
          return {id:look.ід,total:items.length,items};
        });
        later(nextLook,50);
      }
      if (event.крок === 'вибір') {
        choice = true;
        closeLooks();
      }
      if (event.крок === 'збій') {
        stopTimers();
        stage.classList.remove('assembly-faded');
        change('збій',event.текст);
        stage.replaceChildren(element('strong','',event.текст));
        body.hidden = false;
        hide.hidden = true;
        live.setAttribute('role','alert');
      }
    }
    function stopTimers() {
      for (const handle of timers.values()) clearTimeout(handle);
      timers.clear();
    }
    shows.set(run,{
      say(step,text) {
        phrases.set(step,text);
        if (step === root.dataset.step) words.textContent = text;
      },
      stop:stopTimers,
      update() {
        if (run.умови?.length && !title.dataset.ready) {
          title.dataset.ready = '1';
          title.replaceChildren(run.умови[0].текст);
          if (run.умови.length>1) title.append(element('small','',run.умови.slice(1).map(x=>x.текст).join(' · ')));
        }
        const events = run.хід_збору || [];
        while (read < events.length) receive(events[read++]);
        markCards();
      }
    });
    return receive;
  }
  function render(host, run, info) {
    if (host._assembly !== run || !host.querySelector('.assembly')) mount(host,{...info,colors:run.кольори},run);
    shows.get(run).update();
  }
  return {mount,render,say,speak,voice,silence,stop,open};
})();
