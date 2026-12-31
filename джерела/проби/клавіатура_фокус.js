/** Кнопка, натиснута з клавіатури, гасне чи зникає — фокус лишається на екрані (#7774). */
module.exports = async ({сторінка, чекатиСтарт, чекатиНа, тест}) => {
  const {w, d, помилки} = сторінка({url: 'https://mightyrochy.github.io/kod-shi-data/', фід: ''});
  /* jsdom не верстає: видиме — те, що не під `hidden` */
  w.Element.prototype.getClientRects = function(){ return this.closest('[hidden]') ? [] : [{}]; };
  try {
    w.eval('підняти_міст_показу = async () => {};');
    await чекатиСтарт(w);
    w.eval("П = {прогін:'клавіатура-7774', картки:[1,2].map(рука => ({рука, речі:[{id:'р'+рука, назва:'Сукня', слот:'сукня'}]}))};"
      + " рендер(false); MirrorRoom.route('образи');");
    const далі = d.getElementById('пж-далі'), назад = d.getElementById('пж-назад');
    await чекатиНа(() => !далі.closest('[hidden]') && !далі.disabled, 'пейджер двох образів');
    далі.focus();
    далі.click();   /* Enter і пробіл дають click із detail 0 */
    await чекатиНа(() => d.activeElement === назад, 'фокус із погаслої «далі»', 10000).catch(() => {});
    тест('Пейджер на краю: фокус переходить на сусідню кнопку, а не губиться',
      далі.disabled && d.activeElement === назад, d.activeElement?.outerHTML.slice(0, 120));
    назад.dispatchEvent(new w.MouseEvent('click', {bubbles: true, detail: 1}));
    /* браузер сам знімає фокус із погаслої кнопки; jsdom — ні, і `blur()` на погаслій у нього нічого не робить */
    const тимчасова = d.body.appendChild(d.createElement('button'));
    тимчасова.focus(); тимчасова.blur(); тимчасова.remove();
    /* таймер, заведений пізніше й довший за обидва відкладені повернення, спрацьовує після них і під навантаженням */
    await new Promise(готово => w.setTimeout(готово, 1800));
    тест('Після натиску мишею фокус не перескакує — ні одразу, ні від давнішої дії клавіатурою',
      назад.disabled && !далі.disabled && d.activeElement === d.body, d.activeElement?.id);
    тест('Фокус після пейджера без винятків', помилки.length === 0, помилки);
  } finally { w.close(); }
};
