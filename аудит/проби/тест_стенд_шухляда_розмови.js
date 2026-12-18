/* Стенд-шухляда-розмови (#6563): шухляда розмови пари сама закривається, коли жінка переходить на інший екран, тож
   «видно? → клацни» у стенді — гонка, і дотик чекає на невидиму кнопку. Тест: справжній Chromium, сторінка-макет з
   тим самим станом, що в `room.js` (`html[data-drawer]`, кнопка згортання, поле чату, перемикач). Без моделі й збірки.
   Гонку вставляє обгортка: щойно стенд побачив кнопку (чи її відсутність), шухляда міняє стан, як це робить продукт.
   Запуск: NODE_PATH=джерела/node_modules node аудит/проби/тест_стенд_шухляда_розмови.js */
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const {згорнутиРозмовуПари, відкритиРозмовуПари} = require('./потік_стенда.js');

const СТОРІНКА = `<!doctype html><meta charset=utf-8><style>
  html[data-drawer=closed] #mirror-conversation .тіло{display:none}
  html[data-drawer=open] #pair-handle{display:none}
</style>
<main id=mirror-work></main>
<aside id=mirror-conversation>
  <button id=pair-handle type=button>Запитай</button>
  <div class=тіло>
    <button type=button data-ux=collapse>×</button>
    <textarea id=чат-поле></textarea>
  </div>
</aside>
<script>
  const корінь = document.documentElement;
  window.шухляда = відкрита => { корінь.dataset.drawer = відкрита ? 'open' : 'closed'; };
  window.шухляда(true);
  document.querySelector('[data-ux=collapse]').onclick = () => window.шухляда(false);
  document.getElementById('pair-handle').onclick = () => window.шухляда(true);
  /* Як у room.js: перехід на телефонну ширину закриває шухляду (mobile.addEventListener change → setDrawer(false)),
     а кнопку згортання на широкому екрані не видно (CSS продукту: pair-chat-head button — лише на телефоні). */
  const телефон = matchMedia('(max-width: 700px)');
  const кнопка = () => document.querySelector('[data-ux=collapse]').style.display = телефон.matches ? '' : 'none';
  телефон.addEventListener('change', () => { кнопка(); window.шухляда(false); });
  кнопка();
</script>`;

const стан = стор => стор.evaluate(() => document.documentElement.dataset.drawer);
const пауза = мс => new Promise(р => setTimeout(р, мс));

/* Обгортка «продукт закрив шухляду зразу після того, як стенд побачив кнопку» — для коду, що питає `isVisible()`. */
function зГонкою(стор, після){
  return new Proxy(стор, {get(ціль, ім){
    if (ім !== 'locator') { const в = ціль[ім]; return typeof в === 'function' ? в.bind(ціль) : в; }
    return вибір => {
      const л = ціль.locator(вибір);
      return new Proxy(л, {get(ціль2, ім2){
        if (ім2 !== 'isVisible') { const в = ціль2[ім2]; return typeof в === 'function' ? в.bind(ціль2) : в; }
        return async (...а) => { const р = await ціль2.isVisible(...а); await після(р); return р; };
      }});
    };
  }});
}

(async () => {
  const браузер = await chromium.launch({executablePath: process.env.CHROMIUM || undefined});
  const вікно = await браузер.newContext();
  const нова = async відкрита => {
    const стор = await вікно.newPage();
    стор.setDefaultTimeout(1500);
    await стор.setViewportSize({width: 390, height: 844});
    await стор.setContent(СТОРІНКА);
    await стор.evaluate(в => window.шухляда(в), відкрита);
    return стор;
  };
  let впало = 0;
  const перевірка = async (назва, дія) => {
    try { await дія(); console.log('  ✔ ' + назва); }
    catch (е) { впало++; console.log('  ✗ ' + назва + ' — ' + String(е.message).split('\n')[0]); }
  };

  await перевірка('відкрита шухляда згортається дотиком', async () => {
    const стор = await нова(true);
    await згорнутиРозмовуПари(стор);
    assert.equal(await стан(стор), 'closed');
  });
  await перевірка('закрита шухляда: дотику нема, чекання нема', async () => {
    const стор = await нова(false);
    await згорнутиРозмовуПари(стор);
    assert.equal(await стан(стор), 'closed');
  });
  await перевірка('шухляда закрилась сама між питанням «видно?» і дотиком — стан той самий, без таймауту', async () => {
    const сирий = await нова(true);
    const стор = зГонкою(сирий, р => р && сирий.evaluate(() => window.шухляда(false)));
    await згорнутиРозмовуПари(стор);
    assert.equal(await стан(стор), 'closed');
  });
  await перевірка('шухляда закривається сама через 0–48 мс після виклику: завжди закрита, без таймауту', async () => {
    for (let мс = 0; мс <= 48; мс += 4){
      const стор = await нова(true);
      await стор.evaluate(з => setTimeout(() => window.шухляда(false), з), мс);
      await згорнутиРозмовуПари(стор);
      assert.equal(await стан(стор), 'closed', 'затримка ' + мс);
      await стор.close();
    }
  });
  await перевірка('перехід на телефонну ширину закриває шухляду після появи кнопки (стенд §4б): 20 прогонів без таймауту', async () => {
    for (let і = 0; і < 20; і++){
      const стор = await нова(true);
      await стор.setViewportSize({width: 1000, height: 800});
      await стор.evaluate(() => window.шухляда(true));
      await стор.setViewportSize({width: 390, height: 844});
      await згорнутиРозмовуПари(стор);
      assert.equal(await стан(стор), 'closed', 'прогін ' + і);
      await стор.close();
    }
  });
  await перевірка('кнопка є, а дотик не закрив шухляду — це збій, а не мовчки', async () => {
    const стор = await нова(true);
    await стор.evaluate(() => { document.querySelector('[data-ux=collapse]').onclick = null; });
    await assert.rejects(згорнутиРозмовуПари(стор), /Timeout/);
  });
  await перевірка('закрита шухляда відкривається перемикачем', async () => {
    const стор = await нова(false);
    await відкритиРозмовуПари(стор);
    assert.equal(await стан(стор), 'open');
  });
  await перевірка('відкрита шухляда: перемикач не чіпаємо (він би закрив)', async () => {
    const стор = await нова(true);
    await стор.evaluate(() => { document.getElementById('pair-handle').onclick = () => window.шухляда(false); document.getElementById('pair-handle').style.display = 'block'; });
    await відкритиРозмовуПари(стор);
    assert.equal(await стан(стор), 'open');
  });
  await перевірка('шухляда відкрилась сама між питанням «видно?» і дотиком — перемикач не закриває її', async () => {
    const стор = await нова(false);
    await стор.evaluate(() => { document.getElementById('pair-handle').onclick = () => window.шухляда(document.documentElement.dataset.drawer !== 'open'); });
    for (let мс = 0; мс <= 48; мс += 4){
      await стор.evaluate(в => window.шухляда(в), false);
      await стор.evaluate(з => setTimeout(() => window.шухляда(true), з), мс);
      await відкритиРозмовуПари(стор);
      assert.equal(await стан(стор), 'open', 'затримка ' + мс);
      await пауза(60);
    }
  });

  await браузер.close();
  console.log(впало ? 'ВПАЛО ' + впало : 'усе гаразд');
  process.exit(впало ? 1 : 0);
})();
