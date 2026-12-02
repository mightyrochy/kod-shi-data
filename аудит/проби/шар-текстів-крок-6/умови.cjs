const assert = require('node:assert/strict');
const path = require('node:path');
const { chromium } = require('playwright');

async function перевірити() {
  const [джерела, знімок, версія] = process.argv.slice(2);
  assert.ok(джерела && знімок && ['до', 'після'].includes(версія));
  const джерело = path.resolve(джерела);
  const шаблон = require(path.join(джерело, 'показ_шаблон.js'));
  const довідник = шаблон.прочитатиДовідникJSON(джерело);
  assert.ok(JSON.parse(довідник).показ);
  const html = шаблон.підставитиШаблон(path.join(джерело, 'показ.html'), {
    '__МОДУЛІ_ПОКАЗУ__': '', '__ЗБІРКА_ПОКАЗУ__': версія, '__ВІДБИТОК__': '',
    '__ФІД_ПОКАЗУ__': '', '__КАТАЛОГ_ПОКАЗУ__': '', '__ДОВІДНИК_ПОКАЗУ__': довідник,
  });

  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const адреса = 'http://localhost/conditions';
    await page.route('**/*', route => route.request().url() === адреса
      ? route.fulfill({ contentType: 'text/html; charset=utf-8', body: html }) : route.abort());
    await page.goto(адреса);
    await page.waitForFunction(() => Екран.стан.запущено);
    await page.evaluate(() => {
      містП = async () => ({ сходинки: [] });
      for (const [поле, значення] of Object.entries({
        'сц-нагода': 'театр', 'сц-пора': 'вечір', 'сц-смуга': 'frost', 'сц-опади': 'ні',
        'сц-вітер': '0', 'сц-макіяж': 'помітний', 'сц-губи': '#c22138', 'сц-губи-обрано': '1',
        'сц-мета': 'експресія',
      })) записатиПолеВипадкуП(поле, значення);
      змінитиПаспортП('відтворення', 'замінити',
        { джерело: 'модель', ошатність: [7, 7], джерело_полів: { ошатність: 'рука' } });
      ВИПАДОК_ЗМІНЕНО_П = false;
      показатиСценарій();
      window.MirrorRoom.pair.stage('understood');
    });
    await page.getByText('Уточнити умови', { exact: true }).click();
    const умови = page.locator('.pair-conditions');
    const рядок = назва => умови.locator('[data-value="' + назва + '"] strong');
    const помада = рядок('макіяж');
    const значення = { макіяж: await помада.textContent(), погода: await рядок('коли').textContent(),
      ошатність: await рядок('дрес').textContent(), мета: await рядок('мета').textContent() };
    console.log(JSON.stringify(значення));
    assert.equal(значення.ошатність, 'Ошатне');
    assert.equal(значення.мета, 'Помітно');
    const збій = 'Підсумок твоєї нагоди не відобразився. Перевір вибрані умови.';
    assert.equal(значення.макіяж, версія === 'до' ? збій : 'Помітний, губи класична червона');
    assert.equal(значення.погода, 'ввечері, мороз, ' + (версія === 'до' ? 'ні' : 'без опадів') + ', безвітря');
    await умови.screenshot({ path: знімок });
    for (const [поле, вхід, підсумок] of [
      ['сц-губи', '#12af38', версія === 'до' ? збій : 'Помітний, губи — свій відтінок'],
      ['сц-губи-обрано', 'стилістка', 'Помітний, губи — хай обере стилістка'],
      ['сц-губи-обрано', '', 'Помітний'],
    ]) {
      await page.evaluate(([поле, вхід]) => {
        записатиПолеВипадкуП(поле, вхід);
        показатиСценарій();
      }, [поле, вхід]);
      await помада.filter({ hasText: підсумок }).waitFor({ state: 'attached' });
      assert.equal(await помада.textContent(), підсумок);
      console.log(підсумок);
    }
  } finally {
    await browser.close();
  }
}

перевірити().catch(помилка => { console.error(помилка); process.exitCode = 1; });
