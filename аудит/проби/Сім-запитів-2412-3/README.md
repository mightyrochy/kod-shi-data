# Сім запитів Марти, третій прогін, 24.12.2026

Та сама жінка, ті самі сім запитів, по три збори, показано образ руки 1 — продукту. Другий прогін —
`аудит/проби/Сім-запитів-2412-2/`. Між ними злито: #7331, #7334, #7336, #7337, #7340, #7341, #7342, #7343, #7344.

- Код: `claude/перехід-6704`, 60e5a2f9551ab86b646e1c3d4d57331213ab690e. Записи каталогу — з тієї самої вершини, 20 289 речей.
- Модель за підпискою, без моста. Кожен збір має свій сід. Збори незалежні: правки «вже бачила» (#7349, #7354) тут ще нема.

## Було — стало

| | було | стало |
|---|---|---|
| зборів із картками | 21 із 21 | 21 із 21 |
| заяв суду на один запропонований образ, руки 1 і 2 | 4,6 | 1,5 |
| заяв про обраний образ, на 21 збір | 90 | 14 |
| ремонт нічого не змінив | 5 із 21 | 12 із 21 |
| різних палітр | 3 | 3 |
| найчастіша палітра | 11 із 21 | 12 із 21 |
| запитів, де три збори дали не одну палітру | 3 із 7 | 1 із 7 |
| речей із бурою назвою (беж, кемел, коричневий, шоколад, коньяк) серед речей каталогу | 86 із 154 | 111 із 168 |
| сукня чи спідниця | 6 із 21 | 6 із 21 |
| речей, що повторились у зборах того самого запиту | 9, одягу 0 | 9, одягу 3 |
| різних речей каталогу в 21 образі | 128 на 154 місця | 128 на 168 місць |
| та сама пара рукавичок | 8 образів | 10 образів |
| головний убір у мороз | 8 із 15 | 12 із 18 |
| шарф у мороз | 6 із 15 | 12 із 18 |
| рукавички в мороз | 10 із 15 | 11 із 18 |
| берет | 1 із 21 | 3 із 21 |
| картки зі словами про колір її очей | 15 із 21 | 12 із 21 |

Час картки руки 1, секунди: було 91 (найдовше 161), стало 91 (найдовше 121). Усі картки: було 108 (161), стало 98 (131).
У другому прогоні сім зборів ішли по одному, решта по два. У третьому по одному йшов один збір («робота», 1: картка 91),
решта — по три водночас.

## Що з цього видно

1. **Суд замовк там, де говорив завжди.** K-OUT-01 і K-OUT-30 стояли в 72 і 70 % запропонованих образів, тепер не стоять
   ніде; K-SHO-01 — 48 % → 2 %. Перелік того, що лишилось, — нижче.
2. **Сукень і спідниць не побільшало.** Джинси й штани різного крою — 12 образів, костюм — 3, сукня — 5, спідниця — 1. У
   пулі їх досить; стилістка щоразу вибирає окремо й не знає, що вже показано. Це міняє #7349 з #7354.
3. **Бурого більше: дві третини речей замість 56 %.** Усі три палітри прогону мають бурувату основу, з волосся.
4. **День народження — `smart`, а не `formal`.** Верхів під день 650 замість 82; образи — дві сукні й
   спідниця. Взуття без підборів, повністю під цей день, у каталозі одна пара; решту 20 добрано найближчими.
5. **Повтори всередині запиту:** весілля — коричневе пальто; гори — коричневий светр і рукавички; щодень — пудрові джинси,
   бежева шапка й рукавички; її джинси — руда хустка й рукавички; робота — рукавички. Рукавичок у каталозі 16.
6. **У 9 з 21 образу на картці бракує фото однієї речі**, здебільшого головної: крамниця відповіла 429 (maxa.ua,
   25union.com.ua, stolyarchuk.com.ua) чи 403 (tm-beart.com). У кожної з цих речей у каталозі
   ще 4–7 фото, відмова стосується одного. Перевірені згодом адреси фото віддали. У другому прогоні відмови
   теж були. Чи так буде з комп'ютера жінки, звідси не видно: усі збори йшли з однієї адреси.

Її слова виконано: весілля без сукні й без чорного, день народження без підборів, її джинси на місці в усіх трьох, співбесіда
без костюма, у горах пуховик чи куртка, черевики й рукавички в кожному зборі, на роботу без светра з джинсами.

## Відповідь, що прийшла після початку збору

У «її джинси» і «збери мені образ на роботу» продукт на перше ж речення каже «збираю» і починає. Друге речення жінки («холодно,
але сухо») міняє нагоду, образи відкидаються, і картка пише «Натисни «Зібрати образи» ще раз». Скрипт цієї кнопки не тисне,
тож перші спроби стояли до кінця часу. Ці п'ять зборів («її джинси» ×3 і дві сцени приймання) зроблено без другого речення; у
другому прогоні воно в «її джинсах» було.

## Заяви суду: що звучить і що міняє

Запропонованих образів у 21 зборі, у руках 1 і 2, — 408. «Із замінами» — скільком заявам код дав, чим лагодити.

| код | правило | заяв | із замінами | в обраних образах | узяла заміну |
|---|---|---|---|---|---|
| `oversize_lets_wind_in` | K-OUT-38 | 167 | 0 | 5 | — |
| `heel_cost_on_walk` | K-SHO-16 | 97 | 0 | 3 | — |
| `outfit_metal_tone_unrepeated` | K-CRA-07 | 79 | 77 | 3 | 2 |
| `outfit_lighter_than_weather` | K-WEA-01 | 36 | 36 | 0 | — |
| `scheme_accent_colour_absent` | K-COL-03 | 35 | 35 | 0 | — |
| `outfit_dressiness_off_occasion` | K-KOH-01 | 28 | 27 | 0 | — |
| `outfit_scheme_accent_absent` | K-PAL-18 | 26 | 19 | 0 | — |
| `item_colour_outside_scheme` | K-PAL-03 | 24 | 0 | 0 | — |
| `trousers_only_layer_on_legs_in_frost` | K-WEA-07 | 19 | 0 | 1 | — |
| `outfit_multiple_foci` | K-CRA-02 | 15 | 0 | 1 | — |
| `outfit_value_scattered` | K-COL-01 | 15 | 14 | 0 | — |
| `outer_edges_nearly_coincide` | K-OUT-03 | 12 | 0 | 0 | — |
| `outfit_hem_reaches_shoes` | K-SHO-01 | 10 | 0 | 1 | — |
| `outfit_footwear_heavier_than_bottom` | K-SHO-02 | 10 | 10 | 0 | — |
| `volume_not_cancelled_by_volume` | K-OUT-21 | 9 | 9 | 0 | — |
| `trench_counted_as_warm_layer` | K-OUT-20 | 9 | 0 | 0 | — |

Решта кодів — по п'ять і менше. Майже завжди тепер не звучить жодна; найчастіша, K-OUT-38, стоїть у 41 %
запропонованих і в 5 обраних. Нуль в обраних не каже, що заява зайва: образ із нею могли саме через неї й не вибрати.

## Після прогону: «вже бачила» наживо, 25.12

Свіжа вершина переходу, 1c1f4eb2ddc64c028f573649e4e0e586b65b27b1, уже з #7349 і #7354. Два запити, у кожному одна жінка в одному
сеансі тисне «Зібрати ще раз» двічі. Показане доходить до вибору: у запиті стилістці 0, потім 2, потім 4 образи (руки 1 і 2).

| запит | збір 1 | збір 2 | збір 3 |
|---|---|---|---|
| день народження | сукня | светр і спідниця | сукня, інша |
| щодень | светр і штани | боді, спідниця, кардиган | джемпер і джинси |

Одяг руки 1 не повторився жодного разу. Повторились: черевики, сережки (день народження); шапка, рукавички, брошка (щодень). Це два
запити, а не весь набір.

## Скільки речей бачить стилістка

Різних речей місця, показаних за три збори: було → стало, далі — скільки в каталозі повністю під цей день.

| місце | робота | день народження | її джинси | весілля | гори | співбесіда | щодень |
|---|---|---|---|---|---|---|---|
| верх | 48 → 41 із 1855 | 43 → 45 із 650 | 46 → 43 із 2621 | 43 → 37 із 453 | 45 → 30 із 2873 | 42 → 48 із 1855 | 49 → 44 із 2862 |
| низ | 44 → 46 із 1686 | 44 → 44 із 953 | — | 46 → 42 із 703 | 36 → 39 із 2290 | 44 → 44 із 1686 | 47 → 47 із 2192 |
| верхній одяг | 41 → 40 із 1184 | 45 → 45 із 980 | 49 → 51 із 1513 | 46 → 39 із 767 | 45 → 46 із 1525 | 47 → 55 із 1629 | 48 → 45 із 1513 |
| взуття | 38 → 38 із 368 | 32 → 24 із 1 | 45 → 34 із 570 | 35 → 35 із 51 | 38 → 39 із 344 | 41 → 52 із 1136 | 45 → 45 із 570 |
| сумка | 36 → 41 із 1068 | 41 → 35 із 658 | 42 → 41 із 1222 | 44 → 39 із 416 | 48 → 45 із 1031 | 41 → 43 із 1068 | 39 → 42 із 1222 |
| убір | 29 → 26 із 78 | 32 → 29 із 60 | 29 → 30 із 198 | 31 → 28 із 38 | 38 → 36 із 198 | 33 → 32 із 78 | 25 → 30 із 198 |
| шарф | 36 → 34 із 272 | 37 → 31 із 93 | 36 → 33 із 319 | 34 → 29 із 84 | 34 → 29 із 319 | 32 → 33 із 272 | 27 → 28 із 319 |
| рукавички | 9 → 8 із 5 | 10 → 8 із 5 | 9 → 8 із 6 | 8 → 7 із 3 | 9 → 8 із 6 | 9 → 8 із 5 | 9 → 8 із 6 |
| сережки | 24 → 27 із 58 | 28 → 27 із 61 | 24 → 25 із 58 | 26 → 26 із 58 | 25 → 23 із 58 | 24 → 25 із 58 | 24 → 20 із 58 |

## Три сцени на приймання каталогу (#6058)

Тека `приймання/`: знімок картки руки 1, картки всіх рук (`*.json.gz`) і `речі.json` — id, сторінка крамниці й фото кожної речі.
Записи самих речей — за id, каталог вершини прогону.

| сцена | її слова | що дістала | фото |
|---|---|---|---|
| паєтки | «хочу щось із паєтками на вечірку» | чорна сукня й срібляста сумка, обидві в паєтках; у пулі 21 річ із паєтками | усі п'ять речей каталогу |
| її річ | фото блузки, «ось моя блузка, збери з нею образ на роботу» | її блуза на місці, з позначкою «твоя річ», у всіх чотирьох руках | бракує шоколадного кардигана 25union: крамниця дала 429 |
| на роботу | «збери мені образ на роботу» | сукня, пальто, чоботи, шапка, шарф, рукавички | усі |

Примірку не робили: вона йде через платний міст, дозволу на витрати нема.

Картки разом з іншими трьома руками — `картки/*.json.gz`. Нижче — рука 1. «Суд → стилістка» — заяви, які вона дістала про
обраний образ; «склад у ремонті» — що після них змінилося.

## робота

> мені завтра в офіс, нічого особливого, але вже нудить від светра з джинсами. на вулиці десь нуль і мокро
>
> Відповідь на запитання продукту: дрес-коду нема, їду автобусом

### Збір 1

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 91 с, усі картки за 91 с. Сід 101.

<table><tr><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/suknia-zhinocha-zymova-zi-spidnytseiu-hofre-856bgd/?attribute_pa_color=korichnevyiy"><img src="https://www.sunwin-store.com/wp-content/uploads/2023/10/IMG00157.webp" height=150></a><br>коньячна сукня-светр</td><td align=center valign=top width=130><a href="https://dolcedonna.com.ua/4525-bezhevoe-palto-midi-dliny-iz-shersti-alpaki-i-yagnenka-medi/"><img src="https://dolcedonna.com.ua/image/cache/catalog/W25-26/fon/IMG_6417-1000x1500.webp" height=150></a><br>пальто кольору кемел</td><td align=center valign=top width=130><a href="https://giardini-shoes.com/choboty-zhokeiky-zhinochi-gc/10351/"><img src="https://giardini-shoes.com/content/images/2/1200x1800l95mc0/choboty-zhokeiky-zhinochi-gc10351-52758778577650.webp" height=150></a><br>коньячні чоботи</td><td align=center valign=top width=130><a href="https://welfare.ua/bags/women/82067-khaki"><img src="https://welfare.ua/image/catalog/products/176928.jpg" height=150></a><br>коричнева сумка</td><td align=center valign=top width=130><a href="https://natalibolgar.com/ua/catalog/aksessuary/sergi/sergi_grace-015as-met-2.html"><img src="https://natalibolgar.com/upload/iblock/b64/7ig1b21bvz59a152lr3owhgdw2ctjgrv/4.jpg" height=150></a><br>сережки-підвіски</td><td align=center valign=top width=130><a href="https://wearme.ua/products/sharf-kashemir-odnotonnyy?variant=45462874587382"><img src="https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000029371_beige_1.jpg?v=1785425858" height=150></a><br>шарф кольору кемел</td></tr><tr><td align=center valign=top width=130><a href="https://honchstudio.com/products/beret-classic-cashemire-beige"><img src="https://cdn.shopify.com/s/files/1/0635/3138/5029/files/1_11zon_426fad0f-a187-487a-a9a4-1a94c0959e25.webp?v=1739447588" height=150></a><br>берет кольору кемел</td><td align=center valign=top width=130><br>щільні коричневі колготки<br>порада, без товару</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td><td align=center valign=top width=130><br>коричнева парасоля<br>порада, без товару</td></tr></table>

Ти сказала, що від светра з джинсами вже нудить, тому я взяла коньячну сукню-светр: в’язка лишається, а готовий образ складає одна річ. Лінію тут задає одне: коньячна сукня-светр облягає до талії й розширюється донизу, тож постать читається з виразною талією. Під твоє «десь нуль» я взяла пальто кольору кемел з вовни й альпаки, яке завдяки вовні зазвичай краще тримає тепло й форму, хоч це не гарантія, та кашеміровий шарф кольору кемел, теплоту якого оцінено як добру. На мокро й дорогу автобусом я обрала коньячні чоботи з натуральної шкіри: за даними крамниці для 37 розміру їхній підбор 1.5 см, він широкий і стоїть стійкіше за тонкий, але зваж, чи тобі буде зручно в них ходити. Бо надворі десь нуль, я додала шоколадні рукавички зі шкіри, утеплені светровою в’язкою. Для офісу я взяла сережки-підвіски зі штучними перлинами неправильної форми, щоб їхній блиск дав помітний акцент біля обличчя.

**Суд → стилістка:** K-OUT-38 `oversize_lets_wind_in` — без замін; K-SHO-16 `heel_cost_on_walk` — без замін. **Склад у ремонті:** зняла: нічого; поставила: головний убір.

### Збір 2

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 91 с, усі картки за 95 с. Сід 102.

<table><tr><td align=center valign=top width=130><a href="https://ricamare.com.ua/zhinocha-sorochka-ukrayinska-pava/2216/"><img src="https://ricamare.com.ua/content/images/17/1200x1800l95mc0/71251272662122.webp" height=150></a><br>бежева сорочка з народним орнаментом</td><td align=center valign=top width=130><a href="https://sezone.ua/shtany-klasychni-priamoho-kroiu/"><img src="https://sezone.ua/content/images/20/1200x1800l80mc0/71045040455732.webp" height=150></a><br>бежеві штани</td><td align=center valign=top width=130><a href="https://giardini-shoes.com/choboty-zhokeiky-zhinochi-gc/10345/"><img src="https://giardini-shoes.com/content/images/46/1200x1800l95mc0/choboty-zhokeiky-zhinochi-gc10345-14024835989376.webp" height=150></a><br>коньячні чоботи</td><td align=center valign=top width=130><a href="https://wearme.ua/products/palto-klasychne-z-paskom?variant=49264810459382"><img src="https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000035381_beige_1.jpg?v=1785405199" height=150></a><br>пальто кольору кемел</td><td align=center valign=top width=130><a href="https://welfare.ua/bags/women/6592-khaki"><img src="https://welfare.ua/image/catalog/products/176669.jpg" height=150></a><br>бежева сумка</td><td align=center valign=top width=130><a href="https://rito.ua/shapka-krupnoyi-v-yazky-z-m-yakoyi-vovny-yagnyat-temno-bezheva"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/512_dark_beige_recoloured-824x1236.webp" height=150></a><br>бежева шапка</td></tr><tr><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td><td align=center valign=top width=130><a href="https://nyni.shop/uk/products/earrings-feelings-pearls-gold-with-pearls"><img src="https://cdn.shopify.com/s/files/1/0859/9558/5826/files/IMG_4741.jpg?v=1763731370" height=150></a><br>сережки-кільця</td><td align=center valign=top width=130><a href="https://welfare.ua/accessories/scarves/woman-scarves/mi29-dbeige"><img src="https://welfare.ua/image/catalog/products/180987.jpg" height=150></a><br>бежевий шарф</td><td align=center valign=top width=130><a href="https://nyni.shop/uk/products/socks-air-grey"><img src="https://cdn.shopify.com/s/files/1/0859/9558/5826/files/91.jpg?v=1763369322" height=150></a><br>світло-сірі шкарпетки</td></tr></table>

Тобі вже нудить від светра з джинсами, тому головною тут стала бежева сорочка з народним орнаментом: червона вишита пташка, квіти й смуги дають образу виразний акцент. В офіс без дрес-коду бежеву сорочку з народним орнаментом беру з простою основою, щоб вишивка лишалася головною. Бежева сорочка з народним орнаментом і бежеві штани донизу йдуть рівно, тож лінія постаті продовжується без різких переломів. На погоду десь нуль у мене тут пальто кольору кемел і бежева шапка, тепло кожної з цих речей окремо оцінене як добре. Для мокрої погоди й дороги до автобуса залишаю коньячні чоботи з натуральної шкіри. Для розміру 37 крамниця вказує висоту підбора 1.5 см, він широкий і стоїть стійкіше за тонкий, але зваж, чи тобі буде зручно в цій парі під час ходи.

**Суд → стилістка:** K-SHO-16 `heel_cost_on_walk` — без замін. **Склад у ремонті:** зняла: нічого; поставила: шарф.

### Збір 3

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 74 с, усі картки за 88 с. Сід 103.

<table><tr><td align=center valign=top width=130><a href="https://natali-style.com.ua/index.php?route=product/product&path=1185&product_id=174"><img src="https://natali-style.com.ua/image/cache/catalog/foto/photo_2026-07-24_21-09-52-510x722.jpg" height=150></a><br>коричнева сукня-сорочка в клітинку</td><td align=center valign=top width=130><a href="https://bella-bicchi.com/catalog/zhinochyy-pukhovyk-basic-106604/"><img src="https://bella-bicchi.com/upload/iblock/ead/u523roydqg9fgzzp1xudnmxo9xe5fjvz/_MG_0188.jpg" height=150></a><br>шоколадний пуховик</td><td align=center valign=top width=130><a href="https://favoriteshoes.com.ua/16567-leberdes-choboti-osnn/"><img src="https://favoriteshoes.com.ua/upload/catalog/21700/21647/s_mg_5020.jpg" height=150></a><br>коричневі чоботи</td><td align=center valign=top width=130><a href="https://welfare.ua/bags/women/3925-lgrey"><img src="https://welfare.ua/image/catalog/products/176721.jpg" height=150></a><br>коричнева сумка</td><td align=center valign=top width=130><a href="https://wearme.ua/products/shapka-anhora-na-flisi?variant=47257620742390"><img src="https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000030295_powder_1.jpg?v=1785451650" height=150></a><br>пудрова шапка</td><td align=center valign=top width=130><br>щільні коричневі колготки<br>порада, без товару</td></tr></table>

Лінію тут тримає коричнева сукня-сорочка в клітинку: вона спадає донизу рівно, аж нижче литки, і веде постать суцільною вертикаллю. Тебе вже нудить від светра з джинсами, тому в офіс я даю тобі коричневу сукню-сорочку в клітинку, яка заміняє обидві ці речі одразу. Коли на вулиці десь нуль і мокро, а ти їдеш автобусом, у дорогу беру шоколадний пуховик із пуховим утеплювачем, дуже теплий як окрема річ, і пудрову шапку з ангори на флісі. Колір коричневої сукні-сорочки в клітинку та шоколадного пуховика повторює колір твоїх очей. Колір пудрової шапки виразно видно поруч із нейтральним відтінком, тож вона дає образу помітний акцент біля обличчя над шоколадним пуховиком. Для дороги на автобус залишаю коричневі чоботи з широким підбором 4 см, який стоїть стійкіше за тонкий, а чи зручно тобі буде в них ходити, вирішуєш ти.

**Суд → стилістка:** K-SHO-16 `heel_cost_on_walk` — без замін. **Склад у ремонті:** той самий.


## день народження

> в суботу у подруги др в ресторані. хочу гарно, але щоб не виглядало ніби я три години збиралась. підбори не вдягну
>
> Відповідь на запитання продукту: ввечері, туди на таксі

### Збір 1

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 83 с, усі картки за 99 с. Сід 201.

<table><tr><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/dzhemper-zhinochij-napivvovnyanij-iz-gorlovinoyu-chovnik-demisezonnij-2986pd/?attribute_pa_color=pudrovyiy"><img src="https://www.sunwin-store.com/wp-content/uploads/2026/09/2986-6.webp" height=150></a><br>пудровий светр</td><td align=center valign=top width=130><a href="https://25union.com.ua/katalog/yubky/spidnytsja-maksi-gofre-kamila-pudra/"><img src="https://25union.com.ua/image/cache/wp/gj/tovar/310-spidnytsja-maksi-gofre-kamila/07-999x999.webp" height=150></a><br>пудрова спідниця</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/vzuttya-3/choboty-cherevyky-ta-botyljony/cherevyky/zolotysti-cherevyky-zi-shkiry-dekorovani-merezhyvom"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/87944/sapogi-i-botinki-twinset-1-700x500.webp" height=150></a><br>кремові черевики з квітковим візерунком</td><td align=center valign=top width=130><a href="https://vilni.store/palto-vovniane-gloucester/"><img src="https://vilni.store/content/images/8/1200x1800l80nn0/gloucester_light_rose_42-85105903132963.webp" height=150></a><br>пудрове пальто</td><td align=center valign=top width=130><a href="https://skripka.com.ua/product/women/sumki/sumka-charlotte-rozheva"><img src="https://skripka.com.ua/wp-content/uploads/2026/06/19-4.jpg" height=150></a><br>пудрова лакована сумка-багет</td><td align=center valign=top width=130><a href="https://gepur.com/uk/product/sergi-47957"><img src="https://img.gepur.com/products/50000/47957/webp/origins/47957_1_1.webp?1738222698=" height=150></a><br>сережки-підвіски</td></tr><tr><td align=center valign=top width=130><br>щільні теплі бежеві колготки<br>порада, без товару</td></tr></table>

Цей склад тримається на довжині: пудрова спідниця сягає щиколотки чи підлоги й продовжує лінію постаті донизу. Ти хочеш гарно, але без враження довгих зборів, тому пудровий светр і пудрова спідниця тут одного кольору: виглядає ошатно й просто. Підбори ти не вдягнеш, тож я взяла кремові черевики з квітковим візерунком без підбора, а їхній золотистий блиск додає святковості для дня народження в ресторані. Для вечора в ресторані я додала сережки-підвіски: великі перлини неправильної форми на золотистих кільцях стають помітним акцентом біля обличчя. Для поїздки на таксі є пудрове пальто, яке продовжує колір образу, а велика бордова застібка під коміром дає йому виразну деталь. На святковий вечір пудрова лакована сумка-багет додає глянцевий блиск і не вибивається з кольору.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** той самий.

### Збір 2

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 88 с, усі картки за 88 с. Сід 202.

<table><tr><td align=center valign=top width=130><a href="https://stolyarchuk.com.ua/katalog/sukni/modjel_837_bjezh_kvitka_armani"><img src="https://stolyarchuk.com.ua/image/cache/webp/catalog/837%20%D0%BD%D0%BE%D0%B2%D1%96/0238_resized-1706x2560.webp" height=150></a><br>коричнева сукня з квітковим візерунком</td><td align=center valign=top width=130><a href="https://cooshwear.com/product/insulated-leather-barefoot-ankle-boots-thea-black"><img src="https://api.cooshwear.com/assets/coosh16720-1-1__preview.jpg" height=150></a><br>чорні черевики</td><td align=center valign=top width=130><a href="https://emmeliedelage.com/shuba-kapuchyno-lama-lusso/"><img src="https://emmeliedelage.com/content/images/7/1286x1800l80nn0/shuba-shokoladna-lama-lusso-14522251571894.webp" height=150></a><br>коричнева шуба</td><td align=center valign=top width=130><a href="https://emmeliedelage.com/sumka-zamsheva-shokoladna-elana/"><img src="https://emmeliedelage.com/content/images/24/1200x1800l80nn0/sumka-zamsheva-shokoladna-elana-79062043492007.webp" height=150></a><br>шоколадна сумка-багет</td><td align=center valign=top width=130><a href="https://natalibolgar.com/ua/catalog/aksessuary/sergi/sergi_grace-015as-met-2.html"><img src="https://natalibolgar.com/upload/iblock/b64/7ig1b21bvz59a152lr3owhgdw2ctjgrv/4.jpg" height=150></a><br>сережки-підвіски</td><td align=center valign=top width=130><br>щільні колготки шоколадного кольору<br>порада, без товару</td></tr></table>

Разом речі гарні тим, що коричнева сукня з квітковим візерунком прилягає по талії, а нижче розширюється, і лінія постаті виходить плавною. Колір, який мають коричнева сукня з квітковим візерунком і коричнева шуба, повторює колір твоїх очей. Ти сказала, що підбори не вдягнеш, тому я взяла чорні черевики без підбора. Тут сережки-підвіски з однією великою нерівною перлиною на кожній дають помітний акцент без набору прикрас, щоб було гарно й не виглядало, ніби ти довго збиралася. Я лишаю коричневу шубу, бо туди ти їдеш на таксі, хоча її вільний крій гріє не краще за прилеглий: крізь широкі рукави задуває. Тут шоколадна сумка-багет перегукується кольором із колготками, тож доповнення виглядають узгоджено.

**Суд → стилістка:** K-OUT-38 `oversize_lets_wind_in` — без замін; K-CRA-07 `outfit_metal_tone_unrepeated` — замін 6, взяла: сумка; K-CRA-02 `outfit_multiple_foci` — без замін. **Склад у ремонті:** зняла: сумка; поставила: сумка.

### Збір 3

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 74 с, усі картки за 88 с. Сід 203.

<table><tr><td align=center valign=top width=130><a href="https://25union.com.ua/katalog/platya/suknja-midi-z-aktsentnoju-linijeju-nyzu-lilit-karamel/"><img src="https://25union.com.ua/image/cache/wp/gj/tovar/508-suknja-midi-z-aktsentnoju-linijeju-nyzu-lilit/karamel/17.097196-999x999.webp" height=150></a><br>сукня кольору кемел</td><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/napivpalto-zhinoche-pryamogo-lakonichnogo-kroyu-demisezonne-2480bn/?attribute_pa_color=korichnevyiy"><img src="https://www.sunwin-store.com/wp-content/uploads/2026/09/2480_braun-14-scaled.webp" height=150></a><br>коричневе пальто</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/vzuttya-3/choboty-cherevyky-ta-botyljony/cherevyky/cherevyky-zi-shkiry-z-perforaciyeyu-na-shnurivci"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/86877/sapogi-i-botinki-prada-1-700x500.jpg" height=150></a><br>чорні глянцеві черевики</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/sumky/sumky-na-pleche/korychneva-shkiryana-sumka-iz-zolotystoyu-furnituroyu"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/86402/sumki-cherez-plecho-coccinelle-1-700x500.webp" height=150></a><br>коньячна сумка</td><td align=center valign=top width=130><a href="https://likeangel.com.ua/product/vyazana-troyanda-broshka-rozhevyj/"><img src="https://likeangel.com.ua/wp-content/uploads/2026/03/bez-nazvy-4-4-3.jpg" height=150></a><br>брошка</td><td align=center valign=top width=130><a href="https://gepur.com/uk/product/sergi-46478"><img src="https://img.gepur.com/products/50000/46478/webp/origins/46478_1_1.webp?1717091293=" height=150></a><br>сережки-кільця</td></tr><tr><td align=center valign=top width=130><a href="https://wearme.ua/products/sharf-kashemir-odnotonnyy?variant=45462874587382"><img src="https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000029371_beige_1.jpg?v=1785425858" height=150></a><br>шарф кольору кемел</td><td align=center valign=top width=130><br>щільні коричневі колготи<br>порада, без товару</td></tr></table>

Лінію образу веде сукня кольору кемел: вона облягає до стегон і розширюється лише знизу, тож постать читається однією плавною лінією з рухом унизу. Ти сказала, що підбори не вдягнеш, тому я взяла чорні глянцеві черевики на рівній платформі. На день народження подруги в ресторані ввечері брошка з м’якими напівпрозорими пелюстками дає образу святковий акцент. Ти хочеш гарно без враження довгих зборів, тож помітні прикраси тут лише брошка і сережки-кільця. Мені подобається, що сукня кольору кемел і коричневе пальто повторюють колір твоїх очей.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** зняла: нічого; поставила: шарф.


## її джинси

> купила темно-сині прямі джинси і не знаю з чим їх носити. треба щоб в п'ятницю і на роботу, і потім одразу в кіно
>
> Відповідь на запитання продукту: холодно, але сухо

### Збір 1

Погода дня: frost. Палітра: нейтралі + акцент: сірувато-жовто-бурий і помаранчевий. Картка за 94 с, усі картки за 108 с. Сід 301.

<table><tr><td align=center valign=top width=130><br>джинси<br>її річ</td><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/vodolazka-bazova-zhinocha-z-korotkim-rukavom-demisezonna-2859pd/?attribute_pa_color=rozovyiy-bezh"><img src="https://www.sunwin-store.com/wp-content/uploads/2026/08/2859_beige_4.webp" height=150></a><br>бежева водолазка</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/odyag/blejzery-ta-zhakety/odnobortni-zhakety/odnobortnyj-zhaket-v-prynt-gusyacha-lapka"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/88530/odnobortnyi-zhaket-v-print-gusinaya-lapka-1-700x500.jpg" height=150></a><br>жакет кольору кемел у клітинку</td><td align=center valign=top width=130><a href="https://yulashop.com.ua/zhinoche-kashemirove-palto-mirray-koloru-camel-yula/"><img src="https://yulashop.com.ua/content/images/37/1077x1460l80bl0/zhinoche-kashemirove-palto-mirray-koloru-camel-yula-68568200678041.webp" height=150></a><br>пальто кольору кемел</td><td align=center valign=top width=130><a href="https://welfare.ua/female-shoes/high-boots/1-25541-47-305-cognac-2026-2027"><img src="https://welfare.ua/image/catalog/products/181495.jpg" height=150></a><br>коньячні чоботи</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/sumky/tout/shkiryanyj-korychnevyj-tout-galleria"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87191/kozhanyi-korichnevyi-tout-galleria-1-700x500.jpg" height=150></a><br>коричневий шопер</td></tr><tr><td align=center valign=top width=130><a href="https://welfare.ua/accessories/belts/belt/vi-06-ginger"><img src="https://welfare.ua/image/catalog/products/177533.jpg" height=150></a><br>коньячний ремінь</td><td align=center valign=top width=130><a href="https://rito.ua/hustka-z-m-yakoyi-vovny-yagnyat-korycya"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/389_cinnamon_1-824x1236.webp" height=150></a><br>руда хустка</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/prykrasy-1/yuvelirni-vyroby-1/serezhky-1/serezhky-sweet-alhambra-iz-zolota"><img src="https://images.theoriginals.com.ua/cache/catalog/2026/DSCt_01096-700x500.jpg" height=150></a><br>сережки-пусети</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td><td align=center valign=top width=130><a href="https://rito.ua/shapka-z-vidvorotom-z-m-yakoyi-vovny-yagnyat-korycya"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/439_dark_red-824x1236.webp" height=150></a><br>руда шапка</td><td align=center valign=top width=130><br>щільні термоколготки чорні<br>порада, без товару</td></tr></table>

Лінію складу тримає те, що темно-сині джинси йдуть донизу рівно й ведуть постать спокійною вертикаллю. Я взяла для тебе жакет кольору кемел у клітинку, бо цей колір повторює колір твоїх очей і волосся. Коли на роботі чи потім у кіно знімеш пальто кольору кемел, дрібна клітинка жакета лишить образ виразним. Оскільки після роботи ти одразу йдеш у кіно, я обрала коньячні чоботи зі стійким підбором. Кольоровим акцентом тут працює руда хустка, бо її колір виразно видно поруч із нейтральним відтінком.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** зняла: нічого; поставила: головний убір.

### Збір 2

Погода дня: frost. Палітра: нейтралі + акцент: сірувато-жовто-бурий і помаранчевий. Картка за 89 с, усі картки за 89 с. Сід 302.

<table><tr><td align=center valign=top width=130><br>джинси<br>її річ</td><td align=center valign=top width=130><a href="https://morandi.ua/product/zhinoche-polo-z-dovhymy-rukavamy-u-kolori-kakao/"><img src="https://morandi.ua/wp-content/uploads/2025/10/41.jpg" height=150></a><br>коричневе поло</td><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/kardigan-zhinochij-na-zapah-trikotazhnij-demisezonnij-2222bg/?attribute_pa_color=bezhevyiy"><img src="https://www.sunwin-store.com/wp-content/uploads/2024/11/2222.6187_2.webp" height=150></a><br>бежевий кардиган</td><td align=center valign=top width=130><a href="https://alot.com.ua/palto_svetlo-korichnevoe_reglan"><img src="https://alot.com.ua/imgs/b862.jpg" height=150></a><br>пальто кольору кемел</td><td align=center valign=top width=130><a href="https://maxa.ua/cherevyky-2/"><img src="https://maxa.ua/wp-content/uploads/2025/02/b-2231-2-scaled-scaled.jpg" height=150></a><br>карамельні ботильйони</td><td align=center valign=top width=130><a href="https://welfare.ua/bags/women/8606-ginger"><img src="https://welfare.ua/image/catalog/products/176164.jpg" height=150></a><br>карамельна сумка-хобо</td></tr><tr><td align=center valign=top width=130><a href="https://natalibolgar.com/ua/catalog/aksessuary/sergi_pearl-013as-met-2.html"><img src="https://natalibolgar.com/upload/iblock/e1e/kw7mgowhpbny97vt3akku4bzcyp5gg3w/2.jpg" height=150></a><br>сережки-підвіски</td><td align=center valign=top width=130><a href="https://rito.ua/hustka-z-m-yakoyi-vovny-yagnyat-korycya"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/389_cinnamon_1-824x1236.webp" height=150></a><br>руда хустка</td><td align=center valign=top width=130><a href="https://diadia.ua/aksesuary/rukavytsi-d15410002/"><img src="https://diadia.ua/image/cachewebp/catalog/2025-10/27-10/D15410002_1-1500x2000.webp" height=150></a><br>світло-сірі рукавички</td><td align=center valign=top width=130><a href="https://honchstudio.com/products/beret-classic-cashemire-beige"><img src="https://cdn.shopify.com/s/files/1/0635/3138/5029/files/1_11zon_426fad0f-a187-487a-a9a4-1a94c0959e25.webp?v=1739447588" height=150></a><br>берет кольору кемел</td><td align=center valign=top width=130><a href="https://nyni.shop/uk/products/handmade-socks-cozy-black"><img src="https://cdn.shopify.com/s/files/1/0859/9558/5826/files/IMG_1285.jpg?v=1766508625" height=150></a><br>чорні шкарпетки</td></tr></table>

Разом коричневе поло та темно-сині джинси гарні тим, що донизу йдуть рівно, тож лінія постаті виходить спокійна й суцільна. Кольоровий акцент тут — руда хустка: цей колір виразно видно поруч із нейтральним відтінком. Для роботи й кіно потому я взяла карамельні ботильйони, бо в них стійкий каблук. Основою образу лишаються темно-сині джинси, хоча в такий холод на ногах тут лише вони.

**Суд → стилістка:** K-WEA-07 `trousers_only_layer_on_legs_in_frost` — без замін. **Склад у ремонті:** зняла: нічого; поставила: головний убір.

### Збір 3

Погода дня: frost. Палітра: нейтралі + акцент: сірувато-жовто-бурий і помаранчевий. Картка за 94 с, усі картки за 94 с. Сід 303.

<table><tr><td align=center valign=top width=130><br>джинси<br>її річ</td><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/svetr-zhinochij-zi-znimnim-komirom-homut-z-premilnoyi-vovni-demisezonnij-2843bg/?attribute_pa_color=burma"><img src="https://www.sunwin-store.com/wp-content/uploads/2025/07/2843_burma_5.webp" height=150></a><br>коричневий светр</td><td align=center valign=top width=130><a href="https://bella-bicchi.com/catalog/zhinoche-palto-stella-polare-25295/"><img src="https://bella-bicchi.com/upload/iblock/71a/gjs7ds0o36dh9vasdcwkdug6li4pew9v/cn4ve32ryf6vh0wzwcxyo8elvljiqkgp.jpg" height=150></a><br>пальто кольору кемел</td><td align=center valign=top width=130><a href="https://giardini-shoes.com/choboty-zhokeiky-zhinochi-q-40662-172-veliur-patagonia-n-kh/9978/"><img src="https://giardini-shoes.com/content/images/29/1200x1800l95mc0/57001759884653.webp" height=150></a><br>коричневі чоботи</td><td align=center valign=top width=130><a href="https://favoriteshoes.com.ua/20293-leberdes-sumka/"><img src="https://favoriteshoes.com.ua/upload/catalog/25400/25342/s_48922da7-a111-11f1-8e8e-04d4c4497b92_48922da9-a111-11f1-8e8e-04d4c4497b92.jpeg" height=150></a><br>коричнева сумка-хобо</td><td align=center valign=top width=130><a href="https://rito.ua/hustka-z-m-yakoyi-vovny-yagnyat-korycya"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/389_cinnamon_1-824x1236.webp" height=150></a><br>руда хустка</td></tr><tr><td align=center valign=top width=130><a href="https://rito.ua/shapka-krupnoyi-v-yazky-z-m-yakoyi-vovny-yagnyat-korycya"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/512_cinnamon_2-824x1236.webp" height=150></a><br>руда шапка</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td><td align=center valign=top width=130><a href="https://nyni.shop/uk/products/earrings-feelings-pearls-gold-with-pearls"><img src="https://cdn.shopify.com/s/files/1/0859/9558/5826/files/IMG_4741.jpg?v=1763731370" height=150></a><br>сережки-кільця</td><td align=center valign=top width=130><br>теплі коричневі термоколготки під джинси<br>порада, без товару</td></tr></table>

Рівні холоші темно-синіх джинсів продовжують прямий крій коричневого светра, тож постать читається однією прямою лінією. Для дня, коли з роботи ти йдеш одразу в кіно, я взяла коричневі чоботи зі стійким каблуком лише 1.5 см. Кольори коричневого светра та пальта кольору кемел повторюють колір твоїх очей і волосся. Кольоровий акцент тут тримають руда хустка і руда шапка, причому рудий біля шиї виразно видно поруч із нейтральним відтінком.

**Суд → стилістка:** K-SHO-01 `outfit_hem_reaches_shoes` — без замін. **Склад у ремонті:** той самий.


## весілля

> кличуть на весілля в лютому, я там майже нікого не знаю. сукні якось не моє, і чорне не хочу
>
> Відповідь на запитання продукту: ресторан, з обіду до ночі

### Збір 1

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 93 с, усі картки за 111 с. Сід 401.

<table><tr><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/odyag/kostyumy/kostyumy-z-shtanamy/bezhevyj-kostyum-zi-shtanamy-klosh"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/65245/kostyumy-versace-2-700x500.webp" height=150></a><br>брючний костюм кольору кемел</td><td align=center valign=top width=130><a href="https://solmar.com.ua/ua/catalog/bodi/bodi_s_asimmetrichnym_elementom_pink/"><img src="http://solmar.com.ua/upload/iblock/acc/bubble_pink_3109_4.png" height=150></a><br>пудрове боді</td><td align=center valign=top width=130><a href="https://emmeliedelage.com/botyliony-kapuchyno-joy-mini-na-shkiri/"><img src="https://emmeliedelage.com/content/images/31/1200x1800l80nn0/botyliony-kapuchyno-joy-mini-na-shkiri-14915954044198.webp" height=150></a><br>бежеві ботильйони</td><td align=center valign=top width=130><a href="https://bella-bicchi.com/catalog/zhinoche-palto-stella-polare-110097/"><img src="https://bella-bicchi.com/upload/iblock/04f/nyhqrqxuqqpb7wyjx9zoivqd5mz2y8vt/IMG_1161.jpg" height=150></a><br>коричневе пальто</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/ua/zhinkam/sumky/sumky-setchel/setchel-miss-sicily"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/85396/setchel-miss-sicily-1-700x500.jpg" height=150></a><br>портфель кольору кемел</td><td align=center valign=top width=130><a href="https://natalibolgar.com/ua/catalog/aksessuary/sergi_pearl-013as-met-2.html"><img src="https://natalibolgar.com/upload/iblock/e1e/kw7mgowhpbny97vt3akku4bzcyp5gg3w/2.jpg" height=150></a><br>сережки-підвіски</td></tr><tr><td align=center valign=top width=130><a href="https://welfare.ua/accessories/belts/belt/vi-06-ginger"><img src="https://welfare.ua/image/catalog/products/177533.jpg" height=150></a><br>коньячний ремінь</td></tr></table>

Ти сказала, що сукні не твоє, тож на весілля я беру для тебе брючний костюм кольору кемел. Чорне ти відклала, тому в мене тут пудрове боді, а зверху коричневе пальто. Облягаючий крій, у який вдягнене пудрове боді, тримає лінію талії чіткою під жакетом. На весіллі з обіду в ресторані сережки-підвіски з великими білими перлинами дають святковий акцент біля обличчя. Для весільного образу я поєднала коньячний ремінь із сережками: полірована срібляста пряжка перегукується з їхніми гладкими сріблястими дужками. У такий холод на ногах тут лише штани.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** той самий.

### Збір 2

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 90 с, усі картки за 98 с. Сід 402.

<table><tr><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/odyag/kostyumy/kostyumy-z-shtanamy/bezhevyj-kostyum-iz-bryukamy-v-polosku"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/84545/bezhevyi-kostyum-s-bryukami-v-polosku-3-700x500.webp" height=150></a><br>брючний костюм кольору кемел у смужку</td><td align=center valign=top width=130><a href="https://dolcedonna.com.ua/2723-yubka-tehas/"><img src="https://dolcedonna.com.ua/image/cache/catalog/products/2723/1-1000x1499.webp" height=150></a><br>верх кольору кемел</td><td align=center valign=top width=130><a href="https://maxa.ua/cherevyky-2/"><img src="https://maxa.ua/wp-content/uploads/2025/02/b-2231-2-scaled-scaled.jpg" height=150></a><br>карамельні ботильйони</td><td align=center valign=top width=130><a href="https://bella-bicchi.com/catalog/zhinoche-palto-stella-polare-110097/"><img src="https://bella-bicchi.com/upload/iblock/04f/nyhqrqxuqqpb7wyjx9zoivqd5mz2y8vt/IMG_1161.jpg" height=150></a><br>коричневе пальто</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/sumky/tout/korychnevyj-tout-z-tysnennyam"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/72929/korichnevyi-tout-s-tisneniem-1-700x500.webp" height=150></a><br>коричнева сумка</td><td align=center valign=top width=130><a href="https://nyni.shop/uk/products/earrings-feelings-pearls-gold-with-pearls"><img src="https://cdn.shopify.com/s/files/1/0859/9558/5826/files/IMG_4741.jpg?v=1763731370" height=150></a><br>сережки-кільця</td></tr><tr><td align=center valign=top width=130><br>щільні коричневі колготки<br>порада, без товару</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/shali-ta-sharfy/zhinochi-hustky/hustka-z-vovny-ta-shovku-bolduc-au-carre"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/86625/platki-i-sharfy-hermes-bolduc-au-carre-1-700x500.webp" height=150></a><br>руда хустка з геометричним візерунком</td></tr></table>

Тобі сукні якось не моє, тому на весілля я обрала брючний костюм кольору кемел у смужку: святковий образ складається без сукні. Чорного ти не хотіла, тож коричневе пальто, карамельні ботильйони й коричнева сумка продовжують теплу гаму, яку задає брючний костюм кольору кемел у смужку. Весілля в ресторані триває з обіду до ночі, тому я взяла карамельні ботильйони зі стійким каблуком. Для весілля сережки-кільця додають біля обличчя перлинну підвіску, помітну й тоді, коли ти в пальті. Прямий крій без прилягання в талії дає змогу м’яко заправити верх кольору кемел під жакет, і лінія постаті лишається цільною.

**Суд → стилістка:** K-CRA-07 `outfit_metal_tone_unrepeated` — замін 3, не взяла. **Склад у ремонті:** той самий.

### Збір 3

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 118 с, усі картки за 123 с. Сід 403.

<table><tr><td align=center valign=top width=130><a href="https://www.tm-beart.com/product/215-040-kostyum-mokko-pidzhak-z-pasmamy-z-vyshyvkoyu-ta-bryuky-2"><img src="https://www.tm-beart.com/wp-content/uploads/2025/12/img_1252-e1766299264448.jpg" height=150></a><br>коричневий брючний костюм</td><td align=center valign=top width=130><a href="https://diadia.ua/futbolky-topy/top-d11998057/"><img src="https://diadia.ua/image/cachewebp/catalog/2026-08/11-08/D11998057_1-1500x2000.webp" height=150></a><br>шоколадний верх</td><td align=center valign=top width=130><a href="https://vmma.com.ua/palto-klasyka-rozheve-osin"><img src="https://vmma.com.ua/image/cachewebp/catalog/Fall%202026/palto-klasyka-rozheve-osin6-900x1350.webp" height=150></a><br>пудрове пальто</td><td align=center valign=top width=130><a href="https://giardini-shoes.com/choboty-klasychni-zhinochi-d/10725/"><img src="https://giardini-shoes.com/content/images/26/1800x1800l95mc0/90610565122895.webp" height=150></a><br>чоботи кольору кемел</td><td align=center valign=top width=130><a href="https://skripka.com.ua/product/women/sumki/sumka-charlotte-rozheva"><img src="https://skripka.com.ua/wp-content/uploads/2026/06/19-4.jpg" height=150></a><br>пудрова лакована сумка-багет</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/ua/zhinkam/aksesuary/prykrasy-1/yuvelirni-vyroby-1/kilcya/nezamknena-kabluchka-zi-sribla"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/77624/ukrasheniya-kochut-2-700x500.webp" height=150></a><br>каблучка</td></tr><tr><td align=center valign=top width=130><a href="https://natalibolgar.com/ua/catalog/aksessuary/sergi/sergi_grace-015as-met-2.html"><img src="https://natalibolgar.com/upload/iblock/b64/7ig1b21bvz59a152lr3owhgdw2ctjgrv/4.jpg" height=150></a><br>сережки-підвіски</td></tr></table>

Ти сказала, що сукні якось не твоє, тож на весілля я взяла коричневий брючний костюм, де вишиті рудувато-коричневі смуги дають ошатність без сукні. Чорного ти не хочеш, тому шоколадний верх і чоботи кольору кемел продовжують теплу гаму поруч із коричневим брючним костюмом. Шоколадний верх прилягає до тіла, тож під коричневим брючним костюмом не додає зайвого об’єму й лінія постаті лишається рівною. Пудрова лакована сумка-багет виразно видна кольором поруч із нейтральним відтінком і повторює тон, який має пудрове пальто. Для ресторану з обіду до ночі я взяла сережки-підвіски: великі блискучі перлини дають помітний світлий акцент біля обличчя. Оскільки святкування триває з обіду до ночі, я обрала чоботи кольору кемел зі стійким каблуком. У такий холод на ногах тут лише штани, які входять у коричневий брючний костюм.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** зняла: нічого; поставила: верх, сережки.


## гори

> їдемо на вихідні в карпати, не кататись, просто гуляти. обіцяють -8 і сніг. хочу щоб тепло, але не як капуста
>
> Відповідь на запитання продукту: гулятимемо по кілька годин

### Збір 1

Погода дня: frost. Палітра: нейтралі + акцент: сірувато-жовто-бурий і помаранчевий. Картка за 98 с, усі картки за 108 с. Сід 501.

<table><tr><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/shali-ta-sharfy/zhinochi-sharfy/dvokolirnyj-sharf-z-firmovym-logo"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/49320/Dvuhcvetnyj-sharf-s-fyrmennym-logo-700x500.webp" height=150></a><br>помаранчевий шарф</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/ua/zhinkam/odyag/verhnij-odyag-1/puhovyky-ta-sportyvni-kurtky/korychnevyj-puhovyk-z-kyshenyamy"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/85389/korichnevyi-puhovik-s-karmanami-1-700x500.webp" height=150></a><br>бежевий пуховик</td><td align=center valign=top width=130><a href="https://cooshwear.com/product/ami-wool-blend-turtleneck-oversize-sweater-brown"><img src="https://api.cooshwear.com/assets/img_7251-ba3c7e__preview.jpg?w=1200&h=1200&mode=resize" height=150></a><br>коричневий светр</td><td align=center valign=top width=130><a href="https://ricamare.com.ua/zhinochi-shtani-z-trinitki/3612/"><img src="None" height=150></a><br>карамельні джогери</td><td align=center valign=top width=130><a href="https://emmeliedelage.com/cherevyky-chornyi-flotar-roux-na-flisi/"><img src="https://emmeliedelage.com/content/images/45/1200x1800l80nn0/cherevyky-chornyi-flotar-roux-na-flisi-54418510622390.webp" height=150></a><br>чорні черевики</td><td align=center valign=top width=130><a href="https://morandi.ua/product/v-iazana-shapka-uniseks-z-kashemirom-svitlo-korychneva/"><img src="https://morandi.ua/wp-content/uploads/2024/10/111-2.jpg" height=150></a><br>коричнева шапка</td></tr><tr><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td><td align=center valign=top width=130><br>бежевий комплект термобілизни<br>порада, без товару</td><td align=center valign=top width=130><a href="https://diadia.ua/aksesuary/shkarpetky-d14098004/"><img src="https://diadia.ua/image/cachewebp/catalog/2026-02/04-02/D14098004-1500x2000.webp" height=150></a><br>чорні шкарпетки</td><td align=center valign=top width=130><a href="https://welfare.ua/bags/women/66026-grey"><img src="https://welfare.ua/image/catalog/products/161249.jpg" height=150></a><br>коричневий рюкзак</td></tr></table>

Я почула твоє «хочу щоб тепло», тому склала разом бежевий пуховик, коричневий светр, карамельні джогери, чорні черевики, коричневу шапку, помаранчевий шарф і шоколадні рукавички. Ти сказала «але не як капуста», і на це тут відповідають самі матеріали: пуховий утеплювач у бежевому пуховику та вовна з акрилом у коричневому светрі. Під твої -8 °C і сніг тут є пух у бежевому пуховику, фліс і глибокий протектор у чорних черевиках та вовна з кашеміром у коричневій шапці. Для прогулянок по кілька годин я додала чорні шкарпетки з вовною, бавовною та еластаном. Карамельні джогери звужуються донизу, тож під просторим верхом коричневого светра лінія ніг лишається чіткою. Колір карамельних джогерів повторює колір твоїх очей і твого волосся. Колір помаранчевого шарфа виразно видно поруч із нейтральним відтінком, тож це яскравий акцент образу.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** той самий.

### Збір 2

Погода дня: frost. Палітра: нейтралі + акцент: сірувато-жовто-бурий і помаранчевий. Картка за 100 с, усі картки за 108 с. Сід 502.

<table><tr><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/svetr-zhinochij-zi-znimnim-komirom-homut-z-premilnoyi-vovni-demisezonnij-2843bg/?attribute_pa_color=burma"><img src="https://www.sunwin-store.com/wp-content/uploads/2025/07/2843_burma_5.webp" height=150></a><br>коричневий светр</td><td align=center valign=top width=130><a href="https://wearme.ua/products/shtany-steysi?variant=47362680160502"><img src="https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000030447_chocolate_1.jpg?v=1785582885" height=150></a><br>коричневі джогери</td><td align=center valign=top width=130><a href="https://onebyone.ua/odyag/puhovik-temno-bezhevogo-koloru-z-komirom-stijkoju-ta-kuliskoju-po-talii"><img src="https://onebyone.ua/image/catalog/00000045962/import_730274b726c0cfde04e7b5d6b7241901_3.jpg" height=150></a><br>коричневий пуховик</td><td align=center valign=top width=130><a href="https://emmeliedelage.com/cherevyky-shokoladnyi-flotar-roux-na-naturalnomu-khutri/"><img src="https://emmeliedelage.com/content/images/35/1200x1800l80nn0/cherevyky-shokoladnyi-flotar-roux-na-naturalnomu-khutri-54660448619592.webp" height=150></a><br>шоколадні черевики</td><td align=center valign=top width=130><a href="https://rito.ua/shapka-v-shyrokyj-rubchyk-bezheva"><img src="https://rito.ua/image/cachewebp/catalog/FW%2024-25/359_beige_2-824x1236.webp" height=150></a><br>бежева шапка</td><td align=center valign=top width=130><a href="https://dolcedonna.com.ua/4536-sherstyanoi-dvuhstoronnii-sharf-temno-sinego-cveta-kenni/"><img src="https://dolcedonna.com.ua/image/cache/catalog/W25-26/fon/IMG_6445-1000x1500.webp" height=150></a><br>коньячний шарф</td></tr><tr><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td><td align=center valign=top width=130><a href="https://favoriteshoes.com.ua/20293-leberdes-sumka/"><img src="https://favoriteshoes.com.ua/upload/catalog/25400/25342/s_48922da7-a111-11f1-8e8e-04d4c4497b92_48922da9-a111-11f1-8e8e-04d4c4497b92.jpeg" height=150></a><br>коричнева сумка-хобо</td><td align=center valign=top width=130><br>коричнева термобілизна<br>порада, без товару</td><td align=center valign=top width=130><a href="https://nyni.shop/uk/products/handmade-socks-cozy-black"><img src="https://cdn.shopify.com/s/files/1/0859/9558/5826/files/IMG_1285.jpg?v=1766508625" height=150></a><br>чорні шкарпетки</td></tr></table>

Ти хотіла тепло, тож під -8 і сніг я взяла коричневий пуховик із синтетичним утеплювачем, дуже теплу річ, а під нього коричневий светр із вовною та альпакою. Для прогулянок по снігу в Карпатах я обрала шоколадні черевики: у них хутро всередині, натуральна шкіра зовні та глибокий протектор. Щоб вийшло не як капуста, коричневі джогери звужуються донизу й збирають лінію ніг під об’ємним верхом. Мені подобається, що коричневий светр, коричневі джогери та коричневий пуховик тримаються одного тону, а різні фактури оживляють образ, хоча на знімку це видно слабше, ніж наживо. Колір, який мають коричневий светр, коричневі джогери, коричневий пуховик і коньячний шарф, повторює колір твоїх очей і волосся.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** той самий.

### Збір 3

Погода дня: frost. Палітра: нейтралі + акцент: сірувато-жовто-бурий і помаранчевий. Картка за 106 с, усі картки за 115 с. Сід 503.

<table><tr><td align=center valign=top width=130><a href="https://diadia.ua/verhniy-odjag/kurtka-d11298034/"><img src="https://diadia.ua/image/cachewebp/catalog/2026-09/06-09/D11298034_3-1500x2000.webp" height=150></a><br>руда куртка</td><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/svetr-zhinochij-zi-znimnim-komirom-homut-z-premilnoyi-vovni-demisezonnij-2843bg/?attribute_pa_color=burma"><img src="https://www.sunwin-store.com/wp-content/uploads/2025/07/2843_burma_5.webp" height=150></a><br>коричневий светр</td><td align=center valign=top width=130><a href="https://fromus.ua/ua/store/bryuki/shtani_12/"><img src="https://fromus.ua/content/images/10/870x1160l95mc0/80723485421712.webp" height=150></a><br>шоколадні джогери</td><td align=center valign=top width=130><a href="https://emmeliedelage.com/cherevyky-chornyi-flotar-roux-na-naturalnomu-khutri/"><img src="https://emmeliedelage.com/content/images/1/1200x1800l80nn0/cherevyky-chornyi-flotar-roux-na-naturalnomu-khutri-30117051419387.webp" height=150></a><br>чорні черевики</td><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/snud-zhinochij-iz-vovni-bebi-alpaka-ta-merinosa-zimovij-4033wt/?attribute_pa_color=ayvori"><img src="https://www.sunwin-store.com/wp-content/uploads/2026/10/4033_ivory_2-1.webp" height=150></a><br>кремова балаклава</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td></tr><tr><td align=center valign=top width=130><a href="https://welfare.ua/bags/women/3304-dbrn"><img src="https://welfare.ua/image/catalog/products/172205.jpg" height=150></a><br>шоколадний рюкзак</td><td align=center valign=top width=130><br>коричнева термобілизна<br>порада, без товару</td><td align=center valign=top width=130><a href="https://nyni.shop/uk/products/handmade-socks-cozy-milk"><img src="https://cdn.shopify.com/s/files/1/0859/9558/5826/files/photo_2024-11-1416.51.11.jpg?v=1765882467" height=150></a><br>кремові шкарпетки</td></tr></table>

Я почула, що ти хочеш тепла, тому для вихідних у Карпатах зібрала руду куртку, коричневий светр, шоколадні джогери, чорні черевики, кремову балаклаву та шоколадні рукавички. Під обіцяні -8 °C і сніг тут є руда куртка із синтетичним утеплювачем, шоколадні джогери з флісом та чорні черевики з хутром і глибоким протектором. Для кількох годин гуляння я взяла кремову балаклаву: вона оцінена як дуже тепла річ, а її широкий комір закриває шию й заходить на верх грудей. Під чорні черевики для снігової прогулянки я додала кремові шкарпетки з вовни. Прямий светр і звужені донизу джогери ведуть лінію постаті від рівного верху до зібраної щиколотки. Кольоровий акцент тут руда куртка: її колір виразно видно поруч із нейтральним відтінком. Колір шоколадних джогерів повторює колір твоїх очей і волосся.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** той самий.


## співбесіда

> в четвер співбесіда, айтішна компанія, сказали що в них вільно. костюм то занадто, а в чому на каву теж не піду
>
> Відповідь на запитання продукту: вранці, в офісі, надворі холодно

### Збір 1

Погода дня: cold. Палітра: тональна: сірувато-жовто-бурий і червонувато-бурий. Картка за 107 с, усі картки за 107 с. Сід 601.

<table><tr><td align=center valign=top width=130><a href="https://sarahberlin.com/uk/katalog/bryuki-shorti/shyroki-shtany-zi-strilkamy-z-figurnym-poyasom-z-italijskoyi-kostyumnoyi-tkanyny/"><img src="https://sarahberlin.com/image/cache/catalog/products/1079/img_7584-2-1000x1500.jpg" height=150></a><br>бежеві штани</td><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/vodolazka-bazova-zhinocha-z-korotkim-rukavom-demisezonna-2859pd/?attribute_pa_color=rozovyiy-bezh"><img src="https://www.sunwin-store.com/wp-content/uploads/2026/08/2859_beige_4.webp" height=150></a><br>бежева водолазка</td><td align=center valign=top width=130><a href="https://emmeliedelage.com/zhaket-shokoladnyi-sabi/"><img src="https://emmeliedelage.com/content/images/4/1350x1800l80nn0/zhaket-shokoladnyi-sabi-54476371710003.webp" height=150></a><br>шоколадний жакет</td><td align=center valign=top width=130><a href="https://25union.com.ua/katalog/palto/palto-prjamogo-syluetu-z-palantynom-mariel-karamel/"><img src="https://25union.com.ua/image/cache/wp/gj/tovar/507-palto-prjamogo-syluetu-z-palantynom-mariel/karamel/17.097964-999x999.webp" height=150></a><br>пальто кольору кемел</td><td align=center valign=top width=130><a href="https://welfare.ua/female-shoes/shoes/1-24254-47-310-camel-2026-2027"><img src="https://welfare.ua/image/catalog/products/181216.jpg" height=150></a><br>лофери кольору кемел</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/sumky/tout/shkiryana-korychneva-sumka-fiamma"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/74940/sumki-cherez-plecho-salvatore-ferragamo-fiamma-1-700x500.webp" height=150></a><br>сумка кольору кемел</td></tr><tr><td align=center valign=top width=130><a href="https://wearme.ua/products/sharf-kashemir-odnotonnyy?variant=45462874587382"><img src="https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000029371_beige_1.jpg?v=1785425858" height=150></a><br>шарф кольору кемел</td><td align=center valign=top width=130><a href="https://gepur.com/uk/product/sergi-47957"><img src="https://img.gepur.com/products/50000/47957/webp/origins/47957_1_1.webp?1738222698=" height=150></a><br>сережки-підвіски</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/ua/zhinkam/aksesuary/prykrasy-1/yuvelirni-vyroby-1/braslet/tekstylnyj-braslet-trinity-iz-zolotym-pidvisom"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/81643/tekstilnyi-braslet-trinity-s-zolotym-podvesom-3-700x500.webp" height=150></a><br>браслет-шнурок</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td><td align=center valign=top width=130><br>теплі коричневі шкарпетки<br>порада, без товару</td></tr></table>

Довжина тут працює разом: пальто кольору кемел нижче литки та бежеві штани до підлоги ведуть лінію постаті донизу. Ти сказала, що костюм занадто, тому для співбесіди я поєднала шоколадний жакет з бежевими штанами: це не костюмна пара. Щоб це не було вбрання просто на каву, є шоколадний жакет з гладкої костюмної тканини: він додає образу для офісу зібраності. Для холодної погоди тут пальто кольору кемел з пальтової вовни та шарф кольору кемел з кашеміру, і кожну з цих речей окремо оцінено як добру за теплом. На холодну дорогу я взяла шоколадні рукавички з натуральної шкіри з в’язаним утеплювачем.

**Суд → стилістка:** K-OUT-38 `oversize_lets_wind_in` — без замін. **Склад у ремонті:** зняла: нічого; поставила: рукавички.

### Збір 2

Погода дня: cold. Палітра: нейтралі + акцент: сірувато-жовто-бурий і помаранчевий. Картка за 84 с, усі картки за 98 с. Сід 602.

<table><tr><td align=center valign=top width=130><a href="https://rito.ua/ob-yemnyj-dzhemper-z-vovny-ta-moheru-na-udzykah-bezhevyj"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/2092sh_7625_beige_1-824x1236.webp" height=150></a><br>светр кольору кемел</td><td align=center valign=top width=130><a href="https://onebyone.ua/shtani/shtani-zavuzheni-bezhevogo-koloru-serednoi-posadki"><img src="https://onebyone.ua/image/catalog/00000040726/import_760b6c2e1167134bd9e5bea5a1c792b7_3.jpg" height=150></a><br>бежеві штани</td><td align=center valign=top width=130><a href="https://giardini-shoes.com/lofery-zhinochi-v/10067/"><img src="https://giardini-shoes.com/content/images/18/1200x1800l95mc0/92537749363948.webp" height=150></a><br>коньячні лофери</td><td align=center valign=top width=130><a href="https://dolcedonna.com.ua/4749-sherstyanoe-dlinnoe-palto-klassicheskogo-bezhevogo-pokroya-kolman/"><img src="https://dolcedonna.com.ua/image/cache/catalog/W26-27/fon/5edf-1000x1500.webp" height=150></a><br>пальто кольору кемел</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/sumky/tout/pryamokutnyj-tout-zi-shkiry-ta-tekstylyu-iz-vizerunkom"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/86484/pryamougolnyi-tout-iz-kozhi-i-tekstilya-s-uzorom-1-700x500.webp" height=150></a><br>шопер кольору кемел у клітинку</td><td align=center valign=top width=130><a href="https://nyni.shop/uk/products/earrings-feelings-pearls-gold-with-pearls"><img src="https://cdn.shopify.com/s/files/1/0859/9558/5826/files/IMG_4741.jpg?v=1763731370" height=150></a><br>сережки-кільця</td></tr><tr><td align=center valign=top width=130><a href="https://welfare.ua/accessories/belts/belt/vi-05-dbrown"><img src="https://welfare.ua/image/catalog/products/177628.jpg" height=150></a><br>коричневий ремінь</td><td align=center valign=top width=130><a href="https://rito.ua/hustka-z-m-yakoyi-vovny-yagnyat-korycya"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/389_cinnamon_1-824x1236.webp" height=150></a><br>руда хустка</td><td align=center valign=top width=130><br>коричневі теплі шкарпетки<br>порада, без товару</td></tr></table>

Разом пальто кольору кемел, светр кольору кемел і бежеві штани тримаються на рівних лініях крою, тож постать читається спокійно й цілісно. На співбесіду я взяла бежеві штани з гладкої костюмної тканини: це зібраніше, ніж вбрання просто на каву, і водночас без костюма. Для холодної погоди тут пальто кольору кемел з кашеміру та светр кольору кемел, обидві речі за оцінкою добре тримають тепло, а бежеві штани гріють помірно. Мені подобається, що светр кольору кемел і пальто кольору кемел кольором повторюють твої очі та волосся. Колірний акцент дає руда хустка, яку виразно видно поруч із нейтральним відтінком. Для ранкової співбесіди в офісі я обрала коньячні лофери зі стійким підбором. Оскільки надворі холодно, я додала теплі шкарпетки.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** той самий.

### Збір 3

Погода дня: cold. Палітра: нейтралі + акцент: сірувато-жовто-бурий і помаранчевий. Картка за 121 с, усі картки за 130 с. Сід 603.

<table><tr><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/dzhemper-polo-zhinochij-bavovnyanij-z-minimalistichnim-vizerunkom-demisezonnij-2876bg/?attribute_pa_color=kremovij-z-shokoladnim"><img src="https://www.sunwin-store.com/wp-content/uploads/2025/07/2876_cream_2.webp" height=150></a><br>бежеве поло в смужку</td><td align=center valign=top width=130><a href="https://alot.com.ua/bryuki_iz_korichnevoy_ekokozhi"><img src="https://alot.com.ua/imgs/m864.jpg" height=150></a><br>коньячні штани</td><td align=center valign=top width=130><a href="https://yulashop.com.ua/copy_palta-malina/1018/"><img src="https://yulashop.com.ua/content/images/19/1000x1500l80bl0/58542566185231.webp" height=150></a><br>пальто кольору кемел</td><td align=center valign=top width=130><a href="https://giardini-shoes.com/lofery-zhinochi-v/10066/"><img src="https://giardini-shoes.com/content/images/17/1200x1800l95mc0/16901785824972.webp" height=150></a><br>карамельні лаковані лофери</td><td align=center valign=top width=130><a href="https://favoriteshoes.com.ua/19821-bella-bertucci-sumka/"><img src="https://favoriteshoes.com.ua/upload/catalog/24900/24867/s_0ff9edcb-43c4-11f1-8e85-04d4c4497b92_0ff9edcd-43c4-11f1-8e85-04d4c4497b92.jpeg" height=150></a><br>чорна сумка-хобо</td><td align=center valign=top width=130><a href="https://brenda.ua/hermes-57"><img src="https://brenda.ua/image/cachewebp/catalog/02.05.26/388-1200x1800.webp" height=150></a><br>помаранчевий ремінь</td></tr><tr><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/prykrasy-1/yuvelirni-vyroby-1/serezhky-1/serezhky-sweet-alhambra-iz-zolota"><img src="https://images.theoriginals.com.ua/cache/catalog/2026/DSCt_01096-700x500.jpg" height=150></a><br>сережки-пусети</td><td align=center valign=top width=130><a href="https://wearme.ua/products/sharf-kashemir-odnotonnyy-1?variant=49933862174966"><img src="https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000030301_beige_1_84759f0f-b731-4e1d-9aa7-3387b4b30c90.jpg?v=1785462508" height=150></a><br>палантин кольору кемел</td><td align=center valign=top width=130><br>теплі коричневі шкарпетки<br>порада, без товару</td></tr></table>

Мені подобається, як бежеве поло в смужку, коньячні штани та пальто кольору кемел тримаються разом на прямому крої: постать читається рівною, спокійною лінією. На співбесіду, де, як тобі сказали, вільно, я беру бежеве поло в смужку: комір і смужка дають зібраність без костюма, який ти вважаєш зайвим. Щоб це не виглядало як вихід на каву, я обрала коньячні штани: стрілка вздовж кожної штанини додає образу строгості для співбесіди. Під холод надворі я взяла пальто кольору кемел: у ньому є вовна й кашемір, а його тепло оцінене як добре. Ще я обрала пальто кольору кемел тому, що цей колір повторює колір твоїх очей і твого волосся. Кольоровий акцент тут дає помаранчевий ремінь: його колір виразно видно поруч із нейтральним відтінком. Для ранку в офісі я поставила карамельні лаковані лофери: лаковий блиск і стійкий підбор виглядають охайно, але не тягнуть образ у бік костюма. На співбесіду я додала сережки-пусети: невеликий білий перламутр у золотистій оправі прикрашає обличчя стримано.

**Суд → стилістка:** K-CRA-07 `outfit_metal_tone_unrepeated` — замін 3, взяла: сумка. **Склад у ремонті:** зняла: сумка; поставила: сумка.


## щодень

> все набридло, хочу щось нове на щодень. навіть не знаю що
>
> Відповідь на запитання продукту: зима, місто, багато ходжу пішки

### Збір 1

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 82 с, усі картки за 85 с. Сід 701.

<table><tr><td align=center valign=top width=130><a href="https://www.sunwin-store.com/shop/dzhemper-zhinochij-napivprozorij-iz-premialnoyi-vovnyanoyi-pryazhi-demisezonnij-2884kf/?attribute_pa_color=mokko"><img src="https://www.sunwin-store.com/wp-content/uploads/2025/07/2884_moko_2.webp" height=150></a><br>коричневий светр</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/ua/zhinkam/odyag/dzhynsy-17/zavuzheni-dzhynsy/skynni-dzhynsy-rozhevogo-koloru-na-serednij-posadci"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/84461/skinni-dzhinsy-rozovogo-cveta-na-srednei-posadke-1-700x500.webp" height=150></a><br>пудрові джинси</td><td align=center valign=top width=130><a href="https://maxa.ua/zhaket-palto-v-klitynku"><img src="https://maxa.ua/wp-content/uploads/2024/07/08337-9-scaled-scaled.jpg" height=150></a><br>коричнева куртка в клітинку</td><td align=center valign=top width=130><a href="https://emmeliedelage.com/cherevyky-zamshevi-karamelni-roux-na-flisi/"><img src="https://emmeliedelage.com/content/images/28/1200x1800l80nn0/cherevyky-zamshevi-karamelni-roux-na-flisi-87704722275083.webp" height=150></a><br>карамельні черевики</td><td align=center valign=top width=130><a href="https://likeangel.com.ua/product/vyazana-troyanda-broshka-dzhyns/"><img src="https://likeangel.com.ua/wp-content/uploads/2026/03/bez-nazvy-37-5.jpg" height=150></a><br>брошка</td><td align=center valign=top width=130><a href="https://rito.ua/shapka-krupnoyi-v-yazky-z-m-yakoyi-vovny-yagnyat-temno-bezheva"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/512_dark_beige_recoloured-824x1236.webp" height=150></a><br>бежева шапка</td></tr><tr><td align=center valign=top width=130><a href="https://wearme.ua/products/sharf-kashemir-odnotonnyy?variant=45462874521846"><img src="https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000029371_beigeisdark_1.jpg?v=1785425861" height=150></a><br>палантин кольору кемел</td><td align=center valign=top width=130><a href="https://diadia.ua/aksesuary/rukavytsi-d15410002/"><img src="https://diadia.ua/image/cachewebp/catalog/2025-10/27-10/D15410002_1-1500x2000.webp" height=150></a><br>світло-сірі рукавички</td><td align=center valign=top width=130><a href="https://welfare.ua/bags/women/6950-beige"><img src="https://welfare.ua/image/catalog/products/176475.jpg" height=150></a><br>сумка кольору кемел</td><td align=center valign=top width=130><br>теплі бежеві термоколготки<br>порада, без товару</td></tr></table>

Лінія тримається на контрасті крою: просторий рівний верх поруч з облягаючим низом, що звужується, робить постать донизу стрункішою. Оскільки ти багато ходиш пішки, я взяла карамельні черевики зі стійкою рівною платформою. На твоє «хочу щось нове» відповідають пудрові джинси: вони вносять у зиму ніжний світлий колір поруч із коричневим. Якщо все набридло, брошка дає свіжу синю пляму у вигляді пухнастої троянди серед теплих відтінків. А коричневу куртку в клітинку я обрала ще й тому, що її колір повторює колір твоїх очей. Тон у тон я поєднала сумку кольору кемел і палантин кольору кемел, щоб доповнення виглядали зібраними між собою. Під низ на зиму я додала теплі бежеві термоколготки.

**Суд → стилістка:** K-OUT-38 `oversize_lets_wind_in` — без замін. **Склад у ремонті:** той самий.

### Збір 2

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 88 с, усі картки за 95 с. Сід 702.

<table><tr><td align=center valign=top width=130><a href="https://emmeliedelage.com/shuba-kapuchyno-lama-lusso/"><img src="https://emmeliedelage.com/content/images/7/1286x1800l80nn0/shuba-shokoladna-lama-lusso-14522251571894.webp" height=150></a><br>коричнева шуба</td><td align=center valign=top width=130><a href="https://cooshwear.com/product/crew-neck-sweater-with-shoulder-pads-brown"><img src="https://api.cooshwear.com/assets/b0079506-db4fe4__preview.jpg" height=150></a><br>коричневий светр</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/ua/zhinkam/odyag/dzhynsy-17/zavuzheni-dzhynsy/skynni-dzhynsy-rozhevogo-koloru-na-serednij-posadci"><img src="https://images.theoriginals.com.ua/cache/webp/catalog/product_photo/84461/skinni-dzhinsy-rozovogo-cveta-na-srednei-posadke-1-700x500.webp" height=150></a><br>пудрові джинси</td><td align=center valign=top width=130><a href="https://vittorossi.ua/ua/shop/82dm_200_q_04_1a_khutro_bezh.html"><img src="https://vittorossi.ua/Foto1Cv8/d84378d1-06ea-11ef-8237-005056003f29_1.jpg" height=150></a><br>бежеві уги</td><td align=center valign=top width=130><a href="https://skripka.com.ua/product/women/sumki/sumka-charlotte-rozheva"><img src="https://skripka.com.ua/wp-content/uploads/2026/06/19-4.jpg" height=150></a><br>пудрова лакована сумка-багет</td><td align=center valign=top width=130><a href="https://rito.ua/shapka-krupnoyi-v-yazky-z-m-yakoyi-vovny-yagnyat-temno-bezheva"><img src="https://rito.ua/image/cachewebp/catalog/FW%2026-27/512_dark_beige_recoloured-824x1236.webp" height=150></a><br>бежева шапка</td></tr><tr><td align=center valign=top width=130><a href="https://welfare.ua/accessories/scarves/woman-scarves/mi51-pink"><img src="https://welfare.ua/image/catalog/products/181010.jpg" height=150></a><br>пудровий шарф</td><td align=center valign=top width=130><a href="https://skripka.com.ua/product/women/prykrasy/serezhky-heartline-red"><img src="https://skripka.com.ua/wp-content/uploads/2025/03/skripka3967.jpg" height=150></a><br>сережки-підвіски</td><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td><td align=center valign=top width=130><br>тілесні термоколготки під джинси<br>порада, без товару</td></tr></table>

Склад тримається на контрасті об’ємів: просторий верх коричневого светра та облягаючі пудрові джинси роблять лінію ніг тоншою поруч із верхом. Ти багато ходиш пішки, тому я взяла бежеві уги на рівній платформі, без окремого підбора. У коричневій шубі мені особливо подобається, що її колір повторює колір твоїх очей. На твоє «хочу щось нове» пропоную на зиму поєднати коричневу шубу з пудровими джинсами: м’який рожевий освіжає глибокий коричневий. Пудрова лакована сумка-багет підхоплює колір, який мають пудрові джинси та пудровий шарф, і додає до нього видимий блиск. Якщо все набридло, спробуй яскраву деталь біля обличчя: сережки-підвіски мають глянцеві червоні сердечка. Бежева шапка перегукується кольором із тим, що внизу, де бежеві уги, тож образ виглядає зібраним.

**Суд → стилістка:** K-OUT-38 `oversize_lets_wind_in` — без замін. **Склад у ремонті:** той самий.

### Збір 3

Погода дня: frost. Палітра: аналогова: сірувато-бурий і рожевий. Картка за 90 с, усі картки за 90 с. Сід 703.

<table><tr><td align=center valign=top width=130><a href="https://stolyarchuk.com.ua/katalog/klas_chni_kostyum/modjel_886_tjemn_j_bjezh_v_jazka"><img src="https://stolyarchuk.com.ua/image/cache/webp/catalog/31_10_0370-2667x4000.webp" height=150></a><br>бежева сукня-светр</td><td align=center valign=top width=130><a href="https://emmeliedelage.com/botforty-bezhevi-slim-na-khutri/"><img src="https://emmeliedelage.com/content/images/11/1000x1500l80nn0/botforty-bezhevi-slim-na-khutri-72623367961432.webp" height=150></a><br>бежеві ботфорти</td><td align=center valign=top width=130><a href="https://alot.com.ua/palto_bezhevoe_so_shlitsey"><img src="https://alot.com.ua/imgs/b989.jpg" height=150></a><br>пальто кольору кемел</td><td align=center valign=top width=130><a href="https://wearme.ua/products/sharf-kashemirovyy-dredy-kolorovi?variant=49167661531382"><img src="https://cdn.shopify.com/s/files/1/0628/0259/1990/files/CB000035472_darkbrown_1_6cf67343-9ea7-4bc1-9588-d93bef9e81b1.jpg?v=1785405606" height=150></a><br>коричневий шарф</td><td align=center valign=top width=130><a href="https://honchstudio.com/products/beret-classic-cashemire-beige"><img src="https://cdn.shopify.com/s/files/1/0635/3138/5029/files/1_11zon_426fad0f-a187-487a-a9a4-1a94c0959e25.webp?v=1739447588" height=150></a><br>берет кольору кемел</td><td align=center valign=top width=130><a href="https://welfare.ua/bags/women/8703-pink"><img src="https://welfare.ua/image/catalog/products/176888.jpg" height=150></a><br>пудрова сумка</td></tr><tr><td align=center valign=top width=130><a href="https://theoriginals.com.ua/zhinkam/aksesuary/rukavyci/shkiryani-rukavychky-z-hutrom"><img src="https://images.theoriginals.com.ua/cache/catalog/product_photo/87384/kozhanye-perchatki-s-mehom-1-700x500.jpg" height=150></a><br>шоколадні рукавички</td><td align=center valign=top width=130><a href="https://natalibolgar.com/ua/catalog/aksessuary/sergi/sergi_grace-015as-met-2.html"><img src="https://natalibolgar.com/upload/iblock/b64/7ig1b21bvz59a152lr3owhgdw2ctjgrv/4.jpg" height=150></a><br>сережки-підвіски</td><td align=center valign=top width=130><br>щільні теплі коричневі колготки<br>порада, без товару</td></tr></table>

Тут бежева сукня-светр донизу йде рівно й веде постать однією безперервною лінією. Ти багато ходиш пішки містом, тому я взяла бежеві ботфорти з низьким стійким ходом. Коли все набридло, свіжу нотку дає пудрова сумка, бо її колір виразно видно поруч із нейтральним відтінком пальта. На зиму й щодень я додала коричневий шарф і шоколадні рукавички як темніші акценти поруч зі світлими речами образу.

**Суд → стилістка:** заяв нема. **Склад у ремонті:** той самий.
