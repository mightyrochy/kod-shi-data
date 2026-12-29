/* ── ЕКРАН: МІСТ І НОВА ЗБІРКА ─────────────────────────────────────────────
   Те, що жінка бачить від моста й збірки, а не від режиму: смужка «Є новіша версія Люстерка» й подія підйому
   середовища розрахунків (рядок про неї малює екран палітри в `пал-стан`, `екран/палітра.js`).
   СТАН ЕКРАНА: `нова_збірка` — прапорець «є новіша»: логіка прочитала штамп (`перевіритиНовішуЗбірку()`,
   `воркер_міст.js`) і кличе `показатиНовуЗбірку()`; `підйом_мосту` — зріз логіки (`зрізПідйомуМостуП()`): код кроку,
   секунди, файли, байти й лічильник подій; логіка кличе `показатиПідйомМосту()` після кожного запису. */
Екран.змінити({нова_збірка: false, підйом_мосту: зрізПідйомуМостуП()});
function показатиНовуЗбірку(){ Екран.змінити({нова_збірка: true}); }
function показатиПідйомМосту(){ Екран.оновити({підйом_мосту: зрізПідйомуМостуП()}); }

/* ── НОВА ЗБІРКА ── Перевірку просить екран: при відкритті й коли вкладка знову видима. Смужка з'являється, коли
   новіша збірка є Й екран уже виконує дотики (`вхід`): до першого входу в режим «Оновити» нічого б не зробила. */
Екран.малювач('нова-збірка', ['нова_збірка', 'вхід'], с => {
  const е = $('нова-версія'); if (е) е.hidden = !(с.нова_збірка && Number(с.вхід) > 0);
});
/* Каталогу цієї сторінки на сайті вже нема. Поки вона нічого не пише й відповіді не чекає, нова сторінка відкривається
   сама; інакше — смужка: її слів перезавантаження не стирає. */
function замінитиЗастарілуСторінку(){
  перевіритиНовішуЗбірку();
  if (!$('чат-поле').value.trim() && !ФОТО_ВКЛАДЕНІ_П.length && !СТАН_РОЗМОВИ_П.хід) відкритиНовуСторінкуП();
}
Екран.дія('оновити-збірку', () => перейтиНаНовішуЗбіркуП());
Екран.слухати({'нова-версія-кн': 'оновити-збірку'});
перевіритиНовішуЗбірку();
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') перевіритиНовішуЗбірку();
});

/* ── ПИТАННЯ ПРО АДРЕСУ МОСТА ── Посилання принесло адресу моста, якої сторінка ще не знає: жінка каже «так» чи
   «ні» у вікні над усім. Логіка (`підтвердитиАдресуМостаП`, `міст.js`) питає на ім'я й дістає її відповідь;
   вузлів вона не знає. Esc — «ні». */
function запитатиПроАдресуМоста(адреса){
  return new Promise(завершити => {
    const в = document.createElement('dialog');
    в.setAttribute('aria-labelledby', 'міст-питання');
    в.style.cssText = 'max-width:min(34rem,calc(100% - 2rem));border:0;border-radius:18px;padding:24px;color:var(--чорнило,inherit);background:var(--полотно,#fff);box-shadow:0 18px 60px #0008';
    const з = document.createElement('h2'); з.id = 'міст-питання'; з.textContent = 'Використовувати цю адресу?';
    const п = document.createElement('p'); текстЖінціП(п, підписЗНазвоюП(['Адреса: ', {назва: адреса}]));
    п.style.cssText = 'overflow-wrap:anywhere;line-height:1.5';
    const д = document.createElement('div'); д.style.cssText = 'display:flex;justify-content:flex-end;gap:10px;flex-wrap:wrap;margin-top:20px';
    const ні = document.createElement('button'); ні.type = 'button'; ні.textContent = 'Ні';
    const так = document.createElement('button'); так.type = 'button'; так.textContent = 'Так, використовувати';
    const відповісти = значення => { в.close(); в.remove(); завершити(значення); };
    ні.onclick = () => відповісти(false); так.onclick = () => відповісти(true);
    в.oncancel = подія => { подія.preventDefault(); відповісти(false); };
    д.append(ні, так); в.append(з, п, д); document.body.appendChild(в); в.showModal();
  });
}

function внутрішняАдресаП(імʼя){
  return !!document.getElementById(імʼя) || !!document.getElementsByName(імʼя).length;
}

/* Верхній діалог не підміняє аркуш профілю чи картку, з якої почато дію. */
function вікноДоступуП(стан, код, перевірити){
  return new Promise(завершити => {
    const в = document.createElement('dialog');
    в.id = 'міст-доступ'; в.className = 'studio-sheet';
    в.setAttribute('aria-labelledby', 'доступ-назва');
    в.setAttribute('aria-describedby', 'доступ-стан');
    const провайдер = стан === 'провайдер' || стан === 'claude';
    const пояснення = {
      порожньо:'Введи код із посилання на Люстерко, щоб продовжити.',
      хибний:'Код не підійшов. Перевір його або введи інший.',
      неперевірено:'Не вдалося перевірити код. Спробуй ще раз за мить.',
      провайдер:ШАБЛОНИ_ЗБОЮ_П.model_provider,
      claude:'Claude не прийняв запит із цієї мережі. Причина не в коді доступу. Якщо користуєшся VPN, вимкни його й повтори спробу.',
    };
    в.innerHTML = '<div class="studio-sheet-head"><h2 id="доступ-назва">Стилістка</h2>'
      + '<button type="button" aria-label="Закрити">×</button></div>'
      + '<form><p id="доступ-стан" role="status"></p>'
      + (провайдер ? '' : '<label>Код доступу<input type="password" name="token" autocomplete="off" required maxlength="240"></label>')
      + '<button class="studio-primary" type="submit">' + (провайдер ? 'Повторити' : 'Застосувати') + '</button></form>';
    const форма = в.querySelector('form'), поле = форма.querySelector('input');
    const напис = форма.querySelector('p'), кнопка = форма.querySelector('button');
    напис.textContent = пояснення[стан];
    if (поле && стан === 'неперевірено') поле.value = код;
    function закрити(згода){
      if (!в.open) return;
      в.close(); в.remove(); завершити(згода);
    }
    в.querySelector('button').onclick = ()=>закрити(false);
    в.onkeydown = е => е.stopPropagation();
    в.oncancel = е => { е.preventDefault(); закрити(false); };
    форма.onsubmit = async е => {
      е.preventDefault();
      if (кнопка.disabled) return;
      if (провайдер){ закрити(true); return; }
      кнопка.disabled = поле.readOnly = true;
      напис.textContent = 'Перевіряю код…';
      const відповідь = await перевірити(поле.value.trim(), ()=>в.open);
      if (відповідь === 'прийнято' || відповідь === 'скасовано'){ закрити(відповідь === 'прийнято'); return; }
      кнопка.disabled = поле.readOnly = false;
      напис.textContent = пояснення[відповідь];
      поле.focus(); поле.select();
    };
    document.body.append(в); в.showModal(); (поле || кнопка).focus();
  });
}

/* Уведений код не потрапляє в адресу, а старий після перезавантаження не проситься знову. */
function прибратиКодЗПосиланняП(){
  const у = new URL(location.href);
  const п = new URLSearchParams(у.hash.includes('=') ? у.hash.slice(1) : '');
  for (const ключ of ['т','t','token']) п.delete(ключ);
  у.hash = п.toString();
  history.replaceState(history.state, '', у);
}
