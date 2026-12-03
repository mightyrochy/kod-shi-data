// Крок 4 наряду «Ядро-вантаж-усе-що-виконує»: опис образу без фото речей (руки 3–4) видно на зібраній сторінці.
// Запуск: NODE_PATH=джерела/node_modules node аудит/проби/ядро-вантаж-крок4/опис_без_фото.js <index.html> <знімок.png>
// Сторінка — вантаж CI («збірка показу») цього PR; Chromium 390×844; дані — записані картки, як у тесті показу.
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [сторінка, знімок] = process.argv.slice(2);
  const б = await chromium.launch();
  const к = await б.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, locale: 'uk-UA' });
  const с = await к.newPage();
  const помилки = [];
  с.on('pageerror', е => помилки.push(String(е)));
  await с.goto('file://' + require('path').resolve(сторінка), { waitUntil: 'load' });
  await с.waitForFunction(() => typeof рендер === 'function', null, { timeout: 120000 });
  await с.waitForFunction(() => !document.getElementById('mirror-intro')?.open, null, { timeout: 30000 });
  const картки = [
    { рука: 3, опис: 'Сукня з жакетом для театру.', мітки: [], знахідки: [], питання: [], речі: [{ id: 'в-1', назва: 'Сукня', слот: 'сукня' }] },
    { рука: 1, опис: 'Образ із речей каталогу.', мітки: [], знахідки: [], питання: [],
      речі: [{ id: 'ж-1', назва: 'Сукня', слот: 'сукня', фото: 'data:image/gif;base64,R0lGODlhAQABAIAAAAUEBAAAACwAAAAAAQABAAACAkQBADs=' }] }];
  const р = await с.evaluate(async (картки) => {
    (0, eval)("режим('образи')");
    (0, eval)('П = ' + JSON.stringify({ в: 'ПОКАЗ-V1', прогін: 'пр-ядро-вантаж', картки }) + '; рендер()');
    await new Promise(д => setTimeout(д, 500));
    document.documentElement.setAttribute('data-pair-looks', 'product');
    const видно = в => !!в && getComputedStyle(в).display !== 'none' && в.getBoundingClientRect().height > 0;
    const т = document.getElementById('к-0')?.querySelector('.текст-образу');
    const п = document.getElementById('к-1')?.querySelector('.колаж-поле');
    document.getElementById('к-0')?.scrollIntoView();
    return { опис_видно: видно(т), опис_текст: т && т.textContent.trim(),
             колаж_плитки_видно: видно(п), правило_has: CSS.supports('selector(:has(*))') };
  }, картки);
  await с.waitForTimeout(300);
  await с.screenshot({ path: знімок });
  console.log(JSON.stringify({ ...р, помилки_сторінки: помилки }));
  await б.close();
  if (!р.опис_видно || р.колаж_плитки_видно || помилки.length) process.exit(1);
  console.log('опис видно');
})();
