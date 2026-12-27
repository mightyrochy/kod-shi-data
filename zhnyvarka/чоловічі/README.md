# Чоловічий одяг і взуття українського виробництва

**31 крамниця, 46 розділів, 110 перевірених сторінок товарів.** Стан на 27 грудня 2026 року.
20 крамниць у добірці дають одяг, 10 — взуття, BEGENTLE — обидві групи.
У [загальному списку](../магазини.tsv) вже були ARBER і BEZET. Ще 29 доменів для нього нові.
У щотижневих [рецептах](../рецепти.tsv) і серед адрес чинного каталогу на час перевірки не було жодного з цих доменів.

Для кожної крамниці є пробний рецепт, усього **31**. На перших сторінках 43 розділів знайдено 509 різних адрес.
Зі 110 перевірених сторінок товарів 99 знайдено за рецептами, 8 розібрано окремо, 3 виключено через країну виробництва.
На збережених сторінках [локальний читач](читач.py) прочитав **99 із 99** пробних карток. Спільний читач прочитав 81.
[Порівняння 18 карток](повторна-перевірка.tsv) показує стан і бал до та після змін, прочитані поля й застереження.
У [списку для ведучої #6058](для-6058.md) окремо описано, що досі втрачає спільний читач.

Перші 17 рядків [таблиці товарів](картки.tsv) — початкова вибірка з Legenda Class, BEZET / Teamv, Авіації Галичини,
HODA й Vasha Para. Щоб побачити всі 52 знайдені за рецептами моделі з українським виробництвом у картці,
виберіть `країна_в_картці = Україна` і `спосіб = проба`. Окремо перевірте стан читача, категорію, ціну, розмір,
наявність та відповідність фото конкретному варіанту.

## Де походження вказано на самій речі

У 15 крамницях **56 карток** прямо вказують Україну. У колонці «Україна» вказано кількість таких карток серед перевірених
у цій крамниці. Посилання веде до першоджерела. У колонці «Проба» перше число показує, скільки
товарів отримало стан `картка` у спільного читача, друге — скільки перевірено серед знайдених на перших сторінках.
Локальний читач пройшов усі проби з обох таблиць. Стан `картка` не гарантує повноти запису чи підтвердженого походження.

| Крамниця | Чоловічі розділи | Україна | Проба |
|---|---|---|---|
| Legenda Class | [Костюми](https://legendaclass.com/products/odyag/kostyumy/), [сорочки](https://legendaclass.com/products/sorochky/), [піджаки](https://legendaclass.com/products/odyag/pidzhaky/), [штани](https://legendaclass.com/products/odyag/shtany/), [пальта](https://legendaclass.com/products/verhnij-odyag/palto/) | [8 з 9](https://legendaclass.com/product/klasychnyj-temno-synij-cholovichyj-kostyum-2/) | 8 з 8 |
| BEGENTLE | [Костюми](https://begentle.ua/catalog/kostyumy/), [взуття](https://begentle.ua/catalog/vzuttya/) | [6 з 6](https://begentle.ua/product/kostyum-trijka-zi-100-shersti-chornogo-koloru/) · [лофери](https://begentle.ua/product/loferi-black-wave/) | 0 з 5 |
| Pobedov / Slavni | [Куртки](https://pobedov.com/catalog/kurtky/), [пальта](https://pobedov.com/catalog/palto/) | [3 з 3](https://pobedov.com/catalog/kurtky/kurtka-slavni-glacier-olyvkovo-korychnevyy-2xl/) | 3 з 3 |
| BEZET Market / Teamv | [Джинси прямі, звужені, mom fit](https://www.bezet.com.ua/category/jeans) | [3 з 3](https://www.bezet.com.ua/product/teamv-dzhinsy-muzhskie-pryamoye-iz-plotnogo-denima-loose-fit-serye-teamv00-9537361630) | 3 з 3 |
| minnim | [Джинси loose і relaxed](https://minnim.ua/dzhinsi/muzhskie-dzhinsi/) | [3 з 3](https://minnim.ua/dzhinsi/muzhskie-dzhinsi/dzhinsi-loose-straight-fit/dzhinsi-loose-straight-fit-concrete/) | 3 з 3 |
| Авіація Галичини | [Поло](https://www.aviatsiyahalychyny.com/men/polo/), [світшоти](https://www.aviatsiyahalychyny.com/men/sweatshirts/) | [1 з 4](https://www.aviatsiyahalychyny.com/men/polo/100-rokiv-ukrayinskoyi-aviatsiyi/) | 4 з 4 |
| OPIUM | [Базові футболки](https://opium.in.ua/dlya-cholovikiv/bazovi-futbolky-ta-mayky) | [3 з 3](https://opium.in.ua/dlya-cholovikiv/bazovi-futbolky-ta-mayky/cholovicha-bila-bazova-futbolka-stylyu-oversize) | 2 з 2 |
| Triko | [Футболки, халати, домашні комплекти](https://triko.com.ua/ua/g135133775-muzhskaya-odezhda) | [4 з 4](https://triko.com.ua/ua/p2071812556-futbolka-muzhskaya.html) | 2 з 3 |
| MAN’s SET | [Анатомічні боксери](https://manset.com.ua/nizhneye-belye/cholovichi-trusy/) | [3 з 3](https://manset.com.ua/nizhneye-belye/anatom-boksery/anatomicheskiye-boksery-classic/cholovichi-anatomichni-bokseri-z-bavovni-anatomic-classic-20-black-series-temno-zeleniy-2056-3/) | 3 з 3 |
| SMTH. | [Чоловічі боксери](https://smth-underwear.com/catalog/cholovikam/cholovicha-bilyzna/) | [2 з 2](https://smth-underwear.com/product/hrafitovi-cholovi-bokserky-zi-sportyvnoiu-rezynkoiu/) | 2 з 2 |
| HODA | [Кеди з нубуку та шкіри](https://www.hoda-ukraine.com.ua/product-category/choloviche-vzuttya/) | [3 з 3](https://www.hoda-ukraine.com.ua/product/nubukovi-tweens/) | 3 з 3 |
| Vasha Para | [Шкіряні шльопанці](https://vashapara.com.ua/choloviche-vzuttia/) | [2 з 2](https://vashapara.com.ua/cholovichi-shkiriani-riznokolorovi-shlopantsi-sk-1071-chornyibilyichervonyi) | 2 з 2 |
| Airstep | [Черевики](https://airstep.com.ua/man-boots/), [чоловіче взуття](https://airstep.com.ua/man/) | [10 з 12](https://airstep.com.ua/krosivki-cholovichi-shkiriani-chorni-8521-28/) | 4 з 9 |
| ClubShoes | [Шкіряні кросівки, черевики](https://clubshoes-kh.com/) | [3 з 3](https://clubshoes-kh.com/kopiya-cholovichi-shkiryani-krosivki-clubshoes-bezhevij-wave/) | 3 з 3 |
| Style Shoes | [Демісезонні й зимові черевики](https://style-shoes.mk.ua/ua/g23542182-muzhskaya-obuv) | [2 з 2](https://style-shoes.mk.ua/ua/p574240433-botinki-muzhskie-kozhanye.html) | 2 з 2 |

**Межі підтвердження**

- У Legenda Class [пальто](https://legendaclass.com/product/palto-choloviche-chorne-odnotonne-osin-zyma-3/) виготовлене в Україні, а [зелене поло](https://legendaclass.com/product/trykotazh-6/) — у Туреччині.
- В Airstep для [черевиків 593022](https://airstep.com.ua/chereviki-cholovichi-shkiriani-na-tsigeitsi-593022-chorni/) зазначено Харків, для [кросівок 593379](https://airstep.com.ua/krosivki-cholovichi-vologostiiki-na-khutri-593379-chorni/) — Китай. Так само виключено [черевики 593007](https://airstep.com.ua/chereviki-cholovichi-zamshevi-na-khutri-593007-chorni/). Для [8521-28](https://airstep.com.ua/krosivki-cholovichi-shkiriani-chorni-8521-28/) окремо вказані виробник і комплектуючі. Враховуємо місце виробництва готової пари.
- На BEZET звіряємо поле «Країна виробник». «Країна бренду» описує бренд. [MAN’s SET](https://manset.com.ua/about-us/) повідомляє про турецьке виробництво шкарпеток, а [SMTH.](https://smth-underwear.com/pro_nas/) описує швейне виробництво у Рівному.
- У чотирьох пробах Авіації Галичини тільки одна картка згадує місце пошиття. Для інших трьох є [заява виробника](https://www.aviatsiyahalychyny.com/individual-orders/).

## Де є заява про лінійку чи виробництво

Тут ще **16 крамниць**. За посиланням у третій колонці можна перевірити, про які вироби йдеться.
Перед додаванням товару потрібно підтвердити, що ця модель належить до заявленої української лінійки.
Якщо опис компанії згадує фабрику без переліку виробів, країна конкретної моделі залишається невідомою.

| Крамниця | Чоловічі розділи | Що підтверджує джерело | Проба |
|---|---|---|---|
| Etnodim | [Светри](https://etnodim.ua/cholovikam/svetry-cholovichi), [штани](https://etnodim.ua/cholovikam/cholovichi-shtany), [вишиванки](https://etnodim.ua/cholovikam/ua-cholovichi-vishivanki) | [Бренд повідомляє, що колекції шиють в Україні](https://etnodim.ua/) | 2 з 2 |
| GARD | [Штани](https://gard.com.ua/ua/muzhskie/shtani_9/), [худі та світшоти](https://gard.com.ua/ua/muzhskie/hudi-svitshoti_12/) | [Бренд описує власні виробничі потужності в Україні](https://gard.com.ua/) | 4 з 4 |
| ACE | [Худі, спортивні штани](https://ace.clothing/man/) | [Власне виробництво у Києві](https://ace.clothing/pro-brend/) | 3 з 3 |
| Батяр | [Футболки з принтами й вишивкою](https://www.batiar.com.ua/product-category/cholovichyy-odiah/) | [Виробник називає місцем власного виробництва Львів](https://www.batiar.com.ua/) | 2 з 2 |
| ARBER | [Поло й футболки](https://arber.ua/catalog/polo-ta-futbolki), [чоловічий розділ](https://arber.ua/catalog/muzskoe) | [ARBER повідомляє про власне виробництво в Україні](https://arber.ua/) | 2 з 2 |
| DIKO | [В’язані джемпери, светри](https://diko.com.ua/catalog/men) | [На головній сторінці трикотаж позначений як зроблений в Україні](https://diko.com.ua/) | 0 з 3 |
| DANSTAR | [Демісезонні куртки, штормівки](https://danstar.com.ua/shop/jackets) | [Фабрика заявляє власне виробництво в Україні та роздрібний продаж](https://danstar.com.ua/) | 0 з 2 |
| Turbat | [Термобілизна, флісові кофти](https://www.turbat.ua/turbat_ukrainian/men) | [Виробник заявляє, що весь одяг Turbat виготовляють в Україні](https://www.turbat.ua/) | 3 з 3 |
| Oslo Wear | [Чоловічі повсякденні костюми](https://www.oslo-wear.com/category/mens-classics) | [Бренд працює з виробництвами в Україні](https://www.oslo-wear.com/) | 2 з 2 |
| M8MATE | [Костюми з льону та конопель](https://m8mate.com.ua/product-category/boys/suits-cat/suits/) | [Бренд вказує власну майстерню в Києві](https://m8mate.com.ua/about/) | 1 з 2 |
| KOSTA | [Трикотажна білизна](https://kosta.ua/colovikam/48-bilizna/) | [Фабрика розташована у Горішніх Плавнях Полтавської області](https://kosta.ua/) | 3 з 3 |
| Desso Sneakers | [Високі кеди](https://desso-sneakers.com.ua/product-category/cholovichi/kedy-vysoki/), [літні кеди](https://desso-sneakers.com.ua/product-category/cholovichi/kedy-litni/) | [Окремо для високих і літніх кедів заявлено виготовлення в Україні](https://desso-sneakers.com.ua/product-category/cholovichi/kedy-vysoki/) · [літні](https://desso-sneakers.com.ua/product-category/cholovichi/kedy-litni/) | 4 з 4 |
| MERLE | [Анатомічні туфлі, черевики](https://merle.ua/choloviche-vzuttia/) | [Власне виробництво анатомічного взуття в Харкові](https://merle.ua/about/) | 3 з 3 |
| Stefano Collection | [Туфлі](https://stefano.com.ua/tufli-cholovichi), [черевики](https://stefano.com.ua/cherevyky-cholovichi), [сліпони](https://stefano.com.ua/lofery-cholovichi) | [Виробник описує львівську фабрику взуття](https://stefano.com.ua/pro-nas) | 4 з 4 |
| NV Brand | [Шкіряні кеди](https://nvbrand.ua/choloviche-vzuttya) | [Бренд повідомляє, що всі вироби виготовляються в Україні](https://nvbrand.ua/) | 1 з 2 |
| SLAT | [Туфлі-лофери](https://slat.com.ua/uk/catalog/choloviche-vzuttya) | [Виробник вказує Харків та українське виробництво](https://slat.com.ua/uk/about) | 3 з 3 |

Окремо залишили поза добіркою [MIDA](https://mida.ua/product-category/cholovicha-kolekcziya/) через гуртові пропозиції
без роздрібної ціни у пробах. Для [Sun’s House](https://sunshouse.com.ua/ua/muzhskie-kurtki/) з власним та імпортним
асортиментом не встановили країну перевірених моделей.

## Як користуватися даними

- [Магазини](магазини.tsv) містять умови відбору та виявлені проблеми для кожного домену. Перші вісім колонок читає
  `жниварка.читати_магазини`. Для обходу всього сайту задано `вимкнено`, стать за замовчуванням — `невідомо`.
- [Розділи](розділи.tsv) дають адресу кожної вітрини. У Airstep дві спільні адреси на сторінках взуття й черевиків
  пораховано один раз у підсумку. Загальну сторінку ARBER, вишиванки Etnodim і сліпони Stefano залишено для ручної перевірки.
- [Пробні рецепти](рецепти.tsv) обмежують пошук розділами та формою адреси. У Airstep дозволено лише дев’ять
  перевірених артикулів. Рецепти не перевіряють походження нових товарів автоматично.
- [Картки](картки.tsv) містять 110 унікальних адрес. На 56 зазначено Україну, ще на 51 країну конкретної моделі
  не встановлено. Для перевірки відсіву збережено три імпортовані моделі зі способом `виключено`. Для кожної
  картки є посилання на джерело. Спосіб `вручну` означає окремо відкриту картку, якої немає серед адрес, знайдених у пробі.
- `розміри_зліпка` показують, що прочитав браузер із розмітки. `розміри_запису` показують, що зберіг спільний
  читач. Колонки з суфіксом `_читача` теж показують його початкові результати. Це діагностичні значення, у них є помилки. Порожнє поле означає брак даних. Наявність кожного варіанта
  треба перевіряти окремо. У HODA, Desso та DANSTAR валюта відсутня в записі, хоча на сторінці є ціна в гривнях.
- Зі спільним читачем із 99 пробних карток 81 отримала стан `картка`, 13 — `нижче_порогу`, 5 — `неповна_розбірка`.
  Перевірено перші сторінки за збереженим HTML у Chromium з вимкненими скриптами крамниць. Для кожної проби відкрито
  по одному фото. Для трьох речей Turbat основна адреса дала HTTP 404, у таблиці вказано доступну мініатюру з картки.

### Як перевірити виправлення

Із теки `zhnyvarka` в [середовищі жниварки](../readme.md) виконайте тести без мережі. Друга команда покаже
сім крамниць, чиї формати доповнює локальний читач. Третя відкриє першу сторінку кожного вибраного розділу
й до трьох товарів кожної крамниці. Для вибору інших рецептів є `--магазини` з доменами через кому.

~~~
python3 -m unittest чоловічі.тест_читач
python3 -m чоловічі.читач --крамниці-json
python3 -m чоловічі.читач --журнал "$(mktemp -d)" --стеля 3
~~~

Для кожної проби використовуйте окремий журнал поза репозиторієм. У локального читача власний відбиток рецепта.
Зміна відбитка в тому самому журналі запускає нове коло зі стиранням попередніх сирих карток крамниці.

### Початкова проба спільним читачем

Запускайте команди з теки `zhnyvarka` у середовищі [жниварки](../readme.md). Перша показує вибрані крамниці без запитів.
Друга читає до трьох карток кожної з 18 доданих крамниць у новий тимчасовий журнал.

~~~
python3 виконавець.py --рецепти чоловічі/рецепти.tsv --крамниці-json
python3 виконавець.py --рецепти чоловічі/рецепти.tsv \
  --магазини begentle.ua,pobedov.com,minnim.ua,opium.in.ua,triko.com.ua,manset.com.ua,smth-underwear.com,diko.com.ua,danstar.com.ua,turbat.ua,oslo-wear.com,m8mate.com.ua,kosta.ua,airstep.com.ua,clubshoes-kh.com,style-shoes.mk.ua,nvbrand.ua,slat.com.ua \
  --журнал "$(mktemp -d)" --сторінок 1 --стеля 3 --пауза 2 --без-огляду
~~~

Новий запуск бере поточний асортимент, тому адреси можуть змінитись. Виконавець також додає відомі адреси домену
з каталогу, якщо вони там є. Результат проби залишається в окремому журналі. Щотижневий збір та опублікований каталог
ця добірка не змінює.
