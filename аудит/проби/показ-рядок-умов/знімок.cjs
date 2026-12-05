// Знімок 390×844 «Моя нагода → Уточнити умови» (дзеркало): ввечері, мороз, «Без опадів», безвітря, мета «Помітно»,
// макіяж «Помітний», губи — намистина «класична червона» сходинки помад. Сходинку віддає записана відповідь
// `bridge.виклик("помади")` (помади.json, ті самі hex, що `помада.СХОДИНКИ`) — лише щоб намалювались намистини;
// решта мосту штатна. Вивід — рядки «Уточнити умови» й винятки сторінки.
// Вжиток: node знімок.cjs <зібраний index.html> <вихід.png> помади.json
// ДО — збірка main c261d9434, ПІСЛЯ — збірка гілки claude/показ-рядок-умов-словами (`build_артефакт.py … показ-повний`).
const {chromium} = require('playwright');
const fs = require('fs');
const [,, html, вихід, помадиФайл] = process.argv;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 1});
  const помилки = []; p.on('pageerror', e => помилки.push(String(e)));
  await p.goto('file://' + html);
  await p.waitForFunction(() => typeof Екран !== 'undefined' && Екран.стан.запущено === true, null, {timeout: 120000});
  const помади = JSON.parse(fs.readFileSync(помадиФайл, 'utf8'));
  await p.evaluate(помади => {
    const штатний = містП;
    містП = async (ім, ...а) => ім === 'помади' ? JSON.parse(JSON.stringify(помади)) : штатний(ім, ...а);
    ПРОФІЛЬ_СТВОРЕНО = true; режим('сценарій');
  }, помади);
  const клік = async (ряд, слово) => p.evaluate(([ряд, слово]) => {
    const п = [...document.querySelectorAll('#' + ряд + ' .плитка')].find(п => п.textContent.trim().startsWith(слово));
    if (!п) throw new Error('нема плитки ' + слово); п.click(); }, [ряд, слово]);
  await клік('сц-нагода-плитки', 'Театр');
  await клік('сц-відчуття-плитки', 'мороз');
  await клік('сц-опади-плитки', 'Без опадів');
  await клік('сц-мета-плитки', 'Помітно');
  await p.evaluate(() => { записатиПолеВипадкуП('сц-пора', 'вечір'); записатиПолеВипадкуП('сц-вітер', '0');
    записатиПолеВипадкуП('сц-дрес', 'smart'); поляЗміненоП(); });
  await клік('сц-макіяж-плитки', 'Помітний');
  await p.waitForFunction(() => [...document.querySelectorAll('#сц-губи-ряд .чип')].some(ч => ч.textContent.trim() === 'класична червона'), null, {timeout: 20000});
  await p.evaluate(() => [...document.querySelectorAll('#сц-губи-ряд .чип')].find(ч => ч.textContent.trim() === 'класична червона').click());
  await p.waitForTimeout(1500);
  await p.evaluate(() => { if (Екран.стан.аркуш) закритиАркуш(); });
  await p.waitForTimeout(500);
  // дзеркало: сторінка «Моя нагода» з розкритим «Уточнити умови» — там вона й читає рядки підсумку умов
  await p.evaluate(() => { режим('бібліотека'); режим('сценарій'); });
  await p.waitForTimeout(800);
  // з дому люстерка: «Куди збираємось?» → «До умов нагоди» — шлях її пальця до «Моя нагода»
  await p.evaluate(() => { if (document.documentElement.dataset.pairPage !== 'understood') document.querySelector('[data-ux="pair-occasion"]').click(); });
  await p.waitForTimeout(800);
  await p.evaluate(() => { const к = [...document.querySelectorAll('[data-ux="pair-summary"]')].find(х => х.offsetParent);
    if (document.documentElement.dataset.pairPage !== 'understood') к.click(); });
  await p.waitForTimeout(800);
  await p.evaluate(() => { const д = document.querySelector('details.pair-conditions'); if (!д) throw new Error('нема «Уточнити умови»');
    д.open = true; д.scrollIntoView({block: 'start'}); });
  await p.waitForTimeout(500);
  const сторінка = await p.evaluate(() => document.documentElement.dataset.pairPage);
  const рядки = await p.evaluate(() => [...document.querySelectorAll('details.pair-conditions button[data-ux="pair-edit"]')]
    .map(р => р.innerText.replace(/\s+/g, ' ').trim()));
  await p.screenshot({path: вихід});
  console.log(JSON.stringify({сторінка, рядки, помилки}, null, 1));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
