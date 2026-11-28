/* Мірило (г) наряду Річ-ознаки-обличчя-колорит-кодом: екран профілю, блок «Твої кольори», 390×844, три жінки.
   node аудит/проби/колорит-код/знімки.js <тека-виходу>
   Без моделі й мосту: стан профілю ставиться з кодів колориту (як після читання), плитки — зразки з тих кодів. */
const fs = require('fs'), path = require('path');
const {chromium} = require('../../../джерела/node_modules/playwright');
const корінь = path.resolve(__dirname, '../../..');
const {прочитатиДовідникJSON, підставитиШаблон, зібратиШаблонПоказу} = require(path.join(корінь, 'джерела/показ_шаблон.js'));
const шаблон = підставитиШаблон(зібратиШаблонПоказу(path.join(корінь, 'джерела/показ.html')), {
  __МОДУЛІ_ПОКАЗУ__: 'ЗАГЛУШКА', __ЗБІРКА_ПОКАЗУ__: 'знімок', __ВІДБИТОК__: 'abc', __ФІД_ПОКАЗУ__: '', __КАТАЛОГ_ПОКАЗУ__: '',
  __ДОВІДНИК_ПОКАЗУ__: прочитатиДовідникJSON(path.join(корінь, 'джерела'))})
  .replaceAll('__РЕЗЕРВ_КАНАЛУ__', () => fs.readFileSync(path.join(корінь, 'джерела/резерв_каналу.json'), 'utf8'))
  .replace(/<script [^>]*src="https:\/\/cdn\.jsdelivr\.net[^"]*"[^>]*><\/script>/, '<script>window.loadPyodide=null;</script>');
const ЖІНКИ = {
  світла_холодна: {
    поля: {skin_depth: 'very_light', skin_undertone: 'cool', hair_depth: 'very_light', hair_tone: 'ash', hair_grey: 'none',
           eye_family: 'blue', eye_depth: 'light', clarity: 'soft'},
    зразки: {шкіра: '#e7bdb6', волосся: '#d9d4cc', очі: '#9093bd'}, слово: []},
  глибока_тепла: {
    поля: {skin_depth: 'mid_deep', skin_undertone: 'warm', hair_depth: 'very_deep', hair_tone: 'neutral', hair_grey: 'none',
           eye_family: 'brown', eye_depth: 'deep', clarity: 'clear'},
    зразки: {шкіра: '#a27c5b', волосся: '#221f1c', очі: '#472911'}, слово: []},
  середня_оливкова_сива: {
    поля: {skin_depth: 'mid_light', skin_undertone: 'olive', hair_depth: 'mid_deep', hair_tone: null, hair_grey: 'partial',
           eye_family: 'green', eye_depth: 'mid_lightness', clarity: null},
    невідомо: {hair_tone: 'grey', clarity: 'makeup'},
    зразки: {шкіра: '#c9a57f', волосся: '#6e6a66', очі: '#6b7d4f'}, слово: ['skin_undertone']}
};
(async () => {
  const вихід = path.resolve(process.argv[2] || '/tmp/знімки-колориту'); fs.mkdirSync(вихід, {recursive: true});
  const браузер = await chromium.launch({headless: true});
  const факти = [];
  try{
    for (const [ім, ж] of Object.entries(ЖІНКИ)){
      const стор = await браузер.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2});
      await стор.route(/^https?:/, r => r.abort());
      await стор.setContent(шаблон);
      await стор.waitForFunction(() => typeof показатиПрофіль === 'function' && !!document.getElementById('кол-колорит'), null, {timeout: 20000});
      await стор.evaluate(ж => {
        КОЛІР = {шкіра: ж.зразки.шкіра, волосся: ж.зразки.волосся, очі: ж.зразки.очі, колір_очей: ж.поля.eye_family,
                 кільце: null, точки: {шкіра: [ж.зразки.шкіра], волосся: [ж.зразки.волосся]}, походження: 'оцінка_моделі',
                 колорит: {поля: ж.поля, невідомо: ж.невідомо || {}, слово: ж.слово}};
        режим('профіль'); показатиПрофіль();
        
      }, ж);
      await стор.evaluate(() => { const в = document.getElementById('mirror-intro'); if (в && в.open) в.close(); });
      await стор.waitForTimeout(300);
      await стор.getByText('Зрозуміло').click({timeout: 2000}).catch(() => {});
      await стор.locator('button[data-аркуш="кол-блок"]').click();
      await стор.waitForTimeout(600);
      факти.push({ім, ознаки: await стор.evaluate(() => [...document.querySelectorAll('#кол-колорит .кол-ознака')]
        .map(е => [е.querySelector('.кол-ознака-назва').textContent, е.querySelector('select').selectedOptions[0].textContent,
                   е.querySelector('.кол-ознака-хто').textContent])),
        плиток: await стор.evaluate(() => document.querySelectorAll('#кол-свотчі .св').length)});
      await стор.screenshot({path: path.join(вихід, ім + '.png'), animations: 'disabled'});
      await стор.close();
    }
  }finally{ await браузер.close(); }
  fs.writeFileSync(path.join(вихід, 'знімки.json'), JSON.stringify(факти, null, 2));
  console.log(JSON.stringify(факти, null, 1));
})();
