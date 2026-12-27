"""Правила приймання каталогу, яким реєстр дав «у код» (#6610): кожне — на записаному вході й виході, без моделі й мережі.

Розбір фіду (R-FEED-01…05, R-FP-05), запис речі (R-FP-03, K-CUT-00, R-PRN-09a) і добір
(Т9-6). Тести розбору читають фікстуру YML, записані на диск у тимчасовий файл."""
import gzip
import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import фід_розбір as фід
import фід_слот
import чистка_каталогу
from ядро import записи_речей, записи_таблиці, питання_речі, пул, ситуація
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import Факт
from ядро.тести.записи_проб import збережений
from ядро.тести.тест_н2 import _запис

_ФІД = """<yml_catalog><shop>
<categories><category id="1">Одяг</category><category id="2" parentId="1">Сукні</category>
<category id="3" parentId="2">Міді</category></categories>
<offers>
<offer id="P1" available="" group_id="551"><name>Блуза</name><name_ua>Блуза шовкова</name_ua><categoryId>2</categoryId>
 <price>1</price><param name="колір"><value lang="ru">Белый</value><value lang="uk">Білий|Чорний</value></param></offer>
<offer id="P2" available="склад" group_id="551"><name>Блуза</name><categoryId>2</categoryId><price>1</price></offer>
<offer id="R1" available="false"><stock_quantity>5</stock_quantity><vendor>V</vendor><article>A-1</article>
 <name>Сукня S</name><categoryId>3</categoryId><price>1</price></offer>
<offer id="R2" available="true"><quantity_in_stock>0</quantity_in_stock><stock_quantity>9</stock_quantity>
 <article>A-1</article><name>Сукня M</name><categoryId>3</categoryId><price>1</price></offer>
<offer id="R3" available="true"><article>A-2</article><name>Сукня L</name><categoryId>3</categoryId><price>1</price></offer>
<offer id="S1"><vendor>V</vendor><name>Топ, розмір S</name><categoryId>2</categoryId><price>1</price></offer>
<offer id="S2" available="true"><vendor>V</vendor><name>Топ, розмір M</name><categoryId>2</categoryId><price>1</price></offer>
<offer id="N1" type="vendor.model" available="true"><typePrefix>Спідниця</typePrefix><vendor>Бренд</vendor><model>7712</model>
 <name>ігнорується</name><categoryId>2</categoryId><price>1</price></offer>
</offers></shop></yml_catalog>"""


def _оферта(текст):
    return ET.fromstring(текст)


class РозбірФіду(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as тека:
            шлях = os.path.join(тека, "фід.xml")
            with open(шлях, "w", encoding="utf-8") as ф:
                ф.write(_ФІД)
            cls.офери, cls.діаг = фід.читати_yml(шлях, показ=False)
        cls.за_ід = {о["id_жниварки"]: о for о in cls.офери}

    def test_R_FEED_03_наявність_за_схемою_постачальника(self):
        читає = lambda x: фід.доступність(_оферта(x))[0]
        self.assertIs(читає('<offer available="склад"/>'), True)
        self.assertIs(читає('<offer available=""/>'), False)
        self.assertIs(читає('<offer available="false"/>'), False)
        self.assertIsNone(читає('<offer/>'))
        # лишок перемагає атрибут: більше 0 — є навіть при available=false, 0 — нема навіть при available=true
        self.assertIs(читає('<offer available="false"><stock_quantity>3</stock_quantity></offer>'), True)
        self.assertIs(читає('<offer available="true"><stock_quantity>0</stock_quantity></offer>'), False)
        # `quantity_in_stock` старший за `stock_quantity` (специфікація Prom)
        self.assertIs(читає('<offer><quantity_in_stock>0</quantity_in_stock><stock_quantity>9</stock_quantity></offer>'),
                      False)

    def test_R_FEED_03_фід_і_жниварка_читають_наявність_одним_читачем(self):
        self.assertEqual(фід.наявність_за_схемою("склад", ()), (True, "available=склад"))
        self.assertEqual(фід.наявність_за_схемою(None, [("stock_quantity", "2")])[0], True)
        self.assertEqual(фід.наявність_за_схемою("true", [("stock_quantity", "0")])[0], False)

    def test_R_FEED_01_ключ_на_речах_різних_місць_не_ключ(self):
        місце = {"1": "сукня", "2": "верх", "3": "сукня", "4": "сукня", "5": None}
        офери = [{"id": ід, "group_id": ключ, "ключ_гілка": "vendorCode"}
                 for ід, ключ in (("1", "зріст 175"), ("2", "зріст 175"), ("3", "A-1"), ("4", "A-1"), ("5", "A-1"))]
        фід.зняти_ключі_різних_місць(офери, lambda о: місце[о["id"]])
        self.assertEqual([(о["group_id"], фід.вид_ключа(о["ключ_гілка"])) for о in офери],
                         [("1", "нерозвʼязаний"), ("2", "нерозвʼязаний"), *[("A-1", "явний")] * 3])

    def test_R_FEED_01_ключ_групи_за_гілками(self):
        ключі = {ід: (о["group_id"], фід.вид_ключа(о["ключ_гілка"])) for ід, о in self.за_ід.items()}
        self.assertEqual(ключі["P1"], ("551", "явний"))
        self.assertEqual(ключі["R1"], ("A-1", "явний"))
        self.assertEqual(self.за_ід["R1"]["group_id"], self.за_ід["R2"]["group_id"])
        # Без явного ключа зі слів назви його не відновлюють (#6625): «Топ, розмір S» і «Топ, розмір M» — два дизайни.
        self.assertEqual(ключі["S1"], ("S1", "нерозвʼязаний"))
        self.assertEqual(ключі["S2"], ("S2", "нерозвʼязаний"))
        self.assertFalse(hasattr(фід, "стем_назви"))

    def test_R_FEED_02_покриття_частки_груп_і_нерозвязані_окремо(self):
        д = self.діаг
        self.assertEqual(д["оферів_поза_наявністю"], 2)          # P1: порожнє → нема; R2: лишок 0 → нема; R1: лишок 5 → є; S1 — невідомо
        self.assertEqual(д["оферів_у_лічбі"] + д["оферів_поза_наявністю"], д["офферів"])
        self.assertEqual(sum(д["ключ_моделі_частки"].values()), 1.0)
        self.assertEqual(set(д["ключ_моделі_частки"]), {"явний", "нерозвʼязаний"})
        self.assertEqual(д["оферів_нерозвʼязаних"], 2)                      # S1, S2: ключа фід не дав
        self.assertEqual(д["груп_підтверджених"], len({о["group_id"] for о in self.офери
                                                       if фід.вид_ключа(о["ключ_гілка"]) == "явний" and о["available"] is not False}))

    def test_R_FEED_02_річ_якої_нема_в_лічбу_покриття_не_йде(self):
        self.assertIs(self.за_ід["P1"]["available"], False)
        self.assertIs(self.за_ід["R2"]["available"], False)
        self.assertIs(self.за_ід["R1"]["available"], True)
        self.assertIsNone(self.за_ід["S1"]["available"])
        self.assertEqual(self.діаг["оферів_у_лічбі"], len(self.офери) - 2)

    def test_R_FEED_01_артикул_на_розмір_видно_у_звіті(self):
        with tempfile.TemporaryDirectory() as тека:
            шлях = os.path.join(тека, "фід.xml")
            офери = "".join(f'<offer id="{і}" available="true"><article>K{і}</article><name>Сукня</name>'
                            f'<categoryId>2</categoryId><price>1</price></offer>' for і in range(3))
            with open(шлях, "w", encoding="utf-8") as ф:
                ф.write(f'<yml_catalog><shop><categories><category id="2">Сукні</category></categories>'
                        f'<offers>{офери}</offers></shop></yml_catalog>')
            _, діаг = фід.читати_yml(шлях, показ=False)
        self.assertEqual(діаг["ключ_на_кожен_офер"], {None: 3})

    def test_R_FEED_04_param_uk_перед_ru_роздільники_за_діалектами(self):
        о = self.за_ід["P1"]
        self.assertEqual((о["колір_назва"], о["кольори_акценти"]), ("Білий", ["Чорний"]))
        self.assertEqual(фід.СЕП_КОЛЬОРУ.split("Олива, Хакі"), ["Олива", "Хакі"])
        self.assertEqual(фід.СЕП_КОЛЬОРУ.split("Black/Green"), ["Black", "Green"])
        self.assertEqual(фід.текст_параметра(_оферта("<param>Олива<br/>Друге</param>")), "Олива, Друге")

    def test_R_FEED_05_порядок_назви(self):
        self.assertEqual(self.за_ід["P1"]["назва"], "Блуза шовкова")                 # name_ua перед name
        self.assertEqual(self.за_ід["P2"]["назва"], "Блуза")
        self.assertEqual(self.за_ід["N1"]["назва"], "Спідниця Бренд 7712")           # vendor.model: name ігнорується
        назва, гілка = фід.назва_товару(_оферта("<offer/>"))
        self.assertEqual(назва, "")
        self.assertIn("НАЗВИ НЕМА", гілка)

    def test_R_FP_05_глибина_категорій_лічиться_без_гейта(self):
        self.assertEqual(self.діаг["глибина_категорій"]["найглибша"], 3)
        з = фід.глибина_категорій(["А / Б / В / Г / Д", "А", ""])
        self.assertEqual(з, {"найглибша": 5, "розподіл": {1: 1, 5: 1}, "понад_референс": ["А / Б / В / Г / Д"]})


class МовніВерсіїСторінки(unittest.TestCase):
    """Дошка 17992: українська й російська сторінки того самого товару стояли в каталозі двома речами."""

    @staticmethod
    def _зняті(*адреси):
        """{знята адреса: лишена}: кадри скрізь різні, тож річ упізнає лише адреса."""
        каталог = _оферта("<offers>%s</offers>" % "".join(
            '<offer id="%d"><url>https://fromus.ua%s</url><picture>https://fromus.ua/%d.webp</picture></offer>' % (і, а, і)
            for і, а in enumerate(адреси)))
        стала = lambda о: о.findtext("url").removeprefix("https://fromus.ua")
        return {стала(о): стала(лишена) for о, лишена in чистка_каталогу.всі_двійники(каталог)}

    def test_лишається_українська_версія(self):
        for інші in (("/f-13/",), ("/ru/f-13/", "/f-13/"), ("/en/f-13/",)):
            for порядок in ((*інші, "/ua/f-13/"), ("/ua/f-13/", *інші)):
                with self.subTest(порядок):
                    self.assertEqual(self._зняті(*порядок), dict.fromkeys(інші, "/ua/f-13/"))
        self.assertEqual(self._зняті("/en/f-13/", "/f-13/"), {"/en/f-13/": "/f-13/"})

    def test_різні_речі_лишаються(self):
        for адреси in (("/ua/f-13/", "/f-14/"), ("/ua/f-13/?variant=1", "/f-13/?variant=2"), ("/en/f-13/",),
                       ("/f-13/", "/f-13/#", "/ua/f-14/")):
            with self.subTest(адреси):
                self.assertEqual(self._зняті(*адреси), {})

    def test_кольорів_однієї_адреси_не_зливає(self):
        адреси = ("/ua/f-13/", "/ua/f-13/", "/f-13/", "/f-13/")
        каталог = _оферта("<offers>%s</offers>" % "".join("<offer><url>https://a.ua%s</url></offer>" % а for а in адреси))
        self.assertEqual(чистка_каталогу.мовні_двійники(каталог), [])

    @staticmethod
    def _повтори(*речі):
        """{номер знятої: номер лишеної}: (варіація, колір, стиль, чи в наявності, кадр) речей однієї сторінки Shopify."""
        каталог = _оферта("<offers>%s</offers>" % "".join(
            '<offer id="%d" available="%s"><url>https://w.ua/products/s?variant=%s</url>%s<param name="Колір">%s</param>'
            '<param name="~Стиль">%s</param></offer>' % (і, є, ід, "<picture>https://w.ua/%s.jpg</picture>" % кадр if кадр else "",
                                                         колір, стиль)
            for і, (ід, колір, стиль, є, кадр) in enumerate(речі)))
        return {int(о.get("id")): int(л.get("id")) for о, л in чистка_каталогу.всі_двійники(каталог)}

    def test_кольори_однієї_сторінки_різні_речі_і_без_кадрів_і_зі_спільним(self):
        for кадр in ("", "спільний"):
            with self.subTest(кадр):
                self.assertEqual(self._повтори(("1", "Чорний", "", "true", кадр), ("2", "Білий", "", "true", кадр),
                                               ("3", "Білий", "смуга", "true", кадр)), {})

    def test_з_повторів_лишається_наявна(self):
        self.assertEqual(self._повтори(("1", "Чорний", "", "false", ""), ("2", "чорний ", "", "true", "")), {0: 1})
        self.assertEqual(self._повтори(("1", "Чорний", "", "true", ""), ("2", "Чорний", "", "true", "")), {1: 0})


class ЗаписРечі(unittest.TestCase):
    def test_R_FP_03_кожна_група_ознак_має_питання_таблиці(self):
        """9 надкатегорій ознак Fashionpedia (тема 7, §3.2) — перелік, за яким звіряють повноту словника запису."""
        групи = {"Silhouette": "fit", "Waistline": "waistline", "Length": "hem", "Sleeve length": "sleeve",
                 "Opening type": "closure", "Non-textile material": "material", "Textile finishing": "surface",
                 "Textile pattern": "pattern", "Nickname": "kind"}
        self.assertEqual({г for г, питання in групи.items() if питання not in питання_речі.ПИТАННЯ}, set())

    def test_R_PRN_09a_військова_ознака_запису_а_не_слова_назви(self):
        def чому(слово):
            рядок = {"id": "1", "слот": "верх", "назва": "Сорочка військова"}
            запис = збережений(f"place top | kind shirt | pattern camouflage\nreal military uniform or insignia {слово}")
            return записи_таблиці.вкласти(рядок, запис, рядок).get("без_показу")
        self.assertEqual((чому("yes"), чому("no")), (записи_речей.ВІЙСЬКОВІ_ЗНАКИ, None))


class НевідомийВид(unittest.TestCase):
    def test_річ_без_виду_в_назві_іде_в_базу_без_місця_а_чоловіче_дитяче_й_не_одяг_ні(self):
        def офер(назва, стать=None):
            о = {"id": назва, "назва": назва, "категорія": "без розділу", "параметри": {"стать": стать} if стать else {}}
            return {**о, "запис_речі": фід.побудувати_запис_речі(о)}
        по_слотах, без_слота = фід_слот.розкласти_по_слотах(
            [офер("Сліпони Vero"), офер("Сукня Vero"), офер("Сліпони Marco", "чоловіче"), офер("Сліпони Lina", "дитяче"),
             офер("Чохол для одягу")])
        self.assertEqual({місце: [о["id"] for о in речі] for місце, речі in по_слотах.items()},
                         {"інше": ["Сліпони Vero"], "сукня": ["Сукня Vero"]})
        self.assertEqual(без_слота, {"без розділу": 3})
        рядок = {"id": "Сліпони Vero", "слот": "інше"}
        self.assertEqual(записи_речей.вкласти([рядок], {})[0]["без_показу"], записи_речей.БЕЗ_ЗАПИСУ)
        вкладений = записи_таблиці.вкласти(рядок, збережений("place shoes | kind loafers"), рядок)
        self.assertEqual((вкладений["слот"], вкладений.get("без_показу")), ("взуття", None))

    def test_картхолдер_не_сумка_а_сумка_з_брелоком_сумка(self):
        лишились = ("Шкіряна сумка тоут з брелоком", "Брелок-підвіс Коник", "Сумка для телефону білого кольору")
        зайві = ("Картхолдер Ophidia з канви", "Біла монетниця зі шкіри", "Рожевий брелок із хутра",
                 "Ремінець для сумок сірого кольору")
        канали = {н: фід.побудувати_запис_речі({"id": н, "назва": н, "категорія": "Сумки", "параметри": {}})["канали"]
                  for н in (*лишились, *зайві)}
        self.assertEqual({н for н, к in канали.items() if к}, set(лишились))

    def test_стать_речі_каже_розділ_крамниці_потім_поле_потім_адреса(self):
        def офер(назва="Лофери замшеві чорні", розділ=None, стать=None, адреса="https://g.com/lofery/1/"):
            параметри = {к: з for к, з in (("категорія_магазину", розділ), ("стать", стать)) if з}
            return {"назва": назва, "url": адреса, "параметри": параметри}

        def канал(*а, **к):
            return фід_слот.канал_речі(офер(*а, **к))
        для_нього = "Головна > Колекція > Для нього > Лофери > Лофери замшеві чорні"
        self.assertEqual(канал(розділ=для_нього, стать="жіноче"), "чоловіче")
        self.assertEqual(канал(розділ=для_нього, стать="невідомо"), "чоловіче")
        self.assertEqual(канал(стать="невідомо", адреса="https://g.com/lofery-cholovichi-lb/9621/"), "чоловіче")
        # чоловічий крій жіночої сорочки — не стать: ні в адресі, ні в крихті з назвою речі
        сорочка = "Сорочка чоловічого покрою"
        self.assertEqual(канал(сорочка, "Жінкам > Сорочки > " + сорочка, "жіноче"), "жіноче")
        self.assertEqual(канал(сорочка, "Сорочки > " + сорочка, "жіноче", "https://g.com/rubashka-muzhskogo-pokroya/"),
                         "жіноче")
        self.assertIsNone(канал(розділ="Головна > Взуття > Лофери", стать="невідомо"))
        # унісекс і «невідомо» каналу не мають однаково, а статтю різняться: чоловікові дістається лише перше
        for поля, стать in (({"стать": "унісекс"}, "унісекс"), ({"розділ": "Унісекс > Лофери"}, "унісекс"),
                            ({"стать": "невідомо"}, "невідомо"), ({}, "невідомо"), ({"стать": "дитяче"}, "дитяче")):
            self.assertEqual(фід_слот.стать_речі(офер(**поля)), стать, поля)
            self.assertEqual(канал(**поля), "дитяче" if стать == "дитяче" else None, поля)

    def test_каталог_читає_решту_записів_повз_зіпсований_рядок(self):
        запис = {"редакція": РЕДАКЦІЯ, "рядки": "place dress | kind dress"}
        цілі = [json.dumps([ід, запис], ensure_ascii=False, separators=(",", ":")) for ід in "ваг"]
        self.addCleanup(записи_таблиці.записи.cache_clear)
        with tempfile.TemporaryDirectory() as тека:
            файл = Path(тека) / "записи.jsonl.gz"
            for збитий in ('["б",{"рядки"', '["б",{"рядки":[]}]', '["б"]', "7"):
                with self.subTest(збитий=збитий), patch.object(записи_таблиці, "ФАЙЛ", файл):
                    файл.write_bytes(gzip.compress("\n".join([цілі[0], збитий, *цілі[1:]]).encode()))
                    записи_таблиці.записи.cache_clear()
                    self.assertEqual(set(записи_таблиці.записи()), set("ваг"))


class ФільтрПередРанжуванням(unittest.TestCase):
    def test_Т9_6_відсіяна_фільтром_річ_у_жереб_не_потрапляє(self):
        день = ситуація.скласти(1, {"опади": Факт("downpour", "форма")}, None)
        каталог = [_запис(ід, слот, запис=збережений(рядки)) for ід, слот, рядки in (
            ("suede", "взуття", "place shoes | kind pumps | material suede; where outside"),
            ("rubber", "взуття", "place shoes | kind pumps | material rubber; where outside | rain and snow protects"),
            ("dress", "сукня", "place dress | kind dress | hem knee | sleeve sleeveless | warms moderately"))]
        with patch.object(пул, "_жереб", wraps=пул._жереб) as жереб:
            добір = пул.зібрати(день, 1, 37, каталог)
        self.assertEqual([(р["ід"], р["межа"]) for р in добір.відкинуто], [("suede", "K-WEA-05")])
        self.assertNotIn("suede", {a[0][2] for a in жереб.call_args_list})
        self.assertIn("rubber", {a[0][2] for a in жереб.call_args_list})


if __name__ == "__main__":
    unittest.main()
