/* Жінка в браузері для проходу «Розмова-перелік-1»: відкрити Люстерко (index.html з кореня main), заповнити профіль, писати
   в розмову, чекати відповіді чи образів і знімати, що вона бачить. Модель — лише стенд `ZHYVA=sonnet` (`claude -p` за
   підпискою, `спільне.js`); без ZHYVA міст відповідає 503. Коду продукту не міняє. */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок} = require('./спільне.js');
const здоровя = require('./здоровя.js');
const ФОТО = path.resolve(__dirname, '../../../../../джерела/аудит/фото_v2');
const пауза = мс => new Promise(р => setTimeout(р, мс));
const СУФ = {телефон: 'тел', к1280: '1280', к1440: '1440'};

async function жінка(розмір = 'телефон', {живий = true, стан} = {}){
  const S = await відкрити(розмір, {живий, стан});
  const {стор} = S;
  стор.setDefaultTimeout(30000);
  const суф = СУФ[розмір];
  const ж = {S, стор, розмір, кадри: []};
  ж.зн = async (ім, о) => { const ф = await знімок(стор, (process.env.СЦЕНА || 'с') + '_' + ім + '_' + суф, о); ж.кадри.push(ф); return ф; };
  ж.зн_повний = ім => ж.зн(ім, {fullPage: true});
  ж.скинути = async () => { await стор.evaluate(() => { if (Екран.стан.аркуш) закритиАркуш(); document.querySelectorAll('dialog[open]').forEach(д => д.close()); }); await пауза(300); };
  ж.рядок = async р => { await стор.locator('#mirror-work button', {hasText: р}).first().click(); await пауза(700); };
  ж.мобільний = () => стор.evaluate(() => matchMedia('(max-width: 899px)').matches);
  ж.шухляда = async відкрита => {
    const зараз = await стор.evaluate(() => document.documentElement.dataset.drawer);
    if ((зараз === 'open') !== відкрита && await ж.мобільний() && await стор.locator('#pair-handle').isVisible()) { await стор.click('#pair-handle'); await пауза(500); }
  };
  ж.почати = async () => {
    await стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
    await стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
    await стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
  };
  /* профіль тим самим способом, що в `інтерфейс-перелік-1/жива_сцена_2.js`: портрет, усі вісім кольорів, обхвати */
  ж.профіль = async () => {
    await стор.setInputFiles('#ф-портрет input[type=file]', {name: 'portret.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(path.join(ФОТО, 'ж-07560@natalibolgar.com.jpg'))}); await пауза(3000); await ж.скинути();
    await ж.рядок('Твої кольори'); { const к = ['mid_light', 'warm', 'mid_deep', 'golden', 'none', 'brown', 'mid_lightness', 'soft']; for (let i = 0; i < к.length; i++){ const в = стор.locator('#аркуш select').nth(i);
      for (let с = 0; с < 4; с++){ if (await в.inputValue() === к[i] && /твоє слово/.test(await в.evaluate(е => е.nextElementSibling?.innerText || ''))) break;
        await в.selectOption(к[i]); await стор.waitForFunction(і => /твоє слово/.test(document.querySelectorAll('#аркуш select')[і].nextElementSibling?.innerText || ''), i, {timeout: 90000}).catch(() => {}); await пауза(300); } } } await стор.click('#аркуш-готово'); await пауза(500);
    await ж.рядок('Обхвати'); { const в = [168, 38, 92, 72, 98]; for (let i = 0; i < 5; i++) await стор.locator('#аркуш input').nth(i).fill(String(в[i])); await стор.click('#аркуш-готово'); await пауза(500); }
    await стор.click('[data-ux=pair-profile-done]'); await пауза(1500);
  };
  /* стан, який бачить жінка і який записав застосунок */
  ж.знімокСтану = () => стор.evaluate(() => {
    const к = typeof картаСценаріюЯдраП === 'function' ? картаСценаріюЯдраП() : null;
    const с = typeof ситуаціяЯдраП === 'function' ? ситуаціяЯдраП() : null;
    return {
      екран: Екран.стан.режим + ' / ' + (Екран.стан.сторінка || ''),
      бульбашки: ЧАТ_П.map(р => ({хто: р.хто, текст: String(р.текст || '').slice(0, 900), тема: р.тема || null,
        інструмент: р.інструмент ? JSON.stringify(р.інструмент).slice(0, 600) : null,
        хід: (р.мова_шару || []).map(з => ({потреба: з.потреба, виклик: з.інструмент_виклик, викликів: з.викликів_моделі, види: з.види,
          мс: з.мс, причина: з.причина, не_прийнято: з.не_прийнято, інструмент_ядра: з.інструмент_ядра ? JSON.stringify(з.інструмент_ядра).slice(0, 800) : undefined}))})),
      картка: к ? {рядки: (к.рядки || []).map(р => ({поле: р.поле, назва: р.назва, значення: р.значення, уривок: р.уривок, виведено: р.виведено, джерело: р.джерело, з_чого: р.з_чого})),
        не_записано: к.не_записано, не_прийнято: к.не_прийнято} : null,
      сказала: с ? JSON.stringify(с.сказала).slice(0, 4000) : null,
      виведено: с ? JSON.stringify(с.виведено || null).slice(0, 1500) : null,
      збирання: (() => { try { const з = зрізЗбиранняП(); return {є: з.є, готово: з.готово, успіх: з.успіх, статус: з.статус}; } catch (е) { return String(е); } })(),
      робоча: (document.querySelector('#mirror-work') || document.body).innerText.replace(/\s+/g, ' ').slice(0, 2500),
    };
  });
  ж.здоровя = () => стор.evaluate(здоровя);
  /* її репліка: слова (і фото) у поле, «Надіслати», чекати, доки хід скінчиться */
  ж.сказати = async (текст, {фото = [], чекати = 600000} = {}) => {
    await ж.скинути();
    await ж.шухляда(true);
    if (фото.length){
      await стор.setInputFiles('#чат-фото-вхід', фото.map(ф => ({name: path.basename(ф), mimeType: 'image/jpeg', buffer: fs.readFileSync(path.isAbsolute(ф) ? ф : path.join(ФОТО, ф))})));
      await стор.waitForFunction(() => !Екран.стан.розмова?.читаєФото, null, {timeout: 60000}); await пауза(500);
    }
    const було = await стор.evaluate(() => ЧАТ_П.length);
    /* новий чи відкритий сценарій міняє саму розмову (`ЧАТ_П` іншої довжини): тоді кінець ходу — інша розмова й вільний ввід */
    await стор.evaluate(() => { window.__розмова_до = розмоваЯдраП(); window.__чат_до = ЧАТ_П; });
    await стор.fill('#чат-поле', текст);
    const т0 = Date.now();
    await стор.click('#чат-слати');
    await стор.waitForFunction(н => (ЧАТ_П.length > н + 1 || розмоваЯдраП() !== window.__розмова_до || ЧАТ_П !== window.__чат_до) && !Екран.стан.розмова?.зайнято, було, {timeout: чекати, polling: 1000}).catch(е => console.log('⏱ відповіді нема', String(е).slice(0, 120)));
    await пауза(1500);
    const нові = await стор.evaluate(н => (ЧАТ_П === window.__чат_до ? ЧАТ_П.slice(н) : ЧАТ_П).filter(р => р.хто === 'ші').map(р => ({текст: р.текст, інструмент: р.інструмент || null,
      хід: (р.мова_шару || [])[0] ? {потреба: р.мова_шару[0].потреба, виклик: р.мова_шару[0].інструмент_виклик, викликів: р.мова_шару[0].викликів_моделі, види: р.мова_шару[0].види} : null})), було);
    return {с: Math.round((Date.now() - т0) / 1000), нові};
  };
  /* збирання образів: чекати, доки готово (чи збій) */
  ж.чекатиОбразів = async (чекати = 900000) => {
    const т0 = Date.now();
    await стор.waitForFunction(() => { try { const з = зрізЗбиранняП(); return з.є && з.готово; } catch (_) { return false; } }, null, {timeout: чекати, polling: 2000}).catch(е => console.log('⏱ образів нема', String(е).slice(0, 120)));
    await пауза(3000);
    return Math.round((Date.now() - т0) / 1000);
  };
  ж.закрити = () => S.браузер.close();
  return ж;
}
module.exports = {жінка, пауза, ФОТО};
