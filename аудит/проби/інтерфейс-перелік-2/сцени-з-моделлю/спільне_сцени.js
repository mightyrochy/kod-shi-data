/* Спільні кроки живих сцен «Інтерфейс-доказ-з-моделлю»: профіль із каталожних кадрів, чат, знімок + текст екрана. Коду продукту не міняє. */
const fs = require('fs'), path = require('path');
const {відкрити, адреса, знімок, БАЗА, ТЕКА_ЗНІМКІВ} = require('./спільне.js');
const здоровя = require('./здоровя.js');
const ФОТО = path.resolve(__dirname, '../../../../джерела/аудит/фото_v2');
const кадр = н => ({name: 'kadr.jpg', mimeType: 'image/jpeg', buffer: fs.readFileSync(path.join(ФОТО, н))});
const КАДРИ = {портрет: 'ж-01223@stolyarchuk.com.ua.jpg', зріст: 'ж-07190@maxa.ua.jpg', вбрання: 'ж-04753@wearme.ua.jpg'};
const пауза = мс => new Promise(р => setTimeout(р, мс));
const t0 = Date.now(), с = () => Math.round((Date.now() - t0) / 1000);
function сцена(розмір, суф, рез){
  const S = {};
  S.старт = async () => {
    Object.assign(S, await відкрити(розмір, {живий: true}));
    S.стор.setDefaultTimeout(30000);
    await S.стор.goto(адреса(), {waitUntil: 'load', timeout: 180000});
    await S.стор.waitForFunction(() => typeof Екран !== 'undefined' && !!Екран.стан.запущено, null, {timeout: 180000});
    await S.стор.click('#mirror-intro button').catch(() => {}); await пауза(800);
  };
  S.текст = () => S.стор.evaluate(() => document.body.innerText.replace(/\s+/g, ' '));
  S.робота = () => S.стор.evaluate(() => (document.querySelector('#mirror-work') || document.body).innerText.replace(/\s+/g, ' '));
  S.зн = async ім => { await знімок(S.стор, ім + '_' + суф); return ім + '_' + суф + '.png'; };
  S.крок = async (ід, ф) => { try { const р = await ф(); рез[ід] = Object.assign({ок: true, с: с()}, р || {}); console.log(с(), '✓', ід, JSON.stringify(рез[ід]).slice(0, 300)); }
    catch (е) { рез[ід] = {ок: false, с: с(), помилка: String(е).replace(/\x1b\[[0-9;]*m/g, '').split('\n').slice(0, 3).join(' ⏎ ').slice(0, 400)}; console.log(с(), '✗', ід, рез[ід].помилка); await S.скинути().catch(() => {}); } };
  S.скинути = async () => { for (let i = 0; i < 3; i++){ await S.стор.evaluate(() => { if (Екран.стан.аркуш) закритиАркуш(); document.querySelectorAll('dialog[open]').forEach(д => д.close()); }); await пауза(200); } };
  S.рядок = async р => { await S.стор.locator('#mirror-work button', {hasText: р}).first().click(); await пауза(700); };
  S.профіль = async ({зріст = true} = {}) => {
    const {стор} = S;
    await стор.setInputFiles('#ф-портрет input[type=file]', кадр(КАДРИ.портрет));
    await стор.waitForFunction(() => /кольори\s+зчитано\s+з\s+портрета/i.test(document.body.innerText), null, {timeout: 240000});
    await S.зн('01_портрет_кольори_зчитано');
    if (зріст){ await стор.setInputFiles('#ф-зріст input[type=file]', кадр(КАДРИ.зріст)).catch(async () => { await стор.locator('input[type=file]').nth(1).setInputFiles(кадр(КАДРИ.зріст)); }); await пауза(3000); await S.скинути(); }
    await S.рядок('Обхвати'); { const в = [168, 38, 92, 72, 98]; for (let i = 0; i < 5; i++) await стор.locator('#аркуш input').nth(i).fill(String(в[i])); await стор.click('#аркуш-готово'); await пауза(500); }
  };
  S.чат = async (слова, {макс = 240, ім} = {}) => {
    const {стор} = S;
    const до = await S.текст();
    await стор.fill('#чат-поле', слова); await пауза(300); await стор.click('#чат-слати');
    const т1 = Date.now(); let ост = '', кадри = [];
    for (let i = 0; i < макс / 3; i++){ await пауза(3000); const т = await S.текст(); const думає = /Думаю|Люстерко думає|Дивлюсь|Читаю…/.test(т);
      if (т !== ост){ ост = т; кадри.push({с: Math.round((Date.now() - т1) / 1000), думає}); }
      if (!думає && Date.now() - т1 > 6000) break; }
    await пауза(1500);
    const після = await S.текст();
    await S.зн(ім || ('чат_' + слова.slice(0, 12).replace(/\W+/g, '_')));
    return {слова, секунд: Math.round((Date.now() - т1) / 1000), текстПісля: після.slice(0, 1800)};
  };
  S.закрити = async () => { if (process.env.STAN) await S.ctx.storageState({path: process.env.STAN, indexedDB: true}).catch(е => console.log('стан не збережено', String(е).slice(0, 200))); fs.writeFileSync(path.join(__dirname, 'записи', (process.env.SCENE || 'сцена') + '_результати.json'), JSON.stringify({консоль: S.консоль, зовнішні: S.зовнішні.slice(0, 20), рез}, null, 1)); await S.браузер.close(); };
  return S;
}
module.exports = {сцена, пауза, кадр, КАДРИ, с, здоровя};
