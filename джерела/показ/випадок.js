/* ── ЕКРАН ВИПАДКУ Й ПАКЕТ ВХІД-V1 ────────────────────────────────────────
   Таблиці нагод/місць/кодів — НЕ копія, а вивід `pipeline.довідник()`, який
   збирач підставляє сюди на місце плейсхолдера (Т-08 крок 3, Н-outfit-2-093).
   Доти тут стояв рукописний літерал, і він розійшовся з кодом на шести межах:
   жінка читала «Візьмемо: ошатність — …» з копії, а суд ішов за `outfit`.
   Тепер (наряд 3.7) смуги — лише щаблі драбини `формальність.ДРАБИНА`, слова —
   `pipeline.ДОВІДНИК_ПІДПИСИ`. Плитки, списки й слово ошатності беруть лише
   рядки з `плитка: true` (зріз для людини); повний перелік ключів лишається в
   таблиці, бо паспорт із чату може принести будь-який із них, і `знайти`
   мусить його впізнати. Вільні слова не тлумачаться тут: їх зводить у ключі
   ші у виклику 0 за тим самим довідником. */


function людяно(к){ return String(к||'').replace(/_/g,' '); }
/* Нагоди — плитки, не список: сім основних напрямків і «Інше» (НГ-5, власник 28.09 і 02.10:
   плитки — швидкий допоміжний вхід, «не мають бути громіздкими»); решту нагод — весілля,
   траур, церкву… — приносить розмова. Значки весілля й трауру лишаються для підсумку
   сценарію, коли таку нагоду поставила розмова. */
const ІКОНИ_НАГОД = ДОВІДНИК.показ.ІКОНИ_НАГОД;
/* «Інше» списку нагод «Оціни» — не ключ довідника: нагоду каже її слово в «Що хочеш знати?» (НГ-5) */
const ІНШЕ_ОЦІНКИ_П = 'інше';
const ОПАДИ = ДОВІДНИК.показ.плитки_опадів;
/* ВІДЧУТТЯ ПОГОДИ БЕЗ ГРАДУСІВ. З ПОГОДИ «надворі мороз» стає `погода_відчуття: frost` без
   числа (`смуга_погоди` — None), а рядок «Коли й погода» читав лише поле градусів — типові +18 °C — і казав жінці
   протилежне її словам. Коди — `внутрішня_мова.ТАБЛИЦЯ["weather_feel"]`; підписи — сталі, як у плиток опадів. */
const ВІДЧУТТЯ_П = {deep_frost: 'сильний мороз', frost: 'мороз', cold: 'холодно', cool: 'прохолодно',
                    mild: 'помірно тепло', warm: 'тепло', hot: 'спекотно'};
function ключВідчуттяП(){
  const ключ = полеВипадкуП('сц-смуга');
  return ВІДЧУТТЯ_П[ключ] ? ключ : null;
}
function відчуттяКарткиП(){ return ВІДЧУТТЯ_П[ключВідчуттяП()] || null; }
/* Повторний дотик по обраному відчуттю прибирає його із Ситуації. */
function обратиВідчуттяП(ключ){
  const нове = (ключВідчуттяП() === ключ) ? '' : ключ;
  записатиПолеВипадкуП('сц-смуга', нове); рукаТоркнуласьП('сц-смуга');
  поляЗміненоП(); зберегтиВипадок();
  return нове;
}
/* «ХАЙ ОБЕРЕ СТИЛІСТКА» — СВІДОМИЙ ВИБІР, А НЕ ПОРОЖНЕЧА.
   Слова — ті самі, що на екрані палітри (аудит/ПРОДУКТ.md п.7: слова «ші» в текстах для
   людини нема). Різниця з палітрою одна й навмисна: там чип стоїть підсвіченим, коли
   вибору НЕМА, а тут ключ лягає в поле випадку й переживає повернення на екран — бо
   «я віддала це коду» і «я сюди не дійшла» мають виглядати по-різному. У міст ключ не
   їде ніколи: паспорт знає «невідомо», і саме його код і дістає. */
const СТИЛІСТКА_КЛЮЧ = 'стилістка', СТИЛІСТКА_СЛОВО = 'хай обере стилістка';
/* Рівні макіяжу — слова K-CLR-03 («помітний макіяж = +1 крок контрасту біля обличчя»)
   і R-MUA-04 («яскравий» уже тримає фокус на обличчі). Ключі читає `face_contrast`;
   `стилістка` ключем рівня НЕ Є і до `зібратиВхід` не доходить. */
const МАКІЯЖ = [...ДОВІДНИК.плитки_поради.makeup, [СТИЛІСТКА_КЛЮЧ, СТИЛІСТКА_СЛОВО, null]];
/* СТАНИ ПОЛЯ ГУБ — ЇХ ТРИ, І ВСІ ТРИ В ОДНОМУ `сц-губи-обрано`:
   '' — вона сюди не дійшла; `СТИЛІСТКА_КЛЮЧ` — свідомо віддала рішення коду;
   `ГУБИ_НАЗВАНО_П` — назвала відтінок (зі сходинки або своїм вибором кольору).
   КОДУ перші два стани дають те саме: `зібратиВхід` кольору не шле, і важіль
   K-CLR-03 бере крок контрасту сталим — поведінка не змінилась. ЖІНЦІ вони
   різні: показ памʼятає вибір, і рядок картки називає його словом. */
const ГУБИ_НАЗВАНО_П = '1';
const губиСтанП = ()=> (полеВипадкуП('сц-губи-обрано') || '');
const губиНазваноП = ()=> губиСтанП() === ГУБИ_НАЗВАНО_П;
/* ПРИКРАСИ З ЦИМ ОБРАЗОМ — шість слів рядка «Прикраси». Перші п'ять мусять збігатися з
   `паспорт_нагоди.ПРИКРАСИ_БАЖАННЯ` (мінус «інші»: це залишковий клас для слів РОЗМОВИ,
   рукою його не обирають — «без металу» рука каже словами «перли» або «етно»); слово,
   якого нема в тому переліку, `паспорт_нагоди` мовчки викине, і рядок перестане бути
   полем, лишившись на екрані. Шостий — свідоме «хай обере стилістка». */
/* МЕТА ОБРАЗУ — ДВІ ОСІ (рішення власника «3б»). Ключі — коди паспорта (`паспорт_нагоди`:
   «мета» — вісь уваги, «мета_важливо», «мета_зони»), слова й ноти — сталі написи показу. Нота каже, що плитка
   справді міняє (правило з входом у доборі чи суді, п.4). Доти — чотири плитки одним вибором: «Щоб личило» стало
   «Звично», «Не привертати уваги» — «Тихо», «Щоб дивились» — «Помітно», «Здаватись вищою» — «Довша лінія». */
const МЕТА_П = ДОВІДНИК.плитки_поради.goal;
const МЕТА_ВАЖЛИВО_П = ДОВІДНИК.плитки_поради.goal_extra;
const МЕТА_ЗОНИ_КЛЮЧ_П = 'зони', МЕТА_ЗОНИ_СЛОВО_П = 'Відвести погляд від…';
/* Зони — слова переліку `goal_zone`; родовий відмінок для рядка картки, називний — для чипа (сталі написи). */
const МЕТА_ЗОНИ_П = ДОВІДНИК.показ.зони_родовий;
const МЕТА_ЗОНИ_ЧИП_П = ДОВІДНИК.показ.зони_чипи;
function списокПоляП(ід){ return String(полеВипадкуП(ід) || '').split(',').map(x=>x.trim()).filter(Boolean); }
function метаСловомП(){
  const ч = [], у = (МЕТА_П.find(([к])=>к === полеВипадкуП('сц-мета')) || [])[1];
  if (у) ч.push(у);
  списокПоляП('сц-мета-важливо').forEach(к=>{ const с = (МЕТА_ВАЖЛИВО_П.find(([кк])=>кк === к) || [])[1];
    if (с) ч.push(ч.length ? с.toLowerCase() : с); });
  const з = списокПоляП('сц-мета-зони').map(з=>МЕТА_ЗОНИ_П[з]).filter(Boolean);
  if (з.length) ч.push((ч.length ? 'відвести' : 'Відвести') + ' погляд від ' + з.join(' і '));
  return ч.join(' · ');
}
const ПРИКРАСИ_П = [...ДОВІДНИК.плитки_поради.jewelry, [СТИЛІСТКА_КЛЮЧ, СТИЛІСТКА_СЛОВО, null]];
/* ЗОНИ ВЕТО — ЧИПИ, А НЕ ЛИШЕ СЛОВА (Т-09). Словник закритий і мусить збігатися з
   `pipeline.ЗОНИ_ВЕТО`: чип, якого нема в тому списку, `bridge._застосувати_паспорт`
   мовчки викине, і межа перестане бути межею, лишившись на екрані. Гейт §126 звіряє
   ці два списки, бо вони написані різними мовами в різних файлах. */
const ЗОНИ_ВЕТО_П = ДОВІДНИК.показ.ЗОНИ_ВЕТО_П;
/* ЗОНА ЛЮДСЬКОЮ ФРАЗОЮ. Плитка більше не
   зветься «Не відкривати», а «Не хочу» — і під цією назвою голе слово читається
   навиворіт: «Не хочу: ноги». Зона — це не частина тіла, від якої вона
   відмовляється, а ВІДКРИТА частина тіла. Той самий зворот уже пише рядок над
   образами («не відкриваємо ноги»), тут він просто іменником.
   КЛЮЧ НЕ МІНЯЄТЬСЯ: у `сц-вето-зони` й у паспорті лежить те саме слово, що й
   доти, — міняється лише те, що бачить жінка. */
const ЗОНА_ЛЮДИНІ_П = ДОВІДНИК.показ.зони_вето_підписи;
const зонаЛюдині = з => ЗОНА_ЛЮДИНІ_П[з] || з;
function зониВето(){
  return (полеВипадкуП('сц-вето-зони')||'').split(',').map(з=>з.trim()).filter(Boolean);
}

/* Стрічка розмови одна для всіх екранів. */
const ЧАТ_ЛІМІТ_П = 1e9; /* чат — головний вхід, без ліміту реплік */
let ЧАТ_П = [];                    // [{хто:'людина'|'ші', текст, тема:'сценарій'|'довідка', голосом?}] — одна стрічка
/* ЧИ ЦЮ РЕПЛІКУ НАДИКТОВАНО. Прапорець ставить голос, знімає
   порожнє поле: продиктоване й стерте рукою — це вже не диктування. У журнал
   він їде на САМІЙ репліці (`чат`), а не колонкою: надиктувати можна одну з трьох. */
let ЧАТ_ГОЛОСОМ_П = false;
let ВИПАДОК_ПІДТВЕРДЖЕНО_П = false;
const ФОТО_Є = {портрет:false, зріст:false}; let ЗМІНА_ФОТО_П = 0;   // що лежить у слотах — для рядка стану ші
const темаРепліки = р => (р && р.тема) || 'сценарій';

/* Історія для діалогу охоплює всі екрани поточного сценарію. Картка дії — частина відповіді.
   Передаємо лише показаний результат, без журналів, адрес, байтів фото і внутрішніх записів покупки. */
function історіяДіалогуП(стрічка, поточна){
  return стрічка.filter(р => р.хто === 'людина' || р.хто === 'ші').map(р => {
    const текст = String(р.текст || (р.фото?.length ? ПИТАННЯ_ФОТО_П : ''));
    const хід = {хто: р.хто === 'людина' ? 'вона' : 'стилістка', текст};
    if (р !== поточна && темаРепліки(р) === 'довідка') хід.довідка = true;
    if (р.фото?.length) хід.фото = р.фото.map(ф => ф.ід);
    const д = р.інструмент;
    if (р.хто === 'ші' && д?.tool){
      хід.результат = {tool: д.tool, done: д.done === true};
      if (д.чекає_підтвердження) хід.результат.awaiting_confirmation = true;
      if (д.name) хід.результат.name = д.name;
      if (Number.isInteger(д.кількість)) хід.результат.count = д.кількість;
      if (д.варіанти?.length) хід.результат.items = д.варіанти.map(в =>
        ({number: в.номер, name: в.назва, advice: в.підпис, price: в.ціна}));
    }
    return хід;
  }).filter(р => р.текст || р.результат);
}
function людськихРеплікП(){ return ЧАТ_П.filter(р=>р.хто === 'людина').length; }
function реплікиСценарію(){ return ЧАТ_П.filter(р=>темаРепліки(р) === 'сценарій'); }

/* ── ФОТО РЕЧІ В РОЗМОВІ ─────────────────
   «Потрібно в головний діалог додати можливість додавання фото речей. Щоб людина
   могла запитати, чи підійде мені ця річ і з чим її носити.» Фото лежить НА
   ТЕЛЕФОНІ — у самій репліці стрічки, тож його несуть ті самі чернетка й бібліотека
   сценаріїв, що вже несуть розмову (`станСценарію`), і окремого сховища нема.
   Зменшується тим самим `блобВБазу`, що й фото для приміряння (довга сторона 1568,
   JPEG, стеля символів). У модель воно їде лише у виклику: у виклику 0 (стилістка
   бачить річ) і в описі образу; у звіт вердиктів їде лише його ід і розмір. */
let ФОТО_ВКЛАДЕНІ_П = [];          // фото ще не надісланої репліки: [{ід, тип, дані, ширина, висота}]
const ПИТАННЯ_ФОТО_П = 'Чи підійде мені ця річ і з чим її носити?';   // коли вона шле фото без слів
/* мітка нагоди, яку код підставив для речі з фото, — той самий код автора, що `паспорт_основи.ТИПОВА_НАГОДА_РЕЧІ`.
   Доти тут стояло старе слово «типово для речі з фото», а Python пише код `item_default`: жоден читач екрана мітки не
   впізнавав, і «звичайний день» під річ з фото лягав на плитку як її вибір (крок 15420). Жінці мітка не показується —
   її слова на картці `ПРИЧИНА_НАГОДИ_РЕЧІ_П`. */
function фотоРозмовиП(){ return ЧАТ_П.flatMap(р=>(р && р.фото) || []); }
function фотоЗаІдП(ід){ return фотоРозмовиП().find(ф=>ф.ід === ід) || null; }
function фотоТієїРеплікиП(ід){ return ((ЧАТ_П.find(р=>р && (р.фото || []).some(ф=>ф.ід === ід)) || {}).фото) || []; }
/* ЇЇ РІЧ НА КАРТЦІ, В ОПИСІ Й ПРИМІРЯННІ — байти з телефона, з репліки, що принесла
   фото в розмову. ЗВІДКИ — каже викликач: ід «ф1» живе в межах однієї розмови, і в
   новому сценарії «ф1» — вже інше фото. Картка й приміряння читають знімок сценарію
   своїх карток (`фотоКартокП`), збирання — стрічку, з якої воно почалось (`ЗБ.фото_чат`).
   У картку байти не пишуться. */
function фотоВласноїРечіП(ід, чат){
  if (!ід) return null;
  return (чат || ЧАТ_П).flatMap(р=>(р && р.фото) || []).find(ф=>ф && ф.ід === ід && ф.дані) || null;
}
const фотоКартокП = () => ((П || {}).сценарій_знімок || {}).чат || ЧАТ_П;
const урлФотоП = ф => ф ? ('data:' + (ф.тип || 'image/jpeg') + ';base64,' + ф.дані) : '';
const блокФотоП = ф => ({type:'image', source:{type:'base64', media_type: ф.тип || 'image/jpeg', data: ф.дані}});
/* ФОТО ЗАКРІПЛЕНИХ РЕЧЕЙ — ОДНАКОВО ВСІМ ЧОТИРЬОМ РУКАМ (п.6 наряду): руки
   різняться кодом, а не тим, що жінка принесла. Одне фото — одне зображення, навіть коли
   з нього названо кілька речей. Без закріпленої речі — null, і виклик той самий, що доти. */
function наступнийІдФотоП(){
  const н = фотоРозмовиП().concat(ФОТО_ВКЛАДЕНІ_П)
    .map(ф=>parseInt(String(ф.ід || '').replace(/^ф/, ''), 10)).filter(x=>isFinite(x));
  return 'ф' + ((н.length ? Math.max(...н) : 0) + 1);
}
/* Репліка для журналу й звіту: фото — ідентифікатором і розміром, без байтів.
   Звіт копіюють у повідомлення власнику, і мегабайти base64 там — не інформація. */
/* ЧИ РЕПЛІКУ НАДИКТОВАНО. Стоїть в ОБОХ переписувачах репліки —
   журнальному (`реплікаБезБайтівП`) і чернетковому (`реплікаЗФотоП`): власник
   читає позначку у звіті, а жінка не має губити її при перезавантаженні. Ключ
   кладеться, лише коли він правда: `false` у кожній репліці — це шум у звіті,
   який власник читає рядок за рядком. */
const голосомУРепліку = (р, к) => { if (р.голосом) к.голосом = true; return к; };
function реплікаБезБайтівП(р){
  const к = голосомУРепліку(р, {хто: р.хто, текст: р.текст, тема: темаРепліки(р)});
  if ((р.мова_шару || []).length) к.мова_шару = р.мова_шару;   // мовний шар: було → стало
  if (р.опис_фото) к.опис_фото = р.опис_фото;                  // П-1: запит і відповідь «речі з фото»
  if ((р.фото || []).length) к.фото = р.фото.map(ф=>({ід: ф.ід, ширина: ф.ширина, висота: ф.висота}));
  return к;
}
/* Репліка для чернетки й бібліотеки: фото з байтами — інакше після перезавантаження
   мініатюри й річ для виміру зникли б. */
function реплікаЗФотоП(р){
  const к = голосомУРепліку(р, {хто: р.хто, текст: р.текст, тема: темаРепліки(р)});
  if ((р.мова_шару || []).length) к.мова_шару = р.мова_шару;
  if (р.локальна) к.локальна = р.локальна;
  if (р.інструмент) к.інструмент = р.інструмент;
  if (р.опис_фото) к.опис_фото = р.опис_фото;
  if (р.порада_питанням) к.порада_питанням = true;             // «Можна не відповідати…» не зникає після перезавантаження
  if ((р.фото || []).length) к.фото = р.фото.filter(ф=>ф && ф.дані)
    .map(ф=>({ід: ф.ід, тип: ф.тип || 'image/jpeg', дані: ф.дані, ширина: ф.ширина, висота: ф.висота}));
  return к;
}
/* ВКЛАДЕНІ ФОТО — ДАНІ ЛОГІКИ, ЕКРАН ЇХ ЛИШЕ ПОКАЗУЄ (`екран/розмова.js`). Файли дія екрана дає списком, подій і
   вузлів логіка не бачить; про зміну каже `показатиРозмову()`. Нечитане фото лишає слід і код напису рядка стану. */
/* Поле, голос та вкладення належать одному незавершеному повідомленню. Перехід між
   екранами його не міняє. Надсилання, зміна профілю або сценарію починають нове. */
let ВВІД_РОЗМОВИ_П = {номер: 0, читань: 0};
function новийВвідРозмовиП(){
  ВВІД_РОЗМОВИ_П = {номер: ВВІД_РОЗМОВИ_П.номер + 1, читань: 0};
  ФОТО_ВКЛАДЕНІ_П = [];
  ЧАТ_ГОЛОСОМ_П = false;
  СТАН_РОЗМОВИ_П.напис = '';
}
async function вкластиФотоРечіП(файли){
  const ф = [...(файли || [])].filter(x=>x && /^image\//.test(x.type || 'image/'));
  if (!ф.length) return;
  const ввід = ВВІД_РОЗМОВИ_П, живий = живийХідП();
  const чинний = () => ввід === ВВІД_РОЗМОВИ_П && живий();
  ввід.читань++;
  показатиРозмову();
  try{
    for (const файл of ф){
      try{
        const б = await блобВБазу(файл);
        if (!чинний()) return;
        ФОТО_ВКЛАДЕНІ_П.push({ід: наступнийІдФотоП(), тип: б.тип || 'image/jpeg', дані: б.дані,
                             ширина: б.ширина || null, висота: б.висота || null});
      }catch(err){
        if (!чинний()) return;
        збійЖінціП(null, 'photo_unreadable', err); написРозмовиП('збій_фото');
      }
    }
    return true;
  }finally{
    ввід.читань--;
    if (чинний()) показатиРозмову();
  }
}
function прибратиВкладенняП(ід){
  ФОТО_ВКЛАДЕНІ_П = ФОТО_ВКЛАДЕНІ_П.filter(ф=>ф.ід !== ід); показатиРозмову();
}
/* чи репліку, що лежить у полі, надиктовано: ставить голос, знімає порожнє поле */
function реплікуНадиктованоП(так){ ЧАТ_ГОЛОСОМ_П = !!так; }

/* ЇЇ СЛОВА ПРО ВИПАДОК — ЦЕ Й КАНАЛ ВИМОГ. Із v4 окремого поля «своїми словами»
   нема: слова живуть у розмові, і в міст вони їдуть звідси — інакше жінка, яка
   все сказала стилістові, їхала б у міст із порожніми вимогами: блок «ВИМОГИ
   ЛЮДИНИ» не з'явився б, `brief.послаблення` мовчав би, а рядок меж (`зрізМежП`) не
   відрізнив би «слів не було» від «слова були, меж нема». Довідкові питання сюди
   не входять: «навіщо обхват голови» — не вимога до образу. */
/* РЕПЛІКИ — НОВИМ РЯДКОМ, А НЕ ПРОБІЛОМ: межа репліки — межа речення для моделі,
   що їх читає. У чаті крапку в кінці не ставлять, і «…, без підборів» + «В мене світлі джинси
   кльош…» склеювались в одне речення: її власні джинси ставали її ж «межею». Код її слів не
   читає (Ч-4): словник заперечень, що різав їх по [.!?;\n], знято. */
function словаЛюдиниП(){
  return реплікиСценарію().filter(р=>р.хто === 'людина').map(р=>(р.текст||'').trim()).filter(Boolean).join('\n');
}

/* ── ЩО ПОМІЧНИЦЯ ЗНАЄ ПРО ЗАСТОСУНОК (П-4) ─────────────────────
   Довідка живе в самій сторінці, бо описує саме її: екрани, елементи, що з чим робить код.
   Правиться разом із розміткою. АНГЛІЙСЬКОЮ: вона їде в промпт функціональної моделі
   (`міст_помічниця`, поле `app`; аудит/ПРОДУКТ.md п.12) — без ID правил, без чисел, яких людині не
   показують, і без прикладів її фраз (збирач промптів їх забороняє: 25.09 MamayLM вигадувала
   факти прямо з прикладів промпта). Доти тут стояв той самий зміст українською (723 слова,
   ~80 фраз у лапках), і його дописував до промпта сам показ, повз збирач.
   НАПИСИ ЕКРАНА — КЛЮЧАМИ `{…}`: `довідкаП` ставить на їхнє місце «напис» з `написиДовідкиП`.
   Сталі написи інтерфейсу лишаються в показі (п.12), а помічниця називає кнопку тими словами,
   що в неї на екрані. */
const ШІ_ДОВІДКА = `ABOUT. Lyusterko is a stylist in the browser. From her colours (skin, hair and eyes, read from her portrait), four girths (shoulders, bust, waist, hips) with her height, and her case (where she is going), the code picks four outfits from a catalogue of Ukrainian shops, checks them against style rules and shows them with photos and prices; she judges each one, and her verdicts stay on her phone. Everything personal (photos, measurements, colours, cases, outfits, verdicts) is kept in this phone's browser; a model receives only what it needs for one answer.

NAVIGATION. Four tabs at the bottom: {tab_case} (the main screen: the chat with the stylist and the case card), {tab_outfits} (the latest outfits; from there {all_outfits} opens the outfit library and the verdict log; before any outfits exist the tab leads straight to the library), {tab_review} (photos of what she is wearing now → a verdict on her own outfit) and {tab_profile}. The current tab is marked with two gold dots. The chat field: on an empty case it is a large sheet in the middle of the screen; once the chat has started, a window above the tabs; on other screens it is folded into a pill with the last answer, and a tap unfolds it. During onboarding and while outfits are being built there are no tabs; onboarding has {back} and {next} at the bottom. The word {logo} at the top also leads to the main screen, and the circle on the right of the header switches between day and night on every screen. On a laptop (a wide screen) the same four sections form a rail on the left together with {new_case_rail}, {saved} and the list of saved cases; the chat field sits under the chat and the case card to the right of it (on the profile, the photos are on the right). Edits are made in a sheet that rises from the bottom: it has {done}, and a tap on the dimmed background closes it.

ONBOARDING — three steps, once, while there is no profile yet. Step 1 {step_about}: the portrait (as soon as it is added, the skin, hair and eye colours are read automatically; {read_colours} reads them again; {other_way} lets her copy the request into any chat assistant and paste its answer back), a full-length photo (needed only to try an outfit on her), a name or pseudonym (the profile is called by it in the list of people and in the verdict record) and consent to record shades together with verdicts. Step 2 {step_face}: three pairs of fields next to her face — gold or silver, pure white or milky white, warm or cool neutrals ({no_difference} is a full answer) — and whether her own colouring is bright or muted. These answers narrow the temperature of the palette when the photo cannot establish it; the step can be skipped and done later. Step 3 {step_figure}: shoulders, bust, waist and hips in cm at the widest point over underwear, and height; the code derives the figure type from them. {done} creates the profile and opens the case screen.

PROFILE (tab) — rows, each showing what is already there: {row_photo} (portrait and full length), {row_colours} (three swatches: skin, hair, eyes), {row_name} (and consent), {step_face} (her answers), {row_girths} (four numbers and height), {row_extra} (all optional: high hip, knee, calf and ankle refine the fit on the legs and hips; foot length in mm and head girth in cm check shoe and hat sizes), {row_people} ({whose_profile} switches between people and {new_profile} adds one: several people can use one phone, each with her own data). A tap on a row opens its editor as a sheet with the same fields as in onboarding. What is still missing for building is labelled in gold.

CASE — the main screen; the one main thing on it is the chat. Before the chat starts, under the question {where_going} there is a letter sheet: she writes into it, as to a friend, where she is going, when, what the weather is, what she wants and does not want; below it are three example beads (a tap puts the example into the field without sending it) and {fill_by_hand} (shows an empty case card). From her words the stylist builds the case passport: event, occasion, place, formality, part of day, temperature, precipitation, requirements and limits. The messages form a thread, and under the last answer lies the case card with rows: {row_occasion} ({occasions}), {row_place} ({places}), {row_formality} (the step of dress for this outing — home, everyday, neat, smart, strict, evening dress or ceremonial — set by whose standard holds there and the evening, not the event's name; a dress code chosen by hand overrides it), {row_when} (part of day, temperature, {precipitation}, wind, de-icing chemicals on the roads), {row_makeup} ({makeup_levels}; for the last two also a lip colour — noticeable makeup gives the outfit one more step of contrast near the face, bold makeup already holds the focus on the face; {stylist_chooses} hands this decision to the code on purpose; the lip colour is chosen from a ladder of shades split into those recommended for her and the rest, each with its reason, next to {own_shade} and {stylist_chooses} for the colour itself), {row_jewelry} ({jewelry} or {stylist_chooses}: the code matches gold and silver against the metal of the items and removes the opposite metal from the pick, no jewellery removes jewellery altogether, and pearls cannot be told from ethnic pieces because shops do not say so — the code says this in its report), {row_dont_want} ({zones} — a hard limit, not a wish: the code removes such items from the pick itself; limits the stylist heard in her words go here too — items, fabrics, prints, colours: the card row names only what the code actually holds, which is colours and what she refused in her own words, and the rest of what was heard is shown in the sheet, where a tap removes something heard by mistake) and {row_palette} (opens a separate screen). A tap on a row opens its editor as a sheet with tiles and lists; after a manual edit the passport is rebuilt from the whole chat before building. Grey values are defaults: she has not chosen there. The card also has the question {all_right} ({yes} confirms, {fix} returns to the field), the button {build} (it needs read colours, four girths and height, and an occasion or a description in her own words; the button says what is missing, and a hint with {to_profile} appears at the top of the screen) and {save_case} (into the library, with a name; an opened saved case can be updated with {update} or saved with {save_as_new}). When the stylist does not know something (for example, how formal), quick-answer beads from the reference tables appear above the field, and a tap sends the answer.
ITEM PHOTOS: next to {send}, both in the letter sheet and in the chat field, there is a photo button — she can add one or several photos of an item (her own, or one she is thinking of buying) and ask whether it suits her and what to wear it with; a photo without words means exactly that question. The photo is shown as a thumbnail in her message; it stays on the phone with the case draft and is saved with the case in the library; a model receives it only within a call. The stylist names the item (what it is, colour, cut, length, fabric, whose it is), and the code measures its colour from the photo itself and decides whether the item suits her — it suits, it suits with a condition (for example, away from the face, with her neutral near the face), or another one would be better — and why; the stylist only retells this verdict. If she has not named an occasion, the item is judged for an ordinary day, and this is said. {build} puts the item from the photo into every outfit and picks the rest around it; on the card it stands with its photo and the mark {your_item} (or {item_from_photo}), without a shop or price, and {total} does not count it. An item that does not suit her can still be built with — the card says in one line what softens it.
AN ITEM IN WORDS: she can also describe her own item without a photo; the stylist adds it to the case, and the code puts it into every outfit in the same way. Its colour then comes from her words, not from a measurement, and the card says so in the list of what the code does not know. Such a sentence, or a wish for an outfit with that item, written on any other screen, the code itself puts into the case chat and says it was added to the case; other questions outside the case do not go into building.
VOICE: next to the photo button there is a microphone — here in the chat and on the outfit card under the verdict field. The first tap starts recording and the second stops it; while she speaks, the text appears in the field at once and is appended to what is already written, so she can correct it by hand. It goes nowhere by itself: {send} sends the message, {record_verdict} records the verdict. The voice is recognised not by Lyusterko but by the browser's service (Google in Chrome, Apple on iPhone), and the sound goes to it; only the text it returns lands in the field. Where recognition is unavailable or the microphone is blocked, the button says so and suggests the microphone on the phone's keyboard, which types into the same field. The owner's report shows that a comment or a message was dictated.
At the top of the screen are {saved} (a list: a tap opens a case, {delete} needs two taps) and {new_case} (a clean screen). An unsaved draft survives a page reload.

PALETTE — a separate screen, opened from the {row_palette} row of the card. It is computed from her colours, so it needs read colours; the colour maths starts here, and the first time it takes up to a minute. Gamut ({gamut_options}), base — the main colour the outfit stands on ({stylist_chooses} lets the code pick; {recommended} marks the code's recommendation), and colour scheme — the branches legitimate for her colouring; without a choice the code takes the first. At the top is {to_case}.

BUILDING takes two to three minutes, longer the first time (an environment of about 15 MB loads). Without the access token (the owner's link ending with #token) neither the chat nor building works.
WAITING SCREEN: a loom weaving cloth in the colours of the chosen palette (the base as the thread, the accent as towel stripes) and four windows that clear up with the stages of building: the code gathers candidates, a model composes outfits, the code checks them, a model picks and describes them from photos of the chosen items. The chat field works here too.

OUTFITS (tab): four cards, one per screen, in random order. A card has a collage of item photos, the list of items with shop links and prices, {total}, {why_look}, {how_to_wear} and {try_on} (draws her in these items from her full-length photo; it costs a model call; a picture can also be added by hand). The verdict: {will_wear} ({wear_options}) → {yours_or_pretty} → the main part: a large field for her impressions in her own words, typed or dictated, under a question that follows her two answers (before them it reads {verdict_question}; after them it asks what makes the outfit hers, what is missing for it to be hers, or what is in the way and what the outfit should have been) → optionally, below the field, one tap on short words, the same for every verdict ({aspect_options}): {aspects_plus} after «as it is» with «hers» or no second answer, {aspects_minus} otherwise; and the mark {not_this} on the item that is wrong → {record_verdict}. Above the cards: {change_case} returns to the main screen, {build_again} gives four new outfits for the same case, {all_outfits} opens the library, and {open_case} restores the case the outfit was built from.
LIBRARY ({all_outfits}): the built outfits grouped by case; a tap opens an outfit again, and judging it again adds a new record while the previous one stays. Below is the verdict log of this phone with {copy_verdicts} to pass them to the owner. If there are latest outfits, {latest_outfits} is at the top.`;
/* НАПИСИ ЕКРАНА ДЛЯ ДОВІДКИ — ті самі, що в розмітці. Переліки плиток беруться з таблиць, з
   яких їх малює сам екран (`ДОВІДНИК`, `ОПАДИ`, `МАКІЯЖ`, `ПРИКРАСИ_П`, `ЗОНИ_ВЕТО_П`, `ГАМИ`,
   `ВЕРДИКТ_П`, `АСПЕКТИ_ВЕРДИКТУ_П`, `ПИТАННЯ_ПОЛЯ_П`), тож розійтися з ним вони не можуть. Кожен ключ довідки мусить мати напис,
   і кожен напис — стояти в довідці (тест показу, розділ помічниці). */
function написиДовідкиП(){
  const плитки = с => (с || []).filter(х => х && х.плитка).map(х => х.підпис);
  const безСтилістки = с => с.filter(х => х[0] !== СТИЛІСТКА_КЛЮЧ).map(х => х[1]);
  return {
    tab_case: 'Сценарій', tab_outfits: 'Образи', tab_review: 'Оцінити', tab_profile: 'Профіль',
    all_outfits: 'Усі образи ›',
    back: 'Назад', next: 'Далі', logo: 'люстерко', new_case_rail: 'Новий сценарій', saved: 'Збережені',
    new_case: 'Новий', delete: 'видалити', done: 'Готово', send: 'Надіслати',
    step_about: 'Про тебе', read_colours: 'Зчитати кольори з портрета',
    other_way: 'Інший шлях — через будь-який чат-помічник', step_face: 'Що тобі до лиця',
    no_difference: 'не бачу різниці', step_figure: 'Фігура',
    row_photo: 'Фото', row_colours: 'Твої кольори', row_name: "Ім'я", row_girths: 'Обхвати і зріст',
    row_extra: 'Розширені виміри', row_people: 'Люди на цьому телефоні', whose_profile: 'Чий це профіль',
    new_profile: 'Новий профіль', where_going: 'Куди ти збираєшся?', fill_by_hand: 'Або заповнити рукою',
    row_occasion: 'Нагода', occasions: плитки((ДОВІДНИК || {}).нагоди), row_place: 'Де',
    places: плитки((ДОВІДНИК || {}).місця), row_formality: 'Ошатність', row_when: 'Коли й погода',
    precipitation: ОПАДИ.map(о => о[1]), row_makeup: 'Макіяж', makeup_levels: безСтилістки(МАКІЯЖ),
    stylist_chooses: СТИЛІСТКА_СЛОВО, own_shade: 'свій відтінок', row_jewelry: 'Прикраси',
    jewelry: безСтилістки(ПРИКРАСИ_П), row_dont_want: 'Не хочу', zones: ЗОНИ_ВЕТО_П.map(зонаЛюдині),
    row_palette: 'Палітра', all_right: 'Усе правильно?', yes: 'так', fix: 'поправити',
    build: 'Зібрати образи', to_profile: 'До профілю', save_case: 'Зберегти сценарій', update: 'Оновити',
    save_as_new: 'Зберегти як новий', your_item: 'твоя річ', item_from_photo: 'річ з фото',
    record_verdict: 'Записати вердикт', gamut_options: ГАМИ,
    recommended: 'радимо', to_case: '← До сценарію', total: 'Разом', why_look: 'Чому цей образ',
    how_to_wear: 'Як це носити', try_on: 'Приміряти на себе', will_wear: 'Вдягнеш?',
    wear_options: ВЕРДИКТ_П.map(ч => ч.ярлик),
    yours_or_pretty: 'Це саме твоє — чи просто гарний образ?', verdict_question: ПИТАННЯ_ПОЛЯ_П.start,
    aspects_plus: АСПЕКТИ_МІТКА_П.plus, aspects_minus: АСПЕКТИ_МІТКА_П.minus,
    aspect_options: АСПЕКТИ_ВЕРДИКТУ_П.map(ч => ч.ярлик), not_this: ЗАМІНА_П.дія, change_case: 'Змінити сценарій',
    build_again: 'Зібрати ще раз', open_case: 'Відкрити сценарій цього образу',
    copy_verdicts: 'Скопіювати всі вердикти', latest_outfits: '← Останні образи'};
}
/* Довідка з написами на місцях ключів: напис — у «лапках», перелік — через кому. Ключ без
   напису лишається `{ключем}` — його ловить тест, а не мовчазна дірка в тексті. */
function довідкаП(){
  const н = написиДовідкиП(), лапки = т => '«' + т + '»';
  return ШІ_ДОВІДКА.replace(/\{([a-z_]+)\}/g, (ц, к) => !(к in н) ? ц
    : (Array.isArray(н[к]) ? н[к].map(лапки).join(', ') : лапки(н[к])));
}

/* ПІДКАЗКА В ПОЛІ — ЗАПРОШЕННЯ, А НЕ ІМ'Я: на сценарії поле саме ставить
   головне питання; деінде — коротке «спитай про…». Коротше за ширину поля. */
/* підказка в АРКУШІ ЛИСТА — на порожньому сценарії, замість пояснення під заголовком */
/* ЗАПРОШЕННЯ ПИТАННЯМ — ПОРАДА (п.9): модель запрошує розповісти питанням, і код його пропускає
   (`мовний_шар.суд_частин`); що відповідати не мусить, каже цей сталий напис під бульбашкою, а не модель. */
const ПОРАДА_НЕОБОВʼЯЗКОВА_П = 'Можна не відповідати — образи зберуться й так.';
const ПІДКАЗКА_ЛИСТА = 'Напиши, як подрузі: куди йдеш, коли, яка погода, чого хочеш і чого не хочеш. Я складу сценарій, а ти поправиш, що треба.';

/* Приклади під аркушем листа — живі речення, якими вона б і написала сама, без
   напису над ними (власник: підписи читались як замітки девелопера).
   Тап вписує речення в поле й не шле — слово лишається за нею. */
const ПРИКЛАДИ_СЦЕНАРІЮ = ['Іду на побачення в ресторан, увечері. Обіцяють дощ',
                           'Завтра презентація для клієнта в офісі',
                           'Прогулянка з дитиною в парку, +8 і вітер'];

/* Палітра словами — з ВИБОРУ, без Pyodide: підпис основи запамʼятовується в
   момент дотику (`словоПалітри`), тож рядок є і на щойно відкритому сценарії. */
/* Коротко для рядка картки: лише те, що вона обрала; нічого — «хай обере стилістка». */
function палітраКоротко(){
  const вк = ВИБІР.вибір_кольору || {}, сл = ВИБІР.слова || {}, ч = [];
  if (вк.база) ч.push('основа: ' + (сл.база || вк.база_назва || вк.база_hex));
  if (ВИБІР.гілка != null || ВИБІР.схема) ч.push('схема: ' + (сл.схема || (ВИБІР.схема ? String(ВИБІР.схема).replace(/_/g, ' ') : 'гілка ' + ВИБІР.гілка)));
  if (вк.насиченість) ч.push('гама: ' + вк.насиченість);
  return ч.join(' · ');
}
function словоПалітри(к, з){
  const с = Object.assign({}, ВИБІР.слова); if (з) с[к] = з; else delete с[к];
  ВИБІР.слова = Object.keys(с).length ? с : null;
}
/* Дотик до палітри — зміна сценарію: позначити, записати чернетку, перерахувати. */
function змінаПалітриП(){ позначитиЗміну(); показатиСценарій(); зберегтиЧернетку(); оновитиПалітруП(); }

/* Місце словами довідника, якщо для нього є підпис. */
function словаМісцяП(м){
  return м && (м.плитка || м.слова) ? м.підпис : null;
}
const ПОРА_СЛОВОМ_П = ДОВІДНИК.показ.пора_словом;
/* Помічниця бачить поля, підпис поточного сценарію, дані профілю й кількість збережених образів. */
function станДляШі(збереженіОбрази){
  const акт = ПРОФІЛІ.find(п=>п.ід === АКТИВНИЙ);
  const мірки = міркиПрофіляП(), число = v => isFinite(v) && v > 0 ? v : null;
  const основні = ДОВІДНИК.показ.обхвати;
  let сценарій = {};
  try{ сценарій = зібратиВхід().сценарій || {}; }catch(e){ console.warn('стан для помічниці без полів сценарію:', e); }
  const вк = ВИБІР.вибір_кольору || {};
  return {
    екран: window.MirrorRoom?.currentExtra() || режимЕкрана(), крок: режимЕкрана() === 'старт' ? крокЕкрана() + 1 : null,
    профіль: {назва: (акт && акт.назва) || null, профілів: ПРОФІЛІ.length, створено: !!ПРОФІЛЬ_СТВОРЕНО,
              кольори: !!КОЛІР.шкіра, зріст: число(мірки.зріст),
              обхвати: Object.fromEntries(ПОЛЯ_ОБХВАТІВ.map(([, к]) => [к, число(мірки.обхвати[к])])),
              аксесуарні: мірки.аксесуарні,
              що_до_лиця: ДОВІДНИК.показ.групи_драпу.filter(к=>ДРАП[к]).length,
              фото: {портрет: !!ФОТО_Є.портрет, зріст: !!ФОТО_Є.зріст}},
    сценарій: {назва: СЦ.назва || null, збережений: !!СЦ.ід, змінено: !!СЦ.змінено,
               паспорт: випадокРядком() || null,
               підтверджено: ВИПАДОК_ПІДТВЕРДЖЕНО_П,
               поля: сценарій, зони: зониВето()},
    палітра: {основа: вк.база || null, схема: ВИБІР.схема || null, гама: вк.насиченість || null},
    /* чого бракує для збирання — ті самі умови, що `чогоБракує`, ключами, а не рядком кнопки */
    бракує: [].concat(кольориЄП() ? [] : ['кольори'],
                      число(мірки.зріст) ? [] : ['зріст'],
                      ПОЛЯ_ОБХВАТІВ.filter(([, к]) => основні.includes(к) && !число(мірки.обхвати[к])).map(([, к]) => к),
                      єВипадокП() ? [] : ['нагода']),
    образів: (П && П.картки) ? П.картки.length : 0,
    збережених: СЦН_ЛІЧБА,
    збережених_образів: Number.isInteger(збереженіОбрази) ? збереженіОбрази : null};
}

/* Помічниця поза сценарієм: промпт — зі збирача англійською (`міст_помічниця`, П-4), виклик —
   тієї самої типової моделі, вихід — текст. Мова відповіді — `моваТекстуП`: English із мовним
   шаром (текст жінці пише мовна модель — `мовоюП` чи перекладач репліки), Ukrainian без нього. */
/* ЗАПОБІЖНИК ОБІЦЯНКИ стоїть у реєстрі, не тут (Е2-межі-показу): ендпойнти `помічниця` і `стилістка`
   другим кроком віддають {відповідь, обіцянка} (`міст_помічниця.ОБІЦЯНКА`). Поза сценарієм сказане в
   збирання не йде, тож відповідь з «врахуємо» / «запам'ятаю» / «додам до образу» — неправда, і
   жінка її не бачить: замість неї — де це написати. Промпт це теж забороняє, але промпт — побажання. */
const моваТекстуП = () => МОДЕЛЬ_МОВИ_П ? 'English' : 'Ukrainian';
/* Довідці потрібні поточне питання й стан, а з історії — найновіший контекст. */
function скоротитиДовідкуП(дані){
  if (!Array.isArray(дані.conversation) || !дані.conversation.length) return null;
  дані.conversation.shift();
  return 'довідка_історія:1';
}
async function помічникП(текст, мова){
  const розмова = історіяДіалогуП(ЧАТ_П.slice(0, -1));
  /* збережені образи — той самий перелік, що «Усі образи» й інструмент `looks` (`прочитатиБібліотекуП`) */
  const бібліотека = await прочитатиБібліотекуП();
  const р1 = await містП('помічниця', {питання: String(текст || ''), довідка: довідкаП(),
                                       стан: станДляШі(бібліотека ? бібліотека.плитки.length : null),
                                       розмова, мова_тексту: мова || моваТекстуП()});
  if (!р1 || р1.помилка || !р1.промпт) throw new Error((р1 && р1.помилка) || 'bridge_no_prompt: helper');
  const сира = блокиВТекст(await модельЗадачіП(р1.промпт, null, скоротитиДовідкуП));
  const р2 = await містП('помічниця', {відповідь_моделі: String(сира == null ? '' : сира)});
  if (!р2 || р2.помилка) throw new Error((р2 && р2.помилка) || 'bridge_no_answer: helper');
  return {текст: р2.відповідь, обіцянка: !!р2.обіцянка};
}

/* ── ЇЇ ПИТАННЯ ПРО ОБРАЗ — СТИЛІСТЦІ З ФОТО Й РЕЧАМИ (М-1, розбір 8/8) ─────────────
   З мовним шаром питання йшло помічниці про застосунок — без фото, речей і вердикту коду,
   і на «чи підійде ця спідниця?» вона казала «я не бачу фото». Тепер перекладач називає,
   про що питання (`question_about`); про образ — сюди: ендпойнт `стилістка` (промпт зі
   збирача, `міст_стилістка`) бачить її речі з паспорта з вердиктом коду й випадок, а
   фото її речей їдуть блоками — найновіше першим (його `вмістити_запит_П` не знімає ніколи),
   боком `СТОРОНА_ФОТО_РЕЧІ_П`, як у кожному виклику над її річчю; стелю моста тримає сам
   `модельП` (наряд Л-2), а що він зменшив чи зняв — у `вміщення`.
   «CASE» — КОДАМИ ПАСПОРТА (п.12): міст бере сам паспорт і сценарій і складає випадок
   тими самими кодами, що опис картки.
   Повертає {текст, обіцянка, фото: скільки фото поїхало, вміщення}; збій — кидає (причину пише викликач). */
async function стилісткаП(питання, мова, паспорт){
  const речі = ((паспорт || {}).речі_з_фото || []).filter(р => р && р.ід);
  const сирі = [];
  речі.slice().reverse().forEach(р => { const ф = р.фото ? фотоЗаІдП(р.фото) : null;
                                        if (ф && ф.дані && !сирі.includes(ф)) сирі.push(ф); });
  const фото = сирі.length ? await фотоДляЗапитуП(сирі, СТОРОНА_ФОТО_РЕЧІ_П) : [];
  const р1 = await містП('стилістка', {питання: String(питання || ''), речі,
                                       паспорт: паспорт || null, сценарій: вхідМостаП().сценарій || null,
                                       фото_речей: фото.map(ф => ф.ід),
                                       мова_тексту: мова || моваТекстуП()});
  if (!р1 || р1.помилка || !р1.промпт) throw new Error((р1 && р1.помилка) || 'bridge_no_prompt: stylist');
  const вміщення = {}, зг = {};
  /* жоден кадр речей не дійшов — відповідь стилістки була б «про фото», якого модель не бачила: збій ходу, не відповідь */
  const сира = блокиВТекст(await модельЗадачіП(р1.промпт, фото, null, undefined, зг, null, вміщення));
  кадрівНеДійшлоП('stylist');
  let р2 = await містП('стилістка', {відповідь_моделі: сира, промпт: р1.промпт});
  /* відповідь не прочиталась — ОДИН повтор словами розбіжності (реєстр `ВІДПОВІДЬ_СТИЛІСТКИ`);
     без `промпт` другого нема, і збій лишається причиною в записі ходу, а решта відповіді йде їй */
  if (р2 && !р2.помилка && !р2.відповідь && р2.промпт_повтору){
    const сираП = блокиВТекст(await модельЗадачіП(р2.промпт_повтору, фото, null, undefined, зг, null, вміщення));
    кадрівНеДійшлоП('stylist_retry');
    р2 = await містП('стилістка', {відповідь_моделі: сираП});
  }
  if (!р2 || р2.помилка) throw new Error((р2 && р2.помилка) || 'bridge_no_answer: stylist');
  if (!р2.відповідь) throw new Error('stylist_no_answer: ' + (р2.причина || 'empty'));
  return {текст: р2.відповідь, обіцянка: !!р2.обіцянка, фото: фото.length - ((вміщення.знято || []).length), вміщення};
}

/* Підтвердження сценарію з інструмента розмови. */
function підтвердитиРозумінняП(){
  ВИПАДОК_ПІДТВЕРДЖЕНО_П = true; показатиСценарій();
  return true;
}
