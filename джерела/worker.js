/* ─────────────────────────────────────────────────────────────────────────────
   МІСТ ДО МОДЕЛІ — ключі живуть тут, а не в тестувальниці.

   НАВІЩО. Сторінка кличе api без ключа лише в пісочниці артефакта, і платить
   там ГЛЯДАЧ: прогін тестувальниці з'їдав ЇЇ ліміт. На звичайній сторінці
   ключа в браузері бути не може — його побачить кожен, хто відкрив devtools.
   Отже ключ лежить тут, а сторінка ходить сюди.

   ТРИ ПРОВАЙДЕРИ, ОДИН ФОРМАТ (третій — OpenAI, лише зображення). Сторінка завжди шле й читає формат Anthropic;
   переклад у бік Google живе ТІЛЬКИ тут. Тому зміна моделі — це правка рядка
   `МОДЕЛЬ_П` у показі, і більше нічого: маршрут вибирається за префіксом імені.
   Розбір відповіді, лічба токенів, читання `stop_reason` у сторінці лишаються
   тим самим кодом для обох провайдерів — інакше кожна нова модель тягла б за
   собою другу гілку розбору, і вони розійшлися б на першій правці.

   ДЕ ЦЕ ЖИВЕ: Cloudflare Workers (безкоштовний тариф). Ключі — секретами:
       GEMINI_API_KEY    — секрет: ключ з aistudio.google.com (починається на AIza)
       ANTHROPIC_API_KEY — секрет: ключ API Anthropic (текст продукту — Claude, кредити з підписки)
       OPENAI_API_KEY    — секрет: ключ API OpenAI (зображення примірки, `gpt-image-…`; кредити з підписки)
       CLAUDE_EFFORT     — звичайна змінна, необов'язкова: `output_config.effort` для
                           `claude-` (low | medium | high | …), `as-is` — без поля. Без змінної: low.
       TESTER_TOKENS     — секрет: токени через кому, ЛИШЕ латиниця (tok-a1,tok-b2)
       ALLOWED_ORIGINS   — звичайна змінна: https://твій.github.io
       GEMINI_THINKING   — звичайна змінна, необов'язкова. Скільки Gemini
                           дозволено мислити: minimal | low | medium | high
                           (покоління 3), число або `off` (покоління 2.5),
                           `як є` — не чіпати. Без змінної: minimal.
       GEMINI_FALLBACK   — звичайна змінна, необов'язкова: моделі через кому,
                           які пробуються по черзі, коли основна мовчить довше
                           за стелю або віддає 503/429/524.
                           Напр.: gemini-2.5-flash-lite,gemini-2.5-flash
       PROVIDER_TIMEOUT_S — стеля секунд на одну спробу (типово 85; Cloudflare
                           ріже мовчазний підзапит на ~100 с).

   ПРАВИТИ КОД ПЕРЕД ДЕПЛОЄМ НЕ ТРЕБА. Відкрий адресу воркера в браузері: GET
   віддає вкладену сторінку-пробу, яка перевіряє все й називає кожну поломку
   окремо, замість одного «не працює».
   ───────────────────────────────────────────────────────────────────────────── */

/* ── ПОХОДЖЕННЯ ЗАДАЄТЬСЯ ЗМІННОЮ, А НЕ ПРАВКОЮ КОДУ ────────────────────────
   Правка коду перед деплоєм — зайвий крок, на якому легко помилитись і важко
   помітити помилку: 403 виглядає так само, як «міст не працює». Тому список
   їде змінною ALLOWED_ORIGINS (через кому). Порожня змінна = не пускається
   ніхто, крім самого воркера: мовчазний «пускаю всіх» був би гіршим за
   помилку, бо ключ роздавав би кредити невідомо кому.
   Власне походження воркера дозволене завжди — інакше вкладена проба нижче
   не могла б постукати сама до себе. */
function дозволені(env) {
  return (env.ALLOWED_ORIGINS || "").split(",").map(s => s.trim()).filter(Boolean);
}

/* Типові значення відповіді провайдера — одне визначення, читання посилаються на нього (Е3, п.5). */
const ТИПОВИЙ_MIME_КАРТИНКИ = "image/png";     // картинка у відповіді без mime-типу
const ТИПОВА_ПРИЧИНА_ЗУПИНКИ = "end_turn";     // відповідь без причини зупинки
const ПІДПИС_БЕЗ_СТАТУСУ = "(нема)";           // відповідь Interactions API без статусу
const СТЕЛЯ_ВИХОДУ     = 4000;
const ЗАПАС_ДУМОК_CLAUDE = 12000;   // токенів на думки Claude 5.5 понад стелю відповіді (провайдер anthropic)
/* Зусилля мислення Claude, коли змінна CLAUDE_EFFORT не задана: low — вимір 19.11
   (`аудит/проби/модель-текст-claude/`), якість образів як без межі, вихід на чверть менший. */
const ТИПОВЕ_ЗУСИЛЛЯ_CLAUDE = "low";
/* OpenAI images/edits (провайдер openai). Параметри НЕ виміряні наживо — ключа не було; це пропозиція за
   документацією («Lower complexity can suit focused edits», типова якість — auto): задати інші — правка тут. */
const ЯКІСТЬ_ЗОБРАЖЕННЯ_OPENAI = "medium";
const СКЛАДНІСТЬ_ЗОБРАЖЕННЯ_OPENAI = "medium";
/* Ціни $ за млн токенів (developers.openai.com/api/docs/pricing, 19.11.2026): gpt-image-2.6-sunburst і -flare. */
const ЦІНА_OPENAI_ВХІД_ЗОБР = 8, ЦІНА_OPENAI_ВХІД_ТЕКСТ = 5, ЦІНА_OPENAI_ВИХІД_ЗОБР = 30;
/* Запобіжник від помилкового запиту, а не робоча межа: ту тримає показ (`СТЕЛЯ_ЗАПИТУ_П`), і вона не більша за цю.
   Повний запит складання — ≈ 453 000 симв (158 тис. токенів). */
const СТЕЛЯ_ВХОДУ_СИМВ = 600000;
const ПРОГОНІВ_НА_ДОБУ = 40;

/* ── ТЕМПЕРАТУРА ДОХОДИТЬ ДО ОБОХ ПРОВАЙДЕРІВ ──
   ЩО БУЛО. Показ шле `temperature: 0` у тілі запиту (`мовний_шар.ВИБІРКА` →
   `_дзвінокП`), бо рішення власника «температура мовного шару 0» тримається на
   тому, що ОДНАКОВА РЕПЛІКА дає ОДИН ПАСПОРТ. Маршрут `claude-` віддає тіло як
   є, тож там поле доїжджало. Маршрут `gemini-` будує тіло НАНОВО
   (`contents` + `generationConfig`) і брав із нього лише `max_tokens` і
   мислення — температура мовчки зникала, а модель шару відповідала з
   температурою за замовчуванням провайдера (для Gemini це 1.0). Тобто
   стабільність паспорта не гарантувалась НІЧИМ саме на тому провайдері, на
   якому крутиться шар (`МОДЕЛЬ_МОВИ_П` — gemini-).

   ЩО ТЕПЕР. Число з `temperature` тіла їде провайдеру його власним полем
   (Gemini — `generationConfig.temperature`), і що саме поїхало, видно в заголовку
   `x-temperature` — без нього «дійшла чи ні» лишалось би твердженням. Маршрут
   `claude-` поля не шле зовсім (`без_температури`, наряд «Модель-збої-один-шлях»):
   моделі Claude 5 відкидали нетипове 400, і кожен такий виклик ішов двічі.

   ЧОМУ ЛИШЕ ЧИСЛО Й ЛИШЕ ЦЕ ПОЛЕ. Не-число (null, рядок, NaN) поле ЗНІМАЄ, а не
   перетворює: `{"temperature": null}` у `generationConfig` Gemini відкидає 400,
   і причина 400 виглядала б як поломка моделі. Решти полів вибірки (`top_p`,
   `top_k`, `seed`) показ не шле — додавати їх наперед означало б зашити здогад
   про імена, яких ніхто не виміряв. Межі значення міст НЕ править: Anthropic
   приймає 0..1, Gemini 0..2, і тихе підганяння дало б модель, що відповідає не
   з тією температурою, яку просили; чуже 400 із текстом провайдера чесніше. */
/* ── 400 ЧЕРЕЗ САМЕ ЦЕ ПОЛЕ — ЗНЯТИ Й СКАЗАТИ (М-6) ──────────────
   Сучасні моделі Anthropic (Opus 4.7 і новіші, Sonnet 5, Fable 5) приймають
   `temperature` ЛИШЕ типовим значенням: НЕтипове дає 400 «Sampling parameters
   rejected» (документація міграції Anthropic). Тобто рішення «температура шару 0»
   на маршруті `claude-` упало б 400 на першому ж виклику — рівно та сама
   хвороба, що службове поле `_думки`, і лікується так само, як каскад
   мислення Gemini: на 400 ЧЕРЕЗ ЦЕ ПОЛЕ міст повторює запит без нього й каже про
   це заголовком (`x-temperature: dropped`). Вгадувати покоління за іменем моделі
   ми не будемо — ім'я задає сторінка, а протухлий список моделей брехав би мовчки. */
const температура_тіла = т => {
  if (т && т._без_темп) return null;
  const з = Number(т && т.temperature);
  return (т && т.temperature !== null && т.temperature !== undefined && Number.isFinite(з)) ? з : null;
};

/* ── КЕШ НЕЗМІННОГО ПОЧАТКУ ЗАПИТУ (наряд К-4) ───────────────────
   СЛОВО ВЛАСНИКА: «незмінна частина кожного запиту збирання образів (словник
   кодів, правила, роль, схема полів) стає закешованим початком запиту. Швидкість та
   сама, а платимо за цю частину значно менше.»

   ЩО САМЕ НЕЗМІННЕ. Збирач промптів ставить обʼєкт `task` («завдання» в українському
   шаблоні) ПЕРШИМ, а дані виклику — після нього (`збирач_промптів.зібрати`, К-4). Отже
   незмінний початок — від `{` повідомлення до коми перед `input`: усередині `task` збирач
   так само ставить незмінне (роль, правила, межі, мова, імʼя відповіді, схема) перед тим,
   що зібране з даних цього виклику (`input`, `statement_codes`).

   ДВА ПРОВАЙДЕРИ — ДВА РІЗНІ МЕХАНІЗМИ, І ЛИШЕ ОДИН ПОТРЕБУЄ ПОЛЯ В ТІЛІ.
   · Anthropic: кеш пишеться на ЯВНІЙ МЕЖІ `cache_control` в кінці блоку, який має
     лишатись однаковим (документація «Prompt caching», Messages API). Одним текстовим
     блоком межу поставити нікуди — вона впала б у кінець усього промпта, тобто за
     пулом, і кожен виклик лише ПИСАВ би кеш (125 % ціни) без жодного влучання. Тому
     міст ріже перший текстовий блок надвоє рівно на цій межі; склеєний текст
     байт у байт той самий, що й був, — модель бачить те саме повідомлення.
   · Gemini: неявний кеш (implicit caching) вмикається сам на моделях 2.5+ і тримається
     на СТАЛОМУ ПРЕФІКСІ запиту — поля в тілі для нього нема взагалі. Явне кешування
     (`cachedContents`) обрано НЕ БУЛО, і не «бо складніше», а ЗА ЧИСЛАМИ. Воно вимагає
     окремого ресурсу (створити, тримати ключ десь між викликами — у воркера для цього
     є лише KV, — і видалити) і ПЛАТИ ЗА ЗБЕРІГАННЯ: $1.00 за мільйон токенів на годину
     (прайс Google). Наш незмінний початок складання — 1 642 токени (вимір
     `проби/кеш_незмінне.py`): година зберігання коштує $0.0016, а одне влучання
     економить 1 642 × ($0.30 − $0.03)/10⁶ = $0.00044. Тобто явний кеш окупається лише
     від чотирьох влучань на годину — на одну жінку з її чотирма руками він був би
     ЗБИТКОМ. Неявний кеш не коштує нічого й дає ту саму знижку 90 %.
     ЧОГО ВІН НЕ ДАЄ, СКАЗАНО ЧЕСНО: неявний кеш має поріг спільного префікса —
     2 048 токенів на 2.5 Flash і 4 096 на 3.x Flash. Наші 1 642 його не досягають, тож
     на `gemini-3.x` знижки поки не буде; на маршруті `claude-` (поріг 1 024 для Sonnet 5,
     512 для Opus 5) — буде. Це межа виміряна, а не здогадана, і лежить рядком дошки.

   ЧОМУ БЕЗ `ttl`. Типовий TTL Anthropic — 5 хвилин, і запис у такий кеш коштує 125 %
   базової ціни входу; година коштує 200 % і (на час написання) окремого заголовка
   `anthropic-beta`. Один збір образів — це десятки секунд, тобто всі виклики прогону
   влазять у пʼять хвилин. Беремо дешевше й без беженого заголовка.

   ЧОМУ ЛИШЕ ПЕРШИЙ БЛОК І ЛИШЕ КОЛИ ВІН ПЕРШИЙ. Перед текстом у повідомленні можуть
   стояти фото (`модельП` кладе блоки `image` попереду). Фото — це саме те, що між
   викликами міняється, тож префікс із ним несталий: кеш писався б і не влучав, а запис
   дорожчий за звичайний вхід. Коли текст не перший — міст не чіпає нічого. */
function межа_кешу(текст) {
  // Завдання мусить бути ПЕРШИМ ключем повідомлення (після необовʼязкової «версії») —
  // саме так його ставить збирач. Промпт іншої будови (складений рядком у показі, чи
  // старого порядку «дані першими») межі не дістає: там вона різала б навпіл змінне.
  const м = /^\{(?:"(?:version|версія)":"[^"]*",)?"(?:task|завдання)":\s*\{/.exec(текст || "");
  if (!м) return -1;
  let глибина = 0, у_рядку = false, екран = false;
  for (let і = м[0].length - 1; і < текст.length; і++) {
    const з = текст[і];
    if (екран) { екран = false; continue; }
    if (з === "\\") { екран = true; continue; }
    if (з === '"') { у_рядку = !у_рядку; continue; }
    if (у_рядку) continue;
    /* МЕЖА — ПЕРЕД «input», А НЕ В КІНЦІ ЗАВДАННЯ. Кеш Anthropic збігається лише тоді,
       коли ВЕСЬ текст до межі той самий; за межею вміст може бути будь-який. А в кінці
       завдання стоять два розділи, зібрані з даних ЦЬОГО виклику: «input» (лише наявні
       поля) і «statement_codes» (лише наявні коди). Поставити межу за ними означало б
       писати кеш, який не влучить, щойно у виклику зʼявилось інше поле: на ремонті це
       160 токенів спільного початку замість ~980 (вимір `проби/кеш_незмінне.py`). Тому
       ріжемо там, де збирач кінчає незмінне, — на комі перед «input»/«вхід». */
    if (глибина === 1 && з === "," && (текст.startsWith(',"input":', і) || текст.startsWith(',"вхід":', і)))
      return і;
    if (з === "{") глибина++;
    else if (з === "}" && --глибина === 0) return і + 1;
  }
  return -1;
}
const з_кешем = т => {
  const п = (т.messages || [])[0];
  if (!п || !Array.isArray(п.content) || !п.content.length) return т;
  const б = п.content[0];
  if (!б || б.type !== "text" || б.cache_control) return т;
  const к = межа_кешу(б.text);
  if (к <= 0 || к >= String(б.text || "").length) return т;
  return {...т, messages: [{...п, content: [
    {type: "text", text: б.text.slice(0, к), cache_control: {type: "ephemeral"}},
    {type: "text", text: б.text.slice(к)},
    ...п.content.slice(1),
  ]}, ...т.messages.slice(1)]};
};

/* ── ПРОВАЙДЕРИ ─────────────────────────────────────────────────────────────
   ІМЕНА МОДЕЛЕЙ НЕ ВШИТІ НАВМИСНО. Каталог Google рухається швидко (лінія 2.5
   гаситься восени 2026), і зашитий список моделей протух би мовчки, віддаючи
   404 замість відповіді. Тут стоїть лише ПРЕФІКС — маршрут; точне ім'я задає
   сторінка, і воно видно в помилці, якщо не існує. */
const ПРОВАЙДЕРИ = [
  {
    ім: "anthropic", префікс: "claude-", ключ: "ANTHROPIC_API_KEY", потік: true,
    адреса: () => "https://api.anthropic.com/v1/messages",
    шапка: k => ({"content-type":"application/json", "x-api-key":k,
                  "anthropic-version":"2023-06-01"}),
    /* РІДНИЙ ФОРМАТ, АЛЕ БЕЗ СЛУЖБОВОГО ПОЛЯ. Каскад мислення
       нижче пише в тіло `_думки` (для Gemini — `null`, «без поля»), і доти
       `запит: т => т` віддавав його Anthropic як є. API Anthropic на невідоме
       поле відповідає 400 «Extra inputs are not permitted», тобто маршрут
       `claude-` не працював би з першого ж виклику — рівно в момент, коли
       систему роздають тестувальницям. Gemini не зачеплено: його `запит`
       будує нове тіло. */
    /* ── МИСЛЕННЯ CLAUDE З'ЇДАЄ СТЕЛЮ ВИВОДУ (наряд «Модель-текст-на-Claude», вимір 19.11) ──
       Sonnet 5.6 і Haiku 5.5 мислять завжди (adaptive), а думки рахуються в `max_tokens`. Без поля
       `effort` Sonnet 5.6 думає на medium (попередня версія — на high); на high 13.11 через `claude -p` 44 з 382 викликів продукту вийшли понад
       4000 токенів (до 23 178), і 5 тривали понад 85 с — на мості зі стелею 4000 це обрізані відповіді
       й 504. Тому, як каскад Gemini: рівень задає змінна `CLAUDE_EFFORT` (типово low, «as-is» — без
       поля), поле їде як `output_config.effort`, на 400 через нього міст повторює без нього. Стеля
       відповіді сторінки лишається її (`СТЕЛЯ_ВИХОДУ`), а до `max_tokens` провайдеру додається запас на
       думки `ЗАПАС_ДУМОК_CLAUDE`: на low з 382 викликів попередньої версії Sonnet найбільший вихід разом із думками —
       9 459 (повтор трьох найдовших — до 11 045), думок — до 10 224 (`аудит/проби/модель-текст-claude/`). Sonnet 5.6 мислення вимкнути не дає
       (400 і на `disabled`, і на `between_tools`); на Haiku 5.5 `disabled` — лише для мовного шару. */
    змінна_думок: "CLAUDE_EFFORT",
    думки: н => {
      const з = String(н || "").trim().toLowerCase();
      if (з === "as-is" || з === "як є") return [];
      return [{effort: з || ТИПОВЕ_ЗУСИЛЛЯ_CLAUDE}];
    },
    запит: т => { const р = з_кешем({...т}); delete р._думки; delete р._без_темп;
                  delete р.temperature;
                  if (т._думки && т._думки.effort)
                    р.output_config = Object.assign({}, р.output_config, {effort: т._думки.effort});
                  р.max_tokens = (Number(т.max_tokens) || СТЕЛЯ_ВИХОДУ) + ЗАПАС_ДУМОК_CLAUDE;
                  return р; },
    /* ── КРЕДИТИ СКІНЧИЛИСЬ ─────────────────────────────────────────────
       Кредити API з підписки — $100 на місяць; скінчились — Anthropic відповідає 400
       invalid_request_error «Your credit balance is too low to access the Anthropic API…»
       (чи 402 billing_error). Сторінка такого не повторює, але й не відрізнила б від будь-якого
       збою: жінка бачила «Не змогла відповісти» і пробувала ще. Міст називає це одним видом —
       402 `credits_exhausted`, — а слова жінці пише сторінка (`ШАБЛОНИ_ЗБОЮ_П.credits_exhausted`). */
    без_кредитів: (статус, текст) => (статус === 400 || статус === 402)
      && /credit balance is too low|billing_error/i.test(текст),
    /* ── ФОТО ЗА АДРЕСОЮ ТЯГНЕ МІСТ, ЯК ДЛЯ ІНШИХ ПРОВАЙДЕРІВ (наряд «Модель-збої-один-шлях») ──
       ЩО БУЛО. Блок `source:{type:"url"}` їхав в Anthropic як є, і кадр тягнув сам Anthropic: крамниця його не
       віддавала — 400 «Unable to download the file» на ВЕСЬ виклик (21 з 513 викликів прогону через міст 20.11, усі
       не-200 прогону), і опис образу з фото не приходив зовсім. ЩО ТЕПЕР. Те саме визначення, що в Gemini й OpenAI:
       байти тягне міст (CORS крамниць на нього не діє), кладе base64 у рідний блок Anthropic, а мертве фото лишає
       своє місце текстом «(image not delivered)» і лічиться в `x-images-dropped` — решта кадрів не зсувається
       (кожен іде під своїм підписом «Photo N:», `підписатиКадри` сторінки), і виклик іде. */
    підготувати: т => ПРОВАЙДЕРИ.find(x => x.ім === "gemini").підготувати(т),
    /* ── ТЕМПЕРАТУРА ДО CLAUDE НЕ ЇДЕ (наряд «Модель-збої-один-шлях») ──
       Моделі Claude, які кличе продукт (покоління 5: `claude-sonnet-5-6`, `claude-haiku-5-5`), приймають
       `temperature` лише типовою, а сторінка шле 0 (`ВИБІРКА_П`). Доти міст слав поле, діставав 400 «Sampling
       parameters…», знімав його й слав той самий запит удруге: 38 з 67 викликів с8 (прогін через міст 20.11) ішли
       двічі. Поле, яке модель відкидає, до неї тепер не йде зовсім — виклик один, `x-temperature: n/a`. */
    без_температури: true,
    відповідь: д => д,
  },
  {
    ім: "gemini", префікс: "gemini-", ключ: "GEMINI_API_KEY",
    /* ДВА МАРШРУТИ GOOGLE В ОДНОМУ ПРОВАЙДЕРІ. Старі моделі (NB2
       `gemini-3.1-flash-image`, текстові) — `:generateContent`; Nano Banana 2.1
       і далі — лише `/v1beta/interactions` (див. `через_interactions`). Решта
       провайдера — ключ, шапка, стеля часу, драбина, заголовки — спільна. */
    адреса: м => через_interactions(м)
      ? "https://generativelanguage.googleapis.com/v1beta/interactions"
      : "https://generativelanguage.googleapis.com/v1beta/models/"
        + encodeURIComponent(м) + ":generateContent",
    шапка: k => ({"content-type":"application/json", "x-goog-api-key":k}),
    змінна_думок: "GEMINI_THINKING",
    /* ── МИСЛЕННЯ З'ЇДАЄ СТЕЛЮ ВИВОДУ (спіймано першим живим прогоном) ─
       Flash-моделі Gemini мислять за замовчуванням, і `thoughtsTokenCount`
       рахується ПРОТИ `maxOutputTokens`. Проба зі стелею 16 віддала
       `finishReason: MAX_TOKENS`, 13 токенів виходу й ПОРОЖНІЙ текст. У
       реальному прогоні це вбивало б кожну руку: показ читає `stop_reason` і
       кидає «відповідь обрізано», бо судити обрізаний образ не можна.

       ЧОМУ НЕ ПРОСТО `thinkingBudget: 0`. Поле залежить від покоління:
       2.5 розуміє `thinkingBudget` (0 = вимкнути), 3.x — `thinkingLevel`
       ("minimal"/"low"/…), і надіслати обидва разом = 400. А `gemini-flash-latest`
       це АЛІАС: яке саме покоління за ним стоїть сьогодні, звідси не видно.
       Тому налаштування ЗАДАЄТЬСЯ ЗМІННОЮ, а на 400 через саме це поле міст
       ПОВТОРЮЄ запит без нього й каже про це заголовком. Вгадувати покоління
       за іменем аліаса означало б будувати на здогаді, який мовчки протухне. */
    думки: н => {
      const з = String(н || "").trim().toLowerCase();
      if (з === "as-is" || з === "як є") return [];
      if (з === "off") return [{thinkingBudget: 0}];
      if (/^\d+$/.test(з)) return [{thinkingBudget: parseInt(з, 10)}];
      if (з) return [{thinkingLevel: з}];
      /* «minimal» → «low» → budget 0 → без поля. 3.8 Flash minimal
         НЕ підтримує (документація: «minimal is not supported on 3.8 Flash»,
         підлога — low); без цього щабля каскад падав у thinkingBudget, який
         покоління 3 теж відкидає, і далі — у мислення за замовчуванням,
         тобто high: повільно й дорого (думки рахуються як вихід). Так 3.7
         Flash висів 85 с на пробі. */
      return [{thinkingLevel: "minimal"}, {thinkingLevel: "low"}, {thinkingBudget: 0}];
    },
    /* ── МОДЕЛЬ КАРТИНОК ВИМАГАЄ `responseModalities` ─────────
       СПІЙМАНО ПЕРШИМ ПРОГОНОМ: «Приміряти» повернуло ТЕКСТ — «Ось опис
       згенерованого фотореалістичного зображення…». Документація Google
       каже прямо: щоб модель віддала зображення, у `generationConfig`
       МУСИТЬ стояти `responseModalities: ["TEXT","IMAGE"]`; без нього
       image-модель чесно описує картинку словами. Мислення таким моделям
       не задаємо — воно для них не діє й лише ризикує 400. */
    картинкова: м => /image|nano-banana/i.test(String(м || "")),
    запит(т) { return через_interactions(т.model) ? запит_interactions(т) : this.запит_generate(т); },
    /* Interactions приймає одне повідомлення `user` (`input`); історія в нього —
       `previous_interaction_id`, якого міст не веде. Багатоповідомленевий запит
       на такій моделі — чесний 400 до мережі, а не мовчазне склеювання ролей. */
    перевірити_запит: т => {
      if (!через_interactions(т.model)) return null;
      const пов = т.messages || [];
      return (пов.length === 1 && пов[0].role === "user") ? null
        : "модель «" + т.model + "» іде через Interactions API: міст передає їй рівно одне повідомлення user, "
          + "отримано " + пов.length + (пов.length ? " (перше: " + (пов[0].role || "?") + ")" : "");
    },
    запит_generate: т => ({
      contents: (т.messages || []).map(п => ({
        // Gemini кличе бік моделі «model», Anthropic — «assistant». Роль
        // важить: без неї модель на третій репліці переказує саму себе.
        role: п.role === "assistant" ? "model" : "user",
        parts: (Array.isArray(п.content) ? п.content : [{type:"text", text:п.content}])
          .filter(б => б.type !== "image" || (б.source && б.source.data))
          .map(б => б.type === "image"
            ? {inline_data: {mime_type: б.source.media_type, data: б.source.data}}
            : {text: б.text}),
      })),
      generationConfig: Object.assign({maxOutputTokens: т.max_tokens},
        температура_тіла(т) === null ? {} : {temperature: температура_тіла(т)},
        /image|nano-banana/i.test(String(т.model || ""))
          ? {responseModalities: ["TEXT", "IMAGE"]}
          : (т._думки ? {thinkingConfig: т._думки} : {})),
    }),
    /* ── ФОТО ЗА АДРЕСОЮ: ТЯГНЕ ВОРКЕР, НЕ ТЕЛЕФОН ───────────
       Сторінка шле блок image із `source:{type:"url"}`. Google такого не розуміє, а Anthropic тягнув кадр сам
       і на мертвому валив увесь виклик 400 — тож байти тягне воркер для всіх трьох провайдерів: він сервер, CORS
       магазинів на нього не діє, і 46 політик перестають бути питанням.
       Фото, яке не завантажилось, ВИПАДАЄ з запиту (не валить його) і
       рахується в заголовку `x-images-dropped`, щоб сторінка назвала це. */
    підготувати: async т => {
      let випало = 0;
      /* ── ПАРАЛЕЛЬНО Й ІЗ СПІЛЬНОЮ СТЕЛЕЮ ВАГИ ─────────────────
         Доти фото тяглись ПО ЧЕРЗІ (одинадцять товарних фото = десятки секунд
         усередині стелі 85 с) і без спільної межі: Google приймає в одному
         запиті близько 20 МБ inline, а товарне фото буває 2–3 МБ, тож образ із
         десяти речей міг дати 400 самою вагою. Тепер тягнемо разом, кожне фото
         ≤ `СТЕЛЯ_ФОТО`, усі разом ≤ `СТЕЛЯ_ФОТО_РАЗОМ`; що не влізло —
         випадає й рахується в `x-images-dropped`, а не валить виклик. */
      const СТЕЛЯ_ФОТО = 4 * 1024 * 1024, СТЕЛЯ_ФОТО_РАЗОМ = 14 * 1024 * 1024;
      const блоки = [];
      for (const п of (т.messages || [])) {
        if (!Array.isArray(п.content)) continue;
        for (const б of п.content)
          if (б.type === "image" && б.source && б.source.type === "url") блоки.push(б);
      }
      const тягнути = async б => {
        const ctrl = new AbortController();
        const таймер = setTimeout(() => ctrl.abort(), 20000);
        try {
          const в = await fetch(б.source.url, {headers: {"accept": "image/*"}, signal: ctrl.signal});
          const тип = (в.headers.get("content-type") || "").split(";")[0].trim();
          /* Крамниця може не віддати MIME-тип: тоді вирішує сигнатура нижче.
             Явно непідтримуваний тип, помилки й межі ваги відсіюємо як раніше. */
          if (!в.ok || (тип && !тип_картинки(тип))) return null;
          const довжина = Number(в.headers.get("content-length"));
          if (Number.isFinite(довжина) && довжина > СТЕЛЯ_ФОТО) {
            await в.body?.cancel();
            return null;
          }
          const читач = в.body?.getReader();
          if (!читач) return null;
          const шматки = []; let розмір = 0;
          while (true) {
            const {done, value} = await читач.read();
            if (done) break;
            розмір += value.byteLength;
            if (розмір > СТЕЛЯ_ФОТО) { await читач.cancel(); return null; }
            шматки.push(value);
          }
          const байти = new Uint8Array(розмір); let зсув = 0;
          for (const шматок of шматки) { байти.set(шматок, зсув); зсув += шматок.byteLength; }
          /* СИГНАТУРА, НЕ ЗАГОЛОВОК: content-type крамниці бреше, а
             Gemini на чужі байти відповідає 400 «Unable to process input image»
             і валить увесь виклик. GIF Gemini не приймає взагалі; < 1 КБ — заглушка. */
          const справжній = сигнатура_картинки(байти);
          if (!справжній || байти.length < 1024) return null;
          return {б, тип: справжній, байти};
        } catch (_) { return null; }
        finally { clearTimeout(таймер); }
      };
      const здобуті = new Array(блоки.length);
      let наступний = 0;
      await Promise.all(Array.from({length: Math.min(4, блоки.length)}, async () => {
        while (наступний < блоки.length) {
          const i = наступний++;
          здобуті[i] = await тягнути(блоки[i]);
        }
      }));
      let разом = 0;
      /* ФОТО-513: кадр, що не дійшов, ЛИШАЄ СВОЄ МІСЦЕ — текстом «not delivered». Доти він просто
         зникав із запиту, і модель, яка лічить зображення, віддавала наступній речі чужий кадр. */
      const випав = б => { б.type = "text"; б.text = "(image not delivered)"; delete б.source; };
      for (let i = 0; i < здобуті.length; i++) {
        const з = здобуті[i];
        if (!з) { випало++; випав(блоки[i]); continue; }
        if (разом + з.байти.length > СТЕЛЯ_ФОТО_РАЗОМ) { випало++; випав(блоки[i]); continue; }
        разом += з.байти.length;
        let бін = ""; const шм = 0x8000;
        for (let i = 0; i < з.байти.length; i += шм) бін += String.fromCharCode.apply(null, з.байти.subarray(i, i + шм));
        з.б.source = {type:"base64", media_type: з.тип, data: btoa(бін)};
      }
      return випало;
    },
    відповідь(д, модель) {
      return через_interactions(модель) ? відповідь_interactions(д) : this.відповідь_generate(д);
    },
    відповідь_generate: д => {
      const к = (д.candidates || [])[0] || {};
      const частини = (к.content || {}).parts || [];
      const текст = частини.map(ч => ч.text || "").filter(Boolean).join("\n");
      /* ── КАРТИНКИ ПРОВОДЯТЬСЯ, А НЕ ВИКИДАЮТЬСЯ ───────────────
         Перекладач брав лише текстові частини, тож будь-яка згенерована
         картинка мовчки зникала: виклик «успішний», відповідь порожня. Для
         приміряння образу на власне фото це рівно та частина, заради якої
         виклик і робиться. Формат Anthropic має свій блок `image`, тож
         переклад іде в НЬОГО — сторінка й далі читає один контракт. */
      const картинки = частини
        .filter(ч => ч.inlineData || ч.inline_data)
        .map(ч => { const д2 = ч.inlineData || ч.inline_data;
          return {type:"image", source:{type:"base64",
                  media_type: д2.mimeType || д2.mime_type || ТИПОВИЙ_MIME_КАРТИНКИ,
                  data: д2.data}}; });
      const u = д.usageMetadata || {};
      return {
        content: [...(текст ? [{type:"text", text:текст}] : []), ...картинки],
        // `finishReason: "MAX_TOKENS"` мусить стати `stop_reason:"max_tokens"`,
        // інакше сторінка не помітить обрізаного хвоста й тестувальниця
        // судитиме стелю виводу замість образу.
        stop_reason: (к.finishReason === "MAX_TOKENS") ? "max_tokens"
                   : (к.finishReason || ТИПОВА_ПРИЧИНА_ЗУПИНКИ).toLowerCase(),
        /* ── КЕШОВАНІ ТОКЕНИ — ОДНИМ ІМЕНЕМ НА ОБОХ ПРОВАЙДЕРАХ (К-4) ──────────
           Сторінка читає формат Anthropic, де `input_tokens` — це вхід БЕЗ кешу, а
           прочитане з кешу стоїть окремо в `cache_read_input_tokens`. Google рахує
           інакше: документація generateContent про `promptTokenCount` каже прямо —
           «this is still the total effective prompt size meaning this includes the
           number of tokens in the cached content». Тож віддавати `cachedContentTokenCount`
           поруч із повним `promptTokenCount` означало б порахувати кеш ДВІЧІ (показ
           додає обидва поля). Тому тут кеш ВІДНІМАЄТЬСЯ — і два провайдери починають
           означати те саме число тим самим словом. */
        usage: {input_tokens: Math.max(0, (u.promptTokenCount || 0) - (u.cachedContentTokenCount || 0)),
                cache_read_input_tokens: u.cachedContentTokenCount || 0,
                output_tokens: (u.candidatesTokenCount || 0) + (u.thoughtsTokenCount || 0),
                // ОКРЕМИМ ЧИСЛОМ. Разом із текстовими токенами воно ховає
                // причину порожньої відповіді за словом «вихід».
                thinking_tokens: u.thoughtsTokenCount || 0},
        _провайдер: "gemini", _причина_сира: к.finishReason || null,
      };
    },
  },
  {
    /* ── OPENAI: ЛИШЕ ЗОБРАЖЕННЯ (наряд «Модель-примірка-на-OpenAI») ─────────────────────────────
       ЩО ВІДОМО З ДОКУМЕНТАЦІЇ (developers.openai.com, прочитано 19.11.2026; ключа в сесії нема, живого
       виклику не було):
       · `POST /v1/images/edits`, `Content-Type: application/json` (довідник «Create image edit»):
         `{model, prompt, images:[{image_url | file_id}] (1…16; image_url — URL або data:-URL, до 20 МБ),
          quality, size, complexity, output_format, moderation, safety_identifier, n}`;
         перше зображення — те, що редагують, решта — опорні (гайд, «Create a new image using image
         references»). Моделі `gpt-image-2.6-sunburst` / `gpt-image-2.6-flare` (сторінка цін, 19.11);
       · відповідь: `{data:[{b64_json}], output_format, quality, size, usage:{input_tokens,
         input_tokens_details:{image_tokens,text_tokens}, output_tokens, total_tokens}}`; `url` для
         GPT Image не підтримано; відмова безпеки — 400 `error.code = moderation_blocked`;
       · ціна — за токени зображення: вхід $8, вихід $30 за млн; текст входу $5 (там само).
       ЧОГО В ДОКУМЕНТАЦІЇ НЕМА: скільки токенів дає ОДНА примірка 2.6 — калькулятор гайда рахується
       скриптом сторінки, у тексті є лише таблиця «до gpt-image-2». Тому міст віддає `usage` і сам
       рахує гроші заголовком `x-cost-usd`: перше число — з першого живого виклику.
       Маршрут обирає ім'я: `gpt-image-`. Мислення, драбина й температура картинковій моделі не потрібні. */
    ім: "openai", префікс: "gpt-image-", ключ: "OPENAI_API_KEY",
    адреса: () => "https://api.openai.com/v1/images/edits",
    /* `content-type` JSON — тіло не multipart: довідник приймає `application/json` з `images[]`. */
    шапка: k => ({"content-type":"application/json", "authorization":"Bearer " + k}),
    картинкова: () => true,
    /* Температури в images/edits нема: заголовок `x-temperature` — `n/a`, а 400 зі словом sampling/temperature
       не лікується її зняттям (повтор був би тим самим платним запитом). */
    без_температури: true,
    /* Фото за адресою воркер тягне й кладе base64 так само, як для Gemini (одне визначення): магазин
       може не віддати фото самому OpenAI, а мертве посилання валило б увесь виклик 400. */
    підготувати: т => ПРОВАЙДЕРИ.find(x => x.ім === "gemini").підготувати(т),
    /* КАДР, ЩО НЕ ДІЙШОВ, — ВІДМОВА ДО ПЛАТНОГО ВИКЛИКУ. images/edits бере масив і ОДИН промпт: мертве фото
       стискало б масив зі зсувом номерів («photo 2» — уже светр, а не пальто), а заглушка `(image not delivered)`
       вклеювалась би в початок промпта. Тому будь-яке фото, що не дійшло, — 422 без виклику OpenAI: краще
       «не вдалось», ніж намальоване не тими речами (клас ФОТО-513). */
    після_підготовки: (т, випало) => випало
      ? "images/edits: " + випало + " фото за адресою не дійшло — виклик OpenAI не зроблено (масив зображень зсунув би номери речей)"
      : null,
    перевірити_запит: т => {
      const пов = т.messages || [];
      if (пов.length !== 1 || пов[0].role !== "user")
        return "модель «" + т.model + "» (OpenAI images/edits) бере рівно одне повідомлення user, отримано " + пов.length;
      const зобр = зображення_openai(пов[0]);
      if (!зобр.length) return "images/edits потребує щонайменше одного фото (блок image із base64 чи url)";
      if (зобр.length > 16) return "images/edits приймає до 16 зображень, отримано " + зобр.length;
      return null;
    },
    запит: т => {
      const м = (т.messages || [])[0] || {};
      const блоки = Array.isArray(м.content) ? м.content : [{type:"text", text:м.content}];
      return {
        model: т.model,
        prompt: блоки.filter(б => б.type === "text" && б.text).map(б => б.text).join("\n\n"),
        images: зображення_openai(м),
        quality: ЯКІСТЬ_ЗОБРАЖЕННЯ_OPENAI,
        complexity: СКЛАДНІСТЬ_ЗОБРАЖЕННЯ_OPENAI,
        size: "auto",
        n: 1,
      };
    },
    /* Кредити API скінчились: 429 `insufficient_quota` чи 400 `billing_hard_limit_reached` — міст
       називає це одним видом 402 `credits_exhausted`, як і в Anthropic. */
    без_кредитів: (статус, текст) => (статус === 429 || статус === 400)
      && /insufficient_quota|billing_hard_limit_reached|exceeded your current quota/i.test(текст),
    відповідь: д => {
      const кадри = ((д && д.data) || []).filter(к => к && к.b64_json);
      if (!кадри.length)
        return {_помилка: "OpenAI images/edits: у відповіді нема картинки"
                          + ((д && д.error && д.error.message) ? " · " + String(д.error.message).slice(0, 300) : "")};
      const u = (д && д.usage) || {}, дет = u.input_tokens_details || {};
      const формат = String((д && д.output_format) || "png").toLowerCase();
      const вхід_зобр = Number(дет.image_tokens) || 0;
      const вхід_текст = Number(дет.text_tokens) || (Number(u.input_tokens) || 0) - вхід_зобр;
      const вихід = Number(u.output_tokens) || 0;
      return {
        content: кадри.map(к => ({type:"image", source:{type:"base64",
                  media_type: "image/" + (формат === "jpg" ? "jpeg" : формат), data: к.b64_json}})),
        stop_reason: "end_turn",
        usage: {input_tokens: Number(u.input_tokens) || 0, cache_read_input_tokens: 0,
                output_tokens: вихід, thinking_tokens: 0},
        _провайдер: "openai", _причина_сира: null,
        _вартість_usd: (вхід_зобр * ЦІНА_OPENAI_ВХІД_ЗОБР + Math.max(0, вхід_текст) * ЦІНА_OPENAI_ВХІД_ТЕКСТ
                        + вихід * ЦІНА_OPENAI_ВИХІД_ЗОБР) / 1e6,
      };
    },
  },
];

/* Блоки image одного повідомлення → `images` OpenAI. base64 їде data:-URL, url — як є. */
function зображення_openai(п) {
  const блоки = Array.isArray(п && п.content) ? п.content : [];
  return блоки.filter(б => б.type === "image" && б.source
                          && (б.source.type === "url" ? б.source.url : б.source.data))
    .map(б => ({image_url: б.source.type === "url" ? б.source.url
                : "data:" + (б.source.media_type || ТИПОВИЙ_MIME_КАРТИНКИ) + ";base64," + б.source.data}));
}

/* ── NANO BANANA 2.1 І ДАЛІ — INTERACTIONS API, А НЕ generateContent ──
   ЩО ВІДОМО (ai.google.dev/gemini-api/docs/nanobanana і /interactions):
   · модель `gemini-nano-banana-2.1`; зразки коду для неї — лише
     `POST /v1beta/interactions`, а `generateContent` Google називає legacy:
     «all new models … will launch on the Interactions API»;
   · запит: `{model, input:[{type:"text",text}, {type:"image",mime_type,data}…],
     response_format:{type:"image"}, generation_config:{max_output_tokens,…}}`;
   · відповідь: `{status, steps:[{type:"model_output", content:[{type:"text",text} |
     {type:"image",data,mime_type}]}, …], usage:{total_input_tokens,
     total_output_tokens, total_thought_tokens, total_cached_tokens,
     total_tokens}, errors:[{code,message}]}`. Кроки `thought` можуть нести проміжні
     картинки — їх не беремо, лише `model_output`.
   НЕ ЗРОБЛЕНО НАВМИСНО: NB2 лишається на generateContent (його гасять пізніше, а
   шлях працює); перемикача в показі нема — маршрут визначає ім'я моделі.
   ЩО ТРЕБА ВИМІРЯТИ ЖИВИМ ПРОГОНОМ (з мережею): чи `total_input_tokens` включає
   кеш (тут, як у `promptTokenCount`, вважаємо, що ТАК), і чи приймає 2.1
   `temperature` (якщо ні — 400 із цим словом знімає поле сам, `x-temperature:
   dropped`). Список моделей — РЕГЕКС, а не перелік імен (див. коментар до
   ПРОВАЙДЕРИ): нове покоління nano-banana піде цим шляхом саме. */
function через_interactions(м) {
  return /nano-banana-(?:2\.[1-9]\d*|[3-9])/i.test(String(м || ""));
}

function запит_interactions(т) {
  const вхід = [];
  for (const п of (т.messages || [])) {
    for (const б of (Array.isArray(п.content) ? п.content : [{type:"text", text:п.content}])) {
      if (б.type === "image") {
        if (б.source && б.source.data)
          вхід.push({type:"image", mime_type: б.source.media_type, data: б.source.data});
      } else if (б.type === "text") вхід.push({type:"text", text: б.text});
    }
  }
  const темп = температура_тіла(т);
  return {
    model: т.model,
    input: вхід,
    response_format: {type: "image"},
    generation_config: Object.assign({max_output_tokens: т.max_tokens},
                                     темп === null ? {} : {temperature: темп}),
  };
}

/* Те саме, що віддає `відповідь_generate`: `content` (text/image у форматі Anthropic),
   `stop_reason`, `usage`. ПОМИЛКА ПРОВАЙДЕРА НЕ КОВТАЄТЬСЯ (СТАНДАРТ_КОДУ п.14): Interactions
   може віддати 200 зі `status:"failed"` або `errors` — це `_помилка`, яку воркер перетворює
   на 422 з текстом Google; порожня відповідь без помилки теж помилка, а не «успіх без картинки». */
function відповідь_interactions(д) {
  const статус = String((д && д.status) || "");
  const вихід = ((д && д.steps) || []).filter(к => к && к.type === "model_output")
    .flatMap(к => Array.isArray(к.content) ? к.content : []);
  const текст = вихід.filter(б => б.type === "text" && б.text).map(б => б.text).join("\n");
  const картинки = вихід.filter(б => б.type === "image" && б.data)
    .map(б => ({type:"image", source:{type:"base64", media_type: б.mime_type || ТИПОВИЙ_MIME_КАРТИНКИ, data: б.data}}));
  const помилки = ((д && д.errors) || []).map(е => ((е && е.code) ? String(е.code).slice(0, 120) + ": " : "") + ((е && е.message) || ""));
  const збій = ["failed", "cancelled"].includes(статус) || (помилки.length && !текст && !картинки.length)
    || (статус && !["completed", "incomplete"].includes(статус))
    || (!текст && !картинки.length);
  if (збій)
    return {_помилка: "Interactions API: status=" + (статус || ПІДПИС_БЕЗ_СТАТУСУ)
                      + (помилки.length ? " · " + помилки.join(" | ").slice(0, 400) : "")
                      + (!помилки.length && !текст && !картинки.length ? " · у відповіді нема ні тексту, ні картинки" : "")};
  const u = (д && д.usage) || {};
  return {
    content: [...(текст ? [{type:"text", text:текст}] : []), ...картинки],
    // `incomplete` — Google обірвав вихід (стеля токенів): сторінка читає це як max_tokens.
    stop_reason: статус === "incomplete" ? "max_tokens" : "end_turn",
    usage: {input_tokens: Math.max(0, (u.total_input_tokens || 0) - (u.total_cached_tokens || 0)),
            cache_read_input_tokens: u.total_cached_tokens || 0,
            // total_output_tokens БЕЗ думок (документований приклад: 7 + 20 + 22 = 49) —
            // як `candidatesTokenCount`, тож думки додаються, а не рахуються двічі.
            output_tokens: (u.total_output_tokens || 0) + (u.total_thought_tokens || 0),
            thinking_tokens: u.total_thought_tokens || 0},
    _провайдер: "gemini", _причина_сира: статус || null,
  };
}

function тип_картинки(т) {
  return /^image\/(jpeg|png|webp)$/i.test(т || "");
}

function сигнатура_картинки(б) {
  if (!б || б.length < 12) return null;
  if (б[0] === 0xFF && б[1] === 0xD8 && б[2] === 0xFF) return "image/jpeg";
  if (б[0] === 0x89 && б[1] === 0x50 && б[2] === 0x4E && б[3] === 0x47) return "image/png";
  if (б[0] === 0x52 && б[1] === 0x49 && б[2] === 0x46 && б[3] === 0x46
      && б[8] === 0x57 && б[9] === 0x45 && б[10] === 0x42 && б[11] === 0x50) return "image/webp";
  return null;
}

function заголовки(п) {
  return {
    "Access-Control-Allow-Origin": п,
    "Access-Control-Allow-Methods": "POST, OPTIONS, HEAD",
    "Access-Control-Allow-Headers": "content-type, x-lyusterko-token",
    // `_межіП()` у показі читає саме ці заголовки. Через проксі пісочниці їх не
    // було взагалі, і 429 на четвертій руці лишився без причини. Anthropic їх
    // шле; Gemini — ні, і тоді показ чесно скаже «заголовків лімітів нема».
    "Access-Control-Expose-Headers":
      "anthropic-ratelimit-requests-remaining, anthropic-ratelimit-requests-reset, " +
      "anthropic-ratelimit-tokens-remaining, anthropic-ratelimit-tokens-reset, " +
      "anthropic-ratelimit-input-tokens-remaining, anthropic-ratelimit-output-tokens-remaining, " +
      "retry-after, x-runs-left, x-provider, x-thinking, x-images-dropped, x-model, x-attempts, " +
      "x-temperature, x-cached-tokens, x-route, x-cost-usd, " +
      "x-bridge-error, x-bridge-colo, cf-placement, x-provider-colo",
    "Access-Control-Max-Age": "86400",
  };
}

/** Відповідь моделі потоком до сторінки. Обрив і стеля часу — подією `error`, як її пише сам Anthropic: сторінка
    складає з потоку ту саму відповідь і не лишається чекати на обірваному з'єднанні. */
function потік(тіло, стеля_с, скинути, обірвати) {
  const читач = тіло.getReader();
  return new ReadableStream({
    async pull(вихід) {
      try {
        const {done, value} = await читач.read();
        if (!done) return вихід.enqueue(value);
      } catch (e) {
        вихід.enqueue(new TextEncoder().encode("\n\nevent: error\ndata: " + JSON.stringify({type:"error",
          error:{type:"timeout_error", message:"міст: відповідь обірвалась (стеля " + стеля_с + " с): " + String(e).slice(0, 80)}}) + "\n\n"));
      }
      скинути();
      вихід.close();
    },
    cancel() { скинути(); обірвати(); },
  });
}

const відмова = (код, чому, п) =>
  new Response(JSON.stringify({error:{type:"міст", message:чому}}),
               {status:код, headers:{...заголовки(п), "content-type":"application/json"}});

export default {
  async fetch(запит, env) {
    const відповідь = await обробити(запит, env);
    // Вузол входу. Коли діє Placement, місце виконання називає Cloudflare у cf-placement.
    const вхід = запит.cf?.colo;
    if (/^[A-Z]{3}$/.test(вхід)) відповідь.headers.set("x-bridge-colo", вхід);
    return відповідь;
  },
};

/** Перевіряє доступ, готує один виклик і повертає відповідь для сторінки. */
async function обробити(запит, env) {
    const своє = new URL(запит.url).origin;
    // GET — сторінка-проба. Класти її нікуди не треба: досить відкрити адресу
    // воркера в браузері. Вона ж і перевіряє все, що нижче.
    if (запит.method === "GET") {
      const проба = ПРОБА.replace("__СТЕЛЯ_ВХОДУ_СИМВ__", String(СТЕЛЯ_ВХОДУ_СИМВ));
      return new Response(проба, {headers:{"content-type":"text/html; charset=utf-8", "cache-control":"no-store"}});
    }
    const п = запит.headers.get("Origin") || "";
    if (п !== своє && !дозволені(env).includes(п)) {
      const заборона = відмова(403, "походження не в списку: " + (п || "(порожнє)"), п || "null");
      заборона.headers.set("x-bridge-error", "origin");
      return заборона;
    }
    // Браузер приховує відмову на OPTIONS. ПРОБА може перевірити походження простим HEAD без токена.
    if (запит.method === "OPTIONS" || запит.method === "HEAD")
      return new Response(null, {status:204, headers:заголовки(п)});
    if (запит.method !== "POST") return відмова(405, "лише POST, GET, HEAD або OPTIONS", п);

    const токен = запит.headers.get("x-lyusterko-token") || "";
    const відомі = (env.TESTER_TOKENS || "").split(",").map(s=>s.trim()).filter(Boolean);
    if (!відомі.includes(токен)) return відмова(401, "невідомий токен", п);

    let тіло;
    try { тіло = await запит.json(); } catch { return відмова(400, "тіло не JSON", п); }

    const пров = ПРОВАЙДЕРИ.find(x => String(тіло.model || "").startsWith(x.префікс));
    if (!пров)
      return відмова(400, "невідомий провайдер для моделі «" + тіло.model + "» — "
                        + "ім'я мусить починатись на "
                        + ПРОВАЙДЕРИ.map(x=>x.префікс).join(" або "), п);
    const ключ = env[пров.ключ];
    if (!ключ) return відмова(500, "на мості нема секрета " + пров.ключ, п);

    тіло.max_tokens = Math.min(Number(тіло.max_tokens) || СТЕЛЯ_ВИХОДУ, СТЕЛЯ_ВИХОДУ);
    const розмір = JSON.stringify(тіло.messages || []).length;
    if (розмір > СТЕЛЯ_ВХОДУ_СИМВ)
      return відмова(413, "запит " + розмір + " симв — понад стелю " + СТЕЛЯ_ВХОДУ_СИМВ, п);

    /* Дешеві відмови — ДО лічильника: запит, який до Google не піде, не їсть добового прогону. */
    const неприйнятне = пров.перевірити_запит && пров.перевірити_запит(тіло);
    if (неприйнятне) return відмова(400, неприйнятне, п);

    // ЧЕСНО ПРО МЕЖУ: без KV лічильник не переживає перезапуск ізоляту, тобто
    // стеля м'яка. Тверда стеля живе не тут: у Anthropic — місячний ліміт
    // воркспейса й вимкнений автодолив; у Gemini — сама дармова квота.
    // ЗНАЧЕННЯ ЗАГОЛОВКА — ТЕЖ ASCII. Тире «—» тут кидало TypeError ще до
    // мережі (спіймано пробою). Те саме стосується ТОКЕНА: кириличний токен
    // тестувальниці не пройшов би вже в браузері, тож роздавати лише ASCII.
    /* ПРОГІН РЕЗЕРВУЄТЬСЯ ДО ФОТО, А ВІДМОВА ЗА ФОТО ЙОГО ПОВЕРТАЄ (дошка 16838, 16868): читання й запис лічильника стоять
       поруч, до `підготувати`, що тягне фото до 20 с. Читання до фото й запис після нього тримали read-modify-write на
       весь час завантаження: паралельні виклики одного токена читали те саме число й писали те саме +1 (8 викликів —
       списано 2), і межа доби переставала бути межею платних викликів. Відмова 422 `після_підготовки` — дешева, виклику
       провайдера нема, тож узятий прогін повертається (−1, не нижче 0). */
    let лишилось = "n/a", ключ_доби = null;
    if (env.COUNTER) {
      ключ_доби = "д:" + токен + ":" + new Date().toISOString().slice(0,10);
      const було = Number(await env.COUNTER.get(ключ_доби)) || 0;
      if (було >= ПРОГОНІВ_НА_ДОБУ)
        return відмова(429, "добова межа токена вичерпана: " + ПРОГОНІВ_НА_ДОБУ, п);
      await env.COUNTER.put(ключ_доби, String(було + 1), {expirationTtl: 172800});
      лишилось = String(ПРОГОНІВ_НА_ДОБУ - було - 1);
    }

    // Фото за адресою міст тягне сам (усі провайдери: `підготувати`)
    const випало_фото = пров.підготувати ? await пров.підготувати(тіло) : 0;
    const після_фото = пров.після_підготовки && пров.після_підготовки(тіло, випало_фото);
    if (після_фото && ключ_доби) {
      const тепер = Math.max(0, (Number(await env.COUNTER.get(ключ_доби)) || 0) - 1);
      await env.COUNTER.put(ключ_доби, String(тепер), {expirationTtl: 172800});
      лишилось = String(ПРОГОНІВ_НА_ДОБУ - тепер);
    }
    if (після_фото) {
      const в422 = new Headers();
      for (const [і,з] of Object.entries(заголовки(п))) в422.set(і,з);
      в422.set("content-type", "application/json");
      в422.set("x-runs-left", лишилось); в422.set("x-provider", пров.ім);
      в422.set("x-images-dropped", String(випало_фото));
      return new Response(JSON.stringify({error:{type:"провайдер", message: після_фото}}), {status:422, headers:в422});
    }
    /* ── СТЕЛЯ ЧАСУ Й ДРАБИНА МОДЕЛЕЙ (спіймано пробою) ────────
       Cloudflare ріже підзапит воркера, що мовчить ~100 с, і віддає йому
       відповідь 524 «error code: 524»; воркер віддавав її сторінці як є —
       125.6 с чекання й незрозумілий код. Проба на одне речення до
       `gemini-flash-latest` (форма thinkingBudget) висіла довше за цю стелю.
       Тепер: (1) кожен виклик провайдера має власну стелю `PROVIDER_TIMEOUT_S`
       (типово 85 с — нижче за чужі 100); (2) після стелі або 524/503/429
       береться НАСТУПНА модель із `GEMINI_FALLBACK` (через кому, напр.
       `gemini-2.5-flash-lite,gemini-2.5-flash`), і яка відповіла — у заголовку
       `x-model`; (3) коли драбина скінчилась — чесний 504 JSON із секундами й
       переліком спроб, а не чужий 524. Що моделі різні за швидкістю — вимір:
       14 → 3 → 72 с на однаковому запиті одного аліаса. */
    const стеля_с = Math.max(5, Number(env.PROVIDER_TIMEOUT_S) || 85);
    /* Драбина НЕ підміняє картинкову модель текстовою: `GEMINI_FALLBACK`
       містить текстові імена, і перехід на них дав би опис замість картинки
       (та сама вада, що й брак `responseModalities`, тільки мовчазна). */
    const _картинкова = пров.картинкова && пров.картинкова(тіло.model);
    const драбина = [тіло.model].concat(
      (пров.ім === "gemini" && !_картинкова ? (env.GEMINI_FALLBACK || "") : "").split(",")
        .map(s => s.trim()).filter(s => s && s !== тіло.model && s.startsWith(пров.префікс)));
    /* Потоком — лише коли сторінка про це просить (`Accept`) і провайдер його має: стара сторінка дістає цілий JSON. */
    const потоком = !!пров.потік && /text\/event-stream/.test(запит.headers.get("Accept") || "");
    const стук = async (модель) => {
      const ctrl = new AbortController();
      const таймер = setTimeout(() => ctrl.abort(), стеля_с * 1000);
      let відкрито = false;   // потік читає сторінка: стеля часу лишається за ним
      try {
        const відповідь = await fetch(пров.адреса(модель), {
          method:"POST", headers:пров.шапка(ключ),
          body:JSON.stringify(Object.assign(пров.запит(Object.assign({}, тіло, {model: модель})), потоком ? {stream: true} : {})),
          signal: ctrl.signal, redirect:пров.ім === "anthropic" ? "manual" : "follow",
        });
        if (відповідь.status >= 300 && відповідь.status < 400) throw new Error("Переспрямування API");
        if (потоком && відповідь.ok) {
          відкрито = true;
          return new Response(потік(відповідь.body, стеля_с, () => clearTimeout(таймер), () => ctrl.abort()),
                              {status: відповідь.status, headers: відповідь.headers});
        }
        const тіло_байти = await відповідь.arrayBuffer();
        return new Response(тіло_байти, {status: відповідь.status,
          statusText: відповідь.statusText, headers: відповідь.headers});
      } catch (e) {
        // стеля часу або мережа — синтетична відповідь, щоб драбина йшла далі
        return new Response("міст: провайдер не відповів за " + стеля_с + " с (" + String(e).slice(0, 80) + ")",
                            {status: 504});
      } finally { if (!відкрито) clearTimeout(таймер); }
    };
    // ── КАСКАД ФОРМ, А НЕ ОДИН ЗДОГАД (виміряно живим прогоном) ──
    // `thinkingLevel` розуміє покоління 3, `thinkingBudget` — 2.5, і надіслати
    // обидва разом = 400. Аліас `-latest` не каже, яке покоління за ним стоїть
    // СЬОГОДНІ: прогін показав, що `thinkingLevel` він відхилив. Зашити тепер
    // `thinkingBudget` означало б замінити один здогад іншим і мовчки
    // зламатись, коли аліас переїде. Тому форми пробуються по черзі, і лише
    // потім поле знімається зовсім. Порожній хвіст `null` — це «без поля».
    const форми = (пров.думки && !_картинкова ? пров.думки(env[пров.змінна_думок]) : []).concat([null]);
    let відп = null, думки_стан = "as-is", модель_ок = тіло.model;
    const спроби = [];
    const почато = Date.now();
    щабель: for (const модель of драбина) {
      модель_ок = модель;
      for (let i = 0; i < форми.length; i++) {
        тіло._думки = форми[i];
        думки_стан = форми[i] ? Object.keys(форми[i])[0] : (i ? "dropped" : "as-is");
        відп = await стук(модель);
        спроби.push(модель + ":" + думки_стан + "=" + відп.status);
        if (відп.status === 400) {
          const т400 = await відп.clone().text();
          /* 400 через саме поле вибірки (див. `температура_тіла`): знімаємо його ОДИН раз і
             повторюємо той самий щабель тією самою формою мислення — інакше «модель не
             приймає температуру» виглядало б як поломка моделі. */
          if (/temperature|top_p|top_k|sampling/i.test(т400) && !тіло._без_темп && !пров.без_температури
              && температура_тіла(тіло) !== null) {
            тіло._без_темп = true;
            спроби[спроби.length - 1] += "(temperature dropped)";
            i--;            // та сама форма мислення, вже без температури
            continue;
          }
          // 400 НЕ через мислення — чужа помилка, віддаємо як є, не крутимо каскад
          if (!/thinking|thought|effort|output_config/i.test(т400)) break щабель;
          /* ПРИЧИНА ВІДМОВИ — У СПРОБАХ (02.09: `gemini-3.7-flash` відхилив
             `thinkingLevel`, і чому — не було видно; наступна форма коштувала
             503 і 85 с тиші). Короткий текст помилки Google — ASCII-безпечно. */
          let чому = ""; try { чому = (JSON.parse(т400).error || {}).message || ""; } catch (_) { чому = т400; }
          спроби[спроби.length - 1] += "(" + чому.replace(/[^\x20-\x7E]/g, "?").replace(/\s+/g, " ").slice(0, 90) + ")";
          continue;
        }
        /* 503 «high demand» (спіймано пробою 02.09 на gemini-3.6-flash за 0.5 с) —
           сплеск, «зазвичай тимчасовий». Одна повторна спроба ТІЄЇ САМОЇ моделі
           через 2.5 с — дешевша за перехід на слабшу; лише потім драбина. */
        if (відп.status === 503 && !спроби.some(x => x.startsWith(модель + ":") && x.endsWith("=503") && x !== спроби[спроби.length - 1])) {
          await new Promise(r => setTimeout(r, 2500));
          відп = await стук(модель);
          спроби.push(модель + ":" + думки_стан + "=" + відп.status);
        }
        // стеля часу / чужий 524 / перевантаження / квота — наступний щабель драбини
        if ([504, 524, 503, 429].includes(відп.status)) continue щабель;
        break щабель;
      }
    }

    const вих = new Headers();
    for (const [і,з] of Object.entries(заголовки(п))) вих.set(і,з);
    відп.headers.forEach((з,і) => {
      if (/^(anthropic-ratelimit|retry-after)/i.test(і)) вих.set(і,з);
    });
    вих.set("content-type", "application/json");
    // Лише код вузла відповіді API. Це не cf-ray браузера і не доказ міста виконання моста.
    const вузол = /-([A-Z]{3})$/.exec(відп.headers.get("cf-ray") || "");
    if (вузол) вих.set("x-provider-colo", вузол[1]);
    вих.set("x-runs-left", лишилось);
    вих.set("x-provider", пров.ім);
    вих.set("x-thinking", думки_стан);
    вих.set("x-images-dropped", String(випало_фото));
    вих.set("x-model", модель_ок);
    /* ЯКИМ МАРШРУТОМ ПІШОВ ЗАПИТ — заголовком, щоб A/B між NB2 і 2.1 було видно на відповіді. */
    вих.set("x-route", пров.ім === "openai" ? "images-edits" : пров.ім !== "gemini" ? "messages"
                       : (через_interactions(модель_ок) ? "interactions" : "generateContent"));
    вих.set("x-attempts", спроби.join(" "));
    /* ASCII, як і решта значень (кирилиця в заголовку кидає TypeError ще до мережі):
       «n/a» — тим самим словом, що й `x-runs-left`, коли числа нема. */
    вих.set("x-temperature", тіло._без_темп ? "dropped"
                            : (пров.без_температури || температура_тіла(тіло) === null ? "n/a" : String(температура_тіла(тіло))));

    if (потоком && відп.ok) {
      вих.set("content-type", "text/event-stream; charset=utf-8");
      вих.set("cache-control", "no-store");
      return new Response(відп.body, {status:200, headers:вих});
    }
    const сире = await відп.text();
    if (пров.ім === "anthropic" && відп.status === 403) {
      let дані;
      try { дані = JSON.parse(сире); } catch { дані = null; }
      const причина = дані?.error;
      // У провайдера одна адреса й один дозвіл. Перенесення відхиленого запиту не дає нового дозволу.
      const відхилено = {error:{type:причина?.type || "permission_error",
        message:"Anthropic: " + (причина?.message || "доступ заборонено")}};
      const номер = відп.headers.get("request-id") || дані?.request_id;
      if (номер) відхилено.request_id = номер;
      return new Response(JSON.stringify(відхилено), {status:403, headers:вих});
    }
    if (відп.status === 504 || відп.status === 524)
      return відмова(504, "провайдер не відповів за " + Math.round((Date.now() - почато) / 1000)
                          + " с (стеля " + стеля_с + " с на спробу; спроби: " + спроби.join(", ") + "). "
                          + "Це латентність моделі, не міст: спробуй інше ім'я моделі або задай GEMINI_FALLBACK.", п);
    if (пров.без_кредитів && пров.без_кредитів(відп.status, сире))
      return new Response(JSON.stringify({error:{type:"credits_exhausted",
        message:"кредити API провайдера " + пров.ім + " скінчились: " + сире.replace(/\s+/g, " ").slice(0, 200)}}),
        {status:402, headers:вих});
    if (!відп.ok) return new Response(сире, {status:відп.status, headers:вих});
    let дані;
    try { дані = JSON.parse(сире); }
    catch { return відмова(502, "провайдер віддав не JSON: " + сире.slice(0,300), п); }
    const наш = пров.відповідь(дані, модель_ок);
    /* Збій, який провайдер віддав під 200 (Interactions: `status:"failed"`, `errors`, порожня
       відповідь), — це 422 з його текстом, а не «успіх» без картинки (СТАНДАРТ_КОДУ п.14).
       НЕ 502/503/504/429/524: саме їх `показ.html` (`модельП_блоки`) повторює двічі з паузами
       20 і 60 с, тобто платить ще два прогони з добового ліміту. Відмова за безпекою чи порожня
       картинка детермінована — повтор її не лікує; 422 показ не повторює й кидає з тілом. */
    if (наш && наш._помилка)
      return new Response(JSON.stringify({error:{type:"провайдер", message: наш._помилка}}),
                          {status:422, headers:вих});
    /* СКІЛЬКИ ВХОДУ ПРИЙШЛО З КЕШУ — ЗАГОЛОВКОМ (К-4). Без нього «кеш працює» лишалось
       би твердженням: тіло читає показ, а ручний огляд і проби дивляться на заголовки.
       ASCII, як і решта значень; `0` — кеш не влучив, і це теж факт. */
    /* Гроші за виклик — заголовком, а не здогадом: токени × ціна з `usage` самого OpenAI. */
    if (наш && typeof наш._вартість_usd === "number") вих.set("x-cost-usd", наш._вартість_usd.toFixed(4));
    вих.set("x-cached-tokens", String(((наш || {}).usage || {}).cache_read_input_tokens || 0));
    return new Response(JSON.stringify(наш), {status:200, headers:вих});
}


/* ── ВКЛАДЕНА СТОРІНКА-ПРОБА (GET) ────────────────────────────────────────
   Вона ж лежить окремим файлом `проба.html` — на випадок, коли треба
   перевірити ще й CORS зі СПРАВЖНЬОГО походження Pages, чого запит із
   самого воркера не перевіряє: там походження своє. */

const ПРОБА = `<!doctype html>\n<html lang="uk">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Проба мосту · Люстерко</title>\n<!--\n  НАВІЩО ЦЯ СТОРІНКА, А НЕ curl.\n  curl НЕ ПЕРЕВІРЯЄ CORS. Він шле запит і читає відповідь незалежно від того,\n  що сказав «Access-Control-Allow-Origin», — бо CORS накладає БРАУЗЕР, а не\n  сервер. Тобто зелений curl нічого не доводить про те, чи запрацює показ.\n  Ця сторінка ходить тим самим шляхом, що й показ: із того самого походження,\n  тим самим заголовком токена, тим самим тілом. Що спрацювало тут — спрацює там.\n\n  ДРУГЕ: вона на телефоні. curl на Android — це Termux і півгодини; ця\n  сторінка — посилання й одна кнопка.\n\n  ТРЕТЄ: вона окремо називає ТРИ різні поломки, які інакше зливаються в одне\n  «не працює»: міст не піднявся · міст живий, але не пускає · міст пускає,\n  а провайдер відмовляє (найчастіше — невірне ім'я моделі, 404).\n-->\n<style>\n  :root { color-scheme: light dark; }\n  body { font: 16px/1.5 system-ui, sans-serif; margin: 0; padding: 18px;\n         max-width: 720px; }\n  h1 { font-size: 20px; margin: 0 0 4px; }\n  p.тьм { color: #6b6b6b; margin: 4px 0 16px; font-size: 14px; }\n  label { display: block; font-size: 13px; color: #6b6b6b; margin: 12px 0 3px; }\n  input { width: 100%; box-sizing: border-box; padding: 10px; font-size: 15px;\n          border: 1px solid #bbb; border-radius: 8px; font-family: ui-monospace, monospace; }\n  button { margin-top: 16px; padding: 12px 18px; font-size: 16px; border: 0;\n           border-radius: 8px; background: #1a1a1a; color: #fff; width: 100%; }\n  button:disabled { opacity: .5; }\n  pre { white-space: pre-wrap; word-break: break-word; background: #f4f4f4;\n        padding: 12px; border-radius: 8px; font-size: 13px; margin-top: 16px;\n        font-family: ui-monospace, monospace; }\n  @media (prefers-color-scheme: dark) { pre { background: #1e1e1e; } }\n  .добре { color: #0a7d32; } .зле { color: #b00020; }\n</style>\n</head>\n<body>\n<h1>Проба мосту</h1>\n<p class="тьм">Перевір, чи приймає міст запити з цієї сторінки і чи відповідає модель.</p>\n<p class="тьм">Найбільший запит, який приймає цей міст: __СТЕЛЯ_ВХОДУ_СИМВ__ знаків.</p>\n\n<label>Адреса мосту</label>\n<input id="адреса" placeholder="https://lyusterko-mist.ТВІЙ.workers.dev" autocapitalize="off" spellcheck="false">\n<label>Токен (латиницею — кирилиця в заголовку HTTP не проходить)</label>\n<input id="токен" type="password" autocomplete="off" placeholder="tok-a1" autocapitalize="off" spellcheck="false">\n<label>Ім'я моделі</label>\n<input id="модель" value="gemini-3.5-flash-lite" autocapitalize="off" spellcheck="false">\n\n<button id="пуск">Перевірити міст</button>\n<pre id="вивід" aria-live="polite">Перевірка звернеться до вибраної моделі й витратить один прогін.</pre>\n\n<script>\n"use strict";\nconst $ = і => document.getElementById(і);\nconst в = $("вивід");\n\n/* Ті самі ключі, що читає показ, — щоб заповнене тут працювало і там. */\n(function(){\n  try{\n    const h = new URLSearchParams((location.hash || "").replace(/^#/, ""));\n    $("адреса").value = h.get("міст")   || localStorage.getItem("міст:адреса")\n      || (location.hostname.endsWith(".workers.dev") ? location.origin : "");\n    $("токен").value  = h.get("т")      || localStorage.getItem("міст:токен")  || "";\n    $("модель").value = h.get("модель") || localStorage.getItem("міст:модель") || "gemini-3.5-flash-lite";\n  }catch(_){}\n})();\n\n/** Показує місто за кодом вузла. Незнайомий код лишається видимим. */\nfunction місто(код) {\n  const міста = {VIE:"Відень", CMH:"Колумбус", IAD:"Ашберн", EWR:"Ньюарк", JFK:"Нью-Йорк",\n    ORD:"Чикаго", SJC:"Сан-Хосе", SFO:"Сан-Франциско", SEA:"Сіетл", DFW:"Даллас", ATL:"Атланта",\n    LAX:"Лос-Анджелес", MIA:"Маямі", WAW:"Варшава", FRA:"Франкфурт", KBP:"Київ", PRG:"Прага",\n    BUD:"Будапешт", OTP:"Бухарест", LHR:"Лондон", AMS:"Амстердам", CDG:"Париж"};\n  return міста[код] ? міста[код] + " (" + код + ")" : код;\n}\n\n/** Вхід у мережу Cloudflare, виконання Worker і вузол API можуть бути в трьох різних містах. */\nfunction маршрут(заг) {\n  const вхід = заг["x-bridge-colo"] || /-([A-Z]{3})$/.exec(заг["cf-ray"])?.[1];\n  const виконання = /^(?:remote|local)-([A-Z]{3})$/.exec(заг["cf-placement"])?.[1];\n  const рядки = [];\n  if (вхід) рядки.push("Вхід у Cloudflare · " + місто(вхід));\n  if (виконання) рядки.push("Виконання моста · " + місто(виконання));\n  if (заг["x-provider-colo"]) рядки.push("Вузол API · " + місто(заг["x-provider-colo"]));\n  return рядки.length ? рядки.join("\\n") + "\\n\\n" : "";\n}\n\nfunction повідомлення(клас, заголовок, текст){\n  const мітка = document.createElement("span");\n  мітка.className = клас;\n  мітка.textContent = заголовок;\n  в.replaceChildren(мітка, document.createTextNode(текст));\n}\n\n$("пуск").onclick = async () => {\n  const адреса = $("адреса").value.trim();\n  const токен  = $("токен").value.trim();\n  const модель = $("модель").value.trim();\n  if (!адреса || !токен){ в.textContent = "Потрібні адреса й токен."; return; }\n  /* Не-ASCII тут падає ще до мережі — краще сказати це словами, ніж дати\n     людині дивитись на TypeError у консолі, якої на телефоні нема. */\n  if (/[^\\x00-\\x7F]/.test(токен)){\n    в.textContent = "✗ Токен має не-ASCII символ. Заголовки HTTP приймають лише "\n                  + "латиницю й цифри — кириличний токен не пройде навіть до мосту.";\n    return;\n  }\n  try{\n    localStorage.setItem("міст:адреса", адреса);\n    localStorage.setItem("міст:токен", токен);\n    localStorage.setItem("міст:модель", модель);\n  }catch(_){}\n\n  $("пуск").disabled = true;\n  в.textContent = "Стукаю…\\nпоходження: " + location.origin;\n  const почато = Date.now();\n  let відп;\n  try{\n    відп = await fetch(адреса, {\n      method: "POST", redirect: "error",\n      headers: {"Content-Type":"application/json", "x-lyusterko-token": токен},\n      /* Найдешевший можливий запит: одне слово, стеля 16 токенів. Мета —\n         перевірити ШЛЯХ, а не якість моделі. Стеля 256, а не 16: Flash мислить\n         за замовчуванням, і думки рахуються ПРОТИ неї — на 16 весь бюджет\n         з'їдали думки, текст був порожній, а виглядало це як «модель мовчить». */\n      /* \`temperature: 0\` — ЩОБ ВИДНО БУЛО, ЧИ ВОНА ДОХОДИТЬ (рядок 158, 27.09.2026).\n         Маршрут \`gemini-\` будує тіло нанову й доти губив це поле мовчки; тепер\n         проба шле його тим самим шляхом, що й показ, а рядок «температура» нижче\n         каже, що міст поклав у запит до провайдера (заголовок \`x-temperature\`). */\n      body: JSON.stringify({model: модель, max_tokens: 256, temperature: 0,\n        messages: [{role:"user", content:[{type:"text",\n          text:"Відповідай одним словом українською: яка зараз пора року в Україні у вересні?"}]}]}),\n    });\n  }catch{\n    // Невдалий OPTIONS браузер приховує. HEAD перевіряє тільки походження, без коду та виклику моделі.\n    let перевірка;\n    try {\n      if (new URL(адреса).origin !== location.origin)\n        перевірка = await fetch(адреса, {method:"HEAD", redirect:"error", credentials:"omit"});\n    } catch { перевірка = null; }\n    if (перевірка?.status !== 403 || перевірка.headers.get("x-bridge-error") !== "origin") {\n      повідомлення("зле", "✗ Немає відповіді моста.", "\\n\\nПеревір адресу, доступ до мережі й стан моста.");\n      $("пуск").disabled = false; return;\n    }\n    відп = перевірка;\n  }\n\n  const заг = Object.fromEntries(відп.headers);\n  const сире = await відп.text();\n  const час = ((Date.now()-почато)/1000).toFixed(1);\n  let д; try{ д = JSON.parse(сире); }catch{ д = null; }\n\n  if (!відп.ok){\n    let підказка = "";\n    const провайдер = заг["x-provider"];\n    const назва = {anthropic:"Anthropic (Claude)", gemini:"Google (Gemini)", openai:"OpenAI"}[провайдер] || провайдер;\n    const від_моста = !провайдер && д?.error?.type === "міст";\n    if (відп.status === 403) {\n      if (назва) підказка = "Запит відхилив " + назва + ".\\nПеревір доступ до моделі й умови провайдера.";\n      else if (заг["x-bridge-error"] === "origin" || (від_моста && /^походження не в списку/.test(д.error.message)))\n        підказка = "Міст не пускає цю сторінку. Якщо довіряєш їй, впиши «" + location.origin + "» у ALLOWED_ORIGINS.";\n      else підказка = "У доступі відмовлено. Причину дивись у відповіді.";\n    }\n    else if (відп.status === 401 && від_моста) підказка = "Міст живий і пускає "\n      + "походження, але ТОКЕН невідомий.\\nПеревір секрет TESTER_TOKENS — через кому, без пробілів.";\n    else if (відп.status === 401 && назва) підказка = "Провайдер " + назва + " не прийняв ключ.";\n    else if (відп.status === 400) підказка = "Міст живий, але не впізнав модель.\\n"\n      + "Ім'я має починатись на gemini-, claude- або gpt-image-.";\n    else if (відп.status === 404) підказка = "МОДЕЛІ З ТАКИМ ІМЕНЕМ НЕМА.\\n"\n      + "Це найчастіша поломка: каталог Google рухається, і ім'я треба звірити\\n"\n      + "в AI Studio. Пробуй інші, міняючи лише поле «модель».";\n    else if (відп.status === 429) підказка = "Квота вичерпана або запити занадто часті.\\n"\n      + "На дармовому тарифі Gemini це 10–15 запитів на хвилину.";\n    else if (відп.status === 503) підказка =\n      "МОДЕЛЬ ПЕРЕВАНТАЖЕНА (сплеск попиту в Google, тимчасово). Міст уже спробував\\n"\n      + "двічі. Що робити: повторити за хвилину, або задати на воркері\\n"\n      + "GEMINI_FALLBACK=gemini-3.5-flash-lite — тоді міст сам перейде на неї,\\n"\n      + "а яка модель відповіла, покаже рядок «відповіла».";\n    else if (відп.status === 504 || відп.status === 524) підказка =\n      "МІСТ ПРАЦЮЄ — МОВЧИТЬ МОДЕЛЬ. Спроби й секунди — у тілі нижче.\\n"\n      + "Це латентність провайдера, не міст. Що робити: інше ім'я моделі в полі\\n"\n      + "«модель» (напр. gemini-2.5-flash-lite), змінна GEMINI_THINKING=off,\\n"\n      + "і GEMINI_FALLBACK=gemini-2.5-flash-lite,gemini-2.5-flash на воркері —\\n"\n      + "тоді міст сам перейде на наступну, коли основна мовчить.";\n    else if (відп.status === 500 && /секрета/.test(сире)) підказка =\n      "Міст живий, але секрета з ключем на ньому нема.\\n"\n      + "Додай GEMINI_API_KEY (або ANTHROPIC_API_KEY) у Variables and Secrets.";\n    повідомлення("зле", "✗ HTTP " + відп.status, "  ·  " + час + " с\\n\\n"\n      + (підказка ? підказка + "\\n\\n" : "") + маршрут(заг)\n      + (заг["x-attempts"] ? "Спроби · " + заг["x-attempts"] + "\\n\\n" : "")\n      + сире.slice(0, 900));\n    $("пуск").disabled = false; return;\n  }\n\n  const текст = д && (д.content||[]).map(б=>б.text||"").join(" ").trim();\n  const u = (д && д.usage) || {};\n  повідомлення("добре", "✓ Міст працює.", "  ·  " + час + " с\\n\\n"\n    + маршрут(заг) + "провайдер   : " + (заг["x-provider"] || "?") + "\\n"\n    + "відповіла   : " + (заг["x-model"] || "?") + (заг["x-attempts"] ? "  (спроби: " + заг["x-attempts"] + ")" : "") + "\\n"\n    + "модель      : " + модель + "\\n"\n    + "відповідь   : " + (текст || "(порожньо)") + "\\n"\n    + "токени      : вхід " + (u.input_tokens ?? "?") + " · вихід " + (u.output_tokens ?? "?")\n    + (u.thinking_tokens ? " (з них думок " + u.thinking_tokens + ")" : "") + "\\n"\n    + "мислення    : " + ({"thinkingLevel":"обмежене (рівень)",\n                          "thinkingBudget":"обмежене (бюджет)",\n                          "as-is":"як у моделі за замовчуванням",\n                          "dropped-after-400":"⚠ модель не приймає це поле — знято"}\n                         [заг["x-thinking"]] || заг["x-thinking"] || "?") + "\\n"\n    + "температура : " + (заг["x-temperature"] === "dropped"\n                          ? "⚠ модель не приймає це поле — міст зняв його й повторив запит"\n                          : !заг["x-temperature"] || заг["x-temperature"] === "n/a"\n                          ? "⚠ у запит не пішла — провайдер узяв свою"\n                          : заг["x-temperature"] + " — пішла в запит до провайдера") + "\\n"\n    + "stop_reason : " + (д?.stop_reason || "?") + "\\n"\n    + "прогонів    : " + (заг["x-runs-left"] || "n/a"));\n  $("пуск").disabled = false;\n};\n</script>\n</body>\n</html>\n`;
