/* Відповідь 00001 зі сцени 11.12 через штатну розмову без моделі. Збирання образів не запускається.
   Запуск із кореня: node аудит/проби/ошатність-картки-дня/відтворення.cjs [тека знімків] */
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const {mkdirSync, readFileSync} = require('node:fs');
const path = require('node:path');
const {createInterface} = require('node:readline');
const запис = require('./00001.json');

const джерела = path.resolve(__dirname, '../../../джерела');
const {chromium} = require(require.resolve('playwright', {paths: [джерела]}));
const {підставитиШаблон, прочитатиДовідникJSON} = require(path.join(джерела, 'показ_шаблон.js'));
const адреса = 'https://mightyrochy.github.io/kod-shi-data/показ.html';
const текаЗнімків = process.argv[2];

async function відтворити(){
  const html = підставитиШаблон(path.join(джерела, 'показ.html'), {
    __МОДУЛІ_ПОКАЗУ__: 'ЗАГЛУШКА',
    __ЗБІРКА_ПОКАЗУ__: 'тест',
    __ВІДБИТОК__: 'abc',
    __ФІД_ПОКАЗУ__: 'каталог_brief.xml',
    __КАТАЛОГ_ПОКАЗУ__: 'каталог_стенд.xml · 639 речей',
    __ДОВІДНИК_ПОКАЗУ__: прочитатиДовідникJSON(джерела),
  }).replaceAll('__РЕЗЕРВ_КАНАЛУ__', () => readFileSync(path.join(джерела, 'резерв_каналу.json'), 'utf8'))
    .replace(/<script [^>]*src="https:\/\/cdn\.jsdelivr\.net[^"]*"[^>]*><\/script>/, '<script>window.loadPyodide=null;</script>');

  const браузер = await chromium.launch();
  const ядро = spawn('python3', ['-u', '-c',
    'import json, sys, bridge\nfor рядок in sys.stdin:\n    print(json.dumps(json.loads(bridge.виклик("ядро", рядок)), ensure_ascii=False), flush=True)'],
    {cwd: джерела, stdio: ['pipe', 'pipe', 'inherit']});
  try {
    const відповіді = createInterface({input: ядро.stdout})[Symbol.asyncIterator]();
    const сторінка = await браузер.newPage({viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true});
    const помилки = [];
    сторінка.on('pageerror', е => помилки.push(е.message));
    await сторінка.route('**/*', маршрут => {
      const url = decodeURI(маршрут.request().url()).split('#')[0];
      return url === адреса ? маршрут.fulfill({body: html, contentType: 'text/html; charset=utf-8'}) : маршрут.abort();
    });
    await сторінка.exposeFunction('ядроПроби', async вхід => {
      ядро.stdin.write(JSON.stringify(JSON.parse(вхід)) + '\n');
      const {done, value} = await відповіді.next();
      if (done) throw new Error('Ядро завершилося до відповіді');
      return JSON.parse(value);
    });
    await сторінка.goto(адреса + '#ядро=1');
    await сторінка.waitForFunction(() => typeof Екран !== 'undefined' && Екран.стан.запущено === true);
    await сторінка.waitForFunction(() => !document.getElementById('mirror-intro')?.open);
    await сторінка.evaluate(відповідь => {
      ПРОФІЛЬ_СТВОРЕНО = true;
      режим('сценарій');
      МІСТ_П.токен = 'tok-a1';
      транспортМостуП = (ім, вхід) => {
        if (ім !== 'ядро') throw new Error('Несподіваний виклик моста: ' + ім);
        return window.ядроПроби(вхід);
      };
      відповідьМоделіЯдруП = async () => {
        if (!відповідь) throw new Error('У записі є лише відповідь 00001');
        const текст = відповідь;
        відповідь = null;
        return {текст};
      };
    }, запис.відповідь);
    await сторінка.fill('#чат-поле', запис.репліка);
    await сторінка.evaluate(async () => {
      await слатиЧатП();
      await ЧЕРГА_РОЗМОВИ_ЯДРА_П;
      MirrorRoom.pair.stage('understood');
    });
    const кнопка = '[data-ux="pair-core-remove"][data-value="ошатність"]';
    const рядок = сторінка.locator('.pair-fact').filter({has: сторінка.locator(кнопка)});
    await рядок.waitFor();
    const стан = () => сторінка.evaluate(дія => {
      const ряд = document.querySelector(дія)?.closest('.pair-fact');
      return {
        підсумок: document.getElementById('зн-дрес').textContent,
        подробиці: ряд?.querySelector('strong')?.textContent ?? null,
        джерело: ряд?.querySelector('div > small')?.textContent ?? null,
        підказка: document.getElementById('сц-діапазон').textContent,
        плитка: document.getElementById('сц-дрес').value,
        письмовийКод: картаСценаріюЯдраП()?.рядки.find(р => р.поле === 'письмовий_код')?.значення ?? null,
      };
    }, кнопка);
    const післяРозмови = await стан();
    if (текаЗнімків){
      mkdirSync(текаЗнімків, {recursive: true});
      /* Шухляда розмови затуляє сторінку — згортаємо її штатною запоною. */
      if (await сторінка.evaluate(() => document.documentElement.dataset.drawer === 'open')) await сторінка.evaluate(() => document.getElementById('pair-curtain').click());
      await сторінка.waitForFunction(() => document.documentElement.dataset.drawer !== 'open');
      await рядок.scrollIntoViewIfNeeded();
      await сторінка.screenshot({path: path.join(текаЗнімків, 'подробиці.png')});
      const умови = сторінка.locator('#mirror-work .pair-conditions');
      await умови.locator('summary').click();
      await умови.locator('[data-value="дрес"]').scrollIntoViewIfNeeded();
      await сторінка.screenshot({path: path.join(текаЗнімків, 'підсумок.png')});
    }
    await сторінка.locator(кнопка).click();
    await сторінка.evaluate(() => ЧЕРГА_РОЗМОВИ_ЯДРА_П);
    await рядок.waitFor({state: 'detached'});
    const післяПрибирання = await стан();
    console.log(JSON.stringify({післяРозмови, післяПрибирання}, null, 2));

    assert.equal(післяРозмови.підсумок, 'Ошатне');
    assert.equal(післяРозмови.подробиці, післяРозмови.підсумок);
    assert.equal(післяРозмови.джерело, 'Люстерко вивело з');
    assert.match(післяРозмови.підказка, /ошатність — ошатне/);
    assert.equal(післяРозмови.плитка, '');
    assert.equal(післяПрибирання.підсумок, 'не обрано');
    assert.equal(післяПрибирання.подробиці, null);
    assert.doesNotMatch(післяПрибирання.підказка, /ошатність/);
    assert.equal(післяПрибирання.письмовийКод, післяРозмови.письмовийКод);
    assert.deepEqual(помилки, []);
  } finally {
    ядро.kill();
    await браузер.close();
  }
}

відтворити().catch(помилка => {
  console.error(помилка);
  process.exitCode = 1;
});
