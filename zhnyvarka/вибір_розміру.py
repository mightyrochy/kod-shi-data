"""Вибір розміру на сторінці товару → розміри, які крамниця шиє, і ті, що є зараз.

Вибір упізнаємо за підписом, який бачить жінка («Розмір», «Оберіть розмір», `aria-label="Розмір"`), а не за класом
розмітки: класи в кожної платформи свої, підпис один. Розміри — кнопки, пункти й перемикачі біля підпису. Таблиця мірок,
фільтр розділу й підпис без вибору — не вибір.
"""
import functools
import json
import re
from urllib.parse import parse_qsl, unquote, urlsplit

ПІДПИС = re.compile(r"\W*(?:(?:оберіть|виберіть|вкажіть|обрати|вибрати|выберите|select|choose)\s+)?(?:ваш\s+|свій\s+|a\s+|your\s+)?"
                    r"(?:розміри?|размеры?|sizes?)(?:\s+(?:чоловіч(?:ий|і|их|ого)|жіноч(?:ий|і|их|ого)|мужск(?:ой|ие|их|ого)|женск(?:ий|ие|их|ого)))?"
                    r"(?:\s+(?:взуття|одягу|білизни|обуви|одежды|белья|сукні|спідниці|штанів|брюк|джинсів|костюма|блузи|сорочки|футболки|куртки|пальта|"
                    r"жакета|піджака|шортів|комбінезона|светра|худі|платья|юбки|топа|майки|боді|гольфа|кофти|кардигана|лонгсліва|бомбера|жилета|жилетки|"
                    r"пальто|плаща|тренча|пуховика|сарафана|комплекту|купальника|халата|піжами|легінсів|лосин|шапки))?(?:\s*\(?(?:eu|eur|ua|int)\)?)?\s*[:*]?\s*", re.I)
КНОПКА_РОЗМІРУ = re.compile(r"(?:size|розмір|размер)\s+(\S.*)", re.I)          # `aria-label="size xs"`: підпис на самій кнопці
ВАРІАНТ = ("option, button, a, label, li, input, [role=radio], [role=option], [class*=size-option], [class*=size__item], "
           "[class*=sizes-item], [class*=sizes__item], [class*=size__tile], [class*=size-btn], [class*=size][class*=item]")
# Чим крамниця дає вибрати в рядку таблиці «Розмір | …»: таблиця мірок має в клітинках лише текст.
КЕРУВАННЯ = ("select, button, input[type=radio], input[type=checkbox], [role=radio], [role=option], [class*=swatch], "
             "[class*=variable-item], [class*=size-option], [class*=size__], [class*=size-btn]")
# Атрибут розміру варіації Woo: такий `select` чи радіо — вибір розміру й без видимого підпису.
АТРИБУТ_РОЗМІРУ = re.compile(r"attribute_(?:pa_)?(?:rozmi?r|razmer|size|розмір|размер)", re.I)
ПІДПИС_ЧАСТИНИ = re.compile(r"(?:розмір|размер|size)\s.{2,40}", re.I)        # набір: «Розмір Топ LOUNGE» у вузлі `…sizes-title`
КЛАС_ПІДПИСУ = re.compile(r"size[\w-]*(?:title|label|name|head)", re.I)
КЛАС_РОЗМІРУ = re.compile(r"size|rozmir|razmer", re.I)
КЛАС_КУПІВЛІ = re.compile(r"cart|buy", re.I)
АТРИБУТ_Є = ("y", "yes", "true", "1")          # значення `data-available` варіанта, який крамниця продає
АТРИБУТ_НЕМА = ("n", "no", "false", "0")
ФІЛЬТР = re.compile(r"filter|facet|woof|sidebar|widget|fltsect", re.I)
# Клас-налаштування макета (`no-sidebar`, `reviews-position-tabs`), колонка самої картки (`product__sidebar`) чи обгортка
# конструктора (`elementor-widget` на кожному блоці) — не назва панелі чи чужого блока: усередині лежить сам товар.
МАКЕТ = re.compile(r"\S*-position-\S*|\S*(?<![a-z])(?:no|without|with|has)[-_]sidebar\S*|\S*product(?:-page)?__sidebar(?![\w-])"
                   r"|elementor-widget(?![a-z])", re.I)
НЕМА_КЛАС = re.compile(r"(?:^|[\s_-])(?:disabled|is[-_]out|unavailable|not-?available|stock-?out|out-?of-?stock(?![-_]?low)|no-?stock|sold-?out|soldout|"
                       r"out[-_]?stock|outofstock|missing|absent)(?:$|[\s_-])|(?<!\S)(?:disable|empty)(?!\S)", re.I)
ЗАМОВЛЕННЯ_КЛАС = re.compile(r"(?:^|[\s_-])pre-?order(?:$|[\s_-])", re.I)       # цей розмір крамниця ще шитиме
ЗАМОВЛЕННЯ_СЛОВО = re.compile(r"під замовлення|передзамовлення|пошиття", re.I)
СТРОК = re.compile(r"(?:(?:від|до) )?(?:\d+(?: ?[-–—] ?\d+)?|два|три|чотири|п[’'ʼ]ять) (?:робоч\w+ )?(?:(?:дн|тижн)\w+|діб|доб[уи])", re.I)
# Увесь напис варіанта замість розміру: крамниця шиє річ лише на замовлення.
НА_ЗАМОВЛЕННЯ = re.compile(r"(?:індивідуальн\w+|під|под)\s+(?:замовлення|пошиття|пошив|заказ)|индивидуальн\w+\s+(?:заказ|пошив)", re.I)
ЯВНО_Є_КЛАС = re.compile(r"(?:^|[\s_-])in[-_]?stock(?:$|[\s_-])", re.I)
НЕМА_СЛОВО = re.compile(r"нема|нет в наличии|out of stock|sold out|відсутн|повідомити", re.I)
ІНШИЙ_ПІДПИС = re.compile(r"\W*(?:зріст|ріст|рост|height)\s*[:*]?\s*", re.I)   # підпис іншої мірки: кнопки під ним — не розміри
ЛІТЕРИ = r"(?:\d{1,2}\s?)?X{0,5}[SLМСM]"
# Під підписом «Розмір» будь-яке коротке число чи літера — розмір; решта слів («Оберіть», «Таблиця розмірів») — ні.
РОЗМІР = re.compile(r"(?:(?:EU|EUR|IT|FR|UK|US|DE|UA|INT|W|L)?\s?\d{1,3}(?:[.,]\d)?(?:\s*[-–/]\s*\d{1,3}(?:[.,]\d)?){0,3}(?:\s*(?:EU|UA))?"
                    r"|W\s?\d{2}\s?[-/X×]?\s?L\s?\d{2}|(?:[6-9]\d|1[01]\d)\s?(?:AA|DD|[A-H])|%s(?:\s*[-–/]\s*%s)*|ONE\s*SIZE|1\s?SZ|OS|UN|UNI|OVERSIZE|УНІВЕРСАЛ\w*|ОДИН РОЗМІР)"
                    r"(?:\s*\([\w\s.,/–-]{1,14}\))?" % (ЛІТЕРИ, ЛІТЕРИ), re.I)
ДЖИНСОВИЙ = re.compile(r"W\s?(\d{2})\s?[-/X×]?\s?L\s?(\d{2})")      # талія й довжина: один напис «W30L32»
КРОКІВ_УГОРУ = 5
# Крамниця зве розмір словом («Маленький», «Середній», «Великий») — це S, M, L; лише коли слово є всім написом варіанта.
СЛОВО_РОЗМІРУ = tuple((re.compile(шаблон, re.I), літера) for шаблон, літера in (
    (r"мал(?:еньк(?:ий|і|ие|ая|а)|ий|ый|і)", "S"), (r"(?:середн|средн)(?:ій|і|ий|ие|яя|я)", "M"),
    (r"(?:велик(?:ий|і|а)|больш(?:ой|ие|ая))", "L")))
# Кома між цифрою й п'ятіркою без пропуску — половина розміру («10,5»), а не межа переліку.
МЕЖА_ПЕРЕЛІКУ = re.compile(r"[;|]|(?<!\d),|,(?!5(?!\d))")


# Примітка, яку крамниця кладе в сам варіант: для читача з екрана чи довідка про мірку.
ПРИМІТКА_КЛАС = re.compile(r"visually-?hidden|sr-only|screen-reader|size[-_]+info", re.I)


def _напис(вузол):
    """Текст варіанта без приміток крамниці («Ще 2 шт», підказка «Немає в наявності»)."""
    частини, примітки = [], []
    for рядок in вузол.find_all(string=True):
        куди = частини
        for п in рядок.parents:
            if п is вузол:
                break
            класи = " ".join(п.get("class") or [])
            if (п.name in ("small", "sup", "script", "style", "template", "svg") or п.has_attr("hidden")
                    or re.search("tooltip|popover|popup|status|notif", класи, re.I)):
                куди = None
                break
            if ПРИМІТКА_КЛАС.search(класи):
                куди = примітки
        if куди is not None:
            куди.append(str(рядок))
    # коли крім примітки у варіанті нічого нема, вона і є написом
    return " ".join(" ".join(частини).split()) or " ".join(" ".join(примітки).split())


def _розмір(вузол):
    """Канонічний напис розміру на варіанті або None."""
    м = КНОПКА_РОЗМІРУ.fullmatch((вузол.get("aria-label") or "").strip())
    напис = м.group(1) if м else _напис(вузол)
    if not напис and вузол.name != "option":
        з_даних = вузол.select_one("[data-text]")
        напис = (вузол.get("title") or (з_даних.get("data-text") if з_даних is not None else "") or "").strip()
    return _напис_розміру(напис)


def _розмір_атрибута(вузол):
    """Розмір порожнього вузла, який назвав рецепт: дані варіанта (`data-…size…="S"`) замість напису."""
    if _напис(вузол):
        return None
    return next((р for а, з in вузол.attrs.items() if а.startswith("data-") and КЛАС_РОЗМІРУ.search(а)
                 and (р := _напис_розміру(str(з).strip()))), None)


def _напис_розміру(напис):
    """Напис → канонічний розмір або None."""
    for слово, літера in СЛОВО_РОЗМІРУ:
        if слово.fullmatch(напис):
            return літера
    напис = напис.upper().replace("М", "M").replace("С", "S").replace("Х", "X") if len(напис) <= 9 else напис.upper()
    return ДЖИНСОВИЙ.sub(r"W\1L\2", напис) if РОЗМІР.fullmatch(напис) else None


def _перемикач(вузол):
    """`input` цього варіанта: усередині, поруч у тій самій обгортці або перед підписом."""
    if вузол.name == "input":
        return вузол
    свій = вузол.find("input")
    if свій is not None:
        return свій
    сусіди = вузол.parent.find_all("input", type=lambda т: т in ("radio", "checkbox"), recursive=False)
    ід = вузол.get("for") or вузол.get("id")
    return (next((с for с in сусіди if ід and с.get("id") == ід), None) or (сусіди[0] if len(сусіди) == 1 else None))


def _нема(вузол):
    """Крамниця каже, що цього розміру зараз нема."""
    перемикач = _перемикач(вузол)
    обгортка = вузол.parent
    # обгортка одного варіанта (`li`, `div` навколо `input` з підписом) — частина самого варіанта
    своя = обгортка.name == "li" or all(д is вузол or д is перемикач for д in обгортка.find_all(True, recursive=False))
    for в in (вузол, перемикач, обгортка if своя else None):
        if в is None:
            continue
        залишок = next((str(в[а]).strip() for а in ("data-stock", "data-option-quantity", "data-quantity", "data-qty") if в.has_attr(а)), "")
        if (в.has_attr("disabled") or в.get("aria-disabled") == "true" or в.get("data-sold-out") == "true" or залишок == "0"
                or str(в.get("data-available", "")).strip().lower() in АТРИБУТ_НЕМА
                or НЕМА_КЛАС.search(" ".join(в.get("class") or []))):
            return True
    if _під_замовлення(вузол):
        return True
    підказка = " ".join(т.get_text(" ", strip=True) for т in вузол.select("small, [class*=tooltip]")) + " " + (вузол.get("title") or "")
    return bool(НЕМА_СЛОВО.search(підказка))


def _під_замовлення(вузол):
    """Крамниця каже, що цей розмір ще шитиме: зараз його нема, та замовити можна."""
    return any(ЗАМОВЛЕННЯ_КЛАС.search(" ".join(в.get("class") or [])) or str(в.get("data-preorder") or "").lower() in АТРИБУТ_Є
               or ЗАМОВЛЕННЯ_СЛОВО.search(в.get("title") or "") for в in (вузол, _перемикач(вузол)) if в is not None)


def розміри_під_замовлення(кор):
    """«40, 44: 2–14 днів» — розміри, які крамниця шиє на замовлення, і строк її словами; строку не названо — самі розміри."""
    свої = [(р, в) for в in кор.select(ВАРІАНТ) if (р := _розмір(в)) and _під_замовлення(в) and not _у_фільтрі(в)]
    if not свої:
        return ""
    строк = next((м[0] for п in [свої[0][1], *свої[0][1].parents][:КРОКІВ_УГОРУ] for т in п.find_all(string=ЗАМОВЛЕННЯ_СЛОВО)
                  if (м := СТРОК.search(" ".join(т.split())))), "")
    return ", ".join(dict.fromkeys(р for р, _ in свої)) + (f": {строк}" if строк else "")


def позначені_наявними(кор):
    """Розміри, про які сам варіант каже «є» (`instock`), коли інший розмір тут — нема: «нема» зі схеми тоді про обраний
    варіант, а не про всю річ."""
    є, нема = {}, False
    for в in кор.select(ВАРІАНТ):
        if (р := _розмір(в)) and not _у_фільтрі(в):
            if _нема(в):
                нема = True
            elif any(ЯВНО_Є_КЛАС.search(" ".join(х.get("class") or []))
                     for х in (в, _перемикач(в), в.parent if в.parent.name == "li" else None) if х is not None):
                є[р] = True
    return list(є) if нема else []


def порожній_обовʼязковий_вибір(кор):
    """Обов'язковий `select` під підписом «Розмір», де лишилась сама підказка: розпродане крамниця з переліку прибрала."""
    for с in кор.select("select"):
        напис = кор.find("label", attrs={"for": с["id"]}) if с.get("id") else None
        if (напис is None or с.has_attr("disabled") or not (с.has_attr("required") or "required" in (с.parent.get("class") or []))
                or not ПІДПИС.fullmatch(" ".join(напис.get_text(" ").split()))):
            continue
        пункти = с.find_all("option")
        if пункти and not any(str(о.get("value", о.get_text())).strip() for о in пункти):
            return True
    return False


def лише_на_замовлення(кор):
    """Єдине, що дає вибрати підпис «Розмір», — «Індивідуальне замовлення»: готових розмірів нема."""
    for вузол, підпис in _підписи(кор):
        if _у_фільтрі(вузол):
            continue
        for в in [вузол, *вузол.parents][:КРОКІВ_УГОРУ]:
            написи = [н for х in в.select(ВАРІАНТ) if х is not підпис and х.get("value") != "" and (н := _напис(х))]
            if написи:
                if all(НА_ЗАМОВЛЕННЯ.fullmatch(н) for н in написи):
                    return True
                break
    return False


def розміри_складу(кор, скрипти):
    """(усі розміри, наявні, «розміри під замовлення: строк») з переліку варіантів зі складом у скрипті сторінки:
    `{"variants": [{"pairs": {опція: значення}, "quantity": 0}]}`, а значення називають `input[data-option-value-id]`.
    Розмір є, коли він лежить хоч в одному кольорі. None — такого переліку нема."""
    осі = {}
    for і in кор.select("input[data-option-id][data-option-value-id]"):
        напис = str(і.get("data-value-label") or "").strip()
        if not НА_ЗАМОВЛЕННЯ.fullmatch(напис):               # «Індивідуальне пошиття» — не розмір
            осі.setdefault(і["data-option-id"], {})[і["data-option-value-id"]] = _напис_розміру(напис)
    розмірні = [(вісь, значення) for вісь, значення in осі.items() if all(значення.values())]
    if len(розмірні) != 1:
        return None
    вісь, значення = розмірні[0]
    for сирий in скрипти:
        місце = сирий.find('{"variants":')
        if місце < 0:
            continue
        try:
            дані = json.JSONDecoder().raw_decode(сирий, місце)[0]
            склад = [(str(в["pairs"][вісь]), float(в["quantity"]) > 0) for в in дані["variants"] if вісь in в["pairs"]]
        except (ValueError, KeyError, TypeError):
            continue
        if not склад:
            continue
        є = [р for з, р in значення.items() if (з, True) in склад]
        пошиття = str((дані.get("stockTexts") or {}).get("preorder") or "")
        замовні = [р for з, р in значення.items() if (з, False) in склад and р not in є] if пошиття else []
        строк = СТРОК.search(пошиття)
        під = ", ".join(замовні) + (f": {строк[0]}" if замовні and строк else "")
        return list(значення.values()), є, під
    return None


def _під_іншим_підписом(вузол, межа):
    """Варіант чи його група стоїть одразу під підписом іншої мірки («Зріст»)."""
    for в in (вузол, *вузол.parents):
        if в is межа:
            return False
        брат = в.find_previous_sibling(True)
        if брат is not None and ІНШИЙ_ПІДПИС.fullmatch(брат.get_text(" ", strip=True)):
            return True
    return False


def _варіанти(вузол, підпис):
    """[(розмір, чи нема)] вузла: беремо найглибший варіант, щоб обгортка не йшла другою."""
    вихід = {}
    for в in вузол.select(ВАРІАНТ):
        if в is підпис or в in getattr(підпис, "parents", ()) or _під_іншим_підписом(в, вузол):
            continue
        розмір = _розмір(в)
        if розмір:
            вихід[розмір] = вихід.get(розмір, False) or _нема(в)
    return вихід


def _класи(вузол):
    """Власні назви класів; `lg:[padding:var(--sidebar-h)]` — стиль, а не назва."""
    return " ".join(к for к in вузол.get("class") or [] if "[" not in к)


def _у_фільтрі(вузол):
    return any(ФІЛЬТР.search(МАКЕТ.sub("", _класи(п) + " " + str(п.get("id") or ""))) and п.name not in ("html", "body")
               for п in [вузол, *вузол.parents])


def _підписи(кор):
    """[(вузол, з якого шукати вибір, вузол підпису)]: видимий підпис, `aria-label` самого вибору чи атрибут `select`."""
    вихід = []
    for рядок in кор.find_all(string=True):
        слова = " ".join(рядок.split()) if len(рядок) < 400 else ""
        if слова and (ПІДПИС.fullmatch(слова) or ПІДПИС_ЧАСТИНИ.fullmatch(слова) and КЛАС_ПІДПИСУ.search(_класи(рядок.parent))):
            вихід.append((рядок.parent, рядок.parent))
    вихід += [(в, None) for а in ("aria-label", "data-title") for в in кор.select(f"[{а}]") if ПІДПИС.fullmatch(в[а].strip())]
    return вихід + [(в, None) for в in кор.select("select")
                    if АТРИБУТ_РОЗМІРУ.search(unquote(" ".join(str(в.get(а) or "") for а in ("name", "id", "data-attribute_name"))))]


def _кнопка_купівлі(вузол):
    """«Обрати розмір» на кнопці кошика — прохання, а не підпис: довкола неї не вибір, а весь товар."""
    return вузол.name in ("button", "a") and bool(КЛАС_КУПІВЛІ.search(_класи(вузол)))


def _названо_значення(підпис):
    """Значення вже названо, вибирати нема з чого: «EU38 | S <span>Розмір</span>» або «Розмір | EU38 | S» одним із рядків
    переліку ознак."""
    рядок, значення = підпис.parent, підпис.find_next_sibling(True)
    if рядок.select_one(КЕРУВАННЯ) is not None:
        return False
    перед = " ".join(т for т in підпис.previous_siblings if isinstance(т, str)).strip()
    if (not перед and значення is not None and рядок.name == "li" and len(значення.select("a, li, label")) <= 1
            and len(рядок.parent.find_all("li", recursive=False)) > 1):
        перед = значення.get_text(" ", strip=True)
    return bool(розміри_характеристики([("Розмір", перед)]))


def _вибір(вузол, підпис, кор):
    """Варіанти найближчого до підпису вузла. Поруч із підписом буває лише обраний розмір, а перемикачі — далі в блоці
    розміру (dolcedonna), тому блок, що сам зветься розміром, читаємо весь."""
    варіанти = {}
    for _ in range(КРОКІВ_УГОРУ):
        if вузол is None or вузол.name in ("table", "dl", "body", "html", "[document]"):
            break
        if вузол.name == "tr":                              # підпис в одній клітинці, вибір — в іншій того самого рядка
            if вузол.select_one(КЕРУВАННЯ) is not None:
                варіанти = _варіанти(вузол, підпис) or варіанти
            break
        if not варіанти or КЛАС_РОЗМІРУ.search(_класи(вузол)):
            варіанти = _варіанти(вузол, підпис) or варіанти
        if вузол is кор:
            break
        вузол = вузол.parent
    return варіанти


def розміри_вибору(кор, товар_є=None, адреса=None, названі=()):
    """(усі розміри, розміри в наявності) вибору цього товару. Кілька виборів того самого товару (телефон і стіл) — один перелік.

    `названі` — варіанти, які селектор рецепта назвав вибором розміру без підпису. Коли частина з них — посилання, а
    решта ні, тих, куди перейти не можна, нема. Порожній вузол даних називає розмір атрибутом; `data-available`
    варіанта, коли він є, і є відповіддю про наявність.

    `товар_є` — False, коли сторінка каже, що товару нема: тоді й обраний розмір, біля якого позначки не ставлять, — нема."""
    знайдено = {}
    посилання = any(в.name == "a" and в.get("href") for в in названі)
    for в in названі:
        if р := _розмір(в) or _розмір_атрибута(в):
            if в.has_attr("data-available"):    # крамниця каже прямо: `data-quantity="0"` поруч із «є» — не облік
                нема = str(в["data-available"]).strip().lower() not in АТРИБУТ_Є or в.has_attr("disabled")
            else:
                нема = _нема(в) or посилання and not (в.name == "a" and в.get("href"))
            знайдено[р] = знайдено.get(р, False) or нема
    for вузол, підпис in sorted(_підписи(кор), key=lambda п: _кнопка_купівлі(п[0])) if not знайдено else ():
        if not (_у_фільтрі(вузол) or знайдено and _кнопка_купівлі(вузол) or підпис is not None and _названо_значення(підпис)):
            for розмір, нема in _вибір(вузол, підпис, кор).items():
                знайдено[розмір] = знайдено.get(розмір, False) or нема
    for радіо in кор.select("input[type=radio][name]"):
        if АТРИБУТ_РОЗМІРУ.search(unquote(радіо["name"])) and not _у_фільтрі(радіо):
            напис = (кор.find("label", attrs={"for": радіо["id"]}) if радіо.get("id") else None) or радіо.find_parent("label")
            if напис is not None and (р := _розмір(напис)):
                знайдено[р] = знайдено.get(р, False) or _нема(напис) or _нема(радіо)
    for ел in кор.select("[data-taxonomy][data-term]"):     # варіант Woo називає атрибут і значення сам
        if АТРИБУТ_РОЗМІРУ.search(unquote(ел["data-taxonomy"])) and not _у_фільтрі(ел) and (р := _напис_розміру(ел["data-term"].strip())):
            знайдено[р] = знайдено.get(р, False) or _нема(ел)
    if not знайдено:                                        # підпис стоїть на самих кнопках
        знайдено = {р: _нема(в) for в in кор.select("button[aria-label], [role=option][aria-label], [role=radio][aria-label]")
                    if КНОПКА_РОЗМІРУ.fullmatch(в["aria-label"].strip()) and not _у_фільтрі(в) and (р := _розмір(в))}
    if not знайдено and адреса:                             # кожен розмір — своя адреса: адреса цієї речі з розміром у хвості
        хвіст = urlsplit(адреса).path.rstrip("/").lower()
        знайдено = {р: _нема(а) for а in кор.select("a[href]") if (р := _розмір(а)) and not _у_фільтрі(а)
                    and urlsplit(а["href"]).path.rstrip("/").lower() == f"{хвіст}-{р.lower()}"}
    for р in [р for р, нема in знайдено.items() if not нема]:
        # прихований `select` форми купівлі: склад варіанта, чиї кнопки цього не кажуть (кнопка обраного — без позначки)
        склади = [str(о["data-stock"]).strip() for о in кор.select("option[data-stock]") if _напис_розміру(_напис(о)) == р]
        if склади and all(с == "0" for с in склади):
            знайдено[р] = True
    є = [] if товар_є is False else [р for р, нема in знайдено.items() if not нема]
    return list(знайдено), є


def наявність_з_даних(кор, скрипти, адреса):
    """{розмір: чи є він} з даних сторінки, яких самі кнопки не повторюють; {} — таких даних нема. Колір — той, чий варіант
    називає адреса (`?variant=`), а без неї — хоч один.

    Два записи: перелік варіантів `{"id", "options", "available"}` (Shopify) у скрипті — лише той, де є варіант форми купівлі
    чи адреси; і залишок `data-stock='{"<data-size-id кнопки>": 3}'` на кожному кольорі."""
    є = {}
    обраний = dict(parse_qsl(urlsplit(адреса).query)).get("variant")
    свої = {в.get("value") for в in кор.select("[name=id], select[name=id] option")} | {обраний}
    for сирий in скрипти:
        if '"available"' not in сирий:
            continue
        try:
            дані = json.loads(сирий)
        except ValueError:
            continue
        дані = дані.get("variants") if isinstance(дані, dict) else дані
        if (isinstance(дані, list) and all(isinstance(в, dict) and isinstance(в.get("options"), list) and isinstance(в.get("available"), bool)
                                           for в in дані) and any(str(в.get("id")) in свої for в in дані)):
            частини = [([р for о in в["options"] if (р := _напис_розміру(str(о).strip()))],
                        [о for о in в["options"] if not _напис_розміру(str(о).strip())], в) for в in дані]
            колір = next((інше for _, інше, в in частини if str(в.get("id")) == обраний), None)
            for розміри, інше, в in частини:
                for р in розміри:
                    є[р] = є.get(р, False) or в["available"] and колір in (None, інше)
    за_ід = {в["data-size-id"]: р for в in кор.select("[data-size-id]") if (р := _розмір(в))}
    for ел in кор.select("[data-stock^='{']"):
        try:
            залишок = json.loads(ел["data-stock"])
        except ValueError:
            continue
        if залишок.keys() & за_ід.keys():
            for ід, р in за_ід.items():
                є[р] = є.get(р, False) or str(залишок.get(ід, 0)) != "0"
    return є


# Дані варіацій форми купівлі (Woo і теми, що їх кладуть у своє поле): чи є кожна варіація — каже лише там.
ДАНІ_ВАРІАЦІЙ = "[data-product_variations], input[class*=variations-data][value]"
ОСЬ_ЗРОСТУ = re.compile(r"zrist|rost|rist|height|зріст|ріст|рост", re.I)
ОСЬ_КОЛЬОРУ = re.compile(r"colou?r|kol[io]r|tsvet|cvet|колір|цвет", re.I)
_СМ = r"(1[4-9]\d|2[01]\d)"
ЗРІСТ_МЕЖАМИ = re.compile(_СМ + r"\s*[-–—]\s*" + _СМ)
ЗРІСТ_ДО = re.compile(r"(?:до|do)[\s-]*" + _СМ, re.I)
ЗРІСТ_У_ПОЗНАЧЦІ = re.compile(r"[\s(-]*%s\s*[-–—]\s*%s\s*(?:см|cm|sm)\s*\)?\s*$" % (_СМ, _СМ), re.I)    # «5XL (182-188см)»


def _дані_варіацій(кор):
    for ел in кор.select(ДАНІ_ВАРІАЦІЙ):
        try:
            дані = json.loads(ел.get("data-product_variations") or ел.get("value") or "")
        except ValueError:
            continue
        if isinstance(дані, list) and дані and all(isinstance(в, dict) and isinstance(в.get("attributes"), dict)
                                                   and "is_in_stock" in в for в in дані):
            return дані
    return None


def _позначки(кор, ключ):
    """{значення атрибута: напис, який бачить жінка} — у порядку сторінки."""
    вихід = {}
    for група in кор.find_all(lambda в: any(в.get(а) == ключ for а in ("name", "data-name", "data-attribute_name"))):
        for в in [група] if група.name == "input" else група.select("option, input, li[data-value]"):
            значення = в.get("value") or в.get("data-value")
            if not значення:
                continue
            if в.name == "input":
                напис = (кор.find("label", attrs={"for": в["id"]}) if в.get("id") else None) or в.find_parent("label")
            else:
                напис = в
            if напис is not None and (текст := _напис(напис) or (напис.get("data-title") or "").strip()):
                вихід.setdefault(значення, текст)
    return вихід


def _позначка(значення, позначки):
    return позначки.get(значення) or unquote(значення)


def _розмір_і_зріст(напис):
    """«5XL (182-188см)» → ("5XL", (182, 188)); без зросту — (розмір, None)."""
    м = ЗРІСТ_У_ПОЗНАЧЦІ.search(напис)
    if м:
        return _напис_розміру(напис[:м.start()].strip()), (int(м[1]), int(м[2]))
    return _напис_розміру(напис.strip()), None


def _зрости(напис):
    """«(182-188 см)», «4 (до 176 см)» → (нижня чи None, верхня); не зріст — None."""
    if м := ЗРІСТ_МЕЖАМИ.search(напис):
        return int(м[1]), int(м[2])
    return (None, int(м[1])) if (м := ЗРІСТ_ДО.search(напис)) else None


def _осі_розміру(дані, позначки):
    """Варіації з їхніми написами → (усі розміри, {(розмір, зріст чи None) наявних}, такі самі пари розмірів, яких зараз нема зовсім);
    розмірної осі нема чи її не прочитати — None.

    `дані` — [(атрибути, чи є)], `позначки` — {атрибут: {значення: напис}}. Зріст — окрема вісь («до 176 см») або хвіст
    напису розміру."""
    розмірні, ростові = [], []
    for ключ in dict.fromkeys(к for атрибути, _ in дані for к in атрибути):
        свої = позначки.get(ключ) or {}
        значення = list(свої)
        значення += [з for з in dict.fromkeys(атрибути.get(ключ) for атрибути, _ in дані) if з and з not in значення]
        назва = unquote(ключ)
        if ОСЬ_ЗРОСТУ.search(назва):
            ростові.append((ключ, {з: р for з in значення if (р := _зрости(_позначка(з, свої)))}))
            continue
        прочитані = [_розмір_і_зріст(_позначка(з, свої)) for з in значення]
        if АТРИБУТ_РОЗМІРУ.search(назва) or (not ОСЬ_КОЛЬОРУ.search(назва) and all(р for р, _ in прочитані)
                                             and any(з or re.search("[SML]", р) for р, з in прочитані)):
            розмірні.append((ключ, dict(zip(значення, прочитані))))
    if len(розмірні) != 1 or not all(р for р, _ in розмірні[0][1].values()):
        return None
    ключ, прочитані = розмірні[0]
    пари = {True: set(), False: set()}
    for атрибути, є in дані:
        for з in [атрибути[ключ]] if атрибути.get(ключ) else прочитані:
            розмір, з_напису = прочитані[з]
            мої = [з_напису] if з_напису else []
            for вісь, зрости in ростові:
                мої += [зрости[х] for х in ([атрибути[вісь]] if атрибути.get(вісь) else зрости) if х in зрости]
            пари[є].update((розмір, зріст) for зріст in мої or [None])
    є_зараз = {р for р, _ in пари[True]}
    return list(dict.fromkeys(р for р, _ in прочитані.values())), пари[True], {п for п in пари[False] if п[0] not in є_зараз}


def _від_сходинки(пари, верхи):
    """«До 176» — від попередньої сходинки зросту цієї ж сторінки; у найменшої нижньої межі нема."""
    return {(р, з and (з[0] or max((с for с in верхи if с < з[1]), default=None), з[1])) for р, з in пари}


def _за_зростом(усі, пари):
    """«48: 170-176; 5XL: 182-188» пар; найменша сходинка — «-164»."""
    порядок = sorted((п for п in пари if п[1]), key=lambda п: (усі.index(п[0]), п[1][1], п[1][0] or 0))
    return "; ".join(f"{розмір}: {низ or ''}-{верх}" for розмір, (низ, верх) in порядок)


def _спільні(одні, другі):
    """Розмір, який на той самий зріст є і в одній частині набору, і в другій: піджак 176–182 і штани 170–176 сходяться на 176."""
    вихід = set()
    for р, а in одні:
        for б in (з for р2, з in другі if р2 == р):
            межі = (max(а[0] or 0, б[0] or 0) or None, min(а[1], б[1])) if а and б else а or б
            if межі is None or (межі[0] or 0) <= межі[1]:
                вихід.add((р, межі))
    # «176-176» поруч із «176-182» нічого не додає
    return {(р, м) for р, м in вихід if not м or not any(р2 == р and б and б != м and (б[0] or 0) <= (м[0] or 0) and м[1] <= б[1] for р2, б in вихід)}


def _частина(усі, пари):
    """«46: 170-176; 48: 176-182, 182-188; 50» — наявне в одній частині набору."""
    зрости = {р: [ш.split(": ")[1] for ш in _за_зростом(усі, [п for п in пари if п[0] == р]).split("; ") if ш] for р in усі if any(п[0] == р for п in пари)}
    return "; ".join(f"{р}: {', '.join(з)}" if з else р for р, з in зрости.items())


def _набір(кор):
    """Конфігурація набору в атрибуті вузла: {"title", "items": [{"kind", "labels", "vars": [{"a", "ok"}]}]}."""
    for ел in кор.select("[data-config]"):
        try:
            дані = json.loads(ел["data-config"])
        except ValueError:
            continue
        частини = дані.get("items") if isinstance(дані, dict) else None
        if частини and all(isinstance(ч, dict) and isinstance(ч.get("vars"), list) and isinstance(ч.get("labels"), dict) for ч in частини):
            return дані
    return None


def _роди_набору(кор, з_жилетом):
    """{вид частини: її моделі} набору."""
    роди = {}
    for частина in (_набір(кор) or {"items": ()})["items"]:
        if з_жилетом or частина.get("kind") != "vest":
            роди.setdefault(частина.get("kind"), []).append(частина)
    return роди


def ціна_набору(кор):
    """Скільки коштує набір: сума всіх частин, кожна — за найдешевшою моделлю (так її показує й сама крамниця в переліку);
    ціни якоїсь частини нема — None."""
    ціни = [[ч["price"] for ч in моделі if isinstance(ч.get("price"), (int, float)) and ч["price"] > 0]
            for моделі in _роди_набору(кор, True).values()]
    return float(sum(map(min, ціни))) if ціни and all(ціни) else None


_ЧАСТИНИ = {"jacket": "піджак", "pants": "штани", "vest": "жилет", "skirt": "спідниця"}


def розміри_набору(кор):
    """Те саме, що `розміри_варіацій`, для набору з частин (костюм), і п'яте — наявне в кожній частині: «піджак = 48: 176-182 |
    штани = 50». Розмір набору є, коли його на той самий зріст має кожна потрібна частина — хоч одна з її моделей; набір є, коли
    щось має кожна. Жилет потрібен, коли набір зветься трійкою."""
    набір = _набір(кор)
    роди = _роди_набору(кор, re.search("трійк|тройк", str((набір or {}).get("title")), re.I))
    if not роди:
        return None
    верхи = {р[1] for моделі in роди.values() for ч in моделі for свої in ч["labels"].values() for напис in свої.values() if (р := _зрости(str(напис)))}
    усі, частини = [], {}
    є_щось = all(any(в.get("ok") for ч in моделі for в in ч["vars"]) for моделі in роди.values())
    for рід, моделі in роди.items():
        пари = set()
        for ч in моделі:
            прочитане = _осі_розміру([(в.get("a") or {}, bool(в.get("ok"))) for в in ч["vars"]], ч["labels"])
            if прочитане is None:
                return є_щось, None, None, None, None
            усі += [р for р in прочитане[0] if р not in усі]
            пари |= _від_сходинки(прочитане[1], верхи)
        частини[рід] = пари
    спільні = functools.reduce(_спільні, частини.values())
    є = [р for р in усі if any(п[0] == р for п in спільні)]
    return є_щось, усі, є, _за_зростом(усі, спільні), " | ".join(f"{_ЧАСТИНИ.get(рід, рід)} = {_частина(усі, пари)}" for рід, пари in частини.items())


def _варіації_адреси(кор, адреса):
    """[(атрибути, чи можна замовити, чи її ще треба шити)] з даних варіацій, звужених адресою; None — даних нема."""
    дані = _дані_варіацій(кор)
    if дані is None:
        return None
    обране = {к: з for к, з in parse_qsl(urlsplit(адреса).query) if к.startswith("attribute_")}
    дані = [в for в in дані if all(в["attributes"].get(к) in (None, "", з) for к, з in обране.items())] or дані
    return [(в["attributes"], bool(в.get("is_in_stock") and str(в.get("max_qty")) != "0"
             and в.get("is_purchasable", True) and в.get("variation_is_visible", True)),
             "available-on-backorder" in str(в.get("availability_html") or ""), в) for в in дані]


def під_замовлення_варіацій(кор, адреса):
    """(«S, M: два робочі дні», чи крамниця лише шиє) за даними варіацій; ("", False) — під замовлення нічого."""
    варіації = _варіації_адреси(кор, адреса) or []
    замовні = [в for _, можна, шити, в in варіації if можна and шити]
    if not замовні:
        return "", False
    позначки = {к: _позначки(кор, к) for атрибути, *_ in варіації for к in атрибути}
    прочитане = _осі_розміру([(атрибути, можна and not шити) for атрибути, можна, шити, _ in варіації], позначки)
    шиють = _осі_розміру([(атрибути, можна and шити) for атрибути, можна, шити, _ in варіації], позначки)
    лише = not any(можна and not шити for _, можна, шити, _ in варіації)
    if прочитане is None or шиють is None:
        return "", лише
    є = {р for р, _ in прочитане[1]}
    розміри = [р for р in шиють[0] if р not in є and any(п[0] == р for п in шиють[1])]
    строк = next((м[0] for в in замовні if (м := СТРОК.search(" ".join(str(в.get("availability_html")).split())))), "")
    return ", ".join(розміри) + (f": {строк}" if розміри and строк else ""), лише


def розміри_варіацій(кор, адреса):
    """(чи є хоч одна варіація, усі розміри, наявні розміри, «розмір: зріст») із даних варіацій; None — даних нема. Зріст — той, на який
    розмір є зараз; розміру, якого нема зовсім, — на який його шиють: тоді знаємо, що розпродано саме його розмір.

    Розмірів нема чи їх не прочитати — (є, None, None, None): наявність речі дані все одно кажуть."""
    варіації = _варіації_адреси(кор, адреса)
    if варіації is None:
        return None
    пари_даних = [(атрибути, можна and not шити) for атрибути, можна, шити, _ in варіації]
    є_щось = any(можна for _, можна, _, _ in варіації)
    позначки = {к: _позначки(кор, к) for атрибути, _ in пари_даних for к in атрибути}
    прочитане = _осі_розміру(пари_даних, позначки)
    if прочитане is None:
        return є_щось, None, None, None
    усі, пари, розпродані = прочитане
    верхи = {р[1] for свої in позначки.values() for напис in свої.values() if (р := _зрости(напис))}
    return є_щось, усі, [р for р in усі if any(п[0] == р for п in пари)], _за_зростом(усі, _від_сходинки(пари | розпродані, верхи))


def _товар_даних(дані, хвіст):
    """Об'єкт товару з цією адресою (`urlPart`, `options`, `productItems` — так дає платформа Wix) будь-де в даних."""
    черга = [дані]
    while черга:
        х = черга.pop()
        if isinstance(х, dict):
            if х.get("urlPart") == хвіст and isinstance(х.get("options"), list) and isinstance(х.get("productItems"), list):
                return х
            черга.extend(х.values())
        elif isinstance(х, list):
            черга.extend(х)
    return None


def розміри_даних(скрипти, адреса, товар_є=None):
    """(усі розміри, розміри в наявності) з даних товару в `script type=application/json`: вибір, який малює скрипт.

    Лише товар із адресою цієї сторінки: поруч лежать дані інших речей."""
    хвіст = unquote(urlsplit(адреса).path.rstrip("/").rsplit("/", 1)[-1])
    for сирий in скрипти:
        if '"productItems"' not in сирий:
            continue
        try:
            товар = _товар_даних(json.loads(сирий), хвіст)
        except ValueError:
            continue
        if товар is None:
            continue
        є_в = {ід for п in товар["productItems"] if п.get("isVisible", True)
               and (п.get("inventory") or {}).get("status") != "out_of_stock" for ід in п.get("optionsSelections") or []}
        знайдено = {}
        for опція in товар["options"]:
            if ПІДПИС.fullmatch(str(опція.get("title") or "")):
                for вибір in опція.get("selections") or []:
                    if р := _напис_розміру(str(вибір.get("value") or "").strip()):
                        знайдено[р] = знайдено.get(р, False) or bool(товар["productItems"]) and вибір.get("id") not in є_в
        if знайдено:
            return list(знайдено), [] if товар_є is False else [р for р, нема in знайдено.items() if not нема]
    return [], []


def розміри_характеристики(пари):
    """«Розмір: UK6 | XS» → ["UK6", "XS"]: крамниця одної речі називає розмір рядком характеристик, а не вибором.

    «Розмір на моделі» й «Розмір сумки» — інші підписи, їх не беремо."""
    значення = next((зн for ключ, зн in пари if ПІДПИС.fullmatch(ключ)), "")
    частки = []
    # «4,5,6» — перелік цілих по зростанню, а не 4,5 і 6
    цілі = [int(х) for х in значення.split(",")] if re.fullmatch(r"\s*\d+(?:,\d+){2,}\s*", значення) else []
    межа = "," if цілі and цілі == sorted(set(цілі)) else МЕЖА_ПЕРЕЛІКУ
    for ч in re.split(межа, значення):
        ч = " ".join(ч.upper().split()).rstrip(" .")
        окремі = re.sub(r"\b([2-9]) (?=X{0,2}L\b)", r"\1", ч).split()      # «50 52 54», але «2 XL» — один розмір
        частки += окремі if not РОЗМІР.fullmatch(ч) and all(РОЗМІР.fullmatch(о) for о in окремі) else [ч]
    return list(dict.fromkeys(ДЖИНСОВИЙ.sub(r"W\1L\2", ч) for ч in частки if РОЗМІР.fullmatch(ч)))


_СМ_НА_РОЗМІРІ = re.compile(r"\(?\s*(\d\d(?:[.,]\d+)?)\s*(?:см|cm)\.?\s*\)?", re.I)


def довжини_на_розмірах(кор, розміри):
    """Довжина, яку крамниця взуття пише приміткою на самому розмірі («42 (28см)»), — таблицею `таблиця_мірок`. Що саме
    міряно, вона не каже, тож підпису нема. Перша довжина розміру чинна: далі на сторінці стоять інші пари."""
    довжини = {}
    for примітка in кор.select("small"):
        if (м := _СМ_НА_РОЗМІРІ.fullmatch(примітка.get_text(" ", strip=True))) and 20 <= float(м[1].replace(",", ".")) <= 35:
            розмір = next((р for в in list(примітка.parents)[:2] if (р := _розмір(в))), None)
            if розмір in розміри and розмір.isdigit() and 34 <= int(розмір) <= 50:
                довжини.setdefault(розмір, м[1] + " см")
    return f"{' | '.join(довжини)} ; {' | '.join(довжини.values())}" if довжини else None


_РОЗМІР_ЧИ_ЗАМІР = re.compile(r"\bРозмір\s+(one size|[\w/.-]{1,9})\s*:|\b((?:Довжина|Ширина|(?:Напів|Пів)?[Оо]бхват|Об[’'ʼ]?єм)\b[^:;|\d]{0,40}?)\s*:\s*(\d+(?:[.,]\d+)?(?:\s*[-–—]\s*\d+(?:[.,]\d+)?)?)\b")
_ПІВОБХВАТ = re.compile(r"(?:напів|пів)обхват", re.I)


def заміри_за_розміром(текст):
    """Заміри речі, які крамниця пише рядками під кожним розміром («Розмір S: Чорний · Довжина виробу: 82 · Обхват грудей: 84»),
    — таблицею `таблиця_мірок`; обхватів нема — None.

    Кожен колір має свій рядок розміру, і чинний перший замір; розмір без замірів у таблицю не йде. Одиниці крамниця коло
    чисел не ставить: це сантиметри. Півобхват стає цілим обхватом: далі їх не розрізняють."""
    ряди, розмір = {}, None
    for м in _РОЗМІР_ЧИ_ЗАМІР.finditer(текст):
        if м[1]:
            розмір = м[1].upper()
        elif розмір:
            назва, см = " ".join(м[2].split()), м[3]
            if _ПІВОБХВАТ.match(назва):
                назва = _ПІВОБХВАТ.sub("Обхват", назва)
                см = re.sub(r"\d+(?:[.,]\d+)?", lambda ч: f"{2 * float(ч[0].replace(',', '.')):g}", см)
            ряди.setdefault(розмір, {}).setdefault(назва, см)
    назви = list(dict.fromkeys(назва for ряд in ряди.values() for назва in ряд))
    if not any("хват" in назва or "єм" in назва for назва in назви):
        return None
    return " ; ".join(" | ".join(р) for р in (["Розмір", *(назва + ", см" for назва in назви)], *([р, *(ряд.get(н, "") for н in назви)] for р, ряд in ряди.items())))
