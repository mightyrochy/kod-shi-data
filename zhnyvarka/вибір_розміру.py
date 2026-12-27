"""Вибір розміру на сторінці товару → розміри, які крамниця шиє, і ті, що є зараз.

Вибір упізнаємо за підписом, який бачить жінка («Розмір», «Оберіть розмір», `aria-label="Розмір"`), а не за класом
розмітки: класи в кожної платформи свої, підпис один. Розміри — кнопки, пункти й перемикачі біля підпису. Таблиця мірок,
фільтр розділу й підпис без вибору — не вибір.
"""
import json
import re
from urllib.parse import unquote, urlsplit

ПІДПИС = re.compile(r"\W*(?:(?:оберіть|виберіть|вкажіть|обрати|вибрати|выберите|select|choose)\s+)?(?:ваш\s+|свій\s+|a\s+|your\s+)?"
                    r"(?:розміри?|размеры?|sizes?)(?:\s+(?:чоловіч(?:ий|і|их|ого)|жіноч(?:ий|і|их|ого)|мужск(?:ой|ие|их|ого)|женск(?:ий|ие|их|ого)))?"
                    r"(?:\s+(?:взуття|одягу|білизни|обуви|одежды|белья))?(?:\s*\(?(?:eu|eur|ua|int)\)?)?\s*[:*]?\s*", re.I)
КНОПКА_РОЗМІРУ = re.compile(r"(?:size|розмір|размер)\s+(\S.*)", re.I)          # `aria-label="size xs"`: підпис на самій кнопці
ВАРІАНТ = ("option, button, a, label, li, input, [role=radio], [role=option], [class*=size-option], [class*=size__item], "
           "[class*=sizes-item], [class*=sizes__item], [class*=size__tile], [class*=size-btn]")
# Чим крамниця дає вибрати в рядку таблиці «Розмір | …»: таблиця мірок має в клітинках лише текст.
КЕРУВАННЯ = ("select, button, input[type=radio], input[type=checkbox], [role=radio], [role=option], [class*=swatch], "
             "[class*=variable-item], [class*=size-option], [class*=size__], [class*=size-btn]")
# Атрибут розміру варіації Woo: такий `select` чи радіо — вибір розміру й без видимого підпису.
АТРИБУТ_РОЗМІРУ = re.compile(r"attribute_(?:pa_)?(?:rozmi?r|razmer|size|розмір|размер)", re.I)
ПІДПИС_ЧАСТИНИ = re.compile(r"(?:розмір|размер|size)\s.{2,40}", re.I)        # набір: «Розмір Топ LOUNGE» у вузлі `…sizes-title`
КЛАС_ПІДПИСУ = re.compile(r"size[\w-]*(?:title|label|name|head)", re.I)
КЛАС_РОЗМІРУ = re.compile(r"size|rozmir|razmer", re.I)
АТРИБУТ_Є = ("y", "yes", "true", "1")          # значення `data-available` варіанта, який крамниця продає
ФІЛЬТР = re.compile(r"filter|facet|woof|sidebar|widget|fltsect", re.I)
# Клас-налаштування макета (`no-sidebar`, `reviews-position-tabs`), колонка самої картки (`product__sidebar`) чи обгортка
# конструктора (`elementor-widget` на кожному блоці) — не назва панелі чи чужого блока: усередині лежить сам товар.
МАКЕТ = re.compile(r"\S*-position-\S*|\S*(?<![a-z])(?:no|without|with|has)[-_]sidebar\S*|\S*product(?:-page)?__sidebar(?![\w-])"
                   r"|elementor-widget(?![a-z])", re.I)
НЕМА_КЛАС = re.compile(r"(?:^|[\s_-])(?:disabled|unavailable|not-?available|stock-?out|out-?of-?stock(?![-_]?low)|no-?stock|sold-?out|soldout|"
                       r"out[-_]stock|outofstock|missing|absent)(?:$|[\s_-])", re.I)
НЕМА_СЛОВО = re.compile(r"нема|нет в наличии|out of stock|sold out|відсутн|повідомити", re.I)
ІНШИЙ_ПІДПИС = re.compile(r"\W*(?:зріст|ріст|рост|height)\s*[:*]?\s*", re.I)   # підпис іншої мірки: кнопки під ним — не розміри
ЛІТЕРИ = r"(?:\d{1,2}\s?)?X{0,5}[SLМСM]"
# Під підписом «Розмір» будь-яке коротке число чи літера — розмір; решта слів («Оберіть», «Таблиця розмірів») — ні.
РОЗМІР = re.compile(r"(?:(?:EU|EUR|IT|FR|UK|US|DE|UA|INT|W|L)?\s?\d{1,3}(?:[.,]\d)?(?:\s*[-–/]\s*\d{1,3}(?:[.,]\d)?){0,3}(?:\s*(?:EU|UA))?"
                    r"|W\s?\d{2}\s?[-/X×]?\s?L\s?\d{2}|%s(?:\s*[-–/]\s*%s)*|ONE\s*SIZE|1\s?SZ|OS|UN|UNI|OVERSIZE|УНІВЕРСАЛ\w*|ОДИН РОЗМІР)"
                    r"(?:\s*\([\w\s.,/–-]{1,14}\))?" % (ЛІТЕРИ, ЛІТЕРИ), re.I)
ДЖИНСОВИЙ = re.compile(r"W\s?(\d{2})\s?[-/X×]?\s?L\s?(\d{2})")      # талія й довжина: один напис «W30L32»
КРОКІВ_УГОРУ = 5
# Крамниця зве розмір словом («Маленький», «Середній», «Великий») — це S, M, L; лише коли слово є всім написом варіанта.
СЛОВО_РОЗМІРУ = tuple((re.compile(шаблон, re.I), літера) for шаблон, літера in (
    (r"мал(?:еньк(?:ий|і|ие|ая|а)|ий|ый|і)", "S"), (r"(?:середн|средн)(?:ій|і|ий|ие|яя|я)", "M"),
    (r"(?:велик(?:ий|і|а)|больш(?:ой|ие|ая))", "L")))
# Кома між цифрою й п'ятіркою без пропуску — половина розміру («10,5»), а не межа переліку.
МЕЖА_ПЕРЕЛІКУ = re.compile(r"[;|]|(?<!\d),|,(?!5(?!\d))")


def _напис(вузол):
    """Текст варіанта без приміток крамниці («Ще 2 шт», підказка «Немає в наявності»)."""
    частини = []
    for рядок in вузол.find_all(string=True):
        примітка = next((п for п in рядок.parents if п is вузол or (п.name in ("small", "sup", "script", "style", "template", "svg")
                         or п.has_attr("hidden") or re.search("tooltip|popover|popup|status|notif", " ".join(п.get("class") or []), re.I))), вузол)
        if примітка is вузол:
            частини.append(str(рядок))
    return " ".join(" ".join(частини).split())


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
    for в in (вузол, перемикач, вузол.parent if вузол.parent.name == "li" else None):
        if в is None:
            continue
        залишок = next((str(в[а]).strip() for а in ("data-stock", "data-option-quantity", "data-quantity", "data-qty") if в.has_attr(а)), "")
        if (в.has_attr("disabled") or в.get("aria-disabled") == "true" or в.get("data-sold-out") == "true" or залишок == "0"
                or НЕМА_КЛАС.search(" ".join(в.get("class") or []))):
            return True
    підказка = " ".join(т.get_text(" ", strip=True) for т in вузол.select("small, [class*=tooltip]")) + " " + (вузол.get("title") or "")
    return bool(НЕМА_СЛОВО.search(підказка))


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
    вихід += [(в, None) for в in кор.select("[aria-label]") if ПІДПИС.fullmatch(в["aria-label"].strip())]
    return вихід + [(в, None) for в in кор.select("select")
                    if АТРИБУТ_РОЗМІРУ.search(unquote(" ".join(str(в.get(а) or "") for а in ("name", "id", "data-attribute_name"))))]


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
    for вузол, підпис in _підписи(кор) if not знайдено else ():
        if not _у_фільтрі(вузол):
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
