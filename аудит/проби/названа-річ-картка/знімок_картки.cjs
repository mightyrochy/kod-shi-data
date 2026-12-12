/* Малює картку з виходу ядра без моделі: node знімок_картки.cjs <корінь дерева> <картка.json> <вихід.png>. Модель не кличеться. */
const path = require('node:path');
const {readFileSync} = require('node:fs');
const [корінь, файлКартки, вихід] = process.argv.slice(2);
const джерела = path.join(корінь, 'джерела');
const {chromium} = require('playwright');
const {підставитиШаблон, прочитатиДовідникJSON} = require(path.join(джерела, 'показ_шаблон.js'));
const адреса = 'https://mightyrochy.github.io/kod-shi-data/показ.html';
(async () => {
  const вхід = JSON.parse(readFileSync(файлКартки, 'utf8'));
  const html = підставитиШаблон(path.join(джерела, 'показ.html'), {
    __МОДУЛІ_ПОКАЗУ__: 'ЗАГЛУШКА', __ЗБІРКА_ПОКАЗУ__: 'тест', __ВІДБИТОК__: 'abc', __ФІД_ПОКАЗУ__: 'каталог_brief.xml',
    __КАТАЛОГ_ПОКАЗУ__: 'каталог_стенд.xml · 639 речей', __ДОВІДНИК_ПОКАЗУ__: прочитатиДовідникJSON(джерела),
  }).replaceAll('__РЕЗЕРВ_КАНАЛУ__', () => readFileSync(path.join(джерела, 'резерв_каналу.json'), 'utf8'))
    .replace(/<script [^>]*src="https:\/\/cdn\.jsdelivr\.net[^"]*"[^>]*><\/script>/, '<script>window.loadPyodide=null;</script>');
  const браузер = await chromium.launch();
  try {
    const сторінка = await браузер.newPage({viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true, deviceScaleFactor: 2});
    const помилки = []; сторінка.on('pageerror', е => помилки.push(е.message));
    await сторінка.route('**/*', м => {
      const url = decodeURI(м.request().url()).split('#')[0];
      return url === адреса ? м.fulfill({body: html, contentType: 'text/html; charset=utf-8'}) : м.abort();
    });
    await сторінка.goto(адреса + '#ядро=1');
    await сторінка.waitForFunction(() => typeof Екран !== 'undefined' && Екран.стан.запущено === true);
    await сторінка.waitForFunction(() => !document.getElementById('mirror-intro')?.open);
    const ж = await сторінка.evaluate(в => {
      const к = {
        речі: в.речі.map(р => ({id: р.ід, назва: р.назва, слот: р.слот, крамниця: р.крамниця, ціна: typeof р.ціна === 'number' ? р.ціна : undefined, фото: []})),
        невідоме: в.невідоме, опис: 'Образ для прогулянки.', як_носити: [], рука: 1,
      };
      П = {картки: [к]};
      const вузол = рендерКартку(0);
      document.body.replaceChildren(вузол);
      document.body.style.cssText = 'margin:0;padding:12px;background:#faf5e9';
      return [...вузол.querySelectorAll('.статус')].map(е => е.textContent);
    }, вхід);
    console.log(JSON.stringify({рядкиСтатусу: ж, помилки}, null, 1));
    await сторінка.screenshot({path: вихід, fullPage: true});
  } finally { await браузер.close(); }
})().catch(е => { console.error(е); process.exitCode = 1; });
