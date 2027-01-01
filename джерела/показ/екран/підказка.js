/* Підказка належить останній репліці. До дотику вона лише напис у порожньому полі.
   Приклад форми ніколи не стає відповіддю людини. */
const підказкаПоляП = (() => {
  const ключ = 'mirror.reply-hint.seen';
  const поля = new WeakMap();
  const перші = ['Завтра конференція. Хочу виглядати впевнено.', 'Що вдягти на прогулянку?', 'Допоможи зібрати образ на роботу.'];
  const початок = ['Як ти можеш мені допомогти?', 'Можна без імені?', 'Почнімо з нагоди.'];
  let номер = Date.now() % перші.length, пояснюємо = true;
  try { пояснюємо = !localStorage.getItem(ключ); } catch {}

  // Порожнє місце праворуч і нижче напису залишаємо для початку власної відповіді.
  // У textarea немає вузла для виміру рядків. Міряємо їх лише в мить дотику.
  function наНаписі(поле, подія){
    if (!подія.detail) return true; // активація без вказівника
    const рамка = поле.getBoundingClientRect(), стиль = getComputedStyle(поле);
    const копія = document.createElement('div'), рядки = document.createElement('span');
    Object.assign(копія.style, {
      position:'fixed', visibility:'hidden', pointerEvents:'none', boxSizing:'border-box',
      left:рамка.left + поле.clientLeft + 'px', top:рамка.top + поле.clientTop - поле.scrollTop + 'px',
      width:поле.clientWidth + 'px', padding:стиль.padding, font:стиль.font,
      lineHeight:стиль.lineHeight, letterSpacing:стиль.letterSpacing, whiteSpace:'pre-wrap', overflowWrap:'break-word'
    });
    рядки.textContent = поле.placeholder;
    копія.append(рядки);
    document.body.append(копія);
    const тут = Array.from(рядки.getClientRects()).some(р =>
      подія.clientX >= р.left - 5 && подія.clientX <= р.right + 5 &&
      подія.clientY >= р.top - 5 && подія.clientY <= р.bottom + 5);
    копія.remove();
    return тут;
  }

  function привʼязати(поле){
    const напис = document.createElement('small');
    напис.id = поле.id + '-порада';
    напис.className = 'порада-поля';
    напис.hidden = true;
    напис.textContent = 'Торкнись підказки або натисни Tab, щоб підставити текст';
    поле.parentElement.after(напис);
    const стан = {напис};
    поля.set(поле, стан);
    const сховати = () => {
      напис.hidden = true;
      поле.removeAttribute('aria-describedby');
      if (пояснюємо && стан.слова){
        пояснюємо = false;
        try { localStorage.setItem(ключ, '1'); } catch {}
      }
    };
    function прийняти(подія){
      if (!стан.слова || поле.value || поле.disabled || поле.readOnly || подія.isComposing || подія.defaultPrevented) return;
      if (подія.type === 'keydown' && (подія.key !== 'Tab' || подія.shiftKey || подія.ctrlKey || подія.metaKey || подія.altKey)) return;
      if (подія.type === 'click' && !наНаписі(поле, подія)) return;
      подія.preventDefault();
      поле.value = стан.слова;
      поле.focus();
      поле.setSelectionRange(поле.value.length, поле.value.length);
      поле.dispatchEvent(new Event('input', {bubbles:true}));
    }
    поле.addEventListener('input', () => { if (поле.value) сховати(); });
    поле.addEventListener('click', прийняти);
    поле.addEventListener('keydown', прийняти);
    return стан;
  }

  return (поле, остання, перша, запасний, зайнято) => {
    const стан = поля.get(поле) || привʼязати(поле);
    const знайомство = поле.id === 'знай-поле';
    if (перша && !стан.перша) стан.початок = (знайомство ? початок : перші)[номер++ % перші.length];
    стан.перша = перша;
    const відповідь = остання?.хто === 'ші' && !остання.пишеться && !остання.обірвано && остання.текст && остання.hint;
    const текст = зайнято ? '' : перша ? стан.початок : typeof відповідь === 'string' ? відповідь.trim() : '';
    const коротка = текст.length <= 72 && !/[\r\n<>]/.test(текст) ? текст : '';
    const приклад = !перша && (/^(~|напр\.)/iu.test(коротка) || /[0-9₴$€]/.test(коротка)
      || знайомство && ['name','size'].includes(остання?.тема));
    стан.слова = приклад ? '' : коротка;
    const напис = коротка && приклад ? 'Напр., ' + коротка.replace(/^(~|напр\.,?)\s*/iu, '') : коротка || запасний;
    if (поле.placeholder !== напис){
      поле.placeholder = напис;
      if (!поле.value) ростиПоле(поле);
    }
    поле.toggleAttribute('data-hint', !!стан.слова);
    стан.напис.hidden = !пояснюємо || !!поле.value || !стан.слова;
    if (стан.напис.hidden) поле.removeAttribute('aria-describedby');
    else поле.setAttribute('aria-describedby', стан.напис.id);
  };
})();
