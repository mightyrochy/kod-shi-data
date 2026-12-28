# -*- coding: utf-8 -*-
"""ВИКОНАВЕЦЬ v1 · 2026-09-07 — тупий, інкрементний, з журналом. Читає рецепти.tsv, нічого не вгадує.

Запуск
  python3 виконавець.py                                   # усі рецепти з транспортом http/браузер (не «дім»)
  python3 виконавець.py --магазини vovk.com,25union.com.ua
  python3 виконавець.py --транспорт дім                    # на ноутбуці: сім заблокованих із дата-центру
  python3 виконавець.py --стеля 150 --секунд-на-магазин 900

Коло крамниці
  Запуск бере стан попереднього й читає далі; коли кожна адреса має висновок, наступний запуск починає нове коло.
  До переліку крамниці додаються адреси її речей із каталогу: так річ, якої крамниця вже не показує, доводить це
  відповіддю своєї сторінки (стан «зникла»), а не відсутністю в переліку.

Вихід
  <журнал>/проходи/<домен>/черга.sqlite3 — адреси кола і їхній стан (журнал_проходу.py).
  <журнал>/сирі/<домен>.jsonl   — картки кола: один JSON на адресу (url, хеш, дата, стан, бал, картка, записи).
  <журнал>/сирі/<домен>.стан.json — курсор пошуку (розділи/сторінки, sitemap), помилки, лічильники.
  <журнал>/огляд/<домен>.jpg    — контактний аркуш: 6 карток із найвищим балом, фото + підпис — «подивитись очима».
  зведення_жнив.tsv    — рядок на магазин: карток, з них повних, середній бал, причини відмов.

ГЕЙТ ПОВНОТИ (рішення власника 07.09):
  Г1 зліпок — картка пишеться цілком: усі рядки «мітка: значення», весь текст картки, усі фото, усі розміри з
     наявністю, хлібні крихти, усі JSON-LD і og. Жнива не відбирають полів — відбирає складання.
  Г2 бал   — на кожній картці рахується бал інформації за КОРИСНІ_ПОЛЯ (поле ← рішення, яке воно змінює).
  Г3 поріг — картка нижче ПОРОГУ не існує для складання (стан «нижче_порогу»), але лишається в журналі.
  Г4 рецепт — якщо картки магазину мають блок характеристик у DOM, а зліпок узяв 0 рядків — це збій розбору:
     стан «неповна_розбірка», рецепт не може стати активним, поки такі є.
  Складання (окремий крок) бере спершу картки з найвищим балом; нижчі — лише коли покриття слота чи
  несхожість недостатні; нижче порогу — ніколи.
  Числові пороги — фольклорні константи до калібрування на стенді.
"""
import argparse, asyncio, csv, datetime, hashlib, json, os, re, sys, time, threading
from html import unescape
from urllib.parse import urlparse, urljoin, urlsplit, urlunsplit
from pathlib import Path
from журнал_проходу import ЖурналПроходу, відбиток_рецепта, ЗАВЕРШЕНІ
from json_прохід import позначити, позиція, сторінка, МЕЖА_СТОРІНОК, прочитати_json, записати as записати_json
from журнал_карток import прочитати
from журнал_таблиці import дописати, створити

ВЕРСІЯ = "виконавець v1 · 2026-09-07"
ШАПКА_ЗВЕДЕННЯ = ("дата", "домен", "сімейство", "транспорт", "адрес_знайдено", "відкрито", "карток",
                    "нижче_порогу", "неповна_розбірка", "російських", "не_картка", "розділів", "зникло", "збоїв", "середній_бал", "секунд", "нотатка")
ЗБОЇВ_ПОСПІЛЬ = 15           # крамниця не відповідає: решту дочитає наступний запуск
ЗАСЛОНІВ_ПОСПІЛЬ = 3
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/128.0.0.0 Safari/537.36")
assert UA.isascii()

# ── корисні поля: поле → (вага, рішення, яке воно змінює). Спільний список для жнив, складання і feed.py. ──
КОРИСНІ_ПОЛЯ = {
    "назва":          (1, "слот, тип речі"),
    "слот_шлях":      (2, "слот (хлібні крихти / категорія магазину)"),
    "фото":           (2, "показ; колір із фото, якщо не оголошений"),
    "фото_2плюс":     (1, "силует і деталі з другого ракурсу"),
    "колір":          (3, "палітра, контраст з обличчям"),
    "склад":          (3, "температура, матеріал, драпірування"),
    "тканина":        (1, "матеріал, формальність"),
    "розміри":        (2, "посадка, доступність"),
    "наявність":      (1, "чи можна купити зараз"),
    "опис_200":       (1, "крій і деталі для пояснення"),
    "характеристик_5":(2, "крій, довжина, деталі — структуровано"),
    "крій_ключі":     (2, "силует: довжина / рукав / виріз / талія / каблук / посадка"),
    "заміри_модель":  (2, "посадка й довжина на тілі (зріст моделі, заміри)"),
    "сезон":          (1, "температура"),
    "артикул":        (0, "ідентифікація (рішень не змінює)"),
    "догляд":         (0, "рішень не змінює — береться, бо є на картці"),
}
ПОРІГ = {"мін_бал": 8, "обовʼязково": ["назва", "фото"], "одне_з": [["колір", "склад"], ["розміри", "опис_200", "характеристик_5"]],
         "без_розмірів": re.compile(r"сумк|bag|аксесуар|ремін|belt|хустк|шарф|шапк|рукавич|прикрас|сережк|кольє|браслет|каблучк|окуляр|гаманц|клатч|рюкзак", re.I),
         "характеристик_мін_без_розмірів": 3}
# ↑ фольклорні константи: поріг 8 з максимуму 24; калібрувати на вердиктах стенду.

_ЧИСЛО = r"(?:\d{1,3}(?:[ \u00a0,]?\d{3})+|\d{3})(?:[.,]\d{2})?"
_ЦІНА = re.compile(r"(?<![\d.,])(?:₴|грн\.?|uah)\s?" + _ЧИСЛО + r"(?![\d])|(?<![\d.,])" + _ЧИСЛО + r"\s?(?:₴|грн\.?|uah)(?![\w])", re.I)
_ШУМ_РЯДКА = re.compile(r"режим роботи|кошик|пн[-–\s]|вт[-–\s]|сб[-–\s]|нд[-–\s]|тел|viber|telegram|instagram|facebook|"
                        r"\{|\}|fill|css|http|@|підпис|розсилк|знижк|акці|доставк|оплат|самовивіз|повернен|гарант|"
                        r"відповімо|працюємо|графік|адрес|e-?mail|пошт", re.I)
_КОЛІР_СЛОВО = re.compile(r"\b(чорн\w*|біл\w*|сір\w*|бежев\w*|синь\w*|син\w*|блакитн\w*|червон\w*|зелен\w*|рожев\w*|бордов\w*|"
                          r"коричнев\w*|молочн\w*|пісочн\w*|хакі|оливков\w*|гірчичн\w*|фіолетов\w*|бузков\w*|лавандов\w*|жовт\w*|"
                          r"помаранчев\w*|м'ятн\w*|бірюзов\w*|золот\w*|срібн\w*|кремов\w*|графіт\w*|кемел|карамел\w*|шоколадн\w*|"
                          r"пудров\w*|смарагдов\w*|теракот\w*|корал\w*|фуксі\w*|індиго|деним|електрик|марсала|айворі|екрю|"
                          r"мультиколор|принт|леопард|клітин\w*|смужк\w*|(?:темно|світло|ніжно|яскраво)-[а-яіїє]+|"
                          r"black|white|gr[ae]y|beige|blue|navy|red|green|pink|brown|milk|sand|khaki|olive|mustard|purple|"
                          r"lilac|lavender|yellow|orange|mint|turquoise|gold|silver|cream|graphite|camel|caramel|chocolate|"
                          r"powder|emerald|terracotta|coral|fuchsia|indigo|burgundy|ivory|ecru|coffee|nude|taupe)\b", re.I)
_SLUG_КОЛІР = {"chorn": "чорний", "bil": "білий", "sir": "сірий", "ser": "сірий", "bezh": "бежевий", "syn": "синій", "sin": "синій",
               "blakyt": "блакитний", "chervon": "червоний", "zelen": "зелений", "rozhev": "рожевий", "bordo": "бордовий",
               "korychn": "коричневий", "korichn": "коричневий", "moloch": "молочний", "pisoch": "пісочний", "khaki": "хакі",
               "olyvk": "оливковий", "girchych": "гірчичний", "fiolet": "фіолетовий", "buzk": "бузковий", "zhovt": "жовтий",
               "pomaranch": "помаранчевий", "biruz": "бірюзовий", "zolot": "золотий", "sribn": "срібний", "krem": "кремовий",
               "grafit": "графітовий", "kemel": "кемел", "karamel": "карамельний", "shokolad": "шоколадний", "pudr": "пудровий",
               "smaragd": "смарагдовий", "terakot": "теракотовий", "koral": "кораловий", "fuksi": "фуксія", "indigo": "індиго",
               "denim": "деним", "marsala": "марсала", "ivory": "айворі", "ekru": "екрю", "temno": "темно-", "svitlo": "світло-"}
_ВОЛОКНО = (r"(?:бавовн\w*|льон\w*|лляна|віскоз\w*|шовк\w*|вовн\w*|шерст\w*|кашемір\w*|поліестер\w*|поліест\w*|еластан\w*|"
            r"ліоцел\w*|модал\w*|тенсел\w*|поліамід\w*|нейлон\w*|акрил\w*|спандекс\w*|лайкр\w*|альпак\w*|мохер\w*|ангор\w*|"
            r"рамі|конопл\w*|купро|ацетат\w*|шкір\w*|замш\w*|гум\w*|поліуретан\w*|каучук\w*|текстил\w*|cotton|linen|"
            r"viscose|silk|wool|polyester|elastane|lyocell|modal|polyamide|nylon|acrylic|leather|suede)")
_СКЛАД = re.compile(r"\d{1,3}\s?%\s?" + _ВОЛОКНО + r"|" + _ВОЛОКНО + r"\s?[-–:]?\s?\d{1,3}\s?%", re.I)
_ТКАНИНА = re.compile(r"\b(бавовн\w*|льон\w*|лляна|віскоз\w*|шовк\w*|вовн\w*|кашемір\w*|трикотаж\w*|деним\w*|джинс\w*|"
                      r"поліестер\w*|еластан\w*|ліоцел\w*|модал\w*|тенсел\w*|замш\w*|шкір\w*|нубук\w*|атлас\w*|шифон\w*|"
                      r"креп\w*|твід\w*|велюр\w*|оксамит\w*|фланел\w*|футер\w*|кулір\w*|інтерлок\w*|плісе)\b", re.I)
_КРІЙ = re.compile(r"довжин|рукав|виріз|горловин|талі|посадк|каблук|підбор|силует|крій|фасон|застібк|підкладк|"
                   r"колір|розмір на моделі", re.I)
_МОДЕЛЬ = re.compile(r"(зріст|ріст)\s*модел|на моделі|параметри моделі|модель\s*одягнен|заміри|обхват|довжина виробу", re.I)
_СЕЗОН = re.compile(r"\b(демісезон\w*|зим\w*|літ\w*|весн\w*|осін\w*|всесезон\w*)\b", re.I)
_ДОГЛЯД = re.compile(r"пранн|прати|хімчист|прасув|догляд", re.I)
_РОСІЙСЬКА = re.compile(r"[ыэъё]")
_СЛУЖБОВЕ = re.compile(r"\.(css|js|svg|pdf|ico|xml|json|zip|mp4|woff2?|ttf)(\?|$)|/cdn-cgi/", re.I)
_ПАГІНАЦІЯ = re.compile(r"[?&]page=\d+|/page/\d+|/page-\d+|PAGEN_\d+=|[?&]p=\d+|[?&]start=\d+|[?&]offset=\d+", re.I)
_РОЗДІЛ_НЕ = re.compile(r"blog|news|novyn|about|pro-nas|o-nas|contact|kontakt|deliver|dostavk|oplat|payment|cart|checkout|"
                        r"login|account|wishlist|compare|lookbook|sertif|certif|gift|podarun|vakans|career|privacy|terms|"
                        r"offer|return|obmin|povern|faq|review|vidguk|brand|tel:|mailto:|javascript:|uhod|dogliad|kosmet|"
                        r"(?:^|[/-])(?:kids|dyt\w*|dit[iy]|child\w*|detsk\w*|men|man|cholov\w*|muzh\w*)(?:$|[/-])|"
                        r"про нас|контакт|доставк|оплат|блог|новин|відгук|вакансі|дитяч|чолові|подарунк|сертифікат|кошик|увійти|вхід", re.I)
_РОЗДІЛ_ТАК = re.compile(r"sukn|platt|plat[iy]|dress|bluz|blous|sorochk|shirt|spidn|yubk|skirt|shtan|bryuk|pants|trous|jeans|"
                         r"dzhins|zhaket|jacket|blazer|kardig|sweater|svetr|sviter|jumper|dzhemper|palto|coat|trench|kurtk|"
                         r"vzutt|obuv|shoes|tufl|cherevik|chobot|boot|sandal|sumk|bag|kostyum|suit|katalog|catalog|collection|"
                         r"odyag|odiag|clothing|aksesuar|accessor|zhinoch|women|верх|низ|сукн|плат|блуз|спідн|штан|взутт|сумк", re.I)

ВИТЯГ_ПОСИЛАНЬ = """() => Array.from(document.querySelectorAll('a[href]')).map(a => {
  const p = a.parentElement, g = p ? p.parentElement : null;
  const near = ((p && p.innerText) || '').slice(0, 200) + ' ' + ((g && g.innerText && g.innerText.length < 400) ? g.innerText : '');
  return {href: a.href, text: (a.innerText || '').trim().slice(0, 80), img: !!a.querySelector('img'), near: near.slice(0, 300)};
})"""

ЗЛІПОК_DOM = """(рецепт) => {
  const селектор = typeof рецепт === 'string' ? рецепт : рецепт && рецепт.блок;
  const назва = typeof рецепт === 'object' && рецепт ? рецепт.назва || 'h1' : 'h1';
  let h1 = document.querySelector('h1');
  let кандидати = [];
  try {
    кандидати = селектор ? [...document.querySelectorAll(селектор)] : [...document.querySelectorAll('[itemtype$="/Product"], [itemtype$="/Product/"]')];
  } catch (e) { кандидати = []; }
  кандидати = кандидати.filter(e => e.tagName !== 'BODY' && e.tagName !== 'HTML');
  const зНазвою = кандидати.filter(e => e.querySelector(назва));
  if (зНазвою.length) кандидати = зНазвою;
  else if (h1 || (рецепт && рецепт.назва)) кандидати = [];
  const містить = (обгортка, елемент) => {
    let предок = елемент;
    while (предок) { if (предок === обгортка) return true; предок = предок.parentElement; }
    return false;
  };
  const обгортка = кандидати[0];
  const однозначно = обгортка && кандидати.every(e => містить(обгортка, e));
  const власники = [];
  (однозначно ? обгортка.querySelectorAll(назва) : []).forEach(заголовок => {
    const предки = кандидати.filter(e => містить(e, заголовок));
    const власник = предки[предки.length - 1];
    if (!власники.includes(власник)) власники.push(власник);
  });
  const основні = власники.filter(e => !власники.some(інший => інший !== e && містить(інший, e)));
  const вузол = основні.length === 1 ? основні[0] : кандидати[кандидати.length - 1];
  const підтверджено = основні.length === 1 || (!основні.length && кандидати.every(e => містить(e, вузол)));
  const блок = однозначно && підтверджено ? вузол.cloneNode(true) : null;
  if (блок && рецепт && рецепт.виключити) блок.querySelectorAll(рецепт.виключити).forEach(e => e.remove());
  if (блок) {
    const вкладені = [...блок.querySelectorAll(селектор || '[itemtype$="/Product"], [itemtype$="/Product/"]')];
    h1 = [...блок.querySelectorAll(назва)].find(e => !вкладені.some(інший => містить(інший, e))) || null;
    if (h1) вкладені.forEach(e => {
      if (!містить(e, h1) && e.querySelector(назва)) e.remove();
    });
    блок.querySelectorAll('script, style, noscript, [class*="related"], [class*="similar"], [class*="recommend"], [class*="upsell"], [class*="viewed"]').forEach(e => e.remove());
    блок.querySelectorAll('header, footer, nav').forEach(e => { if (!e.querySelector(назва)) e.remove(); });
  }
  h1 = блок ? блок.querySelector(назва) : null;
  const T = e => (e && (e.innerText || e.textContent) || '').replace(/\\s+/g, ' ').trim();
  const rows = [];
  (блок ? блок.querySelectorAll('tr') : []).forEach(tr => { const c = tr.querySelectorAll('td,th'); if (c.length === 2) rows.push([T(c[0]), T(c[1])]); });
  (блок ? блок.querySelectorAll('dl') : []).forEach(dl => { const dt = dl.querySelectorAll('dt'), dd = dl.querySelectorAll('dd');
    for (let i = 0; i < Math.min(dt.length, dd.length); i++) rows.push([T(dt[i]), T(dd[i])]); });
  (блок ? блок.querySelectorAll('li, p, div, span') : []).forEach(el => { if (el.children.length <= 3) { const t = T(el);
    if (t.length > 4 && t.length < 160) { const m = t.match(/^([^:]{2,40}):\\s*(.{1,120})$/); if (m) rows.push([m[1].trim(), m[2].trim()]); } } });
  // ── ЧИЙ ЦЕ ЗНІМОК (рядок 126 дошки, 21.09.2026) ────────────────────────────
  // Доти `imgs` брався з УСІХ `img, source` сторінки. На brenda.ua це означало
  // рівно протилежне задуманому: власна галерея речі там лежить у `href` і
  // `style="background-image:url(…)"` посилань-мініатюр, а єдині `img src` на
  // картці — тайли блоку «СХОЖІ ТОВАРИ». Тому в каталог і йшли 12 знімків
  // чужих суконь (`ж-01583@brenda.ua`, скарга власника 21.09).
  // Відрізняємо тайл рекомендації ВИМІРОМ, а не списком класів: він завжди
  // загорнутий у посилання на СТОРІНКУ іншого товару, бо інакше не виконував би
  // своєї роботи; знімок власної галереї або без посилання, або під посиланням
  // на сам файл картинки (lightbox), або під посиланням на цю ж адресу.
  const ФАЙЛ_КАРТИНКИ = /\\.(jpe?g|png|webp|avif)(\\?|$)/i;
  const тут = location.pathname.replace(/\\/+$/, '');
  const чужа_картка = el => {
    const a = el.closest && el.closest('a[href]');
    if (!a) return false;
    const h = a.getAttribute('href') || '';
    if (!h || /^\\s*(#|javascript:|mailto:|tel:|data:)/i.test(h)) return false;
    let u; try { u = new URL(a.href, location.href); } catch (e) { return false; }
    if (ФАЙЛ_КАРТИНКИ.test(u.pathname)) return false;
    return u.host !== location.host || u.pathname.replace(/\\/+$/, '') !== тут;
  };
  const сире = [];
  document.querySelectorAll('img, source, a[href], [style*="background"]').forEach(el => {
    if (чужа_картка(el)) return;
    сире.push(el.currentSrc, el.src, el.dataset && el.dataset.src, el.dataset && el.dataset.lazy,
              el.dataset && el.dataset.original, el.dataset && el.dataset.zoom,
              el.dataset && el.dataset.zoomImage, el.dataset && el.dataset.large,
              el.dataset && el.dataset.full, el.dataset && el.dataset.image,
              el.srcset, el.dataset && el.dataset.srcset);
    if (el.tagName === 'A' && ФАЙЛ_КАРТИНКИ.test((el.getAttribute('href') || '').split('?')[0])) сире.push(el.href);
    const ст = el.getAttribute && el.getAttribute('style');
    const ф = ст && ст.match(/background(?:-image)?\\s*:[^;]*url\\(\\s*['"]?([^'")]+)/i);
    if (ф) сире.push(new URL(ф[1], location.href).href);
  });
  const imgs = сире
    .filter(Boolean).flatMap(s => String(s).split(',').map(x => x.trim().split(' ')[0])).filter(s => /\\.(jpe?g|webp|png)/i.test(s) && !/logo|icon|sprite|payment|visa|master|flag|banner|placeholder|pixel|1x1|sizes?\\.(jpe?g|png|webp)|size[-_]?(chart|table|guide)/i.test(s));
  const main = блок ? блок.cloneNode(true) : null;
  if (main) main.querySelectorAll('script, style, noscript, header, footer, nav').forEach(e => e.remove());
  const sizeRe = /^(XXS|XS|S|M|L|XL|XXL|XXXL|[2-9]XL|\\d{2}([-\\/]\\d{2})?|W\\d{2} ?\\/? ?L\\d{2}|ONE ?SIZE|UNI|універсальн\\w*|один розмір)$/i;
  const sizes = [];
  const примітка = n => /^(SMALL|SUP|BR)$/.test(n.nodeName);             // «40» + «26 см» устілки — розмір 40
  const свій = e => e.querySelector('small, sup') && [...e.childNodes].filter(n => !примітка(n)).map(n => n.textContent).join(' ').replace(/\\s+/g, ' ').trim() || T(e);
  (блок ? блок.querySelectorAll('select option, button, label, a, span, li, div') : []).forEach(e => { if ([...e.children].filter(c => !примітка(c)).length <= 1) { const t = свій(e);
    if (sizeRe.test(t)) sizes.push({р: t.toUpperCase(), нема: !!(e.disabled || /disabled|out-of-stock|outofstock|sold|nostock|unavailable|not-available|нема|немає/i.test(e.className + ' ' + (e.title || '')))}); } });
  const crumbs = [...document.querySelectorAll('[class*=breadcrumb] a, [class*=breadcrumb] span, nav[aria-label*=read] a, [itemtype*=BreadcrumbList] [itemprop=name]')].map(T).filter(Boolean);
  const opts = [...document.querySelectorAll('[class*=color] [title], [class*=colour] [title], [data-color], [class*=color] option')].map(e => e.title || e.dataset.color || T(e)).filter(Boolean);
  return {h1: T(блок ? h1 : null), title: document.title, rows, imgs: [...new Set(imgs)], text: (main ? main.textContent : '').replace(/\\s+/g, ' ').trim().slice(0, 30000),
          sizes, crumbs, opts: [...new Set(opts)].slice(0, 30), has_table: !!(блок && блок.querySelector('table, dl, [class*=characteristic], [class*=attribute], [class*=params], [class*=specif]'))};
}"""


def лог(т):
    print(time.strftime("%H:%M:%S"), т, flush=True)


def домен_із(url):
    return (urlparse(url).netloc or "").lower().replace("www.", "")


def адреса(url):
    """Одна адреса для всіх мовних версій тієї самої сторінки; параметри варіанта лишаються, рекламні мітки — ні."""
    from жниварка import службовий_параметр
    ч = urlsplit(url)
    шлях = re.sub(r"^/(?:ua|uk|ru|en)/", "/", ч.path).rstrip("/")
    return urlunsplit(("https", ч.netloc.lower().removeprefix("www."), шлях,
                       "&".join(п for п in ч.query.split("&") if not службовий_параметр(п.split("=")[0]) and not п.startswith("sc_content=")), ""))


def заголовок_розділу(html):
    """Заголовок сторінки розділу: `h1`, а без нього `title`."""
    for тег in ("h1", "title"):
        м = re.search(r"<%s\b[^>]*>(.*?)</%s>" % (тег, тег), html or "", re.S | re.I)
        слова = " ".join(unescape(re.sub(r"<[^>]+>", " ", м[1])).split()) if м else ""
        if слова:
            return слова[:200]
    return ""


def розділи_адрес(стан):
    """{`адреса` речі: [(адреса розділу, заголовок)]} зі стану пошуку крамниці."""
    вих = {}
    for роз, д in (стан.get("розділи") or {}).items():
        for u in dict.fromkeys(адреса(u) for u in д.get("адреси") or []):
            вих.setdefault(u, []).append((роз, д.get("заголовок") or ""))
    return вих


def одна_версія(адреси, мова):
    """Лишає одну адресу на сторінку: версію мовою рецепта; чужомовну без сестри переводить на мову рецепта."""
    корінь = "/" + (мова or "").strip("/")
    вибір = {}
    for url in адреси:
        ч = urlsplit(url)
        чужа = re.match(r"^/(?:ru|en)(?=/|$)", ч.path)
        if чужа:
            url = urlunsplit(ч._replace(path=корінь.rstrip("/") + ч.path[чужа.end():]))
        мовна = re.match(r"^/(?:ua|uk)(?=/|$)", ч.path)
        своя = not чужа and (мовна.group() if мовна else "/") == корінь
        if адреса(url) not in вибір or своя:
            вибір[адреса(url)] = url
    return list(вибір.values())


def json_ld(html):
    from жниварка import розібрати_ld
    вих = []
    for м in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html or "", re.S | re.I):
        в = розібрати_ld(м.group(1))
        if в is not None:
            вих.extend(в if isinstance(в, list) else [в])
    return вих


def ог(html):
    вих = {}
    for м in re.finditer(r'<meta[^>]+(?:property|name)=["\']((?:og|product|twitter):[^"\']+)["\'][^>]+content=["\']([^"\']*)', html or "", re.I):
        вих.setdefault(м.group(1), м.group(2))
    return вих


def ld_product(html):
    for в in json_ld(html):
        кандидати = [в] + [е for е in (в.get("@graph") or []) if isinstance(е, dict)] if isinstance(в, dict) else []
        for е in кандидати:
            т = е.get("@type")
            if (isinstance(т, list) and any("Product" in str(x) for x in т)) or (isinstance(т, str) and "Product" in т):
                return е
    return None


def бал_інформації(к):
    """← картка з полями зліпка. → (бал, список наявних полів, чи вище порога)."""
    є = []
    рядки = {(м or "").lower(): (з or "") for м, з in к.get("характеристики") or []}
    текст = (к.get("текст") or "") + " " + " ".join(f"{м} {з}" for м, з in рядки.items())
    if к.get("назва"): є.append("назва")
    if к.get("слот_шлях"): є.append("слот_шлях")
    if к.get("фото"): є.append("фото")
    if len(к.get("фото") or []) >= 2: є.append("фото_2плюс")
    if к.get("колір") or к.get("колір_hex") or к.get("кольори_варіантів"): є.append("колір")
    if к.get("склад"): є.append("склад")
    if _ТКАНИНА.search(текст): є.append("тканина")
    if к.get("розміри"): є.append("розміри")
    if any("нема" in р for р in к.get("розміри") or []) or к.get("наявність") is not None: є.append("наявність")
    if len(к.get("опис") or "") >= 200: є.append("опис_200")
    if len(к.get("характеристики") or []) >= 5: є.append("характеристик_5")
    elif len(к.get("характеристики") or []) >= ПОРІГ["характеристик_мін_без_розмірів"] and ПОРІГ["без_розмірів"].search((к.get("назва") or "") + " " + (к.get("слот_шлях") or "")):
        є.append("характеристик_5")                   # сумки/аксесуари: розмірів нема за природою, 3 рядки — достатньо
    if sum(1 for м in рядки if _КРІЙ.search(м)) >= 2: є.append("крій_ключі")
    if _МОДЕЛЬ.search(текст): є.append("заміри_модель")
    if _СЕЗОН.search(" ".join(рядки.keys()) + " " + " ".join(рядки.values())): є.append("сезон")
    if к.get("артикул"): є.append("артикул")
    if _ДОГЛЯД.search(текст): є.append("догляд")
    бал = sum(КОРИСНІ_ПОЛЯ[п][0] for п in є)
    вище = (бал >= ПОРІГ["мін_бал"] and all(п in є for п in ПОРІГ["обовʼязково"])
            and all(any(п in є for п in група) for група in ПОРІГ["одне_з"]))
    return бал, є, вище


def _колір_із(рядки, назва, opts):
    """→ (назва кольору, hex). Порядок: рядок «Колір» → слово в назві → опція. Опції — свотчі всіх варіантів сторінки,
    тож колір чи hex береться з них лише тоді, коли опція одна (одноколірний товар); кілька — «невідомо» (порожньо)."""
    hexи = {o for o in opts or [] if re.fullmatch(r"#?[0-9a-fA-F]{6}", o)}
    hex_ = next(iter(hexи)) if len(hexи) == 1 else ""
    for м, з in рядки:
        if re.search(r"(^|\s)(колір|кольор|color|colour)", (м or "").strip(), re.I) and з and not _ШУМ_РЯДКА.search(з):
            return з.strip()[:60], hex_
    м = _КОЛІР_СЛОВО.search(назва or "")
    if м:
        return м.group(0), hex_
    слова = {o[:60] for o in opts or [] if _КОЛІР_СЛОВО.search(o)}
    if len(слова) == 1:
        return next(iter(слова)), hex_
    return "", hex_


def _колір_зі_slug(url):
    """Останній засіб: колір із транслітерованого slug магазину (напр. …_vrokhutro_chorniy.html → чорний)."""
    шлях = urlparse(url).path.lower()
    знайдені = [укр for lat, укр in _SLUG_КОЛІР.items() if re.search(r"(?:^|[-_/])" + lat, шлях)]
    знайдені = [x for x in знайдені if not x.endswith("-")] or []
    return знайдені[0] if знайдені else ""


def картка_з_dom(url, html, dom, факти=None):
    """Складає браузерну картку зі спільного читача товару й зліпка його блоку."""
    import жниварка as ж
    if факти is None:
        факти = ж.факти_з_картки(html, url)
    ld = ld_product(html) or {}
    o = ог(html)
    є = {str(м).strip(" :").lower() for м, _ in dom.get("rows") or []}
    спільні = [п for п in факти.get("характеристики_сирі") or [] if п[0].lower() not in є]     # рядки `br`, `key`/`val`
    рядки = [(м, з) for м, з in [*(dom.get("rows") or []), *спільні]
             if м and з and len(м) < 60 and not _ШУМ_РЯДКА.search(м) and not re.search(r"\d{1,2}:\d{2}", з)]
    # дедуп рядків, зберігаючи порядок
    бач, рядки2 = set(), []
    for м, з in рядки:
        к = (м.lower(), з.lower())
        if к not in бач:
            бач.add(к); рядки2.append((м, з))
    назва = факти.get("назва") or ""
    текст = dom.get("text") or ""
    опис = факти.get("опис") or ""
    фото = [urljoin(url, x) for x in dom.get("imgs") or []]
    # кадри розмітки, яких нема в галереї, — попереду й у порядку крамниці: першим вона ставить кадр, де річ видно цілою
    розмітка = ld.get("image") if isinstance(ld.get("image"), list) else [ld.get("image")]
    розмітка = [x.get("url") if isinstance(x, dict) else x for x in розмітка]
    фото = [x for x in dict.fromkeys(розмітка) if isinstance(x, str) and x and x not in фото] + фото
    if o.get("og:image") and o["og:image"] not in фото:
        фото.insert(0, urljoin(url, o["og:image"]))
    фото = [x for x in фото if not ж._НЕ_ФОТО.search(x)]
    розміри = sorted({(s["р"] + (" нема" if s.get("нема") else "")) for s in dom.get("sizes") or []}) \
        or sorted(р + ("" if р in (факти.get("розміри_в_наявності") or []) else " нема") for р in факти.get("розміри") or [])
    склад_блоку = (факти.get("характеристики") or {}).get("склад")
    склад = [склад_блоку] if склад_блоку else []
    ціна = f"{факти['ціна']} {факти.get('валюта') or ''}".strip() if факти.get("ціна") is not None else ""
    склад = [x for x in склад if not re.search(r"від вартості|від ціни|від суми|знижк", x, re.I)]
    for м, з in рядки2:                               # взуття/сумки: «Матеріал верху: шкіра» — це склад без відсотків
        if re.search(r"матеріал|склад|тканин|верх|підкладк|підошв|устілк", м, re.I) and _ТКАНИНА.search(з) and len(з) < 80 \
                and not (з == склад_блоку and [м, з] in спільні):
            склад.append(f"{м.strip(': ')}: {з.strip()}")
    склад = list(dict.fromkeys(склад))[:14]
    колір, колір_hex = _колір_із(рядки2, назва, dom.get("opts"))
    колір_джерело = "картка" if колір else ""
    if isinstance(ld.get("color"), str) and not колір:
        колір, колір_джерело = ld["color"][:60], "ld"
    if not колір and ж.колір_зразка(факти.get("свотчі")):
        колір, колір_джерело = ж.колір_зразка(факти.get("свотчі")), "зразок"
    if not колір:
        колір = _колір_зі_slug(url); колір_джерело = "slug" if колір else ""
    колір_сторінки = (колір, колір_hex, колір_джерело)   # колір самої сторінки: власний лише для єдиної варіації
    if ld.get("offers"):
        of0 = ld["offers"] if isinstance(ld["offers"], dict) else (ld["offers"] or [{}])[0]
        if isinstance(of0, dict) and of0.get("price"):
            ціна = f"{of0['price']} {of0.get('priceCurrency', '')}".strip()
    к = {"url": url, "назва": назва[:200], "слот_шлях": " > ".join(dict.fromkeys(dom.get("crumbs") or факти.get("крихти") or []))[:200],
         "колір": "", "колір_hex": "", "колір_джерело": "", "склад": склад, "розміри": розміри, "наявність": None,
         "ціна": ціна, "опис": опис[:4000], "характеристики": рядки2[:120], "фото": фото[:24],
         "артикул": (факти.get("артикул") or next((з for м, з in рядки2 if re.search(r"артикул|код товару|sku|модель", м, re.I)), ""))[:60],
         "бренд": факти.get("бренд") or "",
         "ld": ld, "og": o, "текст": текст[:12000], "опції_кольору": dom.get("opts") or [], "має_таблицю": bool(dom.get("has_table")),
         "назва_російська": bool(_РОСІЙСЬКА.search(назва))}
    варіації = ld.get("hasVariant") or ld.get("offers") or []
    if isinstance(варіації, dict):
        варіації = [варіації]
    if not ld.get("hasVariant") and not any(isinstance(x, dict) and (x.get("sku") or x.get("url")) for x in варіації):
        варіації = []                                  # оферти без hasVariant і без sku/url — розміри чи ціни самої сторінки, не варіації
    варіації = [в for в in варіації if isinstance(в, dict)] or [{"offers": None}]   # без варіацій у ld — сторінка сама
    if len(варіації) == 1:                             # єдина варіація — це сторінка: її колір — колір сторінки
        варіації = [dict(варіації[0], з_сторінки=колір_сторінки)]
    for в in варіації:
        if not _варіація_сторінки(в, url, к["артикул"], len(варіації)):
            continue                                   # варіація сестри: ні колір, ні наявність сторінці не дає
        власний, hex_в, джерело = в.get("color") if isinstance(в.get("color"), str) else "", "", "ld"
        if not власний and в.get("з_сторінки"):
            власний, hex_в, джерело = в["з_сторінки"]
        if власний:
            к["колір"] = власний[:60]
            к["колір_hex"] = hex_в
            к["колір_джерело"] = джерело
        оф = в.get("offers") if "offers" in в else в
        if оф is None:
            оф = ld.get("offers")                      # сторінка без hasVariant: наявність — з її ж офер
        оф = [x for x in (оф if isinstance(оф, list) else [оф]) if isinstance(x, dict) and x.get("availability")]
        if оф:
            к["наявність"] = any("InStock" in str(x["availability"]) for x in оф)
    return к


def _варіація_сторінки(в, url, артикул, всього):
    """Варіація з JSON-LD, що є цією сторінкою: збіг sku з артикулом чи адреси сторінки; єдина — вона. Інакше —
    варіація сестри: голови списку ніхто не бере."""
    sku = str(в.get("sku") or "").strip()
    адреса = str(в.get("url") or "").split("#")[0]
    return всього == 1 or bool((sku and артикул and sku == артикул) or (адреса and адреса == url.split("#")[0]))


def картка_з_shopify(база, p):
    опис = re.sub(r"<[^>]+>", " ", p.get("body_html") or "")
    опис = re.sub(r"\s+", " ", опис).strip()
    варіанти = p.get("variants") or []
    опції = {о.get("name", "").lower(): о.get("values") or [] for о in p.get("options") or []}
    розміри = [str(v.get("option1") or v.get("title")) + ("" if v.get("available", True) else " нема") for v in варіанти]
    ключ_кольору = next(("option%d" % (о.get("position") or і + 1) for і, о in enumerate(p.get("options") or [])
                         if re.search(r"колір|color|colour", (о.get("name") or "").lower())), None)
    кольори = {(в.get(ключ_кольору) or "").strip() for в in варіанти} - {""} if ключ_кольору else set()
    ряд = [("Тип", p.get("product_type") or ""), ("Бренд", p.get("vendor") or ""), ("Теги", ", ".join(p.get("tags") or []) if isinstance(p.get("tags"), list) else str(p.get("tags") or ""))]
    ряд += [(ім, ", ".join(зн)) for ім, зн in опції.items()]
    к = {"url": f"{база}/products/{p.get('handle')}", "назва": p.get("title") or "", "слот_шлях": p.get("product_type") or "",
            "колір": "", "склад": sorted({x.strip() for x in _СКЛАД.findall(опис)})[:12],
            "розміри": sorted(set(розміри)), "наявність": None,
            "ціна": (варіанти[0].get("price") if варіанти else ""), "опис": опис[:4000], "характеристики": [(м, з) for м, з in ряд if з],
            "фото": [i.get("src") for i in p.get("images") or [] if i.get("src")][:24], "артикул": (варіанти[0].get("sku") if варіанти else "") or "",
            "бренд": p.get("vendor") or "", "ld": {}, "og": {}, "текст": опис[:12000], "сире_json": p, "має_таблицю": True,
            "назва_російська": bool(_РОСІЙСЬКА.search(p.get("title") or ""))}
    # Картка — запис товару: колір і наявність їй дає лише власний варіант. Один колір серед варіантів (чи товар без
    # опції кольору) — колір усіх; один варіант — його наявність; інакше «невідомо» (порожньо), а опції й розміри з
    # «нема» лишаються в характеристиках і розмірах.
    for в in варіанти:
        if ключ_кольору and len(кольори) == 1:
            к["колір"] = (в.get(ключ_кольору) or "").strip()[:60]
        elif not ключ_кольору:
            к["колір"] = _колір_із([], " ".join((p.get("title") or "", в.get("title") or "")), [])[0]
        if len(варіанти) == 1:
            к["наявність"] = bool(в.get("available", True))
    return к


def картка_з_woo(база, p):
    опис = re.sub(r"<[^>]+>", " ", (p.get("description") or "") + " " + (p.get("short_description") or ""))
    опис = re.sub(r"\s+", " ", опис).strip()
    атр = [(a.get("name", ""), ", ".join(t.get("name", "") for t in a.get("terms") or [])) for a in p.get("attributes") or []]
    варіації = p.get("variations") or [p]             # товар без варіацій — сам власний варіант
    кольори = {х for в in варіації for х in _кольори_woo(в)}
    розміри = next(([x.strip() for x in з.split(",")] for м, з in атр if re.search(r"розмір|size", м, re.I)), [])
    ряд = атр + [("Категорії", ", ".join(c.get("name", "") for c in p.get("categories") or [])), ("Теги", ", ".join(t.get("name", "") for t in p.get("tags") or []))]
    к = {"url": p.get("permalink") or f"{база}/?p={p.get('id')}", "назва": p.get("name") or "", "слот_шлях": " > ".join(c.get("name", "") for c in p.get("categories") or []),
            "колір": "", "склад": sorted({x.strip() for x in _СКЛАД.findall(опис)})[:12],
            "розміри": sorted(set(розміри)), "наявність": p.get("is_in_stock"), "ціна": ((p.get("prices") or {}).get("price") or ""),
            "опис": опис[:4000], "характеристики": [(м, з) for м, з in ряд if з], "фото": [i.get("src") for i in p.get("images") or [] if i.get("src")][:24],
            "артикул": p.get("sku") or "", "бренд": "", "ld": {}, "og": {}, "текст": опис[:12000], "сире_json": p, "має_таблицю": True,
            "назва_російська": bool(_РОСІЙСЬКА.search(p.get("name") or ""))}
    for в in варіації:                                # колір — з даних своєї варіації; кілька кольорів — «невідомо»
        if len(кольори) == 1 and _кольори_woo(в):
            к["колір"] = _кольори_woo(в)[0][:60]
        elif not кольори:
            к["колір"] = _колір_із([], в.get("name") or p.get("name"), [])[0]
    return к


def _кольори_woo(в):
    """Значення кольору з атрибутів варіації (`value`) чи товару без варіацій (`terms`)."""
    рез = []
    for а in в.get("attributes") or []:
        if re.search(r"колір|color|colour", а.get("name") or "", re.I):
            рез += [а["value"]] if а.get("value") else [т.get("name", "") for т in а.get("terms") or []]
    return [х for х in рез if х]


def завершити(к):
    """Г2+Г3+Г4: бал, поріг, стан."""
    бал, є, вище = бал_інформації(к)
    к["бал"], к["поля_є"] = бал, є
    if к.get("має_таблицю") and not к.get("характеристики") and "сире_json" not in к:
        стан = "неповна_розбірка"                       # Г4: блок є, рядків 0 — це збій розбору, не бідна картка
    elif к.get("назва_російська"):
        стан = "російська_назва"
    elif not вище:
        стан = "нижче_порогу"
    else:
        стан = "картка"
    return стан


def стан_відповіді(код):
    """Висновок із самого коду HTTP; None — сторінка відкрилась, і стан скаже її вміст."""
    if код in (404, 410):
        return "зникла"
    if код in (403, 429, 503):
        return "заслон"
    return "збій" if код >= 400 else None


class Виконавець:
    def __init__(self, a):
        self.a = a
        self.корінь = Path(a.журнал).expanduser().resolve()
        if self.корінь.is_relative_to(Path(__file__).resolve().parents[1]) or any(
                (предок / ".git").exists() for предок in (self.корінь, *self.корінь.parents)):
            raise ValueError("JOURNAL_INSIDE_REPOSITORY")
        (self.корінь / "сирі").mkdir(parents=True, exist_ok=True)
        (self.корінь / "огляд").mkdir(exist_ok=True)
        self.проходи = {}
        self.каталог = None
        self.замок = threading.Lock()
        self.зведення = self.корінь / "зведення_жнив.tsv"
        створити(self.зведення, ШАПКА_ЗВЕДЕННЯ)

    # ── журнал ──
    def _пиши(self, прохід, л, зап):
        """Дописує запис окремим рядком, рахує його й лише потім закриває адресу в черзі."""
        with self.замок:
            дописати(прохід.картки, json.dumps(зап, ensure_ascii=False))
        л[зап["стан"]] = л.get(зап["стан"], 0) + 1
        if зап.get("бал") is not None:
            л["бали"].append(зап["бал"])
        прохід.завершити(зап)

    async def усі(self, рецепти):
        сем = asyncio.Semaphore(self.a.паралельно)
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            браузер = await p.chromium.launch(headless=not self.a.видимо, args=["--disable-blink-features=AutomationControlled", "--lang=uk-UA"])
            try:
                await asyncio.gather(*[self._магазин(браузер, р, сем) for р in рецепти])
            finally:
                try:
                    await asyncio.wait_for(asyncio.shield(браузер.close()), timeout=10)
                except Exception:
                    pass

    async def _магазин(self, браузер, р, сем):
        async with сем:
            домен, t0 = р["домен"], time.time()
            л = {"адрес": 0, "відкрито": 0, "картка": 0, "нижче_порогу": 0, "неповна_розбірка": 0, "російська_назва": 0, "не_картка": 0, "розділ": 0, "зникла": 0, "збій": 0, "бали": [], "нотатка": ""}
            контекст = None
            try:
                async def _кроки():
                    nonlocal контекст
                    контекст = await браузер.new_context(user_agent=UA, locale="uk-UA", timezone_id="Europe/Kyiv", viewport={"width": 1366, "height": 900},
                                                         ignore_https_errors=True, extra_http_headers={"Accept-Language": "uk-UA,uk;q=0.9,en;q=0.7"})
                    await self._жнива(контекст, р, л)
                    if not self.a.без_огляду:
                        try:
                            await asyncio.wait_for(self._огляд(контекст, домен), timeout=min(30, self.a.секунд_на_магазин))
                        except Exception as e:
                            л["нотатка"] += " | огляд: " + str(e).splitlines()[0][:80]

                # Корінь: одна межа часу на всі кроки крамниці
                await asyncio.wait_for(_кроки(), timeout=self.a.секунд_на_магазин)
            except asyncio.TimeoutError:
                л["нотатка"] = (л["нотатка"] + f" | бюджет {self.a.секунд_на_магазин} с вичерпано (таймаут)").strip(" |")
            except Exception as e:  # noqa
                л["нотатка"] = (л["нотатка"] + " | збій: " + str(e).splitlines()[0][:160]).strip(" |")
            finally:
                прохід = self.проходи.pop(домен, None)
                if прохід:
                    л["нотатка"] += " | коло=" + json.dumps(прохід.звіт(), ensure_ascii=False)
                    try:
                        прохід.закрити()
                    except Exception:
                        pass
                if контекст:
                    try:
                        await asyncio.wait_for(asyncio.shield(контекст.close()), timeout=min(5, self.a.секунд_на_магазин))
                    except asyncio.TimeoutError:
                        л["нотатка"] = (л["нотатка"] + " | таймаут закриття контексту").strip(" |")
                    except Exception:
                        pass
                сер = round(sum(л["бали"]) / len(л["бали"]), 1) if л["бали"] else ""
                with self.замок:
                    л["нотатка"] = re.sub(r"[\t\r\n]+", " ", л["нотатка"])
                    дописати(self.зведення, "\t".join(str(x) for x in [datetime.date.today(), домен, р["сімейство"], р["транспорт"], л["адрес"], л["відкрито"], л["картка"],
                                                       л["нижче_порогу"], л["неповна_розбірка"], л["російська_назва"], л["не_картка"], л["розділ"], л["зникла"], л["збій"] + л.get("заслон", 0), сер,
                                                       round(time.time() - t0), л["нотатка"]]))
                лог(f"{домен:<24} карток {л['картка']} · нижче порогу {л['нижче_порогу']} · неповна розбірка {л['неповна_розбірка']} · "
                    f"рос. {л['російська_назва']} · не розпізнано {л['не_картка']} · розділів {л['розділ']} · зникло {л['зникла']} · збоїв {л['збій'] + л.get('заслон', 0)} · бал {сер} · {round(time.time() - t0)} с {л['нотатка']}")

    async def _get(self, контекст, url, тайм=30_000):
        r = await контекст.request.get(url, timeout=тайм, max_redirects=4, headers={"Accept": "application/json, text/xml, text/html;q=0.8"})
        return r.status, await r.text()

    # ── коло крамниці ──
    async def _жнива(self, контекст, р, л):
        """Веде коло крамниці далі: перелік, коли його ще нема чи він уривок, потім адреси без висновку."""
        корінь = "%s://%s" % (urlparse(р["старт"]).scheme, urlparse(р["старт"]).netloc)
        прохід = ЖурналПроходу(self.корінь, р["домен"], відбиток_рецепта(р), self.a.оновити_перелік)
        self.проходи[р["домен"]] = прохід
        if прохід.скінчено():
            прохід.почати_коло()
        json_сімейство = р["сімейство"] in ("shopify", "woo") and not прохід.сторінками()
        if прохід.треба_перелік():
            if json_сімейство and not await self._json_перелік(контекст, р, л, прохід, корінь):
                if not прохід.сторінками():
                    return
                json_сімейство = False
            if not json_сімейство:
                await self._перелік(контекст, р, л, прохід, корінь)
        л["адрес"] += прохід.звіт()["адрес"]
        if json_сімейство:
            await self._читати(прохід, л, lambda url: self._сторінка_є(контекст, прохід, л, url))
            return
        вкладка = await контекст.new_page()
        await вкладка.route("**/*", lambda route: route.abort() if route.request.resource_type in ("image", "media", "font") else route.continue_())
        розділи = розділи_адрес(прочитати_json(self.корінь / "сирі" / f"{р['домен']}.стан.json"))
        await self._читати(прохід, л, lambda url: self._картка(вкладка, р, л, прохід, url, розділи.get(адреса(url), ())))

    async def _читати(self, прохід, л, відкрити):
        """Відкриває адреси без висновку з паузою між ними; що не відкрилось — ще раз наприкінці.

        Крамниця, що не відповідає `ЗБОЇВ_ПОСПІЛЬ` разів (чи ставить заслон `ЗАСЛОНІВ_ПОСПІЛЬ`), до
        наступного запуску лишається в спокої.
        """
        відкрито, поспіль, заслонів = 0, 0, 0
        while адреси := прохід.очікують():
            for url in адреси:
                if self.a.стеля and відкрито >= self.a.стеля:
                    л["нотатка"] += f"стеля {self.a.стеля}; "
                    return
                відкрито += 1
                л["відкрито"] += 1
                прохід.почати(url)
                стан = await відкрити(url)
                поспіль = 0 if стан in ЗАВЕРШЕНІ else поспіль + 1
                заслонів = заслонів + 1 if стан == "заслон" else 0
                if поспіль >= ЗБОЇВ_ПОСПІЛЬ or заслонів >= ЗАСЛОНІВ_ПОСПІЛЬ:
                    л["нотатка"] += f"крамниця не відповідає ({стан} ×{поспіль} поспіль), далі — наступний запуск; "
                    return
                await asyncio.sleep(self.a.пауза + (15 if стан == "заслон" else 0))

    async def _перелік(self, контекст, р, л, прохід, корінь):
        """Складає перелік кола: спершу речі каталогу — їх жінка вже бачить, — потім решта адрес крамниці."""
        if р["сімейство"] == "api":
            лог(f"{р['домен']}: API з рецепта ({р['пошук'][:60]}) ще не підключено — йду списками")
            л["нотатка"] = "api→список; "
        if р["сімейство"] == "horoshop":
            адреси, уривок = await self._horoshop_адреси(контекст, р, л, корінь), False
        else:
            адреси, уривок = await self._список_адреси(контекст, р, л, корінь)
            if not розділи_рецепта(р) and (len(адреси) < 30 or "sitemap" in (р.get("пошук") or "")):
                з_мапи = await self._sitemap_адреси(контекст, р, л, корінь)
                л["нотатка"] += f"sitemap +{len(з_мапи)}; "
                адреси = адреси + з_мапи
        свої = одна_версія(адреси, р.get("мова"))
        названі = {адреса(u) for u in свої}
        речі = одна_версія(self.з_каталогу(р["домен"]), р.get("мова"))
        відомі = {адреса(u) for u in речі}
        if not свої:
            л["нотатка"] += "крамниця не дала жодної адреси, читаю лише речі з каталогу; "
        прохід.перелік([u for u in свої if адреса(u) in відомі] + [u for u in речі if адреса(u) not in названі] + свої,
                       "уривок" if уривок else "є" if свої else "порожній")

    async def _json_перелік(self, контекст, р, л, прохід, корінь):
        """Гортає JSON крамниці від збереженої сторінки; кінець доводить порожня порція з HTTP 200.

        Після кінця до черги стають речі каталогу, яких JSON не назвав. → чи дійшов до кінця.
        Перша сторінка — 404 за кожною адресою: крамниця змінила сайт, і коло йде її сторінками (attico.ua, 12.2026).
        """
        import жниварка as ж
        взято = {з["url"] for з in прочитати(прохід.картки)[0]}
        шаблон = р["пошук"].replace("per_page=100", "per_page=50")
        n, префікс = позиція(прохід.тека)
        мовний = (р.get("мова") or "").rstrip("/")
        префікси = [префікс] if n > 1 else list(dict.fromkeys([мовний, "", "/uk", "/ua"]))    # слова речі — мовою рецепта
        кінець = n + МЕЖА_СТОРІНОК
        while n < кінець:
            збережена, помилка, коди = сторінка(прохід.тека, n), "", set()
            for пр in префікси * 2 if збережена is None else ():
                url, код = корінь + пр + шаблон.replace("{n}", str(n)), None
                try:
                    код, т = await self._get(контекст, url, тайм=90_000)
                    if код != 200:
                        raise ValueError(f"HTTP {код}")
                    дані = json.loads(т)
                    речі = дані.get("products") if р["сімейство"] == "shopify" and isinstance(дані, dict) else дані
                    if not isinstance(речі, list) or any(not isinstance(p, dict) for p in речі):
                        raise ValueError("хибна структура сторінки JSON API")
                    if р["сімейство"] == "woo" and (зі_складом := ж.woo_з_варіаціями(речі, ж.woo_рецепт(р["домен"]))):
                        await self._варіації(контекст, корінь, зі_складом)
                    збережена = сторінка(прохід.тека, n, {"речі": речі, "префікс": пр})
                    await asyncio.sleep(self.a.пауза)
                    break
                except Exception as e:  # noqa
                    коди.add(код)
                    помилка = f"{url[:70]} → {str(e)[:50]}"
                await asyncio.sleep(self.a.пауза)
            if збережена is None and n == 1 and коди <= {404, 410}:
                л["нотатка"] += "JSON крамниці нема (404), читаю сторінками; "
                прохід.сторінками(увімкнути=True)
                return False
            if збережена is None:
                л["збій"] += 1
                л["нотатка"] += f"збій стор. {n}: {помилка}; "
                return False
            префікси = [збережена["префікс"]]
            for p in збережена["речі"]:
                к = картка_з_shopify(корінь, p) if р["сімейство"] == "shopify" else картка_з_woo(корінь, p)
                л["адрес"] += 1
                if к["url"] in взято:
                    continue
                взято.add(к["url"])
                л["відкрито"] += 1
                зап = {"url": к["url"], "дата": datetime.date.today().isoformat()}
                try:
                    факти = ж.факти_платформи(р["домен"], p, корінь)[0] or []
                    кольори = [(ф.get("характеристики") or {}).get("колір") for ф in факти]
                    к["кольори_варіантів"] = кольори if кольори and all(кольори) else []
                    зап.update({"стан": завершити(к), "хеш": hashlib.md5(json.dumps(p, sort_keys=True).encode()).hexdigest()[:12],
                                "бал": к["бал"], "поля_є": к["поля_є"], "картка": к})
                except Exception as e:  # noqa — одна крива річ не спиняє переліку
                    зап["стан"], зап["помилка"] = "збій", (str(e).splitlines() or [type(e).__name__])[0][:160]
                self._пиши(прохід, л, зап)
            if not збережена["речі"]:
                без_варіанта = lambda u: адреса(u).split("?")[0]
                названі = {без_варіанта(u) for u in взято}
                решта = {без_варіанта(u): u.split("?")[0] for u in self.з_каталогу(р["домен"])}
                прохід.перелік([u for к, u in решта.items() if к not in названі], "є" if взято else "порожній")
                return True
            n += 1
            позначити(прохід.тека, n, префікси[0])
            if self.a.стеля and л["відкрито"] >= self.a.стеля:
                л["нотатка"] += f"стеля {self.a.стеля}; "
                return False
        л["нотатка"] += f"межа пагінації {МЕЖА_СТОРІНОК} сторінок за запуск; "
        return False

    async def _варіації(self, контекст, корінь, речі):
        """Варіації товарів Woo однієї сторінки переліку (`_варіації` у товарі): чий кадр і яка наявність кольору.

        Запити йдуть вкладкою обходу з його паузою; межа часу крамниці спиняє й їх.
        """
        import жниварка as ж
        петля, спинено = asyncio.get_running_loop(), threading.Event()

        class Транспорт:
            """Синхронний GET для читача варіацій."""

            час_вийшов = staticmethod(спинено.is_set)

            @staticmethod
            def get(url):
                try:
                    код, тіло = asyncio.run_coroutine_threadsafe(self._get(контекст, url, тайм=90_000), петля).result()
                except Exception as e:  # noqa — читач варіацій сам напише причину
                    return {"код": 0, "тіло": None, "помилка": str(e)[:80]}
                time.sleep(self.a.пауза)
                return {"код": код, "тіло": тіло}

        try:
            await asyncio.to_thread(ж.woo_варіації, Транспорт, корінь, речі, лог)
        finally:
            спинено.set()

    def з_каталогу(self, домен):
        """Адреси речей крамниці з каталогу; каталог читається раз на запуск."""
        with self.замок:
            if self.каталог is None:
                import складальник as с
                self.каталог = с.читати_записи()[1]
        return [з["адреса"] for з in self.каталог if домен_із(з["адреса"]) == домен]

    # ── сімейства ──
    async def _horoshop_адреси(self, контекст, р, л, корінь):
        """Адреси карток із мап каталогу Horoshop."""
        адреси = []
        try:
            код, т = await self._get(контекст, корінь + "/sitemap.xml")
            мапи = [x for x in re.findall(r"<loc>\s*([^<\s]+)", т) if "catalog-sitemap" in x] or [корінь + f"/content/export/{р['домен']}/catalog-sitemap.xml"]
            for м in мапи:
                код, т = await self._get(контекст, м)
                адреси += re.findall(r"<loc>\s*([^<\s]+)", т)
        except Exception as e:  # noqa
            л["нотатка"] += "sitemap: " + str(e)[:80] + "; "
        рх = re.compile(р["річ_regex"]) if р.get("річ_regex") else None
        return [a for a in dict.fromkeys(адреси) if not _СЛУЖБОВЕ.search(a) and (not рх or рх.search(urlparse(a).path))]

    async def _sitemap_адреси(self, контекст, р, л, корінь):
        """Усі loc із sitemap (індекс → до 60 підмап, адрес без стелі); з regex речі — лише збіги, без нього — все, крім явного сміття (картку відсіє гейт)."""
        рх = re.compile(р["річ_regex"]) if р.get("річ_regex") else None
        адреси = []
        try:
            код, т = await self._get(контекст, корінь + "/robots.txt")
            мапи = re.findall(r"(?im)^sitemap:\s*(\S+)", т) if код == 200 else []
            мапи = мапи or [корінь + "/sitemap.xml"]
            черга, бачені = list(мапи), set()
            while черга and len(бачені) < 60:
                м = черга.pop(0)
                if м in бачені: continue
                бачені.add(м)
                код, т = await self._get(контекст, м)
                if код != 200: continue
                loc = re.findall(r"<loc>\s*([^<\s]+)", т)
                if "<sitemapindex" in т:
                    черга += [x for x in loc if not re.search(r"image|news|blog|video", x, re.I)]
                else:
                    адреси += loc
        except Exception as e:  # noqa
            л["нотатка"] += "sitemap: " + str(e)[:60] + "; "
        вих = []
        for a in dict.fromkeys(адреси):
            if домен_із(a) != р["домен"] or _СЛУЖБОВЕ.search(a) or _РОЗДІЛ_НЕ.search(a) or _ПАГІНАЦІЯ.search(a) or "/filter" in a:
                continue
            if рх and not рх.search(urlparse(a).path + ("?" + urlparse(a).query if urlparse(a).query else "")):
                continue
            if р.get("мова") and р["мова"] != "/" and р["мова"].strip("/") not in urlparse(a).path.split("/"):
                continue
            вих.append(a)
        return вих

    async def _список_адреси(self, контекст, р, л, корінь):
        """Розділи з рецепта чи з меню стартової → сторінки з пагінацією → посилання з картинкою і ціною поруч.

        → (адреси, чи забракло часу). Пройдені розділи кола лишаються в `<домен>.стан.json`: уривок іде далі з них.
        """
        import жниварка as ж
        ш_стан = self.корінь / "сирі" / f"{р['домен']}.стан.json"
        стан = dict({"розділи": {}, "помилки": []}, **прочитати_json(ш_стан))
        час_вийшов = False
        до = time.time() + self.a.секунд_на_магазин * 0.5       # перелік — не більше половини бюджету, решту дійде курсор
        сторінка = await контекст.new_page()
        await сторінка.route("**/*", lambda route: route.abort() if route.request.resource_type in ("image", "media", "font") else route.continue_())
        адреси, розділи = [], []
        try:
            await сторінка.goto(р["старт"], wait_until="domcontentloaded", timeout=40_000)
            try: await сторінка.wait_for_load_state("networkidle", timeout=10_000)
            except Exception: pass  # noqa
            пос = await сторінка.evaluate(ВИТЯГ_ПОСИЛАНЬ)
            бали = {}
            for п in пос:
                u = п["href"].split("#")[0]
                if домен_із(u) != р["домен"] or _СЛУЖБОВЕ.search(u) or _РОЗДІЛ_НЕ.search(u) or _РОЗДІЛ_НЕ.search(п["text"]) or _ПАГІНАЦІЯ.search(u) or "?" in u or "/filter" in u:
                    continue
                шлях = urlparse(u).path
                if шлях in ("", "/") or п["img"] or _ЦІНА.search(п["near"] or ""):
                    continue
                б = (3 if _РОЗДІЛ_ТАК.search(п["text"] + " " + шлях) else 0) - (1 if len([x for x in шлях.split("/") if x]) >= 3 else 0)
                if б > 0: бали[u] = max(бали.get(u, 0), б)
            названі = [корінь + ш for ш in розділи_рецепта(р)]
            розділи = названі or [u for u, _ in sorted(бали.items(), key=lambda x: (-x[1], len(x[0])))][:self.a.розділів or ж.РОЗДІЛІВ_МАКС]
            if р.get("мова") and р["мова"] != "/":
                розділи = [u for u in розділи if р["мова"].strip("/") in urlparse(u).path.split("/")] or розділи
            рх = re.compile(р["річ_regex"]) if р.get("річ_regex") else None
            межа_стор = self.a.сторінок or ж.МЕЖА_СТОРІНОК_РОЗДІЛУ
            марних = 0
            for номер_розділу, роз in enumerate(розділи):
                if time.time() > до or (not (self.a.розділів or названі) and номер_розділу >= ж.РОЗДІЛІВ_МІН and марних >= ж.МАРНИХ_ПОСПІЛЬ):
                    час_вийшов = time.time() > до
                    break
                було = стан["розділи"].get(роз) or {}
                if було.get("стан") == "готово":
                    адреси += було["адреси"]                    # цей розділ у колі вже пройдено
                    марних = 0 if було["адреси"] else марних + 1
                    continue
                адреси_розділу, url, сторінок, html_сторінки = [], роз, 0, ""
                заголовок = було.get("заголовок") or ""
                if було.get("наступна"):             # обхід урвався на часі: далі від збереженої сторінки
                    адреси_розділу = list(було.get("адреси") or [])
                    url, сторінок = було["наступна"], int(було.get("сторінок") or 0)
                    адреси += адреси_розділу
                бач, відвідані = set(адреси_розділу), set()
                while url and сторінок < межа_стор:
                    if time.time() > до:
                        час_вийшов = True; break               # стан розділу вже збережено разом із `наступна`
                    сторінок += 1
                    відвідані.add(url)
                    try:
                        await сторінка.goto(url, wait_until="domcontentloaded", timeout=40_000)
                        try: await сторінка.wait_for_load_state("networkidle", timeout=6_000)
                        except Exception: pass  # noqa
                        пос = await сторінка.evaluate(ВИТЯГ_ПОСИЛАНЬ)
                        html_сторінки = await сторінка.content()
                    except Exception as e:  # noqa
                        л["збій"] += 1; стан["помилки"].append(f"{url}: {str(e)[:80]}"); url = None; break
                    заголовок = заголовок or заголовок_розділу(html_сторінки)
                    нові = 0
                    for п in пос:
                        u = п["href"].split("#")[0]
                        if домен_із(u) != р["домен"] or _СЛУЖБОВЕ.search(u) or _ПАГІНАЦІЯ.search(u) or "/filter" in u or u in бач:
                            continue
                        схоже = (п["img"] and _ЦІНА.search(п["near"] or "")) or (рх and рх.search(urlparse(u).path + ("?" + urlparse(u).query if urlparse(u).query else "")))
                        if схоже and not (рх and not рх.search(urlparse(u).path + ("?" + urlparse(u).query if urlparse(u).query else ""))):
                            бач.add(u); адреси.append(u); адреси_розділу.append(u); нові += 1
                    # наступна сторінка — той самий читач пагінації, що в жниварці: посилання, rel=next або зразок
                    наст = ж.наступна_сторінка(html_сторінки, сторінка.url, сторінок, корінь, нові)[0] if нові else None
                    url = наст if наст and наст not in відвідані else None
                    стан["розділи"][роз] = {"стан": "готово" if not url else f"стор.{сторінок}", "наступна": url, "сторінок": сторінок,
                                            "адреси": адреси_розділу, "заголовок": заголовок}
                    записати_json(ш_стан, стан)         # після кожної сторінки: обрив за часом не губить пройдене
                марних = 0 if адреси_розділу else марних + 1
                if not адреси_розділу and html_сторінки and р["домен"] in self.проходи:
                    self.проходи[р["домен"]].зберегти_сторінку(роз, html_сторінки)     # видно, чому розділ порожній
                if час_вийшов:
                    break
            if час_вийшов:
                л["нотатка"] += f"перелік розділів не завершено (час): адрес {len(адреси)}, далі з курсора наступного запуску; "
        except Exception as e:  # noqa
            л["нотатка"] += "пошук: " + str(e).splitlines()[0][:80] + "; "
        finally:
            await сторінка.close()
            стан["розділи_знайдено"] = розділи
            записати_json(ш_стан, стан)
        return list(dict.fromkeys(адреси)), час_вийшов

    async def _сторінка_є(self, контекст, прохід, л, url):
        """Питає сторінку речі, якої JSON крамниці не назвав: зникла вона чи лише поза переліком. → стан."""
        зап = {"url": url, "дата": datetime.date.today().isoformat()}
        try:
            r = await контекст.request.get(url, timeout=30_000, max_redirects=4)
            зап["код"], зап["кінцева"] = r.status, r.url
            зап["стан"] = (стан_відповіді(r.status) or
                           ("зникла" if адреса(r.url).split("?")[0] != адреса(url).split("?")[0] else "поза_переліком"))
        except Exception as e:  # noqa
            зап["стан"], зап["помилка"] = "збій", (str(e).splitlines() or [type(e).__name__])[0][:160]
        self._пиши(прохід, л, зап)
        return зап["стан"]

    async def _картка(self, вкладка, р, л, прохід, url, розділи=()):
        """Відкриває сторінку й записує картку з висновком. → стан."""
        import жниварка as ж
        зап, html = {"url": url, "дата": datetime.date.today().isoformat()}, ""
        try:
            r = await вкладка.goto(url, wait_until="domcontentloaded", timeout=35_000)
            try: await вкладка.wait_for_load_state("networkidle", timeout=4_000)
            except Exception: pass  # noqa
            html = await вкладка.content()
            зап["код"], зап["кінцева"] = r.status if r else None, вкладка.url
            if re.search(r"cf-chl|challenge-platform|Just a moment|Attention Required|перевірка браузера", html[:8000], re.I):
                зап["стан"] = "заслон"
            elif not r:
                зап["стан"] = "збій"
            elif стан_відповіді(r.status):
                зап["стан"] = стан_відповіді(r.status)
            elif len(html) < 1500 or "Application error: a client-side exception" in html:    # Next.js стер сторінку: ще спроба
                зап["стан"] = "збій"
            else:
                зап.update(await self._розібрати(вкладка, р, url, html, ж, розділи))
        except Exception as e:  # noqa
            зап["стан"], зап["помилка"] = "збій", (str(e).splitlines() or [type(e).__name__])[0][:160]
        if html and (зап["стан"] not in ("картка", "зникла") or self.a.усі_сторінки):
            зап["сторінка"] = прохід.зберегти_сторінку(url, html)
        self._пиши(прохід, л, зап)
        return зап["стан"]

    async def _розібрати(self, вкладка, р, url, html, ж, розділи=()):
        """Читає товар з відкритої сторінки: картка, її бал і запис для каталогу."""
        селектори = dict(ж.рецепт_селекторів(р["домен"]))
        селектори.update(ж.селектори_рецепта(р))
        dom = await вкладка.evaluate(ЗЛІПОК_DOM, селектори)
        ф = ж.факти_з_картки(html, вкладка.url, селектори)
        ф["url"] = вкладка.url
        if ф.get("dom_помилка"):
            raise ValueError("PRODUCT_DOM_INVALID")
        if ф.get("наявність_лише_словами") and (склад := ж.запит_складу_woo(html, вкладка.url)):
            try:
                ж.склад_woo(ф, await (await вкладка.context.request.get(склад, timeout=15_000)).json())
            except Exception: pass  # noqa — крамниця складу не відкрила: лишається слово сторінки
        переїзд = адреса(вкладка.url) != адреса(url)
        if not ф.get("є_товар") or переїзд and not ф.get("назва"):
            # Стара адреса веде на розділ чи головну — самої сторінки речі більше нема. Розділ подекуди схожий на товар, та
            # назви не має (rito.ua, /kolaboraciyi/).
            return {"стан": "зникла" if переїзд else "розділ" if ф.get("розділ") else "не_картка"}
        к = картка_з_dom(вкладка.url, html, dom, ф)
        return {"стан": завершити(к), "хеш": hashlib.md5(html.encode("utf-8", "replace")).hexdigest()[:12], "бал": к["бал"],
                "поля_є": к["поля_є"], "картка": к, "записи": [ж.канонічний_запис(ф, {"домен": р["домен"], "стать_типово": р.get("стать_типово")}, "картка", розділи)]}

    async def _огляд(self, контекст, домен):
        """Контактний аркуш 3×2: шість карток з найвищим балом — фото + назва/колір/бал. Для очей."""
        ш = str(self.корінь / "сирі" / f"{домен}.jsonl")
        if not os.path.exists(ш):
            return
        картки = []
        for з in прочитати(ш)[0]:
            try:
                if з.get("стан") == "картка" and з.get("картка", {}).get("фото"): картки.append(з)
            except Exception:  # noqa
                pass
        картки = sorted(картки, key=lambda з: -з["бал"])[:6]
        if not картки:
            return
        try:
            from PIL import Image, ImageDraw, ImageFont
            import io
        except ImportError:
            return
        аркуш = Image.new("RGB", (3 * 360, 2 * 480), "white"); d = ImageDraw.Draw(аркуш)
        try:
            шрифт = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
        except Exception:  # noqa
            шрифт = ImageFont.load_default()
        for i, з in enumerate(картки):
            x, y = (i % 3) * 360, (i // 3) * 480
            try:
                r = await контекст.request.get(з["картка"]["фото"][0], timeout=20_000)
                im = Image.open(io.BytesIO(await r.body())).convert("RGB"); im.thumbnail((340, 380)); аркуш.paste(im, (x + 10, y + 10))
            except Exception as e:  # noqa
                d.text((x + 10, y + 10), "фото не завантажилось", fill="red", font=шрифт)
            к = з["картка"]
            d.text((x + 10, y + 396), (к["назва"] or "")[:40], fill="black", font=шрифт)
            d.text((x + 10, y + 418), f"{к.get('колір','')[:18]} · {к.get('ціна','')[:12]} · бал {з['бал']}", fill="black", font=шрифт)
            d.text((x + 10, y + 440), (к.get("слот_шлях") or "")[:44], fill="gray", font=шрифт)
        аркуш.save(str(self.корінь / "огляд" / f"{домен}.jpg"), quality=80)


def розділи_рецепта(р):
    """Шляхи розділів, які рецепт велить читати замість меню крамниці: пошук «лише розділи: /a/; /b/»."""
    вид, _, шляхи = (р.get("пошук") or "").partition(":")
    return [ш.strip() for ш in шляхи.split(";") if ш.strip()] if вид == "лише розділи" else []


def читати_рецепти(шлях):
    """Читає рецепти з тими самими стартами для виконавця й рішення про повтор обходу."""
    from розвідка import МАГАЗИНИ
    старти = dict(МАГАЗИНИ)
    with open(шлях, encoding="utf-8") as ф:
        з = list(csv.DictReader(ф, delimiter="\t"))
    for р in з:
        р["старт"] = р.get("старт") or старти.get(р["домен"], "https://" + р["домен"] + "/")
    return з


def main(argv=None):
    п = argparse.ArgumentParser(description=ВЕРСІЯ)
    п.add_argument("--журнал", default=str(Path.home() / ".cache" / "liusterko" / "harvest"),
                   help="корінь журналу поза репозиторієм; той самий шлях відновлює незавершений прохід")
    п.add_argument("--оновити-перелік", action="store_true", help="почати нове коло, не дочитавши поточного")
    п.add_argument("--крамниці-json", action="store_true", help="лише надрукувати домени обраних рецептів списком JSON")
    п.add_argument("--без-огляду", action="store_true", help="не завантажувати кадри для контактного аркуша")
    п.add_argument("--рецепти", default="рецепти.tsv")
    п.add_argument("--магазини", default="усі")
    п.add_argument("--транспорт", default="http,браузер", help="які транспорти брати: http,браузер | дім")
    п.add_argument("--паралельно", type=int, default=3)
    п.add_argument("--секунд-на-магазин", type=int, default=900)
    п.add_argument("--стеля", type=int, default=0, help="карток на магазин за один запуск (0 — без стелі: скільки встигне "
                   "бюджет секунд, решту дійде наступний запуск за журналом; #6523)")
    п.add_argument("--розділів", type=int, default=0, help="розділів на магазин (0 — за розміром крамниці: до 80, доки розділи дають нові адреси)")
    п.add_argument("--сторінок", type=int, default=0, help="сторінок пагінації на розділ (0 — до останньої)")
    п.add_argument("--пауза", type=float, default=0.8)
    п.add_argument("--усі-сторінки", action="store_true", help="лишити в журналі й сторінки готових карток: нове читання — без крамниці")
    п.add_argument("--видимо", action="store_true")
    a = п.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa
        pass
    рецепти = читати_рецепти(a.рецепти)
    тр = {x.strip() for x in a.транспорт.split(",")}
    рецепти = [р for р in рецепти if р["транспорт"] in тр]
    if a.магазини.strip() not in ("усі", "all", ""):
        хочу = {x.strip().lower() for x in a.магазини.split(",")}
        рецепти = [р for р in рецепти if р["домен"] in хочу]
    if a.крамниці_json:
        print(json.dumps([р["домен"] for р in рецепти]))
        return
    import bs4  # noqa: F401 — без нього кожна сторінка дала б картку без назви; хай запуск упаде одразу
    лог(f"{ВЕРСІЯ} · рецептів {len(рецепти)} · транспорт {a.транспорт} · паралельно {a.паралельно} · стеля {a.стеля or "за розміром"} · бюджет {a.секунд_на_магазин} с")
    в = Виконавець(a)
    asyncio.run(в.усі(рецепти))
    лог("готово: сирі/ · огляд/ · зведення_жнив.tsv")


if __name__ == "__main__":
    main()
