/* Стенд-шухляда-розмови (#6563, #6629): шухляда розмови пари сама закривається, коли жінка переходить на інший екран чи
   на телефонну ширину. «Видно? → клацни» — гонка (#6563); «кнопки не видно» ≠ «шухляда закрита» (#6629: одразу після
   зміни ширини сторінка вже вузька, а продукт ще не закрив шухляду). Стенд чекає стану, який ставить продукт
   (html[data-drawer], html[data-pair-page]). Тест: справжній Chromium, сторінка-макет з тим самим станом, що в
   «room.js», і з тим самим запізненням зміни ширини (window.затримкаЗміни). Без моделі й збірки.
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
  /* Як у room.js: ширина «mobile» — (max-width: 999px); зміна ширини закриває шухляду на телефоні й розкриває її на
     широкому екрані (mobile.addEventListener change → setDrawer(false), а «expanded» на широкому — завжди), кнопку
     згортання на широкому екрані не видно. Продукт дізнається про зміну ширини не в мить зміни: matches уже нова, а
     подія приходить пізніше, через window.затримкаЗміни мс (на CI — скільки завгодно). Це й є гонка #6629. */
  const телефон = matchMedia('(max-width: 999px)');
  window.затримкаЗміни = 0; window.змін = 0;
  const кнопка = () => document.querySelector('[data-ux=collapse]').style.display = телефон.matches ? '' : 'none';
  let було = телефон.matches;
  addEventListener('resize', () => setTimeout(() => {
    if (телефон.matches === було) return;
    було = телефон.matches; кнопка(); window.шухляда(!телефон.matches); window.змін++;
  }, window.затримкаЗміни));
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
  /* Вікно спершу широке (шухляда розкрита, подію зміни продукт уже обробив), потім телефонне. */
  const вузьке = async (затримка, ширина = 390) => {
    const стор = await нова(true);
    await стор.setViewportSize({width: 1000, height: 800});
    await стор.waitForFunction(() => window.змін === 1 && document.documentElement.dataset.drawer === 'open');
    await стор.evaluate(з => { window.затримкаЗміни = з; }, затримка);
    await стор.setViewportSize({width: ширина, height: 844});
    return стор;
  };
  await перевірка('телефонна ширина: продукт ще не почув зміни — шухляда відкрита, кнопки нема; згортання чекає закритої шухляди', async () => {
    const стор = await вузьке(40);
    const до = await стор.evaluate(() => ({шухляда: document.documentElement.dataset.drawer,
      кнопка: document.querySelector('[data-ux=collapse]').getClientRects().length}));
    assert.deepEqual(до, {шухляда: 'open', кнопка: 0}, 'гонка не відтворена: продукт уже обробив зміну');
    await згорнутиРозмовуПари(стор);
    assert.equal(await стан(стор), 'closed');
  });
  await перевірка('перехід на телефонну ширину закриває шухляду після появи кнопки (стенд §4б): продукт чує зміну через 0–64 мс, 200 прогонів, шухляда завжди закрита', async () => {
    for (let і = 0; і < 200; і++){
      const стор = await вузьке([0, 4, 8, 16, 24, 32, 48, 64][і % 8]);
      await згорнутиРозмовуПари(стор);
      assert.equal(await стан(стор), 'closed', 'прогін ' + і);
      await стор.close();
    }
  });
  await перевірка('широкий екран: шухляда назавжди розкрита, згортати нічого — без чекання', async () => {
    const стор = await нова(true);
    await стор.setViewportSize({width: 1000, height: 800});
    await стор.waitForFunction(() => window.змін === 1);
    await згорнутиРозмовуПари(стор);
    assert.equal(await стан(стор), 'open');
    await відкритиРозмовуПари(стор);
    assert.equal(await стан(стор), 'open');
  });
  await перевірка('головний екран на телефоні: шухляда розкрита, кнопки нема — згортати нічого, без чекання', async () => {
    const стор = await нова(true);
    await стор.evaluate(() => { document.documentElement.dataset.pairPage = 'mirror'; document.querySelector('[data-ux=collapse]').style.display = 'none'; });
    await згорнутиРозмовуПари(стор);
    assert.equal(await стан(стор), 'open');
  });
  await перевірка('після переходу на телефонну ширину шухляда закрита; відкриття перемикачем дочекається відкритої', async () => {
    const стор = await вузьке(0);
    await стор.waitForFunction(() => window.змін === 2);
    assert.equal(await стан(стор), 'closed');
    await відкритиРозмовуПари(стор);
    assert.equal(await стан(стор), 'open');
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
