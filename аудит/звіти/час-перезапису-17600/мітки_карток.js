'use strict';

const fs = require('node:fs');
const path = require('node:path');

function міткиВБраузері() {
  const кнопкаЗбору = '#mirror-work [data-ux="pair-build"], #зб-зібрати';
  const можнаПоказати = к => к && !к.збій && к.речі?.length > 0;
  const видимий = е => е?.checkVisibility({opacityProperty: true, visibilityProperty: true})
    && е.getClientRects().length > 0;
  const відправити = дані => { void window.міткаКартки17600(дані); };
  let дотик, доЗбору, збір, перша, завершено;
  const руки = new Set();

  function записати(подія, час, поля = {}) {
    відправити({подія, мс_від_дотику: Math.round(час - дотик), ...поля});
  }

  function видимаКартка() {
    const готоваФорма = к => можнаПоказати(к) && збір.картки.includes(к);
    // У типовому вигляді плитки речей належать саме активній картці, а не позиції руки в ЗБ.
    const панель = document.getElementById('mirror-look-sides');
    if (готоваФорма(панель?._card) && видимий(панель.querySelector('[data-ux="pair-piece"]'))) return панель._card;
    // На екрані без «пари» зв'язок іде за позицією в поточному показі П.
    return П?.картки?.find((к, поз) => готоваФорма(к)
      && видимий(document.getElementById(`к-${поз}`)?.querySelector('.список > .річ')));
  }

  function знятиКадр() {
    const t = performance.now();
    if (!збір && ЗБ && ЗБ !== доЗбору) {
      збір = ЗБ;
      записати('початок_збирання', t, {почато_utc: new Date(збір.почато).toISOString()});
    }
    if (збір && ЗБ !== збір) {
      записати('стан_збору_змінився', t);
      return;
    }
    if (збір) {
      if (!перша) {
        перша = видимаКартка();
        if (перша) записати('перша_видима_картка', t, {прогін: П.прогін, рука: перша.рука, речей: перша.речі.length});
      }
      збір.картки.forEach((к, позиція) => {
        if (!к || руки.has(позиція)) return;
        руки.add(позиція);
        записати('кінцевий_стан_руки', t, {позиція, рука: к.рука, речей: к.речі?.length ?? 0,
          стан: можнаПоказати(к) ? 'готова' : к.збій ? 'відмова' : 'без_речей',
          причина: к.збій?.вид ?? null, стадія: к.збій?.частина ?? null});
      });
      if (!завершено && збір.готово) {
        завершено = true;
        записати('збирання_завершено', t, {прогін: П?.прогін ?? null, наявних_рук: руки.size,
          очікуваних_рук: збір.картки.length, рук_з_речами: збір.картки.filter(можнаПоказати).length,
          успіх: !!збір.успіх, код: зрізЗбиранняП().статус.код});
      }
      if (завершено && (перша || !збір.картки.some(можнаПоказати))) return;
    }
    requestAnimationFrame(знятиКадр);
  }

  document.addEventListener('click', подія => {
    const кнопка = подія.target.closest(кнопкаЗбору);
    if (дотик !== undefined || !кнопка || кнопка.disabled || !видимий(кнопка)) return;
    дотик = performance.now();
    доЗбору = ЗБ;
    відправити({подія: 'дотик', мс_від_дотику: 0, utc: new Date().toISOString()});
    requestAnimationFrame(знятиКадр);
  }, {capture: true});
}

// NODE_OPTIONS також діє на проксі й допоміжні процеси записувача. Прилад потрібен лише стенду.
if (path.basename(process.argv[1] || '') === 'рв6_стенд.js') {
  const часи = require(path.resolve(path.dirname(process.argv[1]), 'часи_збору.js'));
  const обгорнути = часи.обгорнути;
  часи.обгорнути = async стор => {
    await обгорнути(стор);
    const тека = process.env.ZNIMKY;
    if (!тека) throw new Error('Для міток карток потрібна тека ZNIMKY');
    fs.mkdirSync(тека, {recursive: true});
    const вихід = path.join(тека, 'мітки_карток.jsonl');
    fs.writeFileSync(вихід, '');
    await стор.exposeFunction('міткаКартки17600', мітка => fs.appendFileSync(вихід, JSON.stringify(мітка) + '\n'));
    await стор.evaluate(міткиВБраузері);
  };
}

module.exports = {міткиВБраузері};
