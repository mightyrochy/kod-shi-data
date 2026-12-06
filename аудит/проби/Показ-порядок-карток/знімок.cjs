/* Знімок 390×844: картка руки 1 після збору ядром, руки 3–4 приходять першими. Аргументи: <джерела> <вихід.png> */
const path = require('path'), fs = require('fs');
const [джерела, вихід] = process.argv.slice(2);
const {прочитатиДовідникJSON, підставитиШаблон, зібратиШаблонПоказу} = require(path.join(джерела, 'показ_шаблон.js'));
const {chromium} = require('playwright');
(async () => {
  const html = підставитиШаблон(зібратиШаблонПоказу(path.join(джерела, 'показ.html')), {
    __МОДУЛІ_ПОКАЗУ__: 'ЗАГЛУШКА', __ЗБІРКА_ПОКАЗУ__: 'тест', __ВІДБИТОК__: 'abc',
    __ФІД_ПОКАЗУ__: 'каталог_brief.xml', __КАТАЛОГ_ПОКАЗУ__: 'каталог_стенд.xml · 639 речей',
    __ДОВІДНИК_ПОКАЗУ__: прочитатиДовідникJSON(джерела),
  }).replaceAll('__РЕЗЕРВ_КАНАЛУ__', () => fs.readFileSync(path.join(джерела, 'резерв_каналу.json'), 'utf8'))
    .replace(/<script [^>]*src="https:\/\/cdn\.jsdelivr\.net[^"]*"[^>]*><\/script>/, '<script>window.loadPyodide=null;</script>');
  const файл = '/tmp/знімок/показ.html'; fs.writeFileSync(файл, html);
  const б = await chromium.launch();
  const с = await б.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 1});
  await с.route(/^https?:/, р => р.abort());
  const помилки = []; с.on('pageerror', e => помилки.push(String(e)));
  await с.goto('file://' + файл + '#ядро=1');
  await с.waitForFunction(() => typeof Екран !== 'undefined' && Екран.стан.запущено === true, null, {timeout: 30000});
  const стан = await с.evaluate(async () => {
    const назви = ['Пальто класика чорне', 'Пляжна спідниця жіноча', 'Вовняні штани', 'Товсте вовняне пальто'];
    const картки = [1, 2, 3, 4].map((рука, позиція) => ({рука, позиція, опис_en: назви[позиція],
      речі: [{ід: 'річ-' + рука, назва: назви[позиція], слот: 'сукня'}]}));
    містП = async (ім, дані) => дані.дія === 'почати'
      ? {сесія: 'порядок', картки: картки.slice(2), ще_руки: true}
      : {сесія: 'порядок', картки: картки.slice(0, 2), кінець: true};
    перекладачкаКарткиЯдраП = () => false; приміряти = async () => {};
    await зібратиОбразиЯдромП();
    return П.картки.map(к => к.рука);
  });
  await с.waitForSelector('#пейджер-низ', {state: 'visible', timeout: 15000});
  await с.waitForTimeout(1500);
  const пропустити = с.getByText('Пропустити', {exact: true});
  if (await пропустити.isVisible()) { await пропустити.click(); await с.waitForTimeout(1200); }
  const поз = стан.indexOf(1);
  for (let і = 0; і < поз; і++) { await с.click('#пж-далі'); await с.waitForTimeout(300); }
  await с.screenshot({path: вихід});
  const текст = await с.evaluate(() => [document.querySelector('#пейджер .пж-н')?.textContent,
    document.querySelector('#mirror-look-sides [data-ux="pair-piece"]')?.getAttribute('aria-label')]);
  console.log(JSON.stringify({руки: стан, рука1: поз, на_екрані: текст, помилки}));
  await б.close();
})();
