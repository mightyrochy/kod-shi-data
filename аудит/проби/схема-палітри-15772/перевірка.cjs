const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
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
const адреса = 'http://localhost/схема';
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
const пара = (quote, value) => ({ quote, value });

async function перевірити() {
  const браузер = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    const сторінка = await браузер.newPage({ viewport: { width: 390, height: 844 } });
    const помилки = [];
    const форми = [];
    сторінка.on('pageerror', помилка => помилки.push(String(помилка)));
    await сторінка.exposeFunction('місцевіДані', (ім, дані) => {
      switch (ім) {
        case 'мова':
        case 'паспорт': {
          const джерело = ім === 'мова' ? 'мовний_шар' : 'міст_вхід';
          return JSON.parse(execFileSync('python3', ['-c',
            'import sys, ' + джерело + '; print(' + джерело + '.' + ім + '(sys.stdin.read()))'],
            { cwd: джерела, input: JSON.stringify(дані), encoding: 'utf8' }));
        }
        case 'палітри':
          return палітра;
        case 'вибір_палітри':
          assert.ok(дані.опис_стану);
          return { повідомлення: {} };
        case 'ядро':
          if (дані.дія === 'форма') форми.push(дані.вхід.форма);
          return {};
        default:
          throw new Error('Ендпойнт поза пробою: ' + ім);
      }
    });
    await сторінка.route('**/*', маршрут => маршрут.request().url() === new URL(адреса).href
      ? маршрут.fulfill({ contentType: 'text/html; charset=utf-8', body: html }) : маршрут.abort());
    await сторінка.goto(адреса + '#model_mova=fixture&t=fixture');
    await сторінка.waitForFunction(() => Екран.стан.запущено);
    await сторінка.evaluate(() => {
      містП = (...аргументи) => window.місцевіДані(...аргументи);
      режим('сценарій');
      КОЛІР = { шкіра: '#E1AF91', волосся: '#493428', очі: '#676B54' };
      for (const [поле, значення] of Object.entries({ зріст: 168, плечі: 97, груди: 88, талія: 71, стегна: 96 })) {
        записатиПолеПрофіляП(поле, значення);
      }
      ВИБІР.смуга = 'середні';
      window.ходиПроби = [];
      // Договір ДО правки може завершити репліку старим викликом паспорта.
      модельРукиП = async () => JSON.stringify({ відповідь_людині: 'Поточна схема лишилась.' });
      модельМовиП = async промпт => {
        const маркер = '\nФАКТИ:\n';
        const початокФактів = промпт.lastIndexOf(маркер);
        if (початокФактів >= 0) {
          const факти = JSON.parse(промпт.slice(початокФактів + маркер.length));
          return JSON.stringify({ text: Object.entries(факти)
            .filter(([, факт]) => факт.state !== 'known')
            .map(([номер, факт]) => ({
              about: Object.fromEntries([номер, ...(факт.because || [])].map(ключ => [ключ, факти[ключ].state])),
              says: факт.state === 'ask' ? 'Куди ти збираєшся?' : 'Вибір схеми поки лишився попереднім.',
            })) });
        }
        const вхід = JSON.parse(промпт);
        if (!вхід.her_new_message || !вхід.task?.answer_schema?.update) return '{}';
        window.ходиПроби.push(вхід);
        return JSON.stringify(window.відповідьПроби);
      };
    });
    await сторінка.evaluate(() => оновитиПалітруП());
    const хід = (слова, update, tool) => сторінка.evaluate(async ({ слова, update, tool }) => {
      window.ходиПроби.length = 0;
      window.відповідьПроби = {
        update: { formality: 'neat', formality_reason: 'norm', ...update },
        need: 'case', text: 'Добре, зрозуміла.', ...(tool ? { tool } : {}),
      };
      $('чат-поле').value = слова;
      await слатиЧатП();
      await ЧЕРГА_РОЗМОВИ_ЯДРА_П;
      return {
        паспорт: ПАСПОРТ_П?.схема ?? null,
        факт: КАРТКА_ЗАПИТУ_П.схема?.значення ?? null,
        гілка: ВИБІР.гілка,
        екран: ВИБІР.схема,
        підпис: палітраКоротко(),
        кольори: ВИБІР.вибір_кольору,
        промпти: window.ходиПроби.map(вхід => ({
          поле: вхід.task.codes.find(рядок => рядок.startsWith('- palette ')),
          тип: вхід.task.codes[вхід.task.codes.findIndex(рядок => рядок.startsWith('- palette ')) + 1],
          повтор: вхід.format_error ?? null,
          схемаДоХоду: вхід.passport?.palette ?? null,
        })),
        збій: ЧАТ_П.at(-1)?.мова_шару?.[0]?.причина ?? null,
      };
    }, { слова, update, tool });

    const вибір = (слова, код) => хід(слова, { palette: пара(слова, код) });
    const звіритиСхему = (стан, очікувана) => {
      assert.equal(стан.збій, null);
      assert.deepEqual([стан.паспорт, стан.факт, стан.екран], [очікувана, очікувана, очікувана]);
      if (очікувана) assert.ok(стан.підпис.includes('схема: ' + очікувана));
      else assert.ok(!стан.підпис.includes('схема:'));
    };

    const місце = 'Йду на роботу';
    const тріада = 'Хочу тріаду';
    await хід(місце, { occasion: пара(місце, 'work') });
    const обрано = await вибір(тріада, 'triad');
    звіритиСхему(обрано, 'тріада');
    const зКольорами = await хід('Хочу оливкову основу й середню гаму', {},
      { name: 'set_palette', args: { base: основа, gamut: 'середні' } });
    звіритиСхему(зКольорами, 'тріада');
    assert.equal(зКольорами.кольори.база, основа);
    assert.equal(зКольорами.кольори.насиченість, 'середні');

    const невідомо = await вибір('Ще думаю про схему', 'невідомо');
    звіритиСхему(невідомо, 'тріада');
    await сторінка.evaluate(() => застосуватиПаспортДоЕкрана({ схема: null }));
    assert.equal(await сторінка.evaluate(() => ВИБІР.схема), 'тріада');

    const скинуто = await вибір('Схему теж обери сама', 'stylist_choice');
    звіритиСхему(скинуто, до ? 'тріада' : null);
    assert.deepEqual(скинуто.кольори, зКольорами.кольори);
    assert.equal(скинуто.промпти.length, до ? 2 : 1);
    assert.equal(скинуто.промпти[0].тип.includes('stylist_choice'), !до);
    if (до) assert.match(скинуто.промпти[1].повтор, /palette=stylist_choice/);
    else assert.equal(форми.at(-1).схема, null);

    const мовчить = await хід('Дякую', {});
    звіритиСхему(мовчить, до ? 'тріада' : null);
    assert.equal(мовчить.промпти[0].схемаДоХоду, до ? 'triad' : null);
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

    await сторінка.evaluate(() => режим('сценарій'));
    const інша = await вибір('Краще аналогова', 'analogous');
    звіритиСхему(інша, 'аналогова');
    assert.deepEqual(інша.кольори, зКольорами.кольори);
    const безГами = await хід('Гаму теж обери сама', {}, { name: 'set_palette', args: { gamut: 'stylist' } });
    звіритиСхему(безГами, 'аналогова');
    assert.equal(безГами.кольори.база, основа);
    assert.equal(безГами.кольори.насиченість, undefined);
    const безОснови = await хід('Основу теж обери сама', {}, { name: 'set_palette', args: { base: 'stylist' } });
    звіритиСхему(безОснови, 'аналогова');
    assert.equal(безОснови.кольори?.база, undefined);

    await сторінка.evaluate(() => режим('палітра'));
    await чипСамостійно.click();
    assert.equal(await сторінка.evaluate(() => ВИБІР.схема), null);
    assert.equal(await чипСамостійно.getAttribute('aria-pressed'), 'true');
    await сторінка.evaluate(() => ЧЕРГА_РОЗМОВИ_ЯДРА_П);
    assert.equal(форми.at(-1).схема, null);
    assert.deepEqual(помилки, []);
    console.log(JSON.stringify({ версія, обрано: обрано.паспорт, невідомо: невідомо.паспорт,
      доручено: [скинуто.паспорт, скинуто.екран], викликів: скинуто.промпти.length,
      післяМовчання: [мовчить.паспорт, мовчить.екран], інша: інша.паспорт,
      основаІГама: зКольорами.кольори, чип: 'скидає' }));
  } finally {
    await браузер.close();
  }
}

перевірити().catch(помилка => { console.error(помилка); process.exitCode = 1; });
