const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { createInterface } = require('node:readline');
const { mkdirSync, readFileSync } = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const [текаДжерел, текаЗнімків, версія] = process.argv.slice(2);
assert.ok(текаДжерел && текаЗнімків && ['до', 'після'].includes(версія),
  'node перевірка.cjs <джерела> <тека знімків> <до|після>');
const джерела = path.resolve(текаДжерел);
const шаблон = require(path.join(джерела, 'показ_шаблон.js'));
const довідник = шаблон.прочитатиДовідникJSON(джерела);
assert.ok(JSON.parse(довідник).показ);
const html = шаблон.підставитиШаблон(path.join(джерела, 'показ.html'), {
  '__МОДУЛІ_ПОКАЗУ__': '', '__ЗБІРКА_ПОКАЗУ__': '', '__ВІДБИТОК__': '',
  '__ФІД_ПОКАЗУ__': '', '__КАТАЛОГ_ПОКАЗУ__': '', '__ДОВІДНИК_ПОКАЗУ__': довідник,
}).replaceAll('__РЕЗЕРВ_КАНАЛУ__', () => readFileSync(path.join(джерела, 'резерв_каналу.json'), 'utf8'));
const основа = 'олива·тепла·45·середні';
const палітра = {
  основи: { нейтралі: [], кольори: [{ ключ: основа, назва: 'олива', сім_я: 'зелена', hex: '#5E6B4B' }], інші: [] },
  гілки: [
    { схема: 'тріада', вага_словом: 'помірно', реалізована: true, зразки: ['#5E6B4B', '#A1576B', '#4E6590'] },
    { схема: 'аналогова', вага_словом: 'помірно', реалізована: true, зразки: ['#5E6B4B', '#3B725E', '#A7804C'] },
  ],
  гама_екрана: 'середні',
};
const до = версія === 'до';
const програмаЯдра = `
import json
import sys
from bridge import виклик

for line in sys.stdin:
    print(виклик("ядро", json.loads(line)), flush=True)
`;

async function перевірити() {
  const браузер = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH,
    args: ['--disable-crashpad-for-testing', '--disable-breakpad', '--disable-crash-reporter', '--no-proxy-server'],
  });
  const python = spawn('python3', ['-u', '-c', програмаЯдра],
    { cwd: джерела, stdio: ['pipe', 'pipe', 'inherit'] });
  const рядкиЯдра = createInterface({ input: python.stdout })[Symbol.asyncIterator]();
  try {
    const сторінка = await браузер.newPage({ viewport: { width: 390, height: 844 }, locale: 'uk-UA' });
    const помилки = [];
    const правки = [];
    const збирання = [];
    сторінка.on('pageerror', помилка => помилки.push(String(помилка)));
    сторінка.on('console', запис => {
      if (['error', 'warning'].includes(запис.type())) console.error(запис.text());
    });
    await сторінка.exposeFunction('місцевіДані', async (ім, дані) => {
      switch (ім) {
        case 'палітри':
          return палітра;
        case 'вибір_палітри':
          assert.ok(дані.опис_стану);
          return { повідомлення: {} };
        case 'ядро': {
          if (дані.дія === 'правка') правки.push(дані.вхід);
          if (дані.дія === 'почати') {
            збирання.push(дані.вхід);
            return { кінець: true, картки: [], відмови: [] };
          }
          python.stdin.write(JSON.stringify(дані) + '\n');
          const рядок = await рядкиЯдра.next();
          assert.ok(!рядок.done, 'Python не повернув відповідь ядра');
          return JSON.parse(рядок.value);
        }
        default:
          throw new Error('Ендпойнт поза пробою: ' + ім);
      }
    });
    await сторінка.route('**/*', маршрут => маршрут.abort());
    await сторінка.evaluate(() => {
      const значення = new Map();
      Object.defineProperty(window, 'localStorage', { value: {
        getItem: ключ => значення.get(ключ) ?? null,
        setItem: (ключ, вміст) => значення.set(ключ, String(вміст)),
        removeItem: ключ => значення.delete(ключ),
      } });
      // Локальні чернетки цієї проби живуть у пам’яті, бо сторінка завантажена без мережевого походження.
      const сховища = new Map();
      const база = {
        objectStoreNames: { contains: () => true },
        addEventListener() {},
        close() {},
        transaction() {
          const транзакція = { objectStore(назва) {
            if (!сховища.has(назва)) сховища.set(назва, new Map());
            const записи = сховища.get(назва);
            const запит = result => {
              const р = { result };
              queueMicrotask(() => р.onsuccess?.());
              return р;
            };
            return {
              get: ключ => запит(записи.get(ключ)),
              getAll: () => запит([...записи.values()]),
              getAllKeys: () => запит([...записи.keys()]),
              openCursor: () => запит(null),
              put: (вміст, ключ) => { записи.set(ключ, structuredClone(вміст)); return запит(ключ); },
              delete: ключ => { записи.delete(ключ); return запит(undefined); },
            };
          } };
          setTimeout(() => транзакція.oncomplete?.(), 0);
          return транзакція;
        },
      };
      Object.defineProperty(window, 'indexedDB', { value: { open() {
        const запит = { result: база };
        queueMicrotask(() => запит.onsuccess());
        return запит;
      } } });
      location.hash = 'model_mova=fixture&t=fixture';
    });
    await сторінка.setContent(html, { waitUntil: 'domcontentloaded' });
    try {
      await сторінка.waitForFunction(() => Екран.стан.запущено, null, { timeout: 5000 });
    } catch (помилка) {
      console.error('Помилки запуску екрана', помилки,
        await сторінка.evaluate(() => ЖУРНАЛ_ЗБОЇВ_ЖІНЦІ_П));
      throw помилка;
    }
    const вступ = сторінка.locator('#mirror-intro[open]');
    if (await вступ.isVisible()) await вступ.getByRole('button', { name: 'Пропустити' }).click();
    await сторінка.evaluate(() => {
      if (!ЯДРО_П) throw new Error('Проба очікує типовий шлях ядра');
      містП = (...аргументи) => window.місцевіДані(...аргументи);
      режим('сценарій');
      КОЛІР = { шкіра: '#E1AF91', волосся: '#493428', очі: '#676B54' };
      for (const [поле, значення] of Object.entries({ зріст: 168, плечі: 97, груди: 88, талія: 71, стегна: 96 })) {
        записатиПолеПрофіляП(поле, значення);
      }
      ВИБІР.смуга = 'середні';
      window.ходиПроби = [];
      відповідьМоделіЯдруП = async запит => {
        if (запит.вид !== 'розмова') throw new Error('Запит поза пробою: ' + запит.вид);
        const вхід = JSON.parse(запит.модель.messages[0].content);
        const опис = вхід.task.answer_schema.properties.facts.properties;
        const остання = вхід.conversation.filter(р => р.who === 'her').at(-1);
        const words = Array.from(остання.words.matchAll(/(?:^| )(\d+)=/g), збіг => Number(збіг[1]));
        const { зміни, tool } = window.відповідьПроби;
        const facts = Object.fromEntries(Object.keys(опис).map(ключ => [ключ, null]));
        for (const [ключ, value] of Object.entries(зміни)) {
          facts[ключ] = { value, words, ...(ключ === 'formality' ? { derived: true } : {}) };
        }
        window.ходиПроби.push({
          кодиСхеми: опис.palette.properties.value.enum,
        });
        return { текст: JSON.stringify({
          facts,
          need: 'case',
          reply: 'Добре, зрозуміла.',
          app_action: tool ? { intent: 'requested', words, tool } : { intent: 'not_requested' },
        }) };
      };
    });
    await сторінка.evaluate(() => оновитиПалітруП());
    const хід = (слова, зміни = {}, tool) => сторінка.evaluate(async ({ слова, зміни, tool }) => {
      window.ходиПроби.length = 0;
      window.відповідьПроби = { зміни, tool };
      $('чат-поле').value = слова;
      await слатиЧатП();
      await ЧЕРГА_РОЗМОВИ_ЯДРА_П;
      return {
        факт: ситуаціяЯдраП()?.сказала.схема.значення ?? null,
        підпис: палітраКоротко(),
        гілка: ВИБІР.гілка,
        екран: ВИБІР.схема,
        кольори: ВИБІР.вибір_кольору,
        промпти: window.ходиПроби,
        збій: ЧАТ_П.at(-1)?.мова_шару?.[0]?.не_прийнято ?? null,
      };
    }, { слова, зміни, tool });
    const звіритиСхему = (стан, код, назва) => {
      assert.deepEqual([стан.факт, стан.екран], [код ?? 'невідомо', назва]);
      if (назва) assert.ok(стан.підпис.includes('схема: ' + назва));
      else assert.ok(!стан.підпис.includes('схема:'));
    };

    await хід('Йду на роботу', { occasion: 'work', formality: 'neat' });
    const обрано = await хід('Хочу тріаду', { palette: 'triad' });
    звіритиСхему(обрано, 'triad', 'тріада');
    const зКольорами = await хід('Хочу оливкову основу й середню гаму', {},
      { name: 'set_palette', args: { base: основа, gamut: 'середні' } });
    звіритиСхему(зКольорами, 'triad', 'тріада');
    assert.equal(зКольорами.кольори.база, основа);
    assert.equal(зКольорами.кольори.насиченість, 'середні');

    const невідомо = await хід('Ще думаю про схему');
    звіритиСхему(невідомо, 'triad', 'тріада');

    const правокДоДоручення = правки.length;
    const скинуто = await хід('Схему теж обери сама', { palette: 'stylist_choice' });
    звіритиСхему(скинуто, до ? 'triad' : null, до ? 'тріада' : null);
    assert.deepEqual(скинуто.кольори, зКольорами.кольори);
    assert.equal(скинуто.промпти.length, до ? 2 : 1);
    assert.equal(скинуто.промпти[0].кодиСхеми.includes('stylist_choice'), !до);
    assert.equal(правки.length, правокДоДоручення);
    if (до) assert.equal(скинуто.збій?.поле, 'facts.palette.value');
    else assert.equal(скинуто.збій, null);

    const мовчить = await хід('Дякую');
    звіритиСхему(мовчить, до ? 'triad' : null, до ? 'тріада' : null);
    assert.deepEqual(мовчить.кольори, зКольорами.кольори);

    await сторінка.evaluate(() => режим('палітра'));
    const чипи = сторінка.locator('#пал-схема');
    const чипСамостійно = чипи.getByRole('button', { name: 'хай обере стилістка' });
    const чипТріада = чипи.getByRole('button', { name: /^тріада/ });
    assert.equal(await чипСамостійно.getAttribute('aria-pressed'), String(!до));
    assert.equal(await чипТріада.getAttribute('aria-pressed'), String(до));
    await чипи.evaluate(е => е.scrollIntoView({ block: 'center' }));
    mkdirSync(текаЗнімків, { recursive: true });
    await сторінка.screenshot({ path: path.join(текаЗнімків, версія + '.png'), animations: 'disabled' });

    await сторінка.evaluate(async () => {
      режим('сценарій');
      await зібратиОбразиЯдромП();
    });
    const вхідЗбору = збирання.at(-1);
    assert.equal(вхідЗбору.ситуація.сказала.схема.значення, до ? 'triad' : 'невідомо');
    assert.equal(вхідЗбору.профіль.палітра.схема, до ? 'тріада' : null);
    assert.deepEqual(вхідЗбору.профіль.палітра.вибір_кольору, зКольорами.кольори);

    const інша = await хід('Краще аналогова', { palette: 'analogous' });
    звіритиСхему(інша, 'analogous', 'аналогова');
    assert.deepEqual(інша.кольори, зКольорами.кольори);
    const безГами = await хід('Гаму теж обери сама', {}, { name: 'set_palette', args: { gamut: 'stylist' } });
    звіритиСхему(безГами, 'analogous', 'аналогова');
    assert.equal(безГами.кольори.база, основа);
    assert.equal(безГами.кольори.насиченість, undefined);
    const безОснови = await хід('Основу теж обери сама', {}, { name: 'set_palette', args: { base: 'stylist' } });
    звіритиСхему(безОснови, 'analogous', 'аналогова');
    assert.equal(безОснови.кольори?.база, undefined);

    await сторінка.evaluate(() => режим('палітра'));
    await чипСамостійно.click();
    await сторінка.evaluate(() => ЧЕРГА_РОЗМОВИ_ЯДРА_П);
    assert.equal(await сторінка.evaluate(() => ВИБІР.схема), null);
    assert.equal(await чипСамостійно.getAttribute('aria-pressed'), 'true');
    assert.equal(правки.at(-1).поле, 'схема');
    assert.equal(правки.at(-1).значення, null);
    assert.equal(await сторінка.evaluate(() => ситуаціяЯдраП().сказала.схема.значення), 'невідомо');
    assert.deepEqual(помилки, []);
    console.log(JSON.stringify({ версія, обрано: обрано.факт, невідомо: невідомо.факт,
      доручено: [скинуто.факт, скинуто.екран], викликів: скинуто.промпти.length,
      післяМовчання: [мовчить.факт, мовчить.екран], інша: інша.факт,
      збирання: вхідЗбору.профіль.палітра.схема, основаІГама: зКольорами.кольори, чип: 'скидає' }));
  } finally {
    python.stdin.end();
    await браузер.close();
  }
}

перевірити().catch(помилка => { console.error(помилка); process.exitCode = 1; });
