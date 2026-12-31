# -*- coding: utf-8 -*-
"""Жнива самі доходять до каталогу: коло крамниці на записаних сторінках проходу 21.12 і його зведення, без мережі.

Сторінки, зліпки DOM і речі каталогу — `zhnyvarka/фікстури/жнива_записані.json.gz`: sezone.ua — браузерна крамниця,
nyni.shop — JSON, andretan.ua, gepur.com і alot.com.ua — розділ, natali-style.com.ua і maryline.ua — річ. Вигадане тут:
коли крамниця яку сторінку показує, чужа річ і повтор на andretan.ua, товари з двома кольорами (`shopify`, `woo`).
"""
import argparse
import asyncio
import gzip
import html
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

ЖНИВАРКА = Path(__file__).resolve().parent
sys.path.insert(0, str(ЖНИВАРКА))
sys.path += [str(ЖНИВАРКА.parent / "джерела"), str(ЖНИВАРКА.parent / "джерела" / "прилади")]
from bs4 import BeautifulSoup  # noqa: E402
import вибір_розміру  # noqa: E402
import виконавець  # noqa: E402
import власник_кадру  # noqa: E402
import жнива_каталог  # noqa: E402
import жниварка  # noqa: E402
import кадри_маніфест  # noqa: E402
import журнал_карток  # noqa: E402
from журнал_проходу import ЖурналПроходу  # noqa: E402
import зведення  # noqa: E402
import новинки  # noqa: E402
import річ_каталогу  # noqa: E402
import складальник  # noqa: E402
import чоловічі_записи  # noqa: E402
import фід_власник_кадру  # noqa: E402
import фід_мірки  # noqa: E402
import фід_розбір  # noqa: E402
import фід_розміри  # noqa: E402
import фід_фото  # noqa: E402

ЗАПИСАНЕ = json.loads(gzip.decompress((ЖНИВАРКА / "фікстури" / "жнива_записані.json.gz").read_bytes()))
ЖАКЕТ, СІРИЙ, ПАРКА, ЧЕРВОНИЙ = ЗАПИСАНЕ["сторінки"]
ШАПКА = {"початок": '<yml_catalog><shop><categories><category id="1">сукня</category><category id="2">верх</category>'
                    '<category id="3">верхній_шар</category></categories><offers>', "кінець": "</offers></shop></yml_catalog>"}
МАПА = "https://sezone.ua/content/export/sezone.ua/catalog-sitemap.xml"


class Відповідь:
    """Відповідь HTTP у вигляді, який читає виконавець."""

    def __init__(self, код, тіло, url):
        self.status, self.тіло, self.url = код, тіло, url

    async def text(self):
        """Тіло відповіді."""
        return self.тіло


class Крамниця:
    """Контекст і вкладка браузера над записаними сторінками; `запити` — що крамниця справді віддала."""

    def __init__(self, сторінки):
        """`сторінки`: адреса → (код, тіло, зліпок DOM[, куди переадресовано]); чого нема — 404; None — не відповідає."""
        self.сторінки, self.запити, self.request, self.url, self.зараз = сторінки, [], self, "", None

    def _дати(self, url):
        """Записує запит і віддає сторінку або обрив мережі."""
        self.запити.append(url)
        сторінка = self.сторінки.get(url, (404, "<html>нема</html>", None))
        if сторінка is None:
            raise TimeoutError("крамниця не відповідає")
        return сторінка

    async def get(self, url, **_):
        """Запит без браузера."""
        код, тіло = self._дати(url)[:2]
        return Відповідь(код, тіло, url)

    async def goto(self, url, **_):
        """Відкриває сторінку у вкладці."""
        self.зараз = self._дати(url)
        self.url = self.зараз[3] if len(self.зараз) > 3 else url
        return Відповідь(self.зараз[0], self.зараз[1], url)

    async def content(self):
        """HTML відкритої сторінки."""
        return self.зараз[1]

    async def evaluate(self, *_):
        """Записаний зліпок DOM."""
        return self.зараз[2]

    async def new_context(self, **_):
        """Браузер, контекст і вкладка тут — одне."""
        return self

    async def new_page(self):
        """Та сама вкладка."""
        return self

    async def route(self, *_):
        """Картинок тут і так нема."""

    async def wait_for_load_state(self, *_, **__):
        """Сторінка вже вся."""

    async def close(self):
        """Закривати нічого."""


def відкрита(url, **заміни):
    """Записана сторінка речі; `заміни` — що крамниця на ній змінила."""
    з = ЗАПИСАНЕ["сторінки"][url]
    html = з["html"]
    for старе, нове in заміни.values():
        html = html.replace(старе, нове)
    return 200, html, з["dom"]


def мапа(*адреси):
    """Мапа каталогу Horoshop із цими адресами."""
    return 200, "".join("<url><loc>%s</loc></url>" % u for u in адреси), None


class ЖниваДоКаталогу(unittest.TestCase):
    """Коло крамниці переходить між запусками, а «зникла» — лише те, чию сторінку крамниця прибрала."""

    def setUp(self):
        """Порожній журнал поза репозиторієм і рецепти двох крамниць."""
        тека = tempfile.TemporaryDirectory(prefix="жнива-")
        self.addCleanup(тека.cleanup)
        self.журнал = Path(тека.name)
        self.рецепти = {р["домен"]: р for р in виконавець.читати_рецепти(ЖНИВАРКА / "рецепти.tsv")}

    def запуск(self, домен, сторінки, каталог, стеля=0):
        """Один запуск крамниці. → (що вона віддала, стан адрес із журналу, чи дочитано)."""
        журнал = self.журнал / домен
        а = argparse.Namespace(журнал=журнал, стеля=стеля, секунд_на_магазин=60, без_огляду=True,
                               оновити_перелік=False, пауза=0, розділів=0, сторінок=0, усі_сторінки=False)
        крамниця, жнива = Крамниця(сторінки), виконавець.Виконавець(а)
        жнива.каталог = каталог
        with mock.patch.object(виконавець, "лог"):
            asyncio.run(жнива._магазин(крамниця, self.рецепти[домен], asyncio.Semaphore(1)))
        прохід = ЖурналПроходу(журнал, домен, виконавець.відбиток_рецепта(self.рецепти[домен]))
        self.addCleanup(прохід.закрити)
        return крамниця.запити, {з["url"]: з for з in журнал_карток.прочитати(прохід.картки)[0]}, прохід.дочитано()

    def у_каталог(self, каталог):
        """Зводить журнали обходу з речами каталогу. → ({ід: річ}, лічба за крамницями)."""
        речі, звіт = зведення.звести(self.журнал, ШАПКА, каталог)
        return {р["ід"]: р for р in речі}, звіт

    def речі(self, запити):
        """Запити до сторінок речей, без мапи."""
        return [u for u in запити if u in ЗАПИСАНЕ["сторінки"]]

    def test_рецепт_називає_розділи_а_пагінація_відносна(self):
        """Читаються лише розділи рецепта, до останньої сторінки; сторінку, яку скрипт крамниці стер, питають ще."""
        корінь, посилання = "https://rukavychky.com.ua", lambda *шляхи: [
            {"href": корінь + ш, "text": "Чоловічі", "near": ціна, "img": bool(ціна)} for ш, ціна in шляхи]
        сайт = {корінь + "/": (200, "", посилання(("/catalog/cholovichi", "")))}
        for n in (1, 2, 3):
            далі = '<a href="?page=%d">Вперед</a>' % (n + 1) if n < 3 else ""
            сайт[корінь + "/catalog/zhinochi" + ("?page=%d" % n if n > 1 else "")] = (
                200, далі, посилання(("/product/%d" % n, "166 грн")))
        стерта = корінь + "/product/3"
        сайт[стерта] = (200, "Application error: a client-side exception" + " " * 2000, {})
        запити, картки, дочитано = self.запуск("rukavychky.com.ua", сайт, [])
        self.assertTrue(дочитано)
        self.assertNotIn(корінь + "/catalog/cholovichi", запити)
        self.assertEqual({u: з["стан"] for u, з in картки.items()},
                         {корінь + "/product/1": "зникла", корінь + "/product/2": "зникла", стерта: "збій"})
        self.assertGreater(запити.count(стерта), 1)

    def test_коло_йде_далі_а_нове_бачить_нову_змінену_й_зниклу(self):
        """Два запуски дочитують крамницю; третій бачить нову річ, нову ціну й прибрану сторінку."""
        каталог = [з for з in ЗАПИСАНЕ["каталог"] if з["адреса"] != ЧЕРВОНИЙ]
        сайт = {МАПА: мапа(ЖАКЕТ, ЖАКЕТ.replace(".ua/", ".ua/ru/"), СІРИЙ, ПАРКА),
                ЖАКЕТ: відкрита(ЖАКЕТ), СІРИЙ: відкрита(СІРИЙ), ПАРКА: відкрита(ПАРКА)}
        перші, _, дочитано = self.запуск("sezone.ua", сайт, каталог, стеля=2)
        self.assertEqual((len(self.речі(перші)), дочитано), (2, False))
        другі, картки, дочитано = self.запуск("sezone.ua", сайт, каталог)
        self.assertTrue(дочитано)
        self.assertNotIn(МАПА, другі)
        self.assertEqual(sorted(self.речі(перші) + self.речі(другі)), sorted([ЖАКЕТ, СІРИЙ, ПАРКА]))
        self.assertEqual({з["стан"] for з in картки.values()}, {"картка"})
        self.assertEqual(картки[ЖАКЕТ]["записи"][0]["ціна"], 2800.0)

        сайт = {МАПА: мапа(ЖАКЕТ, СІРИЙ, ЧЕРВОНИЙ), СІРИЙ: відкрита(СІРИЙ), ЧЕРВОНИЙ: відкрита(ЧЕРВОНИЙ),
                ЖАКЕТ: відкрита(ЖАКЕТ, ціна=("2800", "2500"))}
        треті, картки, дочитано = self.запуск("sezone.ua", сайт, каталог)
        self.assertTrue(дочитано)
        self.assertEqual(self.речі(треті)[0], ЧЕРВОНИЙ)
        self.assertEqual(картки[ЖАКЕТ]["записи"][0]["ціна"], 2500.0)
        self.assertEqual({u: з["стан"] for u, з in картки.items()},
                         {ЖАКЕТ: "картка", СІРИЙ: "картка", ЧЕРВОНИЙ: "картка", ПАРКА: "зникла"})

        ід = {з["адреса"]: з["ід"] for з in каталог}
        без, звіт = зведення.звести(self.журнал, ШАПКА, каталог, None)
        self.assertEqual({р["ід"]: р["ціна"] for р in без}[ід[ЖАКЕТ]], "2500")
        self.assertEqual({р["ід"] for р in без}, {ід[ЖАКЕТ], ід[СІРИЙ]}, "новинку лише пораховано")
        self.assertEqual([звіт["sezone.ua"][к] for к in ("нове", "зникле", "новинок не додано")], [0, 1, 1])
        self.assertIn("новинок не додано 1", зведення.текст_звіту(звіт))
        self.assertEqual(зведення.звести(self.журнал, ШАПКА, каталог, "усі", 0), (без, звіт), "межа 0 — як без новинок")
        у_межі, звіт = зведення.звести(self.журнал, ШАПКА, каталог, "усі", 1)
        self.assertEqual((len(у_межі), звіт["sezone.ua"]["нове"]), (3, 1))
        речі, звіт = self.у_каталог(каталог)
        нові = set(речі) - set(ід.values())
        self.assertEqual({к: звіт["sezone.ua"][к] for к in ("нове", "зникле", "збої")}, {"нове": 1, "зникле": 1, "збої": 0})
        self.assertEqual(set(речі) - нові, {ід[ЖАКЕТ], ід[СІРИЙ]})
        self.assertEqual([речі[і]["адреса"] for і in нові], [ЧЕРВОНИЙ])
        self.assertEqual(речі[ід[ЖАКЕТ]]["ціна"], "2500")
        ще, звіт = self.у_каталог(list(речі.values()))
        self.assertEqual((ще, [звіт["sezone.ua"][к] for к in ("нове", "змінене", "зникле")]), (речі, [0, 0, 0]))

    def test_переадресація_на_іншу_річ_чи_розділ_це_зникла(self):
        """25union.com.ua і rito.ua 12.2026: замість знятої речі — схожа чи розділ без назви. Перейменована адреса — та сама річ."""
        нова_адреса = ЖАКЕТ.replace("https://sezone.ua/", "https://sezone.ua/novyi-rozdil/")
        річ = {р["адреса"]: р for р in ЗАПИСАНЕ["каталог"]}
        знята = dict(річ[СІРИЙ], ід="ж-знята", назва="Манишка", адреса="https://sezone.ua/manyshka/1/", кадри=["https://sezone.ua/m.jpg"])
        у_розділ = dict(знята, ід="ж-розділ", адреса="https://sezone.ua/manyshka/2/", кадри=["https://sezone.ua/n.jpg"])
        знята["параметри"] = у_розділ["параметри"] = [п for п in знята["параметри"] if п[0] != "id_магазину"]
        без_назви = "<html><meta property='og:type' content='product'>%s</html>" % ("." * 1500)
        сайт = {МАПА: мапа(нова_адреса, СІРИЙ), СІРИЙ: відкрита(СІРИЙ), нова_адреса: відкрита(ЖАКЕТ),
                ЖАКЕТ: (*відкрита(ЖАКЕТ), нова_адреса), знята["адреса"]: (*відкрита(СІРИЙ), СІРИЙ),
                у_розділ["адреса"]: (200, без_назви, {}, "https://sezone.ua/kolaboratsii/")}
        каталог = [річ[ЖАКЕТ], річ[СІРИЙ], знята, у_розділ]
        _, картки, дочитано = self.запуск("sezone.ua", сайт, каталог)
        self.assertEqual((картки[у_розділ["адреса"]]["стан"], дочитано), ("зникла", True))
        речі, звіт = self.у_каталог(каталог)
        self.assertEqual({ід: р["адреса"] for ід, р in речі.items()},
                         {річ[ЖАКЕТ]["ід"]: нова_адреса, річ[СІРИЙ]["ід"]: СІРИЙ})
        self.assertEqual((звіт["sezone.ua"]["зникле"], звіт["sezone.ua"]["зникло: веде на іншу річ"]), (2, 1))

    def test_новий_сайт_крамниці_речей_не_губить(self):
        """attico.ua 12.2026: стара адреса веде на нову, назва й тека знімка інші, а файл знімка той самий."""
        def о(адреса, назва, кадр):
            """Ознаки чорної речі з одним знімком."""
            return адреса, річ_каталогу.ознаки_картки(
                {"url": адреса, "назва": назва, "колір": "чорний", "фото": [кадр], "характеристики_сирі": []})
        стара = о("https://attico.ua/product/chovniki-1099530", "Туфлі човники, чорні", "https://attico.ua/wp-content/uploads/06/t049-801_1.jpg")
        нова = о("https://attico.ua/product/chovnyky", "Човники ATTICO чор", "https://attico.ua/uploads/06/t049-801_1.jpg")
        чужа = о("https://attico.ua/product/cherevyky", "Черевики ATTICO чор", "https://attico.ua/uploads/06/b071-2232_1.jpg")
        self.assertEqual([річ_каталогу.та_сама_після_переїзду(*стара, *х) for х in (нова, чужа)], [True, False])
        без_імені = [о(а, н, "https://25union.com.ua/%s/031.jpg" % н) for а, н in (("https://25union.com.ua/a", "топ"), ("https://25union.com.ua/b", "майка"))]
        self.assertFalse(річ_каталогу.та_сама_після_переїзду(*без_імені[0], *без_імені[1]))

    def test_назва_губить_ціну_а_не_модель_і_склад(self):
        """Назви maxa.ua, diadia.ua, twice.com.ua 12.2026: «зі 100% льону» ставало «зі 1 льону», «D10142020» — «D»."""
        for назва, чиста in (("Штани barrel зі 100% льону", None), ("Светр оверсайз 30% вовни", None),
                             ("Сукня на бретелях максі, блакитна D10142020", None), ("СУКНЯ МАКСІ З БАВОВНИ TW 003", None),
                             ("LeBERDES Чоботи осінні 000000017481", None), ("Сукня міді лляна -30% 1 299", "Сукня міді лляна")):
            self.assertEqual(жниварка.відірвати_ціну(назва)[0], чиста or назва)

    def test_потрібні_новинки_наявні_й_рідкісні_барви_першими(self):
        """Кольорове взуття й дрібне в наявності; у черзі взуття йде від барви, якої серед записаного найменше."""
        def к(слот, колір, назва="Туфлі", є=True):
            return {"слот": слот, "колір": колір, "назва": назва, "available": є}
        беруть = [к("взуття", "фуксія"), к("взуття", None, "Туфлі темно-сині"), к("рукавички", "чорний"), к("сережки", None)]
        лишають = [к("взуття", "чорний"), к("взуття", "світло-бежевий"), к("взуття", None), к("взуття", "фуксія", є=False),
                   к("взуття", "фуксія", є=None), к("сукня", "фуксія")]
        self.assertEqual([новинки.потрібна(х) for х in беруть + лишають], [True] * 4 + [False] * 6)

        def р(ід, слот, колір, доступність="true"):
            return {"ід": ід, "назва": "Річ", "доступність": доступність,
                    "параметри": [["слот", слот, None], ["Колір", колір, None]]}
        речі = [р("1", "взуття", "червоний"), р("2", "взуття", "червоний"), р("3", "взуття", "рожевий"),
                р("4", "рукавички", "чорний"), р("5", "взуття", "чорний"), р("6", "взуття", "рожевий", "false")]
        self.assertEqual(новинки.черга(речі, {"1"}), ["4", "3", "2"])
        self.assertEqual(новинки.черга(речі, {"1"}, {"3"}), ["4", "2"], "без фото моделі не питаємо вдруге")

    def test_збій_мережі_річчю_не_жертвує(self):
        """Сторінка, що не відповіла, дістає три спроби й лишається збоєм, а не зниклою; решту прочитано."""
        сайт = {МАПА: мапа(ЖАКЕТ, СІРИЙ), ЖАКЕТ: None, СІРИЙ: відкрита(СІРИЙ), ПАРКА: (503, "", None)}
        with mock.patch.object(виконавець.asyncio, "sleep", mock.AsyncMock()):
            запити, картки, _ = self.запуск("sezone.ua", сайт, [{"адреса": ПАРКА}])
        self.assertEqual(запити.count(ЖАКЕТ), 3)
        self.assertEqual({u: з["стан"] for u, з in картки.items()}, {ЖАКЕТ: "збій", СІРИЙ: "картка", ПАРКА: "заслон"})

    def test_без_переліку_крамниці_читаються_речі_каталогу_але_вона_не_дочитана(self):
        """Меню чи мапа не відкрились: речі каталогу оновлюються, крамниця не дочитана й нічого не втрачає."""
        запити, картки, дочитано = self.запуск("sezone.ua", {МАПА: None, ЖАКЕТ: відкрита(ЖАКЕТ)}, [{"адреса": ЖАКЕТ}])
        self.assertEqual((self.речі(запити), картки[ЖАКЕТ]["стан"], дочитано), ([ЖАКЕТ], "картка", False))
        _, картки, _ = self.запуск("sezone.ua", {МАПА: None}, [{"адреса": ПАРКА}])
        речі, звіт = self.у_каталог(ЗАПИСАНЕ["каталог"])
        self.assertEqual((картки[ПАРКА]["стан"], звіт["sezone.ua"]["зникле_чекає_дочитання"]), ("зникла", 1))
        self.assertEqual(list(речі), [з["ід"] for з in ЗАПИСАНЕ["каталог"]])

    def test_мапа_horoshop_дає_і_товари_без_числа_в_адресі(self):
        """giardini-shoes.com 12.2026: 874 товари з 1 359 мають адресу без коду — лише назва."""
        for домен in ("giardini-shoes.com", "kasandra.ua"):
            корінь = "https://" + домен
            товари = [корінь + "/chovnyky-mc-lakovi-fuksiia/", корінь + "/cherevyky/1234/"]
            with self.subTest(домен):
                сайт = {корінь + "/content/export/%s/catalog-sitemap.xml" % домен: мапа(*товари)}
                _, картки, дочитано = self.запуск(домен, сайт, [])
                self.assertEqual((set(картки), дочитано), (set(товари), True))

    def test_json_крамниця_йде_з_урваної_сторінки_мовою_рецепта(self):
        """Обрив на другій сторінці: наступний запуск першої не питає; речі без JSON питає про їхню сторінку."""
        перша, друга, третя = ЗАПИСАНЕ["nyni"]
        def порція(n, *речі):
            """Сторінка JSON мовою рецепта."""
            return {"https://nyni.shop/uk/products.json?limit=250&page=%d" % n: (200, json.dumps({"products": речі}), None)}
        каталог = ЗАПИСАНЕ["nyni_каталог"]
        запити, картки, дочитано = self.запуск("nyni.shop", порція(1, друга), каталог)
        self.assertEqual((запити[0], len(картки), дочитано),
                         ("https://nyni.shop/uk/products.json?limit=250&page=1", 1, False))
        сайт = {**порція(1, друга), **порція(2, третя), **порція(3)}
        запити, картки, дочитано = self.запуск("nyni.shop", сайт, каталог)
        self.assertNotIn("https://nyni.shop/uk/products.json?limit=250&page=1", запити)
        прибрана = next(з["адреса"] for з in каталог if перша["handle"] in з["адреса"])
        self.assertEqual((картки[прибрана]["стан"], len(картки), дочитано), ("зникла", 3, True))

    def test_крамниця_без_json_читається_сторінками(self):
        """attico.ua 12.2026: новий сайт на API відповідає 404 — далі коло йде сторінками, спершу речами каталогу."""
        річ, новинка, мапа_сайту = "https://nyni.shop/uk/a", "https://nyni.shop/uk/b", "https://nyni.shop/sitemap.xml"
        сайт = {мапа_сайту: мапа(новинка, річ), річ: (200, "<html>%s</html>" % ("." * 1500), {})}
        каталог = [{"адреса": річ}, {"адреса": річ + "/нема"}]
        запити, картки, _ = self.запуск("nyni.shop", сайт, каталог, стеля=2)
        self.assertEqual([u for u in запити if u.startswith(річ)], [річ, річ + "/нема"])
        self.assertEqual({u: з["стан"] for u, з in картки.items()}, {річ: "не_картка", річ + "/нема": "зникла"})
        запити, картки, дочитано = self.запуск("nyni.shop", сайт, каталог)
        self.assertEqual((запити, картки[новинка]["стан"], дочитано), ([новинка], "зникла", True), "другий запуск JSON не питає")

    def test_інша_відмова_json_сторінками_не_читає(self):
        """Обрив, 503 чи не JSON — крамниця чекає наступного запуску."""
        перша = "https://nyni.shop%s/products.json?limit=250&page=1"
        for відповідь in (None, (503, "", None), (200, "<html>", None)):
            with self.subTest(відповідь), mock.patch.object(виконавець.asyncio, "sleep", mock.AsyncMock()):
                _, картки, дочитано = self.запуск("nyni.shop", {перша % "/uk": відповідь}, [{"адреса": ЖАКЕТ}])
                self.assertEqual((картки, дочитано), ({}, False))

    def test_галерея_maryline_а_не_блок_образу(self):
        """Кадри речі підписані її назвою; карусель «образ» показує інші речі. В адресі Next.js знімок названо в запиті."""
        img = ('<img alt="%s" width="1920" src="/_next/image?url=https%%3A%%2F%%2Fmedia.cdn.maryline.ua%%2F%s.PNG&amp;w=3840&amp;q=75">')
        образ = "<div class='swiper'>%s<a href='/catalog/zhakety/chornyi'>Жакет чорний</a></div>" % (img % ("Жакет чорний", "B1"))
        свої = img % ("Спідниця Мальва", "A1") + img % ("Спідниця Мальва — фото 2", "A2")
        for назва, кадри, очікує in (("Спідниця Мальва", свої, ["A1", "A2"]), ("Спідниця Мальва 01", свої, ["A1", "A2"]),
                                     ("Спідниця Мальва", "", ["medium_A1"])):
            with self.subTest(назва=назва, кадри=кадри):
                ф = жниварка.факти_з_картки(
                    '<meta property="og:type" content="product"><meta property="og:image" content="https://media.cdn.maryline.ua/medium_A1.PNG">'
                    "<section><h1>%s</h1><button>Купити</button>%s%s</section>" % (назва, кадри, образ), "https://maryline.ua/catalog/spidnici/malva")
                self.assertEqual([а.replace("%2F", "/").rsplit("/", 1)[-1].split(".")[0] for а in ф["фото"]], очікує)

    def test_кадри_й_матеріал_з_нової_сторінки_attico(self):
        """Кадр від кореня стає повною адресою, а матеріал усередині сумки — підкладкою, не складом."""
        рядок = '<div class="product-characteristics__row"><div>%s</div><div>%s</div></div>'
        ф = жниварка.факти_з_картки(
            '<script type="application/ld+json">{"@type": "Product", "name": "Сумка", "image": ["/uploads/1.jpg"]}</script>'
            '<div class="product-info"><h1>Сумка жіноча</h1><div class="product-characteristics">%s%s</div></div>'
            % (рядок % ("Матеріал всередені", "текстиль"), рядок % ("Матеріал ззовні", "шкіра")), "https://attico.ua/product/sumka")
        self.assertEqual((ф["назва"], ф["фото"], ф["характеристики"]),
                         ("Сумка жіноча", ["https://attico.ua/uploads/1.jpg"], {"підкладка": "текстиль", "склад": "шкіра"}))

    def test_багато_зниклих_віримо_коли_решта_на_своїх_сторінках(self):
        """Шість із шістнадцяти сторінок відповіли 404: решта підтвердилась — їх знято; не підтвердилась — усе як було."""
        з = відкрита(ЖАКЕТ)
        ряд = self.запуск("sezone.ua", {МАПА: мапа(ЖАКЕТ), ЖАКЕТ: з}, [])[1][ЖАКЕТ]
        річ = next(р for р in ЗАПИСАНЕ["каталог"] if р["адреса"] == ЖАКЕТ)
        адреси = ["%s%d/" % (ЖАКЕТ, n) for n in range(16)]
        старі = [dict(річ, ід="ж-%d" % n, адреса=u) for n, u in enumerate(адреси)]
        зниклі = [dict(ряд, url=u, стан="зникла", картка=None, записи=None) for u in адреси[:6]]
        живі = [dict(ряд, url=u, записи=[dict(к, url=u) for к in ряд["записи"]]) for u in адреси[6:]]
        for рядки, лишилось, лічба in ((зниклі + живі, 10, "зникле"), (зниклі, 16, "неправдоподібно_зникло")):
            речі, звіт = жнива_каталог.звести_крамницю("sezone.ua", рядки, True, старі, жнива_каталог.Середа({}, {}, set()))
            self.assertEqual((len(речі), звіт[лічба]), (лишилось, 6))

    def test_без_читача_сторінки_жнива_падають_а_не_мовчать(self):
        """Причина порожніх крамниць 21.12: без beautifulsoup4 картка мовчки лишалась без назви."""
        with mock.patch.object(жниварка, "BeautifulSoup", None), self.assertRaises(RuntimeError):
            жниварка.факти_з_картки(ЗАПИСАНЕ["сторінки"][ЖАКЕТ]["html"], ЖАКЕТ)

    def test_крамниця_woo_дає_варіації_разом_із_переліком(self):
        """Кольори товару Woo приходять тим самим обходом: чий кадр, каже варіація, а не здогад."""
        корінь, товар = "https://www.sunwin-store.com/wp-json/wc/store/v1/products", woo("Чорний", "Білий")
        варіації = [dict(id=в["ід"], parent=5, permalink=в["адреса"], is_in_stock=в["є"], images=[{"src": к} for к in в["кадри"]])
                    for в in товар.pop("_варіації")]
        сайт = {корінь + "?per_page=50&page=1": (200, json.dumps([товар]), None), корінь + "?per_page=50&page=2": (200, "[]", None),
                корінь + "?type=variation&parent=5&per_page=100&page=1&_fields=" + жниварка._ПОЛЯ_ВАРІАЦІЇ: (200, json.dumps(варіації), None)}
        _, картки, дочитано = self.запуск("sunwin-store.com", сайт, [])
        self.assertEqual((дочитано, [к["стан"] for к in картки.values()]), (True, ["картка"]))
        речі, _ = self.у_каталог([])
        self.assertEqual({річ_каталогу.параметр(р, "Колір") for р in речі.values()}, {"Чорний", "Білий"})

    def test_річ_з_адресою_розділу_переїжджає_на_свою_сторінку(self):
        """Річ, чиє посилання вело на розділ, дістає сторінку свого знімка; другу таку саму знято; чужу не зачеплено."""
        (річ,), сторінки = ЗАПИСАНЕ["андре"]["каталог"], ЗАПИСАНЕ["андре"]["сторінки"]
        своя, розділ = sorted(сторінки, key=lambda u: "/catalog/" in u)
        чужа = dict(річ, ід="ж-чужа", адреса=розділ + "2", кадри=["https://andretan.ua/files/products/1_black_1.330x300.jpg"])
        каталог = [річ, dict(річ, ід="ж-повтор", адреса=розділ + "1"), чужа]
        відповідь = {u: (200, с["html"], с["dom"]) for u, с in сторінки.items()}
        відповідь[розділ + "1"] = відповідь[розділ + "2"] = відповідь[розділ]
        _, картки, _ = self.запуск("andretan.ua", відповідь, каталог + [{"адреса": своя}])
        self.assertEqual((картки[своя]["стан"], картки[розділ]["стан"]), ("картка", "розділ"))
        речі, звіт = self.у_каталог(каталог)
        self.assertEqual((set(речі), речі[річ["ід"]]["адреса"], речі["ж-чужа"]), ({річ["ід"], "ж-чужа"}, своя, чужа))
        self.assertEqual([звіт["andretan.ua"][к] for к in ("нове", "зникле", "дублі", "без_своєї_сторінки")], [0, 0, 1, 1])

    def test_розділ_крамниці_не_річ_а_сторінка_товару_річ(self):
        """«САРАФАНИ» і «КОСТЮМИ» дочитана крамниця знімає; пальто й жакет, яких обхід не впізнавав, оновлюються."""
        записане = ЗАПИСАНЕ["розділ_чи_річ"]
        стани, рядки_товару = {}, []
        for річ in reversed(записане["каталог"]):
            домен, с = річ_каталогу.параметр(річ, "магазин"), записане["сторінки"][річ["адреса"]]
            _, картки, _ = self.запуск(домен, {річ["адреса"]: (200, с["html"], с["dom"])}, [річ])
            рядки, середа = list(картки.values()), жнива_каталог.Середа({}, {}, {річ["ід"]})
            стани[домен] = рядки[0]["стан"]
            if стани[домен] == "розділ":
                речі, лічба = жнива_каталог.звести_крамницю(домен, рядки, True, [річ], середа)
                self.assertEqual((речі, лічба["без_своєї_сторінки"]), ([річ], 1), "жодного товару не впізнано")
            else:
                рядки_товару = рядки
                self.assertEqual(рядки[0]["записи"][0]["ціна"], float(річ["ціна"]), домен)
            рядки = рядки + [р for р in рядки_товару if р not in рядки]
            речі, лічба = жнива_каталог.звести_крамницю(домен, рядки, True, [річ], середа)
            очікувано = (0, 1, 0) if стани[домен] == "розділ" else (1, 0, 1)
            self.assertEqual((len(речі), лічба["зникле"], лічба["підтверджено"]), очікувано, домен)
            урвана, лічба = жнива_каталог.звести_крамницю(домен, рядки, False, [річ], середа)
            self.assertEqual((len(урвана), лічба["зникле"]), (1, 0), домен)
        self.assertEqual({д for д, стан in стани.items() if стан == "розділ"}, {"gepur.com", "alot.com.ua"})

    def test_нерозпізнана_сторінка_річчю_не_жертвує_а_забагато_розділів_чекають(self):
        """«Не розпізнано» речі не чіпає; понад чверть речей з адресою розділу лишаються й стоять у лічбі."""
        річ = ЗАПИСАНЕ["розділ_чи_річ"]["каталог"][0]
        старі = [dict(річ, ід="ж-%d" % n, адреса=річ["адреса"] + str(n)) for n in range(8)]
        середа, (пальто, с) = жнива_каталог.Середа({}, {}, set()), next(
            п for п in ЗАПИСАНЕ["розділ_чи_річ"]["сторінки"].items() if "natali" in п[0])
        товар = self.запуск("natali-style.com.ua", {пальто: (200, с["html"], с["dom"])}, [{"адреса": пальто}])[1][пальто]
        for стан, чекають in (("не_картка", 0), ("розділ", 8)):
            рядки = [{"url": р["адреса"], "дата": "2026-12-28", "стан": стан} for р in старі] + [товар]
            речі, лічба = жнива_каталог.звести_крамницю("gepur.com", рядки, True, старі, середа)
            self.assertEqual((речі, лічба["зникле"], лічба["без_своєї_сторінки"]), (старі, 0, чекають))

    def test_крамниця_що_не_звелась_лишається_як_була_а_решта_йде_далі(self):
        """Зіпсований журнал однієї крамниці — рядок у звіті, а не кінець зведення."""
        self.запуск("sezone.ua", {МАПА: мапа(ЖАКЕТ, СІРИЙ), ЖАКЕТ: відкрита(ЖАКЕТ), СІРИЙ: відкрита(СІРИЙ)}, [])
        (self.журнал / "nyni.shop").mkdir()
        каталог = ЗАПИСАНЕ["каталог"][:1] + ЗАПИСАНЕ["nyni_каталог"]
        with mock.patch.object(зведення, "прочитати", side_effect=lambda ф: журнал_карток.прочитати(ф) if "sezone" in str(ф) else 1 / 0):
            речі, звіт = self.у_каталог(каталог)
        self.assertEqual([речі[з["ід"]] for з in ЗАПИСАНЕ["nyni_каталог"]], ЗАПИСАНЕ["nyni_каталог"])
        self.assertEqual((звіт["sezone.ua"]["нове"], звіт["nyni.shop"]["збої"]), (1, 1))
        self.assertIn("nyni.shop: нове 0, змінене 0, зникле 0, дублі 0, збої 1; НЕ ЗВЕДЕНО", зведення.текст_звіту(звіт))


ОПИС = "Сукня міді прямого крою з довгим рукавом і круглим вирізом. Склад: 70% віскоза, 30% поліестер. " * 3


def shopify(*кольори, ціна="2100.00"):
    """Товар Shopify: варіант, кадр і ціна на кожен колір, у цьому порядку."""
    return dict(id=7, title="Сукня міді з вирізом", handle="midi", product_type="Сукні", body_html=ОПИС, tags=[],
                options=[dict(name="Color", position=1, values=list(кольори))],
                variants=[dict(id=hash_ід(к), option1=к, price=ціна, available=True, position=і) for і, к in enumerate(кольори, 1)],
                images=[dict(src=кадр(к), position=і, variant_ids=[hash_ід(к)]) for і, к in enumerate(кольори, 1)])


def woo(*кольори):
    """Змінний товар Woo з варіаціями кольорів і кадром кожного."""
    адреса, слаг = "https://sunwin-store.com/product/midi/", {к: "c%d" % hash_ід(к) for к in кольори}
    return dict(id=5, type="variable", name="Сукня міді з вирізом", permalink=адреса, description=ОПИС, sku="", is_in_stock=True,
                prices=dict(price="210000", regular_price="210000", currency_code="UAH", currency_minor_unit=2),
                categories=[dict(name="Сукні")], tags=[], images=[dict(src=кадр("товар"))],
                attributes=[dict(name="Колір", taxonomy="pa_color", has_variations=True,
                                 terms=[dict(name=к, slug=слаг[к]) for к in кольори])],
                variations=[dict(id=hash_ід(к), attributes=[dict(name="Колір", value=слаг[к])]) for к in кольори],
                _варіації=[dict(ід=hash_ід(к), адреса=адреса + "?attribute_pa_color=" + слаг[к], є=True, кадри=[кадр(к)]) for к in кольори])


def hash_ід(колір):
    """Сталий числовий id варіації кольору."""
    return 1000 + sum(map(ord, колір))


def кадр(колір):
    """Адреса кадру кольору."""
    return "https://cdn.shop.test/files/%d.jpg" % hash_ід(колір)


class РозміриТовару(unittest.TestCase):
    """Розміри й наявність кожного — з вибору, який бачить жінка: від сторінки крамниці до мітки розміру у фіді."""

    СТОРІНКИ = {                                        # розмітка крамниці → (усі розміри, з них зараз є)
        "список під підписом": (
            '<div class="modification"><div class="modification__title">Оберіть розмір:</div><ul><li class="is-disabled disabled"><a>36</a></li>'
            '<li><a>37</a></li><li><a>38 <small>Ще 2 шт</small></a></li></ul></div>', ["36", "37", "38"], ["37", "38"]),
        "select із вимкненим": (
            '<p><label>Розмір</label><select><option value="">Оберіть</option><option disabled>S</option><option>М</option></select></p>',
            ["S", "M"], ["M"]),
        "підпис на самій кнопці": (
            '<div class="lg:[padding:var(--product-sidebar)]"><button aria-label="size xs" data-stock="0"></button>'
            '<button aria-label="size s" data-stock="3"></button></div>', ["XS", "S"], ["S"]),
        "перемикачі далі в блоці розміру": (
            '<div class="product-size"><div><span>Розмір:</span> <label>42-44</label></div><div class="list">'
            '<input type="radio" id="a"><label for="a">42-44</label><input type="radio" id="b" disabled><label for="b">46-48</label></div></div>',
            ["42-44", "46-48"], ["42-44"]),
        "фільтр розділу": ('<div class="filter-block"><b>Розмір</b><ul><li>S</li><li>M</li><li>62-66</li></ul></div>', [], []),
        "таблиця мірок": ('<table><tr><th>Розмір</th><td>S</td><td>M</td></tr><tr><th>Груди</th><td>84</td><td>88</td></tr></table>', [], []),
        "таблиця мірок M–XXL": ('<table><tr><th><span>Розмір</span></th><th>M</th><th>L</th><th>XXL</th></tr>'
                                '<tr><td>Ширина</td><td>46</td><td>48</td><td>52</td></tr></table>', [], []),
        "сторінка без бічної панелі": ('<div class="page no-sidebar"><div class="product__sidebar"><div class="sidebar-position-without">'
                                       '<b>Розмір</b> <button>40</button></div></div></div>', ["40"], ["40"]),
        "фільтр у бічній панелі": ('<div class="catalog__sidebar"><b>Розмір</b> <button>40</button></div>'
                                   '<div class="left-sidebar"><b>Розмір</b> <button>41</button></div>', [], []),
        "вибір у сусідній клітинці": ('<table><tr><th><label>Розмір</label></th><td><select><option>Оберіть</option><option>50</option>'
                                      '<option disabled>52</option></select></td></tr></table>', ["50", "52"], ["50"]),
        "select варіації без підпису": ('<select name="attribute_pa_rozmir-kostyumiv"><option value="">Виберіть</option><option>44</option>'
                                        '<option>46</option></select>', ["44", "46"], ["44", "46"]),
        "select кольору без підпису": ('<select name="attribute_pa_color"><option>44</option></select>', [], []),
        "радіо варіації з підписом": ('<input type="radio" name="attribute_pa_size" id="a"><label for="a">50</label>'
                                      '<input type="radio" name="attribute_pa_size" id="b" disabled><label for="b">52</label>',
                                      ["50", "52"], ["50"]),
        "розмір білизни": ('<div><b>Розмір білизни:</b> <button>M</button></div>', ["M"], ["M"]),
        "розмір чоловічий": ('<div><b>Розмір чоловічий</b> <button>41</button></div>', ["41"], ["41"]),
        "розмір чоловічі": ('<div><b>Розмір чоловічі</b> <button>52</button></div>', ["52"], ["52"]),
        "розмір чоловічого взуття": ('<div><b>Розмір чоловічого взуття</b> <button>42</button></div>', ["42"], ["42"]),
        "розмір на моделі": ('<div><b>Розмір на моделі</b> <button>M</button></div>', [], []),
        "талія й довжина": ('<div><b>Розмір</b> <div class="product__size__tile">W30 L32</div><div class="product__size__tile">W32L34</div></div>',
                            ["W30L32", "W32L34"], ["W30L32", "W32L34"]),
        "довжина устілки під розміром": ('<div><b>Розмір</b> <div class="product-size-btn">40 <small>26 см</small></div></div>', ["40"], ["40"]),
        "підпис із назвою речі": ('<div><b>Розмір топа</b> <button>XS/L</button></div><div><b>Розмір пальто</b> <button>M</button></div>',
                                  ["XS/L", "M"], ["XS/L", "M"]),
        "чашка бюстгальтера": ('<div><b>Виберіть розмір:</b> <button>65B</button><button>75C</button></div>', ["65B", "75C"], ["65B", "75C"]),
        "клас disable на обгортці варіанта": (
            '<div><b>Розмір</b><div><div class="option disable"><input type="radio" id="a"><label for="a">44</label></div>'
            '<div class="option"><input type="radio" id="b"><label for="b">46</label></div></div></div>', ["44", "46"], ["46"]),
        "клас is-disabled на обгортці варіанта": (
            '<div><b>Розмір</b><div><div class="swatch is-disabled"><input type="radio" id="a"><label for="a">36</label></div>'
            '<div class="swatch"><input type="radio" id="b"><label for="b">37</label></div></div></div>', ["36", "37"], ["37"]),
        "клас empty на самій плитці": (
            '<div><b>Розмір</b><div><div class="size-row--item empty"><span>36</span></div><div class="size-row--item"><span>37</span></div></div></div>',
            ["36", "37"], ["37"]),
        "примітка для читача з екрана": (
            '<div><b>Розмір</b><div><input type="radio" id="a" class="disabled"><label for="a"><span>S</span>'
            '<span class="visually-hidden">Варіант розпродано або відсутній</span></label><input type="radio" id="b"><label for="b">'
            '<span>M</span><span class="visually-hidden">Варіант розпродано або відсутній</span></label></div></div>', ["S", "M"], ["M"]),
        "довжина стопи під розміром": (
            '<div><b>Розмір</b><div><label><input type="radio">36 <div class="product-size-info"><span>довжина стопи 23,5 см</span></div>'
            '</label></div></div>', ["36"], ["36"]),
        "напис лише для читача з екрана": ('<div><b>Розмір</b><div><button><span class="sr-only">42</span></button></div></div>', ["42"], ["42"]),
        "значення перед підписом": ('<div><div class="tag">EU38 | S <span>Розмір</span></div><ul><li class="size-item">145</li></ul></div>', [], []),
        "значення рядком переліку ознак": (
            '<div><ul><li><span>Розмір</span> <span><a href="#">EU38 | S</a></span></li><li><span>Модель</span> <span>177 см</span></li></ul>'
            '<ul><li class="size-item">145</li></ul></div>', [], []),
    }

    def test_вибір_за_підписом(self):
        for назва, (розмітка, усі, є) in self.СТОРІНКИ.items():
            with self.subTest(назва):
                кор = BeautifulSoup("<body><h1>Річ</h1>%s</body>" % розмітка, "html.parser")
                self.assertEqual(вибір_розміру.розміри_вибору(кор), (усі, є))
                self.assertEqual(вибір_розміру.розміри_вибору(кор, товар_є=False), (усі, []))

    def test_розмір_єдиної_речі_стоїть_характеристикою(self):
        мірки = [["Напівобхват талії", "32"], ["Розмір на моделі", "M"], ["Розмір", "UK6 | XS"]]
        self.assertEqual(вибір_розміру.розміри_характеристики(мірки), ["UK6", "XS"])
        self.assertEqual(вибір_розміру.розміри_характеристики(мірки[:2]), [])

    def test_заміри_виробу_доходять_до_обхватів(self):
        """wearme пише заміри то таблицею «Замір | S | M», то рядками під кожним розміром."""
        from обхвати_крамниці import обхвати
        таблицею = ("<table><tr><th>Замір</th><th>S</th><th>M</th></tr><tr><td>Довжина виробу</td><td>61</td><td>62</td></tr>"
                    "<tr><td>Обхват грудей</td><td>94</td><td>96</td></tr></table>")
        рядками = "".join(f"<p><b>Розмір {р}: </b>{к}<br><b>Довжина виробу: </b>61<br><b>Об’єм талі: </b>{т}<br><b>Обхват грудей: </b>{г}</p>"
                          for р, к, т, г in (("S", "Чорний", 52, 94), ("S", "Білий", 53, 95), ("M", "Чорний", 54, 96)))
        груди = {("S", "bust"): 94, ("M", "bust"): 96}
        for розмітка, чекаємо in ((таблицею, груди), (рядками + "<p><b>Розмір M: </b>Рожевий</p>", груди | {("S", "waist"): 52, ("M", "waist"): 54})):
            with self.subTest(розмітка=розмітка[:12]):
                ф = жниварка.факти_з_картки('<script type="application/ld+json">{"@type": "Product", "name": "Блуза"}</script>'
                                            f'<div class="product-info"><h1>Блуза</h1>{розмітка}</div>', "https://x.ua/bluza",
                                            {"блок": ".product-info"})
                офер = {"параметри": {"таблиця_мірок": ф["таблиця_мірок"], "розміри": "S, M"}, "available": True}
                є = обхвати(офер, "верх", фід_мірки.таблиця_крамниці(ф["таблиця_мірок"]))
                self.assertEqual({(р, зона): до for _, рід, зона, _, до, *свої in є for р in свої if рід == "item"}, чекаємо)

    def test_півобхват_подвоєно_а_вилку_збережено(self):
        self.assertEqual(вибір_розміру.заміри_за_розміром("Розмір S: Білий Довжина виробу: 61 Напівобхват грудей: 62,5 Обхват талії: 84–104"),
                         "Розмір | Довжина виробу, см | Обхват грудей, см | Обхват талії, см ; S | 61 | 125 | 84–104")

    def test_мітка_фіду(self):
        """Одна мітка — один напис, хоч би як її писала крамниця; чого не прочитано, те не розмір."""
        мітки = {"XXXXL": "4XL", "2XS": "XXS", "S-M": "S/M", "S/M(42-44)": "S/M", "44(M)": "44", "ONESIZE": "ONE SIZE", "ХС": "XS",
                 "42-44": "42-44", "150": None, "UK6": None, "23 СМ": None}
        self.assertEqual({м: фід_розміри.мітка_розміру(м) for м in мітки}, мітки)

    def test_наявність_кожного_розміру_доходить_до_фіду(self):
        def мітки(**параметри):
            р = фід_розміри.розміри_одягу({"параметри": параметри})
            return р.get("розміри"), р.get("розміри_нема")
        усі = {"розміри": "S, M, L", "розміри_джерело": "dom"}
        self.assertEqual(мітки(**усі, розміри_в_наявності="M"), (("M",), ("S", "L")))
        self.assertEqual(мітки(**усі), (None, ("S", "M", "L")), "усе розпродано")
        self.assertEqual(мітки(розміри="S, M"), (("S", "M"), None), "наявності крамниця не назвала")


def факти(тіло, назва="Черевики", **селектори):
    """Факти сторінки речі з межею `.p`."""
    return жниварка.факти_з_картки(f'<div class="p"><h1>{назва}</h1><button>Купити</button>{тіло}</div>',
                                   "https://x.ua/product/1", {"блок": ".p", **селектори})


class ФормиЧоловічихКрамниць(unittest.TestCase):
    """Форми розмітки чоловічих крамниць читає спільний читач; поруч — схожа розмітка, яку брати не можна."""

    def test_таблиця_woo_і_віджети_конструктора(self):
        """Клітинка з вибором — не склеєний перелік; `elementor-widget` — не фільтр; «low stock» — не «нема»."""
        ряд = ('<div class="elementor-widget-container"><table class="variations"><tr><th>Розмір</th><td><select '
               'name="attribute_pa_rozmir"><option value="">Виберіть варіант</option><option value="40">40</option><option '
               'value="41">41</option></select></td></tr><tr><th>Колір</th><td><select><option value="">Виберіть варіант'
               '</option><option value="haki">Хакі</option></select></td></tr></table></div>')
        ф = факти(ряд)
        self.assertEqual((ф["розміри"], ф["характеристики"]["колір"], "розмір" in ф["характеристики"]), (["40", "41"], "Хакі", False))
        плитки = ('<div data-taxonomy="attribute_pa_size" data-term="M" class="swatch out-of-stock-low">M</div>'
                  '<div data-taxonomy="attribute_pa_size" data-term="L" class="swatch out-of-stock">L</div>')
        ф = факти(плитки)
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"]), (["M", "L"], ["M"]))

    def test_зріст_і_розміри_окремими_адресами(self):
        ф = факти('<div><div>Розмір</div><div><button>48</button></div><div>Зріст</div><div><button>3</button></div></div>')
        self.assertEqual(ф["розміри"], ["48"])
        for хвіст, розміри in (("1-", ["40", "41"]), ("2-", [])):
            посилання = "".join(f'<a href="/product/{хвіст}{р}">{р}</a>' for р in (40, 41))
            with self.subTest(хвіст):
                self.assertEqual(факти(посилання).get("розміри"), розміри)

    def test_підписана_наявність_сильніша_за_схему(self):
        схема = '<script type="application/ld+json">{"@type": "Product", "offers": {"availability": "OutOfStock"}}</script>'
        for рядок, є in (("Наявність: В наявності", True), ("В наявності в Києві", False)):
            with self.subTest(рядок):
                self.assertIs(факти(схема + f"<p>{рядок}</p>")["available"], є)

    def test_названий_рецептом_вибір_без_підпису(self):
        """Варіанти без слова «Розмір» читає селектор рецепта; серед посилань те, куди перейти не можна, — не в наявності."""
        вибір = '<div class="v"><a class="в" href="/a">40</a><span class="в">41<svg></svg></span></div>'
        self.assertEqual(факти(вибір).get("розміри"), [])
        ф = факти(вибір, розміри=".в")
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"]), (["40", "41"], ["40"]))
        self.assertEqual(жниварка.селектори_рецепта({"селектор_розмірів": ".в", "селектор_складу": None}), {"розміри": ".в"})

    def test_розміри_з_даних_сторінки(self):
        """Вибір, який малює скрипт (Wix): розміри й залишок — з даних товару з адресою цієї сторінки, не сусіднього."""
        def товар(адреса, розміри, нема):
            return {"urlPart": адреса, "options": [{"title": "Розмір", "selections": [{"id": н, "value": р} for н, р in enumerate(розміри)]}],
                    "productItems": [{"optionsSelections": [н], "inventory": {"status": "out_of_stock" if р == нема else "in_stock"}}
                                     for н, р in enumerate(розміри)]}
        дані = json.dumps({"a": [товар("2", ["XXL"], None), товар("1", ["S", "M"], "M")]}, ensure_ascii=False)
        ф = факти(f'<script type="application/json">{дані}</script>')
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"], ф["розміри_джерело"]), (["S", "M"], ["S"], "дані сторінки"))

    def test_гола_коса_риска_не_губить_розмітку_товару(self):
        ф = факти(r'''<script type="application/ld+json">{"@type": "Product", "name": "мод 26-27 ч\з \"а\"",
                      "offers": {"availability": "OutOfStock"}}</script>''')
        self.assertEqual((ф["є_товар"], ф["available"]), (True, False))

    def test_стан_показу_не_робить_другої_адреси(self):
        for чистить in (жниварка.канонічна, виконавець.адреса):
            with self.subTest(чистить.__name__):
                self.assertEqual(чистить("https://x.ua/good/1?reviews=false"), "https://x.ua/good/1")
                self.assertEqual(чистить("https://x.ua/good/1?variant=2&reviews"), "https://x.ua/good/1?variant=2")

    def test_склад_верху_і_названого_вузла(self):
        for тіло, склад in (("<table><tr><td>Матеріал внутрішній</td><td>Кожпідкладка</td></tr>"
                             "<tr><td>Матеріал зовнішній</td><td>Шкіра</td></tr></table>", "Шкіра"),
                            ("<table><tr><td>Верх</td><td>Замша</td></tr></table>", "Замша"),
                            ("<table><tr><td>Верх</td><td>На блискавці</td></tr></table>", None),
                            ("<ul><li>100% органічна бавовна</li></ul>", "100% органічна бавовна"),
                            ("<ul><li>100% гарантія</li></ul>", None),
                            ("<p>Тканина – льон<br/>Нитки – бавовна</p>", "льон")):
            with self.subTest(тіло):
                self.assertEqual(факти(f'<div class="х">{тіло}</div>', характеристик=".х")["характеристики"].get("склад"), склад)

    def test_фото_з_месенджера_і_прапорець_мови(self):
        for адреса, чуже in (("/x/photo_viber_2026-06-12_10-00.jpg", False), ("/x/viber.png", True),
                             ("/catalog/language/uk-ua.png", True),
                             ("/x/futbolka-rozmirna-sitka.jpg", True), ("/x/Product_Review2-1100x1650.webp", True),
                             ("/x/preview_1.jpg", False), ("/x/oversize-u-neck-2.webp", False)):
            with self.subTest(адреса):
                self.assertEqual(bool(жниварка._НЕ_ФОТО.search(адреса)), чуже)

    def test_рядок_характеристики_ділиться_на_розміри(self):
        for значення, розміри in (("50 52 54 56 58 60", ["50", "52", "54", "56", "58", "60"]), ("52,54,56,58.", ["52", "54", "56", "58"]),
                                  ("2 XL 3 XL", ["2XL", "3XL"]), ("2 XL", ["2 XL"]), ("W30 L32", ["W30L32"]), ("EU 38 40", [])):
            with self.subTest(значення):
                self.assertEqual(вибір_розміру.розміри_характеристики([["Розмір", значення]]), розміри)

    def test_блок_з_налаштуванням_відгуків_не_забирає_товар(self):
        тіло = '<div class="%s"><div itemprop="description">Свій опис</div></div>'
        for клас, лишився in (("reviews-position-tabs", True), ("product-reviews", False)):
            with self.subTest(клас):
                суп = BeautifulSoup("<h1>Річ</h1>" + тіло % клас, "html.parser")
                жниварка.прибрати_чуже(суп, суп.h1)
                self.assertEqual("Свій опис" in суп.get_text(), лишився)

    def test_json_ld_з_присвоєнням_перед_обʼєктом(self):
        обʼєкт = '{"@type": "Product", "name": "Труси", "offers": {"price": "450", "priceCurrency": "UAH"}}'
        блок = '<script type="application/ld+json">%s</script>'
        з_переносом = обʼєкт.replace('"offers"', '"description": "перший\nдругий", "offers"')
        for сирий in ('window.product_first_price = 450; ' + обʼєкт, 'window.p = {"a": 1};\n' + обʼєкт + ";",
                      з_переносом, 'window.p = 450; ' + з_переносом):
            with self.subTest(сирий[:30]):
                ф = жниварка.факти_з_картки(блок % сирий, "https://x.ua/product/1", {})
                self.assertEqual((ф["ціна"], ф["валюта"]), (450.0, "UAH"))
                self.assertEqual(виконавець.ld_product(блок % сирий)["name"], "Труси")
        for сирий in ('window.p = 450; track({"id": 1})', '{"@type": "Product", "offers": {"@type": "Offer", "price": 1} зламано'):
            with self.subTest(сирий[:30]):
                self.assertEqual(жниварка.json_ld(блок % сирий), [])

    def test_гривня_з_тексту_сторінки_коли_валюти_нема(self):
        дані = '<script type="application/ld+json">{"@type": "Product", "offers": {"price": "3200"}}</script>'
        for напис, валюта in (("3 200 грн", "UAH"), ("₴3200", "UAH"), ("$3200", None), ("від 500 грн доставка безкоштовна", None)):
            with self.subTest(напис):
                self.assertEqual(факти(дані + f"<p>{напис}</p>")["валюта"], валюта)

    def test_характеристики_з_рядків_опису_й_пар_за_класами(self):
        опис = ('<div class="d">Колір: Чорний<br><br>Крій – Slim Fit<br>Склад –<br>98% вовна,<br>2% еластан<br>'
                'Матеріал — приємний до тіла<br>Тканина – 100% конопля</div>')
        характеристики = факти(опис, опис=".d")["характеристики"]
        self.assertEqual({к: характеристики.get(к) for к in ("колір", "склад")}, {"колір": "Чорний", "склад": "100% конопля"})
        пари = lambda тіло: факти(тіло)["характеристики"]
        self.assertEqual(пари(опис.replace('class="d"', 'itemprop="description"'))["крій"], "Slim Fit")
        self.assertEqual(пари('<div itemprop="description">Склад:<br>98% вовна,<br>2% еластан</div>')["склад"], "98% вовна, 2% еластан")
        self.assertNotIn("склад", пари('<div itemprop="description">Матеріал — приємний до тіла<br>і все</div>'))
        self.assertEqual(пари('<div class="x-row"><span class="x-key">Матеріал</span><span class="x-val">Шкіра</span></div>')["склад"], "Шкіра")
        self.assertNotIn("склад", пари('<div><span class="a-key">Матеріал</span><span class="b-val">Шкіра</span></div>'))
        кольори = '<div itemprop="description"><p>Колір : <strong>сафарі</strong>, <a href="/k-black">чорний</a>.</p></div>'
        self.assertEqual(пари(кольори)["колір"], "сафарі")
        self.assertEqual(жниварка.канонічний_запис(факти(кольори), {"домен": "x.ua"}, "картка")["колір"], "сафарі")

    def test_тип_тканини_лише_коли_складу_нема(self):
        рядок = "<tr><td>%s</td><td>%s</td></tr>"
        сам = факти("<table>" + рядок % ("Тип тканини", "Велсофт") + "</table>")["характеристики"]
        із_складом = факти("<table>" + рядок % ("Тип тканини", "Трикотаж") + рядок % ("Склад", "95% бавовна") + "</table>")
        self.assertEqual((сам["склад"], із_складом["характеристики"]["склад"]), ("Велсофт", "95% бавовна"))

    def test_другий_колір_назви_акцент(self):
        for назва, колір, акценти in (("Зимова куртка LUNGS | чорний - жовтий 4/25", "чорний", ["жовтий"]),
                                      ("Вітровка чорна / темно-синя", "чорний", ["темно-синій"]), ("Чорні кеди на білій підошві", "чорний", [])):
            with self.subTest(назва):
                self.assertEqual(жниварка.колір_речі({}, назва, "")[:2], (колір, акценти))

    def test_колір_активного_зразка(self):
        зразок = ('<ul class="colors"><li><label class="product__color active"><input type="radio" checked>'
                  '<img src="/1.jpg" alt="Коньячний "></label></li><li><a href="/other"><img src="/2.jpg" alt="Білий"></a></li></ul>')
        колір = lambda тіло, назва="Кеди": жниварка.канонічний_запис(факти(тіло, назва), {"домен": "x.ua"}, "картка")["колір"]
        self.assertEqual(колір(зразок), "коньячний")
        self.assertEqual(колір(зразок, "Кеди білі"), "білий", "чинний порядок: назва раніше за зразок")
        self.assertIsNone(колір(зразок.replace(" active", "")))
        self.assertIsNone(колір(зразок.replace("Коньячний ", "Кеди чоловічі")))

    def test_стать_з_розділу_після_картки(self):
        чоловічий = [("https://x.ua/c/48/", "Чоловікам")]
        стать = lambda назва="Куртка", **ще: жниварка.стать_речі([], "https://x.ua/p/1", назва, **ще)
        self.assertEqual(стать(розділи=чоловічий), ("чоловіче", "розділ крамниці"))
        self.assertEqual(стать(розділи=чоловічий, типова="жіноче"), ("чоловіче", "розділ крамниці"))
        self.assertEqual(стать("Куртка жіноча", розділи=чоловічий), ("жіноче", "назва"))
        self.assertEqual(стать(розділи=чоловічий, ld="Female"), ("жіноче", "json-ld"))
        self.assertEqual(стать(розділи=чоловічий, характеристика="жіноча"), ("жіноче", "характеристика"))
        for розділи in (чоловічий + [("https://x.ua/c/49/", "Жінкам")], [("https://x.ua/c/1/", "Чоловікам і жінкам")],
                        [("https://x.ua/c/2/", "Куртки")]):
            with self.subTest(розділи=розділи):
                self.assertEqual(стать(розділи=розділи)[0], "невідомо")

    def test_стать_з_прямих_слів_опису(self):
        стать = lambda опис, **ще: жниварка.стать_речі([], "", "Пальто", опис=опис, **ще)[0]
        self.assertEqual(стать("Пальто, чоловічий крій."), "чоловіче")
        self.assertEqual(стать("Пальто чоловічий крій", типова="жіноче"), "жіноче")
        self.assertEqual(стать("Чоловіча куртка", розділи=[("https://x.ua/zhinochi/", "")]), "жіноче")
        for опис in ("Жакет чоловічого крою", "Сорочка в чоловічому стилі", "Жіноче пальто, чоловічий крій"):
            with self.subTest(опис):
                self.assertNotEqual(стать(опис), "чоловіче")

    def test_розділ_доходить_від_обходу_до_запису(self):
        with tempfile.TemporaryDirectory(prefix="жнива-") as тека:
            корінь = "https://shop.test"
            річ = ('<div itemscope itemtype="https://schema.org/Product"><h1>Черевики шкіряні</h1><button>Купити</button></div>'
                   + "<!--" + " " * 2000 + "-->")
            крамниця = Крамниця({
                корінь + "/": (200, "", []),
                корінь + "/c/48": (200, "<h1>Взуття <span>чоловікам</span></h1>",
                                   [{"href": корінь + "/product/1", "text": "", "near": "900 грн", "img": True}]),
                корінь + "/product/1": (200, річ, {})})
            рецепт = {"домен": "shop.test", "старт": корінь + "/", "сімейство": "список", "транспорт": "браузер", "пошук": "лише розділи: /c/48"}
            а = argparse.Namespace(журнал=Path(тека), стеля=0, секунд_на_магазин=60, без_огляду=True, оновити_перелік=False,
                                   пауза=0, розділів=0, сторінок=0, усі_сторінки=False)
            жнива = виконавець.Виконавець(а)
            жнива.каталог = []
            with mock.patch.object(виконавець, "лог"):
                asyncio.run(жнива._магазин(крамниця, рецепт, asyncio.Semaphore(1)))
            (з,) = журнал_карток.прочитати(Path(тека) / "сирі" / "shop.test.jsonl")[0]
        self.assertEqual((з["записи"][0]["стать"], з["записи"][0]["стать_джерело"]), ("чоловіче", "розділ крамниці"))

    def test_слот_чоловічих_речей(self):
        """Краватка, метелик, смокінг зі штанами й вишиванка — слот лише чоловікові; жіноче й принт лишаються."""
        for назва, тіло, чекаємо in (
                ("Краватка сіра однотонна", "", "шарф"), ("Метелик синій в клітинку", "", "шарф"),
                ("Краватка-метелик чорна", "", "шарф"), ("Краватка жіноча графіт", "", None),
                ("Футболка з метеликом", "", "верх"), ("Сережки Метелик", "", "сережки"), ("Затискач для краватки", "", None),
                ("Смокінг чоловічий", "<p>У комплекті Піджак Slim fit 4 500 ₴ Штани</p>", "комплект"),
                ("Смокінг", '<div itemprop="description">Кишені штанів: дві</div>', "комплект"),
                ("Смокінг", "<p>Схожі: Піджак та штани</p>", None),
                ("Піджак-смокінг чоловічий", "<p>У комплекті Штани</p>", "верхній_шар"),
                ("Сорочка під смокінг", "", "верх"), ("Туфлі під смокінг", "", "взуття"), ("Чоловіча вишиванка", "", "верх"),
                ("Шоколадні оксфорди", "", "взуття"), ("Чорні монки", "", "взуття"), ("Поло чоловіче зелене", "", "верх"),
                ("Сорочка з тканини оксфорд", "", "верх")):
            with self.subTest(назва):
                ф = факти(тіло, назва)
                ф["url"] = "https://x.ua/product/1"
                маг = {"домен": "x.ua", "стать_типово": "чоловіче"}
                self.assertEqual(жниварка.канонічний_запис(ф, маг, "картка")["слот"], чекаємо)

    def test_назва_речі_замість_шляху_в_og_image_не_фото(self):
        def фото(адреса):
            return жниварка.факти_з_картки(
                '<meta property="og:image" content="%s"><h1>Худі чоловічий</h1>' % адреса, "https://x.com.ua/p/1")["фото"]
        self.assertEqual(фото("https://x.com.uaХуді чоловічий “Fear no one"), [])
        self.assertEqual(фото("https://x.com.ua/a/b.jpg"), ["https://x.com.ua/a/b.jpg"])

    def test_назва_з_словом_обох_мов_не_російська(self):
        self.assertEqual(жниварка.російське("Кофта FLEECE пісочний"), [])
        self.assertEqual(жниварка.російське("Укорочені брюки - Білий"), [])
        self.assertTrue(жниварка.російське("Брюки мужские чёрные"))

    def test_boys_крамниці_для_чоловіків(self):
        """Крамниця для чоловіків зве розділ «boys» — річ чоловіча; деінде «boys» і названі тут діти — дитяче."""
        розділ, адреса = [("https://x.ua/product-category/boys/suits-cat/", "Suits")], "https://x.ua/product/suit"
        for крихти, назва, типова, чекаємо in ((["BOYS"], "Suit", "чоловіче", "чоловіче"), ([], "Suit", "чоловіче", "чоловіче"),
                                               (["BOYS"], "Костюм дитячий", "чоловіче", "дитяче"),
                                               (["BOYS"], "Suit", None, "дитяче"), ([], "Suit", "жіноче", "дитяче")):
            with self.subTest((крихти, назва, типова)):
                self.assertEqual(жниварка.стать_речі(крихти, адреса, назва, типова=типова, розділи=розділ)[0], чекаємо)

    def test_вид_і_слот(self):
        слот = lambda назва: жниварка.слот_речі([], назва, "https://x.ua/p/1")[0]
        for назва, чекаємо in (("Черевики чоловічі зимові на шнурку", "взуття"), ("Ботинки на шнурках", "взуття"),
                               ("Шнурки для взуття", None), ("Кроссівки чоловічі", "взуття"),
                               ("Боксерки чоловічі зі спортивною резинкою", None), ("Труси чоловічі", None),
                               ("Берці зимові", "взуття")):
            with self.subTest(назва):
                self.assertEqual(слот(назва), чекаємо)
        self.assertEqual(жниварка._вид_речі({"назва": "Боксерки чоловічі зі спортивною резинкою", "категорія": ""})[0], None)
        self.assertEqual(жниварка._вид_речі({"назва": "Резинка для волосся", "категорія": ""})[0], "резинка")


class НаявністьВаріанта(unittest.TestCase):
    """Річ і її розміри в новому, повторному й оновленому записах."""

    def setUp(self):
        """Поля запису Ірми з повного фіду до виправлення."""
        фід = ЖНИВАРКА.parent / "джерела" / "фікстури" / "наявність_7681.xml"
        self.шапка, (self.стара,) = складальник.розібрати(фід.read_text(encoding="utf-8"))
        п = {ім: зн for ім, зн, _ in self.стара["параметри"]}
        self.факти = {"url": self.стара["адреса"], "назва": self.стара["назва"], "ціна": 5500,
                      "available": True, "наявність": п["наявність"], "розміри": п["розміри"].split(", "),
                      "розміри_в_наявності": [п["розміри_в_наявності"]], "фото": self.стара["кадри"]}

    def test_складальник_називає_суперечливий_запис(self):
        """Зі старого запису не публікуємо суперечливий XML."""
        with self.assertRaisesRegex(ValueError, self.стара["ід"]):
            складальник.скласти(self.шапка, [self.стара])

    def test_підпис_і_розмір_належать_одному_залишку(self):
        """Старий підпис не закриває доступну річ, а розмір не повертає розпроданої."""
        for доступна, стан, очікую, розміри in ((True, "нема", "є", ["39"]), (False, "нема", "нема", []),
                                                 (True, "під замовлення", "під замовлення", ["39"]),
                                                 (None, "невідомо", "невідомо", ["39"])):
            with self.subTest(доступна=доступна, стан=стан):
                факти = dict(self.факти, available=доступна, наявність=стан)
                к = жниварка.канонічний_запис(факти, {"домен": "cooshwear.com"}, "картка")
                self.assertEqual((к["available"], к["наявність"], к["розміри_в_наявності"]), (доступна, очікую, розміри))
                р = річ_каталогу.нова_річ(к, self.стара["ід"], "11", "2026-12-28")
                xml = ET.fromstring(складальник.скласти(self.шапка, [р]))
                self.assertEqual(xml.find(".//offer").get("available"), {True: "true", False: "false", None: None}[доступна])
                self.assertEqual(xml.findtext(".//param[@name='наявність']"), очікую)
                self.assertEqual(xml.findtext(".//param[@name='розміри_в_наявності']"), "39" if розміри else None)

    def test_без_нових_даних_лишився_попередній_стан(self):
        """Прочитали лише ціну. Не губимо підтвердженої наявності чи передзамовлення."""
        к = {"url": self.стара["адреса"], "назва": self.стара["назва"], "ціна": 5200}
        for є, стан in ((True, "під замовлення"), (False, "нема")):
            стара = річ_каталогу.оновити(self.стара, dict(self.факти, available=є, наявність=стан), "2026-12-28", False)
            нова = річ_каталогу.оновити(стара, к, "2026-12-29", False)
            self.assertEqual(нова["доступність"], стара["доступність"])
            self.assertEqual(річ_каталогу.параметр(нова, "наявність"), стан)
            self.assertEqual(річ_каталогу.параметр(нова, "розміри_в_наявності"), "39" if є else None)

    def test_повернулась_у_продаж_а_про_розміри_мовчить(self):
        """Давнє «усі розміри розпродано» не лишається при речі, яку знову продають: котрі розміри є, не знаємо."""
        from фід_розміри import розміри_одягу
        к = dict(self.факти, розміри=[], розміри_в_наявності=[])
        нема = річ_каталогу.оновити(self.стара, dict(к, available=False, наявність="нема"), "2026-12-29", False)
        знову = річ_каталогу.оновити(нема, dict(к, available=True, наявність="є"), "2026-12-30", False)
        мітки = [розміри_одягу({"параметри": {ім: зн for ім, зн, _ in р["параметри"]}}) for р in (нема, знову)]
        self.assertEqual([bool(м.get("розміри_нема")) for м in мітки], [True, False])
        self.assertEqual((знову["доступність"], річ_каталогу.параметр(знову, "розміри")), ("true", "36, 37, 38, 39, 40, 41"))

    def test_новіший_залишок_заступає_давні_наявні_розміри(self):
        """Розпродано. Сторінка вже без кнопок розмірів, а загальний перелік лишається для посадки."""
        к = dict(self.факти, available=False, розміри=[], розміри_в_наявності=[])
        оновлена = річ_каталогу.оновити(self.стара, к, "2026-12-29", False)
        повтор = річ_каталогу._з_повтору(self.стара, оновлена)
        for р in оновлена, повтор:
            self.assertEqual(р["доступність"], "false")
            self.assertEqual(річ_каталогу.параметр(р, "розміри"), "36, 37, 38, 39, 40, 41")
            self.assertIsNone(річ_каталогу.параметр(р, "розміри_в_наявності"))


class ПомилкиЧитача(unittest.TestCase):
    def test_наявність_речі_з_усіх_пропозицій(self):
        for стани, наявність in ((("OutOfStock", "InStock"), "є"), (("OutOfStock", "PreOrder"), "під замовлення"),
                                 (("OutOfStock", "OutOfStock"), "нема"), (("нема в наявності",), "нема")):
            with self.subTest(стани):
                дані = {"@type": "Product", "offers": [{"availability": с} for с in стани]}
                ф = факти(f'<script type="application/ld+json">{json.dumps(дані)}</script>')
                self.assertEqual((ф["наявність"], ф["available"]), (наявність, наявність != "нема"))

    def test_наявність_розмірів_із_даних_варіантів(self):
        """Кнопки без позначок: чи є розмір, кажуть дані варіантів; колір — той, чий варіант називає адреса."""
        варіанти = [{"id": і, "options": [р, к], "available": є} for і, р, к, є in (
            (1, "S", "Чорний", True), (2, "M", "Чорний", False), (3, "S", "Білий", False), (4, "M", "Білий", True))]
        def сторінка(дані, адреса):
            return жниварка.факти_з_картки(
                '<div class="p"><h1>Сукня</h1><button>Купити</button><form><input type="hidden" name="id" value="1"></form>'
                '<b>Розмір</b><div><button>S</button><button>M</button></div>'
                f'<script type="application/json">{json.dumps(дані)}</script></div>', адреса, {"блок": ".p"})["розміри_в_наявності"]
        for назва, дані, адреса, є in (
                ("колір адреси", {"variants": варіанти}, "https://x.ua/p?variant=1", ["S"]),
                ("інший колір адреси", варіанти, "https://x.ua/p?variant=4", ["M"]),
                ("без кольору в адресі", варіанти, "https://x.ua/p", ["S", "M"]),
                ("варіанти іншої речі", [dict(в, id=в["id"] + 10) for в in варіанти[:1]], "https://x.ua/p", ["S", "M"])):
            with self.subTest(назва):
                self.assertEqual(сторінка(дані, адреса), є)

    def test_залишок_розмірів_на_кольорах(self):
        """intimo: кожна кнопка має приховану підказку «немає в наявності», а залишок лежить на кольорах."""
        кнопка = ('<div class="chooser-sizes__item" data-size-id="{}"><span>{}</span><div class="chooser-sizes__tooltip">'
                  'Даного розміру немає в наявності</div></div>')
        ф = факти("<b>Виберіть розмір:</b><div>" + кнопка.format(28, "65B") + кнопка.format(29, "65C") + кнопка.format(34, "70B")
                  + """</div><div data-stock='{"28":3}'></div><div data-stock='{"34":1}'></div>""")
        self.assertEqual((ф["наявність"], ф["розміри_в_наявності"]), ("є", ["65B", "70B"]))

    def test_кожен_розмір_розпроданий_то_речі_нема(self):
        схема = '<script type="application/ld+json">{"@type": "Product", "offers": {"availability": "InStock"}}</script>'
        вибір = '<b>Розмір</b><div><button class="out-stock">S</button><button class="{}">M</button></div>'
        for назва, розмітка, наявність in (
                ("усі позначені", вибір.format("out-stock"), "нема"),
                ("один живий", вибір.format("size"), "є"),
                ("шиють на замовлення", '<b>Розмір</b><div><button data-preorder="1">S</button></div>', "є")):
            with self.subTest(назва):
                self.assertEqual(факти(схема + розмітка)["наявність"], наявність)

    def test_пошиття_в_описі_не_означає_замовлення(self):
        схема = '<script type="application/ld+json">{"@type": "Product", "offers": {"availability": "PreOrder"}}</script>'
        for слова, наявність in (("Тканина для пошиття повсякденного одягу", "є"), ("Якість пошиття на висоті", "є"),
                                 ("Індивідуальне пошиття", "під замовлення"), ("Пошиття 5-7 днів", "під замовлення"),
                                 ("Строк пошиття — два тижні", "під замовлення")):
            with self.subTest(слова):
                self.assertEqual(факти(f"{схема}<div>На складі: є</div><p>{слова}</p>")["наявність"], наявність)

    def test_інші_товари_всередині_блока(self):
        for клас in ("products_list", "buytogether-product-card", "fn_products_slide"):
            with self.subTest(клас):
                чуже = f'<div class="{клас}"><b>Розмір</b><button>XXL</button></div>'
                self.assertEqual(факти("<b>Розмір</b> <button>S</button>" + чуже)["розміри"], ["S"])

    """Помилки, знайдені доборами: половинні розміри й розміри словом, дані вибору поза блоком, нуль на складі,
    чужа валюта під виглядом гривні, вибулий розмір Woo й крамниці, чий товар без блоку рецепта не читається."""

    def test_половинний_розмір_і_розмір_словом(self):
        кнопки = "<div><p>Розмір</p><div><button>Маленький</button><button>Середній</button><button>Великий</button></div></div>"
        self.assertEqual(факти(кнопки)["розміри"], ["S", "M", "L"])
        self.assertEqual(факти("<p>Розмір</p><ul><li>Великі вишивки</li></ul>")["розміри"], [], "слово в реченні — не розмір")
        for значення, розміри in (("10-10,5", ["10-10,5"]), ("8,5 (середній)", ["8,5 (СЕРЕДНІЙ)"]), ("10,5", ["10,5"]),
                                  ("9,5, 10, 10,5", ["9,5", "10", "10,5"]), ("4,5,6", ["4", "5", "6"]),
                                  ("36,37,38", ["36", "37", "38"]), ("44, 46", ["44", "46"])):
            with self.subTest(значення):
                self.assertEqual(вибір_розміру.розміри_характеристики([["Розмір", значення]]), розміри)

    def test_дані_варіантів_поза_блоком_товару(self):
        """Порожні вузли даних поза блоком: розмір — атрибутом, наявність — `data-available`, а не `data-quantity="0"`."""
        вузли = "".join(f'<div data-id="{і}" data-list-sizes="{р}" data-available="{є}" data-quantity="0"></div>'
                        for і, (р, є) in enumerate((("S", "Y"), ("M", ""), ("L", "Y"))))
        сторінка = f'<div class="p"><h1>Гольф</h1><button>Купити</button></div><div id="offers">{вузли}</div>'
        ф = жниварка.факти_з_картки(сторінка, "https://x.ua/product/1", {"блок": ".p", "розміри": "#offers [data-list-sizes]"})
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"]), (["S", "M", "L"], ["S", "L"]))
        без = жниварка.факти_з_картки(сторінка, "https://x.ua/product/1", {"блок": ".p"})
        self.assertEqual(без["розміри"], [], "поза блоком читається лише названий рецептом")

    def test_обраний_розмір_і_нуль_на_складі(self):
        """Обраний розмір — `span` поряд із посиланнями; його склад нуль і видно лише передзамовлення."""
        def сторінка(склад, передзамовлення):
            return факти('<div><div class="x__sizes-title">Розмір</div><div><span class="x__sizes-item"><span>S</span></span>'
                         '<a class="x__sizes-item" href="/p_2"><span>M</span></a><a class="x__sizes-item" href="/p_3"><span>L</span></a>'
                         f'</div></div><form><select name="variant" class="hidden"><option data-stock="{склад}">S</option></select>'
                         f'<button class="fn_is_preorder {передзамовлення}" data-language="product_pre_order">Купити</button></form>')
        ф = сторінка(0, "")
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"], ф["наявність"]), (["S", "M", "L"], ["M", "L"], "під замовлення"))
        ф = сторінка(3, "hidden")
        self.assertEqual((ф["розміри_в_наявності"], ф["наявність"]), (["S", "M", "L"], "є"))
        self.assertEqual(сторінка(3, "")["наявність"], "є", "кнопка передзамовлення без нуля на складі нічого не каже")

    def test_розмір_під_замовлення_зі_строком(self):
        """Крамниця (airstep) ділить розміри на дві групи: ті, що є, і ті, які ще шитиме."""
        ф = факти('<div class="sizes"><div>Розмір</div><div class="g"><span>В наявності</span><button data-value="42">42</button></div>'
                  '<div class="g g--preorder"><span>Під замовлення · пошиття 2–14 днів</span>'
                  '<button class="sp-sz sp-sz--preorder" data-preorder="1">44</button></div></div>')
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"]), (["42", "44"], ["42"]))
        self.assertEqual(ф["розміри_під_замовлення"], "44: 2–14 днів")

    def test_довжина_приміткою_на_розмірі(self):
        """Крамниця (clubshoes) пише довжину поруч із розміром; пари нижче на сторінці — інші."""
        def вибір(*пари):
            return '<div class="product-size-wrapper">%s</div>' % "".join(
                f'<div class="product-size-btn"><span>{р} <small>({д}см)</small></span></div>' for р, д in пари)
        ф = факти("<div>Розмір</div>" + вибір(("42", "28"), ("46", "30.5")) + вибір(("46", "31")))
        self.assertEqual((ф["розміри"], ф["таблиця_мірок"]), (["42", "46"], "42 | 46 ; 28 см | 30.5 см"))
        self.assertIsNone(факти('<div>Розмір</div><div class="s"><button>42 <small>(2 шт)</small></button></div>')["таблиця_мірок"])

    def test_розпродана_річ_з_живою_кнопкою(self):
        """Сторінка legendaclass не каже, що краватки нема: каже лише склад Woo, тож питаємо його за № товару."""
        сторінка = ('<body class="single single-product postid-39719"><div class="p"><h1>Краватка</h1>'
                    '<span class="price">650 грн</span><button>Додати в кошик</button></div></body>')
        ф = жниварка.факти_з_картки(сторінка, "https://x.ua/product/a/", {"блок": ".p"})
        self.assertTrue(ф["наявність_лише_словами"])
        self.assertEqual(жниварка.запит_складу_woo(сторінка, "https://x.ua/product/a/"),
                         "https://x.ua/wp-json/wc/store/v1/products/39719?_fields=id,is_in_stock")
        self.assertIsNone(жниварка.запит_складу_woo(сторінка.replace("single-product", "archive"), "https://x.ua/"))
        жниварка.склад_woo(ф, {"id": 39719, "is_in_stock": True})
        self.assertEqual(ф["наявність"], "є")
        жниварка.склад_woo(ф, {"id": 39719, "is_in_stock": False})
        self.assertEqual((ф["available"], ф["наявність"]), (False, "нема"))

    def test_чужа_валюта_під_виглядом_гривні(self):
        дані = ('<script type="application/ld+json">{"@type": "Product", "name": "Кепка", "offers": '
                '{"price": "74", "priceCurrency": "UAH"}}</script>')
        for напис, валюта in (("<span>74 €</span>", "EUR"), ("<s>230 $</s> <span>$74</span>", "USD"), ("<span>74 грн</span>", "UAH"),
                              ("<span>74 грн</span> <span>≈ 74 €</span>", "UAH"), ("<span>90 €</span>", "UAH"), ("", "UAH")):
            with self.subTest(напис):
                self.assertEqual(факти(дані + напис)["валюта"], валюта)

    def test_woo_розмір_без_варіації_в_наявності(self):
        """Без рецепта кольору розмір лишається варіацією: чи є він, каже вона, а не товар."""
        товар = dict(id=1, type="variable", name="Джинси чорні", permalink="https://x.ua/product/j/", is_in_stock=True,
                     prices=dict(price="199900", currency_code="UAH", currency_minor_unit=2),
                     attributes=[dict(name="Розмір", terms=[dict(name=н, slug=с) for н, с in (("S/M", "s-m"), ("M/L", "m-l"))])],
                     variations=[dict(id=і, attributes=[dict(name="Розмір", value=с)]) for і, с in ((11, "s-m"), (12, "m-l"))])
        self.assertEqual(жниварка.woo_з_варіаціями([товар, dict(id=2, variations=[])]), [товар])
        def є(**заміни):
            ф = жниварка.факти_woo(dict(товар, **заміни), "https://x.ua/")[0]
            return ф["розміри"], ф["розміри_в_наявності"]
        варіації = [dict(ід=11, є=False), dict(ід=12, є=True)]
        self.assertEqual(є(_варіації=варіації), (["S/M", "M/L"], ["M/L"]))
        self.assertEqual(є(), (["S/M", "M/L"], ["S/M", "M/L"]), "варіації не дісталися — знаємо лише наявність товару")

    def test_рядок_рецепта_дає_назву_й_розміри_з_блоку(self):
        """k.ua, cher17 і theoriginals: без межі блоку товару читач не бачить ні назви, ні розмірів."""
        вибір = "<p>Розмір</p><div><button>M</button><button>L</button></div>"
        чуже = '<div class="related"><h2>Інші речі</h2><button>XXL</button></div>'
        for домен, тіло in (
                ("k.ua", f'<div class="product type-product"><h1>Джинси</h1>{вибір}{чуже}</div>'),
                ("cher17.com", f'<section class="product-main"><h1>Джинси</h1>{вибір}</section>'),
                ("theoriginals.com.ua", '<div class="product-info product-page"><h1>Джинси</h1><table class="specification">'
                 '<tr><td>Стан</td><td>добрий</td></tr></table><ul><li>Розмір: M | L</li></ul></div>')):
            with self.subTest(домен):
                ф = жниварка.факти_з_картки(тіло, f"https://{домен}/product/1", жниварка.рецепт_селекторів(домен))
                self.assertEqual((ф["назва"], ф["розміри"]), ("Джинси", ["M", "L"]))

    def test_рядок_рецепта_дає_межу_там_де_розмітки_товару_нема(self):
        """intimo, tm-beart і gepur: без селектора рецепта блок порожній або без вибору розміру."""
        for домен, тіло in (
                ("intimo.com.ua", '<div class="product-card intimo-module"><h1>Боді</h1><p>Розмір</p><button>M</button></div>'),
                ("tm-beart.com", '<div class="single-product-page"><h1>Боді</h1><p>Розмір</p><button>M</button></div>'),
                ("gepur.com", '<div class="styles_product-page__a"><div><div class="styles_sizes-container__b"><div class="styles_size__c">m'
                              '</div></div></div><div><h1>Боді</h1></div></div>')):
            with self.subTest(домен):
                ф = жниварка.факти_з_картки(тіло, f"https://{домен}/product/1", жниварка.рецепт_селекторів(домен))
                self.assertEqual((ф["назва"], ф["розміри"]), ("Боді", ["M"]))

    def test_розпроданий_розмір_і_вибір_у_розмітці_крамниць(self):
        плитки = "".join(f'<div class="product-size-block__row--item"><span>{р}</span></div>' for р in (36, 37))
        for назва, розмітка, усі, є in (
                ("підпис у data-title, клас на пункті",
                 '<div data-title="Оберіть розмір"><ul><li class=" disabled " data-size="30"><input type="radio" id="s0" disabled>'
                 '<label for="s0">30</label></li><li data-size="32"><input type="radio" id="s1"><label for="s1">32</label></li></ul></div>',
                 ["30", "32"], ["32"]),
                ("data-available", '<b>Розмір</b><div><label class="size-label is-out" data-available="false">36</label>'
                                   '<label class="size-label" data-available="true">38</label></div>', ["36", "38"], ["38"]),
                ("залишки магазинів під кнопкою кошика",
                 '<div class="info"><div class="box"><b>Розмір:</b><div><label><input type="radio"><big>30</big></label></div></div>'
                 '<button class="product-buy button-cart">Обрати розмір</button>'
                 '<div class="address"><span class="product-size__item"><big>30 <small>(sold out)</small></big></span></div></div>',
                 ["30"], ["30"]),
                ("плитки без кнопок", f'<div class="product-size-block"><span>Розмір:</span><div>{плитки}</div></div>',
                 ["36", "37"], ["36", "37"]),
                ("«Розмір сукні»", '<div><label>Розмір сукні</label><div><label><input type="radio" name="option-combinations[28]">'
                                   '<span class="value-name">XS/S</span></label></div></div>', ["XS/S"], ["XS/S"]),
                ("звичайні розміри поруч з індивідуальним",
                 '<div><div>Розмір:</div><ul><li><input type="radio" id="a"><label for="a">36</label></li>'
                 '<li><input type="radio" id="b"><label for="b">Індивідуальне замовлення</label></li></ul></div>', ["36"], ["36"])):
            with self.subTest(назва):
                ф = факти(розмітка)
                self.assertEqual((ф["розміри"], ф["розміри_в_наявності"]), (усі, є))

    def test_вибір_що_приїхав_частиною_react(self):
        ф = факти('<!--$?--><template id="B:0"></template><div class="заглушка"></div><!--/$--></div>'
                  '<div hidden id="S:0"><p>Розмір</p><div><button aria-pressed="true">M</button></div></div>'
                  '<script>$RC("B:0","S:0")</script><div>')
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"]), (["M"], ["M"]))

    def test_нема_обраного_розміру_не_робить_нема_всю_річ(self):
        схема = '<script type="application/ld+json">{"@type": "Product", "offers": {"availability": "OutOfStock"}}</script>'
        пункт = '<li class="input-container {}"><label><input type="radio"><span>{}</span></label></li>'
        вибір = "<div><span>Розмір</span><ul>%s</ul></div>"
        ф = факти(схема + вибір % (пункт.format("outstock", 34) + пункт.format("instock", 36)))
        self.assertEqual((ф["наявність"], ф["розміри_в_наявності"]), ("є", ["36"]))
        ф = факти(схема + вибір % пункт.format("instock", 36))
        self.assertEqual((ф["наявність"], ф["розміри_в_наявності"]), ("нема", []), "жоден розмір не позначено відсутнім")

    def test_варіація_яку_ще_шитимуть(self):
        def дані(*стани):
            шиють = '<p class="stock available-on-backorder">Нам знадобиться два робочі дні, щоб пошити</p>'
            варіанти = [{"attributes": {"attribute_pa_size": р}, "is_in_stock": True, "availability_html": шиють if шити else ""}
                        for р, шити in стани]
            return (f'<input type="hidden" class="wc-product-variations-data" value="{html.escape(json.dumps(варіанти))}">'
                    + кнопки("attribute_pa_size", {р: р.upper() for р, _ in стани}))
        for стани, наявність, є, шиють in ((("s", True), ("l", False)), "є", ["L"], "S: два робочі дні"), \
                                          ((("s", True), ("l", True)), "під замовлення", [], "S, L: два робочі дні"):
            with self.subTest(наявність):
                ф = факти(дані(*стани))
                self.assertEqual((ф["наявність"], ф["розміри"], ф["розміри_в_наявності"], ф["розміри_під_замовлення"]),
                                 (наявність, ["S", "L"], є, шиють))

    def test_склад_варіантів_у_скрипті_сторінки(self):
        def сторінка(*кількості):
            дані = {"variants": [{"pairs": {"1": в, "2": к}, "quantity": н} for в, к, н in кількості],
                    "stockTexts": {"preorder": "Пошиття 5-7 діб"}}
            вибір = "".join(f'<label><input type="radio" data-option-id="1" data-option-value-id="{в}" data-value-label="{р}"><span>{р}</span>'
                            '</label>' for в, р in ((139, "XS"), (140, "S"), (9, "Індивідуальне пошиття")))
            return факти(f'<div><span>Розмір</span><div>{вибір}</div></div><script>window.UI = {json.dumps(дані, separators=(",", ":"))};</script>')
        ф = сторінка((139, 1, 1), (139, 2, 0), (140, 1, 0))
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"], ф["розміри_під_замовлення"]), (["XS", "S"], ["XS"], "S: 5-7 діб"))
        ф = сторінка((139, 1, 0), (140, 1, 0))
        self.assertEqual((ф["наявність"], ф["розміри_в_наявності"]), ("під замовлення", []))

    def test_стан_усієї_речі_зі_слів_крамниці(self):
        схема = '<script type="application/ld+json">{"@type": "Product", "offers": {"availability": "PreOrder"}}</script>'
        порожній = ('<div class="form-group required"><label for="o">Розмір</label><select id="o"><option value=""> --- Оберіть --- </option>'
                    '</select></div><table><tr><th>Розмір</th><td>S | M | L</td></tr></table>')
        for назва, розмітка, наявність in (
                ("обгортка out_product", '<div class="fn_variants"><div class="out_product"><span>Немає в наявності</span></div></div>', "нема"),
                ("обов'язковий вибір порожній", порожній, "нема"),
                ("вибір ще заповнить скрипт", порожній.replace(' required"', '"'), "є"),
                ("лише індивідуальне замовлення", '<div><div>Розмір:</div><ul><li><input type="radio" id="a"><label for="a">'
                                                  'Індивідуальне замовлення</label></li></ul></div>', "під замовлення"),
                ("PreOrder лише в схемі", схема + "<div>На складі: <span> є </span></div>", "є"),
                ("PreOrder і слова крамниці", схема + "<div>На складі: є</div><p>Шиємо під замовлення</p>", "під замовлення")):
            with self.subTest(назва):
                self.assertEqual(факти(розмітка)["наявність"], наявність)

    def test_розміри_супутніх_товарів_не_беруться(self):
        плитка = ('<div class="product-small"><div class="variations_form" data-product_id="2"><div>Розмір</div><button>M-L</button>'
                  '</div></div>')
        ф = факти(f'<div class="up-sells upsells products">{плитка}</div>')
        self.assertEqual(ф["розміри"], [])

    def test_картинка_таблиці_розмірів_за_кнопкою_чи_вікном(self):
        for розмітка in ('<div class="open-popup-size" data-size="/t.webp">Розмірна таблиця</div>',
                         '<button class="product__sizes-table" href="/t.webp">Таблиця розмірів</button>',
                         '<div id="sizesTableModal"><img src="/t.webp"></div>', '<div class="size-tab"><img src="/t.webp"></div>'):
            with self.subTest(розмітка):
                self.assertEqual(факти(розмітка)["розмірна_сітка_фото"], "https://x.ua/t.webp")
        self.assertIsNone(факти('<div id="sizesTableModal">Скоро тут буде таблиця розмірів</div>')["розмірна_сітка_фото"])


class КольориТовару(unittest.TestCase):
    """Колір, що продається окремо, — окрема річ зі своїм сталим ід і доказом, чий на ній кадр."""

    def звести(self, домен, старі, товар, стан="картка", дочитано=True, ще=(), дозволені=None):
        """Товар крамниці (і `ще` — її інші сторінки) → речі каталогу за кольором і лічба."""
        рядки = [{"url": "https://%s/products/%s" % (домен, т["handle"] if ще else "midi"), "дата": "2026-12-21", "стан": стан,
                  "картка": {"сире_json": т}} for т in (товар, *ще)]
        магазин = {"домен": домен, "мова": "укр", "стать_типово": "жіноче"}
        середа = жнива_каталог.Середа({домен: магазин}, {"сукня": "1"}, {р["ід"] for р in старі}, дозволені=дозволені)
        речі, лічба = жнива_каталог.звести_крамницю(домен, рядки, дочитано, старі, середа)
        return {річ_каталогу.параметр(р, "Колір"): р for р in речі}, лічба

    def докази(self, речі):
        """Скільки речей дійшли до фіду з доказом, що їхній кадр — їхнього кольору."""
        with tempfile.TemporaryDirectory() as тека:
            шлях = Path(тека) / "каталог.xml"
            шлях.write_text(складальник.скласти(ШАПКА, list(речі.values())), encoding="utf-8")
            офери = фід_розбір.читати_yml(str(шлях))[0]
        збагачення = {о["id"]: {"фото": о["фото"][0]} for о in офери}
        виміри = {о["фото"][0]: [200, 1, 1, "image/jpeg", str(і) * 64] for і, о in enumerate(офери, 1)}
        факти = власник_кадру.факти(офери, збагачення, виміри)
        return [фід_власник_кадру.запис(о, збагачення[о["id"]], факти=факти)["варіант"] != "невідомо" for о in офери]

    def test_кадри_розмітки_йдуть_у_порядку_крамниці(self):
        """Першим лишається кадр, який крамниця ставить головним, а не останній із розмітки (носок чобота)."""
        html = '''<script type="application/ld+json">{"@type":"Product","name":"Чоботи",
              "image":["https://shop.test/ціла.jpg",{"url":"https://shop.test/збоку.jpg"},"https://shop.test/носок.jpg"]}</script>
            <div class="product"><h1>Чоботи</h1></div>'''
        for галерея in ([], ["https://shop.test/збоку.jpg"]):
            кадри = виконавець.картка_з_dom('https://shop.test/product/1', html, {"imgs": галерея})['фото']
            решта = [x for x in ("https://shop.test/збоку.jpg", "https://shop.test/носок.jpg") if x not in галерея]
            self.assertEqual(кадри, ["https://shop.test/ціла.jpg", *решта, *галерея])

    def test_зайва_новинка_не_заступає_наявної_речі(self):
        """Друга сторінка того самого товару понад межу новинок лишає в каталозі річ, яка там була."""
        def товар(сторінка, *кадри):
            т = shopify("Чорний")
            return dict(т, id=len(сторінка), handle=сторінка, images=[dict(т["images"][0], src=к) for к in кадри])
        перед, збоку = "https://cdn.shop.test/files/1.jpg", "https://cdn.shop.test/files/2.jpg"
        перша, друга = товар("midi", перед, збоку), товар("midi-copy", збоку, перед)
        друга["variants"] = [dict(в, price="1900.00") for в in друга["variants"]]
        стара = list(self.звести("wearme.ua", [], перша)[0].values())
        без_межі = self.звести("wearme.ua", стара, перша, ще=[друга])[0]
        self.assertNotEqual(без_межі["Чорний"]["ід"], стара[0]["ід"], "дешевша сторінка заступає річ без запису")
        у_межі, лічба = self.звести("wearme.ua", стара, перша, ще=[друга], дозволені=frozenset())
        self.assertEqual((list(у_межі.values()), лічба["нове"], лічба["новинок не додано"]), (стара, 0, 1))

    def test_ід_тримається_кольору_коли_крамниця_міняє_фото_й_порядок(self):
        """Інше перше фото, ціна й порядок кольорів не пересувають ід; прибраний колір зникає, доданий — нова річ."""
        до, лічба = self.звести("wearme.ua", [], shopify("Чорний", "Білий"))
        self.assertEqual((лічба["нове"], self.докази(до)), (2, [True, True]))
        товар = shopify("Білий", "Чорний", ціна="1900.00")
        нове_фото = "https://cdn.shop.test/files/new.jpg"
        товар["images"].insert(0, dict(src=нове_фото, position=0, variant_ids=[hash_ід("Чорний")]))
        після, лічба = self.звести("wearme.ua", list(до.values()), товар)
        self.assertEqual({к: р["ід"] for к, р in після.items()}, {к: р["ід"] for к, р in до.items()})
        self.assertEqual((після["Чорний"]["кадри"][0], після["Чорний"]["ціна"], лічба["змінене"]), (нове_фото, "1900", 2))
        далі, лічба = self.звести("wearme.ua", list(після.values()), shopify("Чорний", "Синій"))
        self.assertEqual((set(далі), лічба["нове"], лічба["зникле"]), ({"Чорний", "Синій"}, 1, 1))
        self.assertEqual(далі["Чорний"]["ід"], до["Чорний"]["ід"])
        self.assertNotIn(далі["Синій"]["ід"], {р["ід"] for р in до.values()})

    def test_тканина_опцією_варіанта_стає_складом_нової_й_наявної_речі(self):
        """wearme: «Material» — «Штучний шовк», а каталог казав, що складу крамниця не дає."""
        без_опції = shopify("Чорний")
        до, _ = self.звести("wearme.ua", [], без_опції)
        self.assertIsNone(річ_каталогу.параметр(до["Чорний"], "склад"))
        товар = shopify("Чорний", "Білий")
        товар["options"].append(dict(name="Material", position=2, values=["Штучний шовк"]))
        for варіація in товар["variants"]:
            варіація["option2"] = "Штучний шовк"
        після, _ = self.звести("wearme.ua", list(до.values()), товар)
        self.assertEqual(після["Чорний"]["ід"], до["Чорний"]["ід"])
        for річ in після.values():
            self.assertEqual([річ_каталогу.параметр(річ, ім) for ім in ("склад", "склад_джерело", "склад_непевний")],
                             ["Штучний шовк", "shopify:options", "нема_відсотків"])

    def test_кольори_одного_товару_одна_модель_хоч_артикул_у_кожного_свій(self):
        """pitaya: рецепта крамниці нема, sku в кожного кольору свій — 279 товарів розходились на різні моделі."""
        товар = shopify("Чорний", "Білий")
        for в in товар["variants"]:
            в["sku"] = "sku-%d" % в["id"]
        for домен in ("pitaya.ua", "wearme.ua"):
            речі, _ = self.звести(домен, [], товар)
            self.assertEqual([р["артикул"] for р in речі.values()], ["7", "7"])

    def test_перейменований_колір_та_сама_річ(self):
        """nyni 24.12: «White» став «Milk» з тими самими фото й новою варіацією — ід лишається, слово нове."""
        def товар(*кольори, спільний=None):
            т = shopify(*кольори)
            for к in т["images"]:
                к["src"] = спільний or к["src"].replace(кадр("Milk"), кадр("White"))
            return т

        до, _ = self.звести("wearme.ua", [], shopify("White", "Чорний"))
        після, лічба = self.звести("wearme.ua", list(до.values()), товар("Milk", "Чорний"))
        self.assertEqual({к: р["ід"] for к, р in після.items()}, {"Milk": до["White"]["ід"], "Чорний": до["Чорний"]["ід"]})
        self.assertEqual((лічба["нове"], лічба["зникле"], лічба["змінено: колір"]), (0, 0, 1))

        один = "https://cdn.shop.test/files/усі.jpg"
        до, _ = self.звести("wearme.ua", [], товар("White", "Чорний", спільний=один))
        _, лічба = self.звести("wearme.ua", list(до.values()), товар("Milk", "Чорний", спільний=один))
        self.assertEqual((лічба["нове"], лічба["зникле"]), (1, 1), "спільний кадр кількох кольорів — не доказ")

    def test_woo_без_варіацій_нічого_не_міняє(self):
        """Варіації дістались — дві речі з доказом кадру; не дістались — кольори лишаються, як були."""
        до, _ = self.звести("sunwin-store.com", [], woo("Чорний", "Білий"))
        self.assertEqual((set(до), self.докази(до)), ({"Чорний", "Білий"}, [True, True]))
        без = {к: з for к, з in woo("Чорний").items() if к != "_варіації"}
        після, лічба = self.звести("sunwin-store.com", list(до.values()), без)
        self.assertEqual((після, лічба["варіації_не_дісталися"]), (до, 1))

    def test_колір_без_фото_й_картка_нижче_порогу_речами_не_стають(self):
        """Варіант без фото — не річ; картка нижче порогу інформації оновлює свою річ, але нової не дає."""
        товар = shopify("Чорний", "Білий")
        товар["images"].pop()
        речі, _ = self.звести("wearme.ua", [], товар)
        self.assertEqual(set(речі), {"Чорний"})
        self.assertEqual(self.звести("wearme.ua", [], shopify("Чорний"), стан="нижче_порогу")[0], {})
        зміна, _ = self.звести("wearme.ua", list(речі.values()), shopify("Чорний", ціна="1500.00"), стан="нижче_порогу")
        self.assertEqual(зміна["Чорний"]["ціна"], "1500")

    def test_колір_без_свого_фото_несе_кадри_без_господаря(self):
        """Галерея, у якій крамниця не каже, чий кадр, лишається в речі без фото; дала крамниця фото кольору — зникає."""
        без = "кадри_без_господаря"
        товар = shopify("Чорний", "Білий", "Синій")
        for знімок in товар["images"][1:]:
            знімок["variant_ids"] = []
        речі, _ = self.звести("wearme.ua", [], товар)
        нічиї = " ".join(кадр(к) for к in ("Білий", "Синій"))
        self.assertEqual({к: (р["кадри"], річ_каталогу.параметр(р, без)) for к, р in речі.items()},
                         {"Чорний": ([кадр("Чорний")], None), "Білий": ([], нічиї), "Синій": ([], нічиї)})
        речі, _ = self.звести("wearme.ua", list(речі.values()), shopify("Чорний", "Білий", "Синій"))
        self.assertEqual((речі["Білий"]["кадри"], річ_каталогу.параметр(речі["Білий"], без)), ([кадр("Білий")], None))

        товар = woo("Чорний", "Білий")
        for варіація in товар["_варіації"]:
            варіація["кадри"] = [кадр("товар")]
        речі, _ = self.звести("sunwin-store.com", [], товар)
        self.assertEqual({(tuple(р["кадри"]), річ_каталогу.параметр(р, без)) for р in речі.values()}, {((), кадр("товар"))})

    def test_рукавички_колготки_й_гольфи_мають_своє_місце(self):
        """Рукавички — річ образу; у розділі колготок і шкарпеток «гольфи» й «комплект з 2 пар» — не верх і не костюм."""
        ноги = ("Головна", "Шкарпетки", "Жіночі шкарпетки")
        for крихти, назва, слот in (((), "Рукавиці ангорові", "рукавички"), ((), "Мітенки з мохеру", "рукавички"),
                                    ((), "Cotton gloves – Milk", "рукавички"), ((), "Піжама з рукавичками", None),
                                    (ноги, "Гольфи в рубчик", "шкарпетки"), (ноги, "Капронові гольфи комплект з 2 пар", "шкарпетки"),
                                    (("Верх", "Гольфи"), "Гольф у рубчик", "верх"), (("Шкарпетки та білизна",), "Боді", "верх"),
                                    (("Колготки",), "Колготки з ажурними трусиками", "колготи"),
                                    (("Колготки",), "Бавовняні легінси", "низ"), (("Панчохи",), "Пояс для панчіх", "пояс")):
            with self.subTest(назва):
                self.assertEqual(жниварка.слот_речі([*крихти, назва], назва, "https://x.ua/" + назва.lower().replace(" ", "-"))[0], слот)

    def test_колготки_доходять_до_каталогу_без_власного_розділу(self):
        """У файлі каталогу розділу колготок нема: річ стає «без розділу», а місце, щільність і колір має свої."""
        розділи = річ_каталогу.категорії_слотів({"1": "сукня", "11": "без розділу"}, [])
        товар = dict(shopify("Чорний"), title="Колготки матові 60 den", product_type="Колготки")
        рядок = {"url": "https://wearme.ua/products/midi", "дата": "2026-12-21", "стан": "картка", "картка": {"сире_json": товар}}
        середа = жнива_каталог.Середа({"wearme.ua": {"домен": "wearme.ua", "мова": "укр", "стать_типово": "жіноче"}}, розділи, set())
        (річ,), _ = жнива_каталог.звести_крамницю("wearme.ua", [рядок], True, [], середа)
        self.assertEqual((річ["назва"], річ["категорія"]), ("Колготки матові 60 den", "11"))
        self.assertEqual([річ_каталогу.параметр(річ, п) for п in ("слот", "Колір")], ["колготи", "Чорний"])

    def test_та_сама_річ_двічі_лишається_одна(self):
        """Лишається річ із записом, без записів — старша; у «зникло забагато» дублі не йдуть; різні варіації — різні речі."""
        до, _ = self.звести("wearme.ua", [], shopify("Чорний", "Білий"))
        стара, біла = (dict(до[к], адреса=до[к]["адреса"].split("?")[0], параметри=[п for п in до[к]["параметри"] if п[0] != "власник_кадру"])
                       for к in ("Чорний", "Білий"))
        записана = dict(до["Чорний"], ід="ж-записана", ціна="1")
        for записані, ід in ((set(), стара["ід"]), ({"ж-записана"}, "ж-записана"), ({"ж-записана", стара["ід"]}, стара["ід"])):
            речі, скільки = річ_каталогу.розібрати_дублі([стара, біла, записана], записані)
            self.assertEqual(({р["ід"] for р in речі}, скільки), ({ід, біла["ід"]}, 1))
        речі, лічба = self.звести("wearme.ua", [стара, біла] + [dict(записана, ід="ж-%d" % і) for і in range(9)], shopify("Чорний", "Білий"))
        self.assertEqual(({р["ід"] for р in речі.values()}, лічба["дублі"], лічба["зникле"]), ({стара["ід"], біла["ід"]}, 9, 0))
        self.assertEqual((речі["Чорний"]["ціна"], лічба["неправдоподібно_зникло"]), ("2100", 0))
        інша = dict(записана, адреса=стара["адреса"] + "?variant=5", параметри=стара["параметри"])
        self.assertEqual(річ_каталогу.розібрати_дублі([до["Чорний"], інша], set())[1], 0)

    def test_сторінка_двома_мовами_одна_річ(self):
        """Лишається річ із записом з українською адресою, кольором і свіжою ціною; інший знімок — інша річ, значок — не знімок."""
        зразок = self.звести("wearme.ua", [], shopify("Чорний"))[0]["Чорний"]

        def річ(ід, шлях, колір, кадр, день="2026-12-01", ціна="97"):
            інші = [п for п in зразок["параметри"] if п[0] not in ("Колір", "власник_кадру", "знято", "id_магазину")]
            return dict(зразок, ід=ід, адреса="https://wearme.ua" + шлях, ціна=ціна, кадри=[кадр],
                        параметри=інші + [["знято", день, "с"]] + ([["Колір", колір, "с"]] if колір else []))

        значок, сітка = "https://wearme.ua/icon.webp", "https://wearme.ua/image/cache/%s-700x500.%s"
        рос = річ("ж-рос", "/midi", "молочный", сітка % ("a", "jpg"))
        укр = річ("ж-укр", "/ua/midi", "молочний", сітка % ("webp/a", "webp"), "2026-12-20", "4300")
        for речі in ([рос, укр], [укр, рос]):
            (одна,), скільки = річ_каталогу.розібрати_дублі(речі, {"ж-рос"})
            self.assertEqual((одна["ід"], одна["адреса"], річ_каталогу.параметр(одна, "Колір"), одна["ціна"], скільки),
                             ("ж-рос", укр["адреса"], "молочний", "4300", 1))
        self.assertEqual(річ_каталогу.розібрати_дублі([рос, dict(укр, кадри=[сітка % ("b", "jpg")])], set())[1], 0)
        зі_значком = [річ("ж-%d" % і, "/p%d" % (і // 2), колір, значок) for і, колір in enumerate(["білий", "чорний"] * 4)]
        self.assertEqual(річ_каталогу.розібрати_дублі(зі_значком, set())[1], 0)

    def test_товар_на_двох_сторінках_одна_річ_із_нинішньою_ціною(self):
        """Розмір окремою адресою чи копія в розпродажі — та сама річ; інший колір, інший знімок, інша назва — інша."""
        зразок = self.звести("wearme.ua", [], shopify("Чорний"))[0]["Чорний"]
        спільні = [п for п in зразок["параметри"] if п[0] not in ("Колір", "власник_кадру", "знято", "id_магазину")]

        def річ(ід, шлях, ціна, кадри, день="2026-12-01", колір="чорний", **інше):
            параметри = спільні + [["знято", день, "с"], ["Колір", колір, "с"]]
            return dict(зразок, ід=ід, адреса="https://wearme.ua" + шлях, ціна=ціна, параметри=параметри, **інше,
                        кадри=["https://wearme.ua/%s.jpg" % к for к in кадри])

        стара = річ("ж-1", "/flux", "4784", "аб", "2026-09-07")
        нова = річ("ж-2", "/flux/7447", "5980", "ба")
        for записані, ід in (({"ж-1", "ж-2"}, "ж-2"), ({"ж-1"}, "ж-1"), (set(), "ж-2")):
            for речі in ([стара, нова], [нова, стара]):
                (одна,), скільки = річ_каталогу.розібрати_дублі(речі, записані)
                self.assertEqual((одна["ід"], одна["ціна"], одна["адреса"], скільки), (ід, "5980", нова["адреса"], 1))
        for копія, ціна in ((річ("ж-3", "/flux-copy", "2600", "ба"), "2600"), (річ("ж-3", "/flux-copy", "0", "ба"), "5980"),
                            (річ("ж-3", "/flux-copy", "2600", "ба", доступність="false"), "5980")):
            self.assertEqual([р["ціна"] for р in річ_каталогу.розібрати_дублі([стара, нова, копія], set())[0]], [ціна])
        for інша in (річ("ж-4", "/a", "1", "аб", колір="білий"), річ("ж-4", "/a", "1", "вб"), річ("ж-4", "/a", "1", "аб", назва="Топ")):
            self.assertEqual(річ_каталогу.розібрати_дублі([нова, інша], set())[1], 0)

    def test_крамниця_де_зникло_забагато_лишається_як_була(self):
        """Дочитана крамниця, що враз прибрала вісім сторінок із десяти, радше змінила сайт."""
        зразок = ЗАПИСАНЕ["каталог"][0]
        старі = [dict(зразок, ід="ж-%05d" % і, адреса="https://sezone.ua/%d/" % і) for і in range(10)]
        for прибрано, лишилось in ((8, 10), (2, 8)):
            рядки = [{"url": р["адреса"], "дата": "2026-12-21", "стан": "зникла"} for р in старі[:прибрано]]
            речі, лічба = жнива_каталог.звести_крамницю("sezone.ua", рядки, True, старі, жнива_каталог.Середа({}, {}, set()))
            self.assertEqual((len(речі), лічба["неправдоподібно_зникло"]), (лишилось, 8 if лишилось == 10 else 0))


class ПередКомітом(unittest.TestCase):
    """Кадри, що не відкрились, пробуються знову; хибний каталог до коміту не доходить."""

    def test_кадр_що_не_відкрився_пробується_знову(self):
        """Нові адреси — першими, невдалі — за ними, виміряні не чіпаються; знову невдалий лишає свій запис."""
        добрий = [200, "jpeg", 600, 800, "a" * 64, "1", "1", 9, "2026-12-14"]
        збій = ["мережа", "", 0, 0, "", "", "", 0, "2026-12-14"]
        кадри, запити = {"є": добрий, "відкриється": збій, "мертвий": збій}, []

        def пройти(адреси, кадри, **_):
            запити.extend(адреси)
            кадри.update({u: ["мережа", "", 0, 0, "", "", "", 0, "2026-12-21"] if u == "мертвий" else добрий for u in адреси})
            return len(адреси)

        with mock.patch.multiple(кадри_маніфест, читати=lambda: кадри, пройти=пройти, стан_кадру=lambda u: "є"):
            після = зведення.зняти_кадри([dict(ЗАПИСАНЕ["каталог"][0], ід=str(n), кадри=к) for n, к in enumerate((["мертвий", "є"], ["відкриється", "новий"]))], 60)
        self.assertEqual(запити, ["новий", "відкриється", "мертвий"])
        self.assertEqual(після, {"є": добрий, "відкриється": добрий, "новий": добрий, "мертвий": збій})

    def test_прибраний_крамницею_знімок_не_лишається_живим(self):
        """Крамниці кажуть «нема» по-різному: 404, 403, своя сторінка. Перший живий кадр стає головним, а відмова
        через частоту, обрив і крамниця, що відмовляє на все, живого фото не хоронять."""
        добрий = [200, "jpeg", 600, 800, "a" * 64, "1" * 64, "1" * 16, 9, "2026-12-14"]
        сторінка = [200, "html", 0, 0, "h" * 64, "", "", 7, "2026-12-28"]

        def відмова(код):
            return [код, "", 0, 0, "", "", "", 0, "2026-12-28"]

        # У першої речі крамниці нема першого фото; крамниця «е» відмовляє на все.
        нема = {"а": відмова(404), "б": відмова(403), "в": сторінка, "ґ": відмова(429), "д": відмова("мережа"), "е": відмова(403)}
        адреси = ["https://%s.test/%d/%d.jpg" % (х, р, n) for х in нема for р in (1, 2) for n in (1, 2)]
        є = {u: [*добрий[:4], u, u[-5] * 64, *добрий[6:]] for u in адреси}
        кадри = dict(є)
        речі = [dict(ЗАПИСАНЕ["каталог"][0], ід=х + р, кадри=[u for u in адреси if "//%s.test/%s/" % (х, р) in u]) for х in нема for р in "12"]

        def зняти(u):
            х = u.split("//")[1][0]
            return нема[х] if х == "е" or u.endswith("/1/1.jpg") else є[u]

        def заголовки(u):
            код, тип, *_ = зняти(u)
            return код if isinstance(код, int) else None, "text/html" if тип == "html" else "image/" + тип

        with mock.patch.multiple(кадри_маніфест, читати=lambda: кадри, писати=mock.DEFAULT, ІНТЕРВАЛ_ХОСТА=0,
                                 _заголовки=заголовки, зняти=зняти):
            for тиждень in (1, 2):
                галереї = кадри_маніфест.рішення(речі, зведення.зняти_кадри(речі, 60))[0]
                self.assertEqual([ід for ід, г in галереї.items() if len(г) == 1], ["а1", "б1", "в1"], "тиждень %d" % тиждень)
                self.assertTrue(all(галереї[ід][0].endswith("/2.jpg") for ід in ("а1", "б1", "в1")))

    def test_питають_і_фото_що_на_картці(self):
        """Запис назвав річ на другому фото, і саме його бачить жінка: прибрала крамниця його — видно й тоді, коли перше живе."""
        добрий = [200, "jpeg", 600, 800, "a" * 64, "1" * 64, "1" * 16, 9, "2026-12-14"]
        кадри = {"https://а.test/%d.jpg" % n: [*добрий[:4], str(n) * 64, str(n) * 64, *добрий[6:]] for n in (1, 2, 3)}
        речі = [dict(ЗАПИСАНЕ["каталог"][0], ід="а", кадри=list(кадри))]
        нема = [404, "", 0, 0, "", "", "", 0, "2026-12-28"]
        with mock.patch.multiple(кадри_маніфест, читати=lambda: кадри, ІНТЕРВАЛ_ХОСТА=0,
                                 _заголовки=lambda u: (404, "") if "/2" in u else (200, "image/jpeg"),
                                 зняти=lambda u: нема if "/2" in u else кадри[u]), \
                mock.patch.object(зведення.записи_таблиці, "записи", lambda: {"а@а.test": {}}), \
                mock.patch.object(зведення.записи_таблиці, "свої_фото", lambda запис, г: [u for u in г if "/1" not in u]):
            після = зведення.зняти_кадри(речі, 60)
        self.assertEqual(кадри_маніфест.рішення(речі, після)[0]["а"], ["https://а.test/1.jpg", "https://а.test/3.jpg"])

    def test_плитка_списку_фото_речі_не_стає(self):
        """Старий збирач узяв зі сторінки sezone.ua плитки чужих речей: такого кадру річ не несе, свій повний — несе."""
        плитка, повне = "https://sezone.ua/content/images/5/73x110l80nn0/8.webp", "https://sezone.ua/content/images/2/833x1250l95mc0/7.webp"
        кадри = {плитка: [200, "webp", 73, 109, "a" * 64, "1" * 64, "1" * 16, 9, "2026-12-14"],
                 повне: [200, "webp", 833, 1250, "b" * 64, "2" * 64, "2" * 16, 9, "2026-12-14"]}
        речі = [dict(ЗАПИСАНЕ["каталог"][0], ід="з плиток", кадри=[плитка]), dict(ЗАПИСАНЕ["каталог"][0], ід="обидва", кадри=[плитка, повне])]
        після, лічба = кадри_маніфест.рішення(речі, кадри)
        self.assertEqual((після, лічба["мініатюр"], лічба["записів із самих мініатюр"]), ({"з плиток": [], "обидва": [повне]}, 2, 1))

    def test_найбільший_розмір_того_самого_знімка_andretan(self):
        """Крамниця дає кожен ракурс двома розмірами: у вісім місць галереї йдуть вісім ракурсів, а не чотири двічі."""
        адреси = ["https://andretan.ua/files/products/43045_brown_%d.%s.jpg" % (n, р) for n in (1, 2) for р in ("1024x1150", "2000x2000w")]
        self.assertEqual(жниварка._найбільший_на_кадр(адреси), адреси[1::2])
        # За цим іменем річ із плиткою замість фото знаходить свою сторінку.
        self.assertEqual({фід_фото.файл_фото(а) for а in адреси[:2]}, {"files/products/43045_brown_1.jpg"})

    def test_давні_дані_показу_поступаються_свіжому_фото(self):
        """Жнива дали фото, що відкрилось, — давня адреса й «жодне не відкрилось» знято; без нового фото лишаються."""
        добрий = [200, "webp", 833, 1250, "b" * 64, "2" * 64, "2" * 16, 9, "2026-12-28"]
        зразок = dict(ЗАПИСАНЕ["каталог"][0], параметри=[["магазин", "sezone.ua", "с"]])
        прочитана = dict(зразок, ід="ж-1", кадри=["нове"], параметри=[*зразок["параметри"], ["фото_джерело", "json-ld", "с"]])
        речі = [прочитана, dict(прочитана, ід="ж-2", кадри=["нема"]), dict(зразок, ід="ж-3", кадри=["нове"])]
        ключі = ["ж-%d@sezone.ua" % n for n in (1, 2, 3, 4)]                # четвертої в каталозі вже нема
        показ = {"сторінка": {"а": 1}, "адреси": {к: ["давнє"] for к in ключі}, "без_показу": {к: "no_photo_none_opened" for к in ключі}}
        with tempfile.TemporaryDirectory() as тека, mock.patch.object(зведення, "ДЖЕРЕЛА", Path(тека)):
            шлях = Path(тека) / "каталог_показ.json.gz"
            шлях.write_bytes(gzip.compress(json.dumps(показ).encode()))
            зведення.оновити_показ(речі, {"нове": добрий, "нема": ["мережа", "", 0, 0, "", "", "", 0, "2026-12-28"]})
            стало = json.loads(gzip.decompress(шлях.read_bytes()))
        self.assertEqual((стало["сторінка"], *(sorted(стало[к]) for к in ("адреси", "без_показу"))), ({"а": 1}, ключі[1:3], ключі[1:3]))

    def test_хибний_каталог_спиняє_запуск_до_коміту(self):
        """Складений каталог приймається; загублена річ, від’ємна ціна, чужий розділ, повтор ід чи зламаний XML — ні."""
        річ = dict(ЗАПИСАНЕ["каталог"][0], категорія="2")
        зведення.перевірити([річ], складальник.скласти(ШАПКА, [річ]))
        for речі in ([dict(річ, ціна="-1")], [dict(річ, категорія="99")], [dict(річ, назва="")], [річ, річ]):
            with self.assertRaisesRegex(ValueError, "каталог не прийнято"):
                зведення.перевірити(речі, складальник.скласти(ШАПКА, речі))
        with self.assertRaisesRegex(ValueError, "не ті речі"):
            зведення.перевірити([річ], складальник.скласти(ШАПКА, []))
        with self.assertRaises(ET.ParseError):
            зведення.перевірити([річ], складальник.скласти(ШАПКА, [річ])[:-9])

    def test_чоловічі_записи_лежать_окремо_без_дублів_і_з_тими_самими_ід(self):
        """Зі списку карток у чоловічий файл ідуть лише нові чоловічі; довший список дописує нові, наявних не міняє."""
        def картка(слаг, назва, розділ="Чоловікам", є=True):
            факти = {"url": "https://x.com.ua/%s/" % слаг, "назва": назва, "крихти": [розділ, "Футболки"], "ціна": 500.0,
                     "валюта": "UAH", "фото": ["https://x.com.ua/%s.jpg" % слаг], "available": є}
            return жниварка.канонічний_запис(факти, {"домен": "x.com.ua"}, "картка")
        давня = картка("stara", "Футболка Basic біла")
        нова = картка("nova", "Футболка Sport чорна")
        список = [нова, картка("zhinocha", "Футболка Lady біла", "Жінкам"), давня,
                  dict(нова, url="https://www.x.com.ua/ua/nova")]
        with tempfile.TemporaryDirectory() as тека:
            основний, файл = str(Path(тека) / "основний.jsonl.gz"), str(Path(тека) / "чоловічі.jsonl.gz")
            складальник.писати_записи({"схема": "v1", **ШАПКА}, [річ_каталогу.нова_річ(давня, "ж-1", "2", "2026-12-27")],
                                      основний)
            self.assertEqual(чоловічі_записи.читати(файл), [])
            Path(файл).touch()
            self.assertEqual(чоловічі_записи.читати(файл), [])
            Path(файл).unlink()
            перші, лічба = чоловічі_записи.додати(список, файл, основний)
            self.assertEqual([р["адреса"] for р in перші], [нова["url"]])
            self.assertEqual((лічба["не взято: стать: жіноче"], лічба["не взято: адреса вже є"]), (1, 2))
            байти = Path(файл).read_bytes()
            чоловічі_записи.додати(список, файл, основний)
            self.assertEqual(Path(файл).read_bytes(), байти)
            другі, лічба = чоловічі_записи.додати(список + [картка("shche", "Футболка Street сіра")], файл, основний)
            self.assertEqual((другі[0], лічба["додано"], len(чоловічі_записи.читати(файл))), (перші[0], 1, 2))
            # назва з самих слів розділу не відсіює речі, яку справді продають; плитку без наявності й розмірів — відсіює
            _, лічба = чоловічі_записи.додати([картка("dzhemper", "Джемпер чоловічий"),
                                               картка("plytka", "Светр чоловічий", є=None),
                                               dict(картка("nyasno", "Кардиган чоловічий", є=None),
                                                    наявність="невідомо (канал магазину бреше)")], файл, основний)
            self.assertEqual((лічба["додано"], лічба["не взято: назва розділу, не товару"]), (1, 2))

    def test_чоловічі_речі_свіжать_лише_ціну_наявність_і_розміри(self):
        """Перечитана сторінка міняє ціну, наявність і розміри; назва, фото, опис та ід лишаються — їх читала модель."""
        картка = {"url": "https://x.com.ua/kurtka/", "назва": "Куртка Basic", "крихти": ["Чоловікам", "Куртки"], "ціна": 500.0,
                  "валюта": "UAH", "фото": ["https://x.com.ua/1.jpg"], "available": True, "розміри": ["48", "50"], "опис": "Тепла."}
        давня = жниварка.канонічний_запис(картка, {"домен": "x.com.ua"}, "картка")
        свіжа = {**давня, "url": "https://www.x.com.ua/kurtka", "назва": "Інша", "фото": [], "ціна": 400.0, "знято": "2027-01-02",
                 "розміри_в_наявності": ["50"], "розміри_за_зростом": "50: 170-176", "таблиця_мірок": "Розмір | Груди ; 50 | 100"}
        with tempfile.TemporaryDirectory() as тека:
            файл = str(Path(тека) / "чоловічі.jsonl.gz")
            складальник.писати_записи({"схема": "v1", **ШАПКА}, [річ_каталогу.нова_річ(давня, "ж-1", "2", "2026-12-27")], файл)
            було = чоловічі_записи.читати(файл)[0]
            (є,), лічба = чоловічі_записи.оновити([свіжа, {**свіжа, "url": "https://x.com.ua/insha/"}], файл)
            self.assertEqual(чоловічі_записи.читати(файл), [є])
            self.assertEqual({п: є.get(п) for п in є if є.get(п) != було.get(п)}, {"ціна": "400", "параметри": є["параметри"]})
            параметр = річ_каталогу.параметр
            self.assertEqual([параметр(є, п) for п in ("розміри", "розміри_в_наявності", "розміри_за_зростом", "таблиця_мірок", "знято")],
                             ["48, 50", "50", "50: 170-176", "Розмір | Груди ; 50 | 100", "2027-01-02"])
            self.assertEqual((лічба["змінилось: ціна"], лічба["змінилось: наявність"], лічба["адреси нема у файлі"]), (1, 1, 1))
            байти = Path(файл).read_bytes()
            self.assertEqual(чоловічі_записи.оновити([свіжа], файл)[1], {"без змін": 1})
            self.assertEqual(Path(файл).read_bytes(), байти)
            # таблицю, яку запис уже має, сторінка не заступає; частини костюма й строк пошиття — свіжі
            (є,), _ = чоловічі_записи.оновити([{**свіжа, "таблиця_мірок": "Розмір | Груди ; 50 | 90", "розміри_частин": "піджак = 50",
                                                "розміри_під_замовлення": "48: 7 днів"}], файл)
            self.assertEqual([параметр(є, п) for п in ("таблиця_мірок", "розміри_частин", "розміри_під_замовлення")],
                             ["Розмір | Груди ; 50 | 100", "піджак = 50", "48: 7 днів"])
            # сторінки вже нема: річ не продають, а що про неї відомо, лишається
            (нема,), _ = чоловічі_записи.оновити([{"url": свіжа["url"], "наявність": "нема", "available": False}], файл)
            self.assertEqual((нема["доступність"], нема["ціна"], параметр(нема, "розміри")), ("false", "400", "48, 50"))
            self.assertIsNone(параметр(нема, "розміри_в_наявності"))

    def test_чоловічі_сторінки_перечитують_щотижня(self):
        """Свіжа ціна доходить і без слова про наявність; 404 — речі нема; відмова, пересилання на іншу річ і масове зникнення запису не міняють."""
        def сторінка(ціна, назва="Куртка Basic", **наявність):
            товар = {"@context": "https://schema.org", "@type": "Product", "name": назва, "image": "https://x.com.ua/1.jpg",
                     "offers": {"@type": "Offer", "price": ціна, "priceCurrency": "UAH", "availability": "https://schema.org/InStock", **наявність}}
            return '<html><body><h1>%s</h1><script type="application/ld+json">%s</script></body></html>' % (назва, json.dumps(товар))
        def речі(домен, слаги):
            for слаг in слаги:
                yield річ_каталогу.нова_річ(жниварка.канонічний_запис(
                    {"url": "https://%s/%s/" % (домен, слаг), "назва": "Куртка Basic", "крихти": ["Чоловікам", "Куртки"], "ціна": 500.0,
                     "валюта": "UAH", "фото": ["https://%s/%s.jpg" % (домен, слаг)], "available": True}, {"домен": домен}, "картка"),
                    "ж-%s-%s" % (домен, слаг), "2", "2026-12-27")
        x, y = "https://x.com.ua/", "https://y.com.ua/"
        мережа = {x + "a/": (200, сторінка("400"), x + "a/"), x + "b/": (404, "", x + "b/"), x + "c/": (403, "", x + "c/"),
                  x + "d/": (200, сторінка("1", "Інша річ"), x + "insha/"), x + "e/": (200, сторінка("500"), x + "e/"),
                  x + "f/": (200, "<title>Just a moment...</title>", x + "f/"), x + "g/": (200, сторінка("500"), x + "g/"),
                  x + "h/": (200, сторінка("300", availability=""), x + "h/"), y + "a/": (404, "", y + "a/"), y + "b/": (404, "", y + "b/")}
        with tempfile.TemporaryDirectory() as тека:
            файл = str(Path(тека) / "чоловічі.jsonl.gz")
            складальник.писати_записи({"схема": "v1", **ШАПКА}, [*речі("x.com.ua", "abcdefgh"), *речі("y.com.ua", "ab")], файл)
            записи, лічба = чоловічі_записи.перечитати(60, файл, мережа.__getitem__, 0)
            self.assertEqual([(р["ціна"], р["доступність"]) for р in записи],
                             [("400", "true"), ("500", "false")] + [("500", "true")] * 5 + [("300", "true")] + [("500", "true")] * 2)
            self.assertEqual({ч: n for ч, n in лічба.items() if ч.startswith("не прочитано")}, {
                "не прочитано: не відкрилась": 2, "не прочитано: про річ нічого не каже": 1, "не прочитано: зникло понад чверть": 2})
            байти = Path(файл).read_bytes()
            _, лічба = чоловічі_записи.перечитати(-1, файл, мережа.__getitem__, 0)
            self.assertEqual((лічба["не прочитано: забракло часу"], Path(файл).read_bytes() == байти), (10, True))

    def test_чоловічий_писач_упізнає_товар_крамниці_з_іншої_адреси_й_фото(self):
        """Той самий товар крамниці в тому самому кольорі з іншої адреси (окрема сторінка розміру) — не друга річ."""
        def картка(слаг, назва, товар):
            факти = {"url": "https://x.com.ua/%s/" % слаг, "назва": назва, "крихти": ["Чоловікам", "Футболки"], "ціна": 500.0,
                     "валюта": "UAH", "фото": ["https://x.com.ua/%s.jpg" % слаг], "available": True, "id_магазину": товар}
            return жниварка.канонічний_запис(факти, {"домен": "x.com.ua"}, "картка")
        список = [картка("m", "Футболка Basic біла", "7"), картка("xl", "Футболка Basic біла", "7"),
                  картка("chorna", "Футболка Basic чорна", "7"), картка("inshyi", "Футболка Sport біла", "7"),
                  # замість ід товару крамниця віддала адресу розділу — вона різних речей не склеює
                  картка("a", "Футболка Street біла", "https://x.com.ua/futbolky"),
                  картка("b", "Футболка Street біла", "https://x.com.ua/futbolky")]
        with tempfile.TemporaryDirectory() as тека:
            основний, файл = str(Path(тека) / "основний.jsonl.gz"), str(Path(тека) / "чоловічі.jsonl.gz")
            складальник.писати_записи({"схема": "v1", **ШАПКА}, [], основний)
            записи, лічба = чоловічі_записи.додати(список, файл, основний)
            self.assertEqual([р["адреса"] for р in записи], [к["url"] for к in список if "/xl/" not in к["url"]])
            self.assertEqual(лічба["не взято: така вже є"], 1)
            # і проти вже записаного: наступний запуск з ще однією сторінкою того самого товару
            _, лічба = чоловічі_записи.додати([картка("s", "Футболка Basic біла", "7")], файл, основний)
            self.assertEqual(лічба["не взято: така вже є"], 1)


class НаявністьЗаРозміром(unittest.TestCase):
    """Які розміри є зараз, чи є річ і на який зріст пошито розмір."""

    def test_клас_розпроданого_через_дефіс(self):
        ф = факти('<div><span>Розмір</span><div><a href="/s" class="set-item-size"><label>S</label></a>'
                  '<a href="javascript:void(0);" class="set-item-size out-stock"><label>M</label></a></div></div>')
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"]), (["S", "M"], ["S"]))

    def test_підписане_нема_речі_а_не_сусідньої(self):
        вибір = '<div><span>Розмір</span><div><button>40</button></div></div>'
        ф = факти(вибір + '<ul><li class="product__meta-availability">Наявність: <span class="text-error">Немає в наявності</span></li></ul>')
        self.assertEqual((ф["наявність"], ф["розміри"], ф["розміри_в_наявності"]), ("нема", ["40"], []))
        for чуже in ('<div class="product-card__availability"><span>Немає в наявності</span></div>',
                     '<div class="modal"><div class="out_stock">Немає в наявності</div></div>'):
            with self.subTest(чуже):
                ф = факти(вибір + чуже)
                self.assertEqual((ф["наявність"] == "нема", ф["розміри_в_наявності"]), (False, ["40"]))

    def test_залишки_магазину_й_прихований_шаблон_не_псують_наявності(self):
        for шум in ('<div id="modal-product-balances" role="dialog"><p>КИЇВ: Немає в наявності</p></div>',
                    '<div class="wc-product-alert">Немає в наявності</div>', '<p style="display: none">Розпродано</p>'):
            with self.subTest(шум):
                self.assertEqual(факти(шум)["наявність"], "є")

    def test_наявність_варіацій_а_не_кнопок(self):
        """Тема кладе варіації у своє поле; розмір на чужому атрибуті з зростом у позначці — `5XL` на 182-188.
        `L` розпродано зовсім: видно, на який зріст він був."""
        ф = факти(варіації([{"attribute_pa_classic-shirt": р} for р in ("l-182-188sm", "5xl-182-188sm", "5xl-188-192sm")], {1})
                  + кнопки("attribute_pa_classic-shirt", {"l-182-188sm": "L (182-188см)", "5xl-182-188sm": "5XL (182-188см)",
                                                          "5xl-188-192sm": "5XL (188-192см)"}))
        self.assertEqual((ф["наявність"], ф["розміри"], ф["розміри_в_наявності"], ф["розміри_за_зростом"]),
                         ("є", ["L", "5XL"], ["5XL"], "L: 182-188; 5XL: 182-188"))

    def test_зріст_окремою_віссю_від_попередньої_сходинки(self):
        зрости = {"2-do-164-sm": "2 (до 164 см)", "4-do-176-sm": "4 (до 176 см)", "3-do-170-sm": "3 (до 170 см)"}
        пари = [{"attribute_pa_size": р, "attribute_pa_zrist": з} for р in ("46-uk", "48") for з in зрости]
        сторінка = варіації(пари, {0, 4}) + кнопки("attribute_pa_size", {"46-uk": "46", "48": "48"}) + кнопки("attribute_pa_zrist", зрости)
        ф = факти(сторінка)
        self.assertEqual((ф["розміри"], ф["розміри_в_наявності"], ф["розміри_за_зростом"]),
                         (["46", "48"], ["46", "48"], "46: -164; 48: 170-176"))
        запис = жниварка.канонічний_запис(ф, {"домен": "x.ua"}, "картка")
        self.assertEqual(запис["розміри_за_зростом"], ф["розміри_за_зростом"])

    def test_усі_варіації_розпродано(self):
        ф = факти(варіації([{"attribute_pa_size": "m"}], set()) + кнопки("attribute_pa_size", {"m": "M"}))
        self.assertEqual((ф["наявність"], ф["розміри"], ф["розміри_в_наявності"]), ("нема", ["M"], []))

    def test_картинка_таблиці_мірок_цієї_речі(self):
        ф = факти('<div class="image_size_chart"><img src="/image/catalog/A1.jpg" alt="Розмірна сітка"></div>')
        self.assertEqual(ф["розмірна_сітка_фото"], "https://x.ua/image/catalog/A1.jpg")
        for чуже in ('<div class="size-guide"><img src="/static/ui/size-guide/measure.webp"></div>',
                     '<img src="/image/size-guide-shirt.jpg" alt="Сорочка">'):
            with self.subTest(чуже):
                self.assertIsNone(факти(чуже).get("розмірна_сітка_фото"))

    def test_набір_є_лише_там_де_є_кожна_частина(self):
        """Піджак і штани: розмір на зріст спільний; жилет потрібен лише трійці; дві моделі штанів — досить однієї. Піджак і штани в
        різних розмірах — набір є, спільного розміру нема: котрий кому пасує, кажуть частини."""
        зрости = {"4": "4 (до 176 см)", "5": "5 (до 182 см)"}

        def частина(рід, *є):
            return {"kind": рід, "labels": {"attribute_pa_size": {"48": "48", "50": "50"}, "attribute_pa_zrist": зрости},
                    "vars": [{"a": {"attribute_pa_size": р, "attribute_pa_zrist": з}, "ok": (р, з) in є}
                             for р in ("48", "50") for з in зрости]}
        частини = [частина("jacket", ("48", "5"), ("50", "4")), частина("pants", ("48", "5")), частина("pants", ("50", "5")),
                   частина("vest")]
        різні = [частина("jacket", ("48", "4"), ("48", "5")), частина("pants", ("50", "5"))]
        for назва, речі, наявність, є, зріст, окремо in (
                ("Костюм", частини, "є", ["48", "50"], "48: 176-182; 50: 176-176", "піджак = 48: 176-182; 50: -176 | штани = 48: 176-182; 50: 176-182"),
                ("Костюм", різні, "є", [], "", "піджак = 48: -176, 176-182 | штани = 50: 176-182"),
                ("Костюм трійка", частини, "нема", [], "", "")):
            with self.subTest(назва, є=є):
                набір = html.escape(json.dumps({"title": назва, "items": речі}))
                ф = факти(f'<div data-config="{набір}"></div>')
                self.assertEqual((ф["наявність"], ф["розміри"], ф["розміри_в_наявності"], ф["розміри_за_зростом"], ф["розміри_частин"]),
                                 (наявність, ["48", "50"], є, зріст, окремо))

    def test_кухонне_й_наволочка_не_одяг(self):
        for назва in ("Гобеленова рукавичка Галявина", "Набір із двох прихваток-рукавичок", "Великодня рукавиця для гарячого",
                      "Наволочка French Vintage з рюшами"):
            self.assertIsNone(жниварка.слот_речі(["Рукавички"], назва, "")[0], назва)
        for назва in ("Рукавички шкіряні чорні", "Рукавиці з овчини"):
            self.assertEqual(жниварка.слот_речі(["Рукавички"], назва, "")[0], жниварка.слот_речі([], "Рукавички", "")[0], назва)
        self.assertIsNone(жниварка.слот_речі([], "Лляний рушник", "")[0])
        self.assertEqual(жниварка.слот_речі([], "Сорочка з рушниковою вишивкою", "")[0], "верх")

    def test_розмір_рукавичок_з_артикула(self):
        """У welfare розмір рукавичок без вибору стоїть лише в артикулі останньої крихти."""
        for артикул, слово, є, очікую in (("Welfare AC23 BLK-M", "Рукавички", True, (["M"], ["M"])), ("Welfare ZF-46 BLK-XL", "Рукавички", False, (["XL"], [])),
                                          ("Welfare AC2 GREY", "Рукавички", True, ([], [])), ("Welfare T-SHIRT BLK-M", "Футболка", True, ([], []))):
            with self.subTest(артикул):
                з = жниварка.канонічний_запис({"назва": f"{слово} Welfare чорна", "url": "https://welfare.ua/x", "available": є, "ціна": 900.0,
                                               "крихти": ["Аксесуари", слово, f"{слово} {артикул}"]}, {"домен": "welfare.ua"}, "картка")
                self.assertEqual((з["розміри"], з["розміри_в_наявності"]), очікую)

    def test_ціна_зі_знижкою_а_не_закреслена(self):
        схема = '<script type="application/ld+json">{"@type": "Product", "name": "Сукня", "offers": {"price": "1590", "priceCurrency": "UAH"}}</script>'
        for розмітка, ціна, стара in (
                ('<p class="price"><del>4 280,00 грн.</del> <span class="screen-reader-text">Оригінальна ціна: 4 280,00 грн.</span><ins>2 140,00 грн.</ins></p>',
                 2140, 4280),
                ('<div class="price-row"><div class="base-price">-40% 7 658 грн</div><div class="final-price">4 595 грн</div> Повернемо 230 грн</div>', 4595, 7658),
                ('<div class="price-row"><div class="base-price">4 658 грн</div> Повернемо 230 грн</div>', 4658, None),
                ('<div class="price-row"><div class="base-price">1990 грн</div>Повернемо 230 грн</div>', 1990, None),
                (схема + '<div class="price-wrapper"><s>1590 грн</s> 1193 грн</div>', 1193, 1590),
                (схема + '<div class="product__price"><span class="price-old">1590 грн</span> знижка -238 грн 1352 грн</div>', 1352, 1590),
                (схема + '<div class="price">990 грн</div>', 1590, None)):
            with self.subTest(розмітка=розмітка[-90:]):
                ф = факти(розмітка)
                self.assertEqual((ф["ціна"], ф["ціна_стара"]), (ціна, стара))

    def test_набір_з_розпроданою_частиною_не_купити_хоч_розмірів_іншої_й_не_прочитано(self):
        частини = [{"kind": рід, "labels": {"attribute_pa_size": {"x": напис}}, "vars": [{"a": {"attribute_pa_size": "x"}, "ok": є}]}
                   for рід, напис, є in (("jacket", "Індивідуальне пошиття", True), ("pants", "50", False))]
        набір = html.escape(json.dumps({"title": "Костюм", "items": частини}))
        self.assertEqual(факти(f'<div data-config="{набір}"></div>')["наявність"], "нема")

    def test_ціна_набору_це_сума_частин_а_не_ціна_сусіднього_товару(self):
        """Ціну набору рахує скрипт крамниці, тож у розмітці її нема; єдина ціна на сторінці — у плитці «схожі»."""
        def частина(рід, ціна):
            return {"kind": рід, "price": ціна, "labels": {}, "vars": []}
        плитка = '<ul><li class="wp-block-post product"><a href="/p/2">Інший</a><span class="product-price">4 000 ₴</span></li></ul>'
        набір = html.escape(json.dumps({"title": "Костюм", "items": [
            частина("jacket", 4500), частина("pants", 3000), частина("pants", 2800), частина("vest", 1900)]}))
        self.assertEqual(факти(f'<div data-config="{набір}"></div>{плитка}')["ціна"], 9200)
        self.assertIsNone(факти(плитка)["ціна"])
        self.assertEqual(факти(f'<span class="price">7 500 ₴</span>{плитка}')["ціна"], 7500)


def варіації(атрибути, є):
    """Поле з даними варіацій; `є` — номери наявних."""
    дані = [{"attributes": а, "is_in_stock": н in є, "max_qty": 1 if н in є else ""} for н, а in enumerate(атрибути)]
    return f'<input type="hidden" class="wc-product-variations-data" value="{html.escape(json.dumps(дані))}">'


def кнопки(атрибут, позначки):
    return f'<div data-name="{атрибут}"><span>Розмір</span>' + "".join(
        f'<label><input type="radio" value="{з}"><span>{п}</span></label>' for з, п in позначки.items()) + "</div>"


if __name__ == "__main__":
    unittest.main()
