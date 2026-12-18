/* Перевірка екрана «очима машини» — функція виконується у сторінці (`стор.evaluate(здоровя)`): горизонтальна прокрутка,
   обрізаний текст, кнопки за краєм вікна, порожні вікна. Повертає короткий об'єкт. */
module.exports = () => {
  const вид = е => { const р = е.getBoundingClientRect(); const ст = getComputedStyle(е);
    return р.width > 1 && р.height > 1 && ст.visibility !== 'hidden' && ст.display !== 'none' && !е.closest('[hidden],[inert]'); };
  const вікно = {w: innerWidth, h: innerHeight};
  const обрізано = [];
  for (const е of document.querySelectorAll('button, a, h1, h2, h3, p, span, label, li, summary, small, b, strong, div')){
    if (!вид(е)) continue;
    const т = (е.innerText || '').trim();
    if (!т || е.children.length > 3) continue;
    const ст = getComputedStyle(е);
    const клип = ст.overflowX === 'hidden' || ст.overflowX === 'clip' || ст.textOverflow === 'ellipsis' || (ст.webkitLineClamp && ст.webkitLineClamp !== 'none');
    if (клип && (е.scrollWidth > е.clientWidth + 2 || е.scrollHeight > е.clientHeight + 2))
      обрізано.push((е.id ? '#' + е.id : е.tagName.toLowerCase() + '.' + String(е.className).slice(0, 25)) + ' «' + т.replace(/\s+/g, ' ').slice(0, 40) + '» ' + е.scrollWidth + '/' + е.clientWidth + ' ' + е.scrollHeight + '/' + е.clientHeight);
  }
  const поза = [];
  for (const е of document.querySelectorAll('button, a[href], input, select, textarea')){
    if (!вид(е)) continue;
    const р = е.getBoundingClientRect();
    if (р.right > вікно.w + 2 || р.left < -2)
      поза.push((е.id ? '#' + е.id : е.tagName.toLowerCase()) + ' «' + (е.innerText || '').slice(0, 25).replace(/\s+/g, ' ') + '» x=' + Math.round(р.left) + '..' + Math.round(р.right));
  }
  const діалогиПорожні = [...document.querySelectorAll('dialog[open]')].filter(д => !(д.innerText || '').trim()).map(д => д.id);
  return {прокруткаВбік: document.documentElement.scrollWidth > вікно.w + 1 ? document.documentElement.scrollWidth + '>' + вікно.w : false,
    обрізано: обрізано.slice(0, 8), заКраєм: поза.slice(0, 8), порожніДіалоги: діалогиПорожні};
};
