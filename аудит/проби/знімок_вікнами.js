/* ОДИН СПОСІБ ЗНІМАТИ ЕКРАН: лише вікно браузера, тобто те, що бачить жінка (6861).
   Показ гортається не сторінкою, а своєю областю (`.studio-work`, аркуш, діалог, стрічка чату), тому довгий екран —
   це кілька вікон підряд із гортанням саме тієї області на її видиму висоту без малого: `<база>_1.png`, `_2`, …
     сел  — що показати від верху до низу; без нього — найбільша видима область екрана від початку;
     тут  — одне вікно як є, без гортання (мить: екран збирання, стан одразу після дотику).
   Позиції гортання після знімка вертаються, тож наступний крок прогону бачить те саме, що й без знімка. */
const fs = require('fs'), path = require('path');
const пауза = мс => new Promise(р => setTimeout(р, мс));
const НАХЛЕСТ = 48, СТЕЛЯ_КАДРІВ = 60;

/* Фото під `сел` (чи на всій сторінці): зняти лінь і дочекатись, доки браузер закінчить кожне. Невдале перепитуємо
   раз — інакше браузер лишає вже прийняте «не вантажу»; мертвого не чекаємо. */
async function довантажитиФото(стор, сел, таймаутМс) {
  const кінець = Date.now() + таймаутМс;
  for (;;) {
    const у_дорозі = await стор.evaluate(с => {
      const корінь = с ? document.querySelector(с) : document.body;
      let чекаємо = 0;
      for (const і of корінь ? корінь.querySelectorAll('img') : []) {
        if (!і.getClientRects().length) continue;           // схованого жінка не бачить
        if (і.complete && і.naturalWidth > 0) continue;
        і.loading = 'eager';
        const адреса = і.getAttribute('src');
        if (!адреса) continue;
        if (!і.dataset.перевстановлено && !/^data:/.test(адреса)) { і.dataset.перевстановлено = '1'; і.src = адреса; }
        if (!і.complete) чекаємо++;
      }
      return чекаємо;
    }, сел);
    if (!у_дорозі || Date.now() >= кінець) return у_дорозі;
    await пауза(300);
  }
}

/* Обирає область гортання, ставить її на початок того, що знімаємо, і лишає в `window.__кадр` для кроків. */
function почати(сел) {
  const ціль = сел ? document.querySelector(сел) : null;
  const сторінка = document.scrollingElement;
  const гортається = е => е !== сторінка && /auto|scroll|overlay/.test(getComputedStyle(е).overflowY) &&
    е.scrollHeight > е.clientHeight + 4 && е.clientHeight > 80;
  const видима = е => {
    const р = е.getBoundingClientRect();
    const x = Math.min(innerWidth - 1, Math.max(0, р.left + р.width / 2));
    const y = Math.min(innerHeight - 1, Math.max(0, р.top + Math.min(р.height, innerHeight) / 2));
    const т = р.width && р.height ? document.elementFromPoint(x, y) : null;
    return !!т && (е === т || е.contains(т));
  };
  const площа = е => е.clientWidth * Math.min(е.clientHeight, innerHeight);
  const найбільша = список => список.sort((а, б) => площа(б) - площа(а))[0];
  let область = null;
  if (ціль) {
    /* спершу — власна прокрутка цілі (сама або та, що займає її більшу частину), далі — предка */
    const висота = ціль.getBoundingClientRect().height;
    область = найбільша([ціль, ...ціль.querySelectorAll('*')]
      .filter(е => гортається(е) && е.clientHeight >= висота * 0.6));
    for (let е = ціль.parentElement; !область && е && е !== document.body; е = е.parentElement)
      if (гортається(е)) область = е;
  } else область = найбільша([...document.querySelectorAll('body *')].filter(е => гортається(е) && видима(е) &&
    площа(е) > innerWidth * innerHeight * 0.3));
  область = область || сторінка;
  /* Ціль усередині області — знімаємо її межі; область усередині цілі (чи без цілі) — весь вміст області. */
  const межі = ціль && ціль !== область && !ціль.contains(область) ? ціль : null;
  const місця = [];
  for (let е = область; е; е = е.parentElement) місця.push([е, е.scrollTop]);
  if (!місця.some(([е]) => е === сторінка)) місця.push([сторінка, сторінка.scrollTop]);

  /* Видима смуга області: її рамка у вікні без липкого й фіксованого, що лежить на верхньому чи нижньому краї. */
  const смуга = () => {
    const р = область === сторінка ? {top: 0, bottom: innerHeight} : область.getBoundingClientRect();
    let верх = Math.max(0, р.top), низ = Math.min(innerHeight, р.bottom);
    const накладки = [...document.querySelectorAll('body *')].filter(е => {
      const с = getComputedStyle(е);
      return (с.position === 'fixed' || с.position === 'sticky') && с.visibility !== 'hidden' &&
        !е.contains(область) && !(ціль && (е.contains(ціль) || ціль === е));
    }).map(е => е.getBoundingClientRect()).filter(о => о.width && о.height && о.height < (низ - верх) * 0.45);
    for (let зміна = true; зміна;) {
      зміна = false;
      for (const о of накладки) {
        if (о.top <= верх + 24 && о.bottom > верх && о.bottom < низ) { верх = о.bottom; зміна = true; }
        else if (о.bottom >= низ - 24 && о.top < низ && о.top > верх) { низ = о.top; зміна = true; }
      }
    }
    return {верх, низ};
  };
  window.__кадр = {область, межі, місця, смуга};
  область.scrollIntoView({block: 'nearest', behavior: 'instant'});
  if (межі) область.scrollBy({top: межі.getBoundingClientRect().top - смуга().верх, behavior: 'instant'});
  else область.scrollTo({top: 0, behavior: 'instant'});
}

/* Далі вниз на видиму висоту без нахлесту; `false` — кінець уже на екрані або гортати нікуди. */
function далі(нахлест) {
  const {область, межі, смуга} = window.__кадр;
  const {верх, низ} = смуга();
  const кінець = межі ? межі.getBoundingClientRect().bottom : null;
  if (кінець !== null && кінець <= низ + 1) return false;
  const було = область.scrollTop;
  область.scrollBy({top: Math.max(100, низ - верх - нахлест), behavior: 'instant'});
  return область.scrollTop > було + 1;
}

function вернути() {
  for (const [е, top] of (window.__кадр || {}).місця || []) е.scrollTo({top, behavior: 'instant'});
  delete window.__кадр;
}

/* Повертає шляхи записаних кадрів. `стор` — сторінка Playwright або будь-що з її `evaluate` і `screenshot`. */
async function знятиВікнами(стор, база, {сел = null, тут = false, таймаутФотоМс = 30000} = {}) {
  const тека = path.dirname(база), ім = path.basename(база);
  for (const старий of fs.readdirSync(тека))     // повторний знімок з меншим числом кадрів не лишає хвоста
    if (старий.startsWith(ім + '_') && /^\d+\.png$/.test(старий.slice(ім.length + 1))) fs.unlinkSync(path.join(тека, старий));
  const кадри = [];
  let попередній = null;
  const зняти = async () => {
    const байти = await стор.screenshot();
    if (попередній && байти.equals(попередній)) return;
    попередній = байти;
    const шлях = база + '_' + (кадри.length + 1) + '.png';
    fs.writeFileSync(шлях, байти);
    кадри.push(шлях);
  };
  await довантажитиФото(стор, сел, таймаутФотоМс);
  if (тут) { await зняти(); return кадри; }
  await стор.evaluate(почати, сел);
  try {
    for (let і = 0; і < СТЕЛЯ_КАДРІВ; і++) {
      await довантажитиФото(стор, сел, таймаутФотоМс);
      await стор.evaluate(() => new Promise(р => requestAnimationFrame(() => requestAnimationFrame(р))));
      await зняти();
      if (!await стор.evaluate(далі, НАХЛЕСТ)) break;
    }
  } finally { await стор.evaluate(вернути); }
  return кадри;
}

module.exports = {знятиВікнами, довантажитиФото};
