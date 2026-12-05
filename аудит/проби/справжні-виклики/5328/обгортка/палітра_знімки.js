// Попередне завантаження для обгортки: знімки екрана палітри 390×844 ДО (перед першим «слати») і ПІСЛЯ (перед закриттям).
// Стенд і код продукту не міняє: лише додає знімки поза його ходом; стан сторінки відновлює.
const fs = require('fs'), path = require('path');
const dir = process.env.PAL_DIR;
if (dir) {
  const pw = require('playwright');
  const orig = pw.chromium.launch.bind(pw.chromium);
  const знімок = async (стор, ім) => {
    try {
      fs.mkdirSync(dir, { recursive: true });
      const було = await стор.evaluate(() => Екран.стан.режим);
      await стор.evaluate(() => режим('палітра'));
      await стор.waitForTimeout(1500);
      const стан = await стор.evaluate(() => ({
        режим: Екран.стан.режим, вибір: JSON.parse(JSON.stringify(ВИБІР.вибір_кольору || null)), смуга: ВИБІР.смуга,
        є_палітра: !!ПАЛІТРА, позначені: [...document.querySelectorAll('#е-палітра .чип.обране, #е-палітра .чип.вибраний, #е-палітра .чип[aria-pressed="true"]')].map(ч => ч.textContent.trim()),
        текст: (document.getElementById('е-палітра') || {}).innerText || '' }));
      await стор.screenshot({ path: path.join(dir, ім + '.png'), fullPage: false });
      fs.writeFileSync(path.join(dir, ім + '.json'), JSON.stringify(стан, null, 1), 'utf8');
      if (було && було !== 'палітра') await стор.evaluate(р => режим(р), було);
    } catch (e) { fs.writeFileSync(path.join(dir, ім + '.помилка.txt'), String(e), 'utf8'); }
  };
  pw.chromium.launch = async (...a) => {
    const браузер = await orig(...a);
    const nc = браузер.newContext.bind(браузер);
    браузер.newContext = async (...b) => {
      const к = await nc(...b);
      const np = к.newPage.bind(к);
      к.newPage = async (...c) => {
        const стор = await np(...c);
        let було = false;
        const fill = стор.fill.bind(стор);
        стор.fill = async (сел, ...r) => {
          if (!було && сел === '#чат-поле' && process.env.PAL_DO === '1') { було = true; await знімок(стор, 'палітра_ДО'); }
          return fill(сел, ...r);
        };
        стор.__знімокПісля = () => знімок(стор, 'палітра_ПІСЛЯ');
        браузер.__стор = стор;
        return стор;
      };
      return к;
    };
    const close = браузер.close.bind(браузер);
    браузер.close = async (...r) => { if (браузер.__стор) await браузер.__стор.__знімокПісля(); return close(...r); };
    return браузер;
  };
}
