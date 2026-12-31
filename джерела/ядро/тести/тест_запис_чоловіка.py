"""Чоловіча річ записується тим самим запитом зі своєю таблицею питань, а жіночий запит лишається як був (#6473, #7493)."""
import hashlib
import json
import re
import unittest

import запис_покупки
import запит_запису
from запит_запису import Річ, записати, зі_збереженого, стала_частина
from міст_річ import річ_з_фото
from читання_запису import з_її_словом, прочитати
from ядро import записи_речей, записи_таблиці, питання_речі as таблиця
from ядро.місце_речі import ЙОГО_СЛОТИ, за_записом, за_місцем_таблиці
from ядро.назва_речі import назва
from ядро.річ_таблиці import ЗВИЧНЕ, НЕ_ЗНАЄМО, НЕ_ПИТАЛИ
from ядро.слова_запису import українською
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.факти_речі import слова

ФОТО = {"type": "image", "фото": "ф1"}
ЙОГО = таблиця.ЧОЛОВІЧА.РЕДАКЦІЯ
# Відбиток усієї сталої частини жіночого запиту за редакцією питань. Інший текст — інший запит: каталог записано не ним.
ЖІНОЧИЙ_ЗАПИТ = {6: "3ffed0de251d9f1659ca5cdb53a03909a12f9e6b74e377f851866ffb2b4095f2"}


def річ(рядки, редакція=ЙОГО):
    return прочитати(рядки, редакція)


class ЖіночийЗапит(unittest.TestCase):
    def test_байт_у_байт_той_самий(self):
        self.assertEqual(hashlib.sha256(стала_частина().encode()).hexdigest(), ЖІНОЧИЙ_ЗАПИТ[таблиця.РЕДАКЦІЯ])
        self.assertEqual(запит_запису.зі_сталою([]), запит_запису.зі_сталою([], ЖІНКА))

    def test_її_запис_чоловічих_слів_не_приймає(self):
        р = річ("place shoes | kind derbies", таблиця.РЕДАКЦІЯ)
        self.assertEqual((р["kind"].стан, [в.слово for в in р.вади if в.ключ == "kind"]), (НЕ_ЗНАЄМО, ["derbies"]))

    def test_чоловічого_слова_її_модель_не_мала(self):
        """Оксфорди в її таблиці — і дербі теж, тож «не дербі» про них не кажемо; питання про сорочку їй не ставили."""
        self.assertIsNone(річ("place shoes | kind oxfords", таблиця.РЕДАКЦІЯ)["kind"].є("derbies"))
        self.assertEqual(річ("place top | kind shirt", таблиця.РЕДАКЦІЯ)["shirt hem"].стан, НЕ_ПИТАЛИ)


class ЧоловічаТаблиця(unittest.TestCase):
    def test_текст_про_нього_й_англійською(self):
        текст = таблиця.текст(ЧОЛОВІК)
        self.assertNotRegex(текст, r"(?i)\b(she|her|hers|herself|woman|women)\b")
        self.assertNotRegex(текст, "[а-яіїєґА-ЯІЇЄҐ]")

    def test_має_всі_спільні_питання_й_слова_в_тому_самому_порядку(self):
        ширші = {к: set(п.values()) for к, п in таблиця.ЧОЛОВІЧА.ширше.items()}
        for ключ, опис in таблиця.ВІДПОВІДІ.items():
            його = таблиця.ЧОЛОВІЧА.ВІДПОВІДІ[ключ]["слова"]
            спільні = [с for с in опис["слова"] if с in його]
            if ключ != "kind":  # види — не шкала: краватка в нього на своєму місці, а не серед шарфів
                self.assertEqual([с for с in його if с in опис["слова"]], спільні, ключ)
            self.assertLessEqual(set(опис["слова"]) - set(його), ширші.get(ключ, set()), ключ)

    def test_нашивка_частини_це_військовий_знак(self):
        """Поло з нашивкою бригади — цивільна річ, тож на «справжню форму чи відзнаку» модель казала «ні», і сторож пропускав
        його в каталог (#7773). Малюнок, напис і знак Повітряних сил лишаються прикрасою."""
        питання, = (р for р in таблиця.текст(ЧОЛОВІК).splitlines() if р.startswith("- `real military uniform or insignia`"))
        для_нього = питання.partition("confirmed regulation one — yes")[2]
        for слово in ("patch or chevron", "brigade", "civilian brand"):
            self.assertIn(слово, для_нього.partition("A printed picture")[0])
        self.assertRegex(для_нього, "printed picture or slogan, .* Air Force as decoration — no$")

    def test_речі_з_нашивкою_частини_каталог_не_показує(self):
        """Сторож відсіває їх за записом, а не за списком: футболка тієї самої марки з друком бригади лишається."""
        свої = {ід: запис for ід, запис in записи_таблиці.записи().items() if ід.endswith("@aviatsiyahalychyny.com")}
        каталог = записи_речей.вкласти([{"id": ід, "слот": "інше", "назва": "", "фото": запис["кадри"]} for ід, запис in свої.items()], свої)
        сховані = {р["id"][:12] for р in каталог if р.get("без_показу") == записи_речей.ВІЙСЬКОВІ_ЗНАКИ}
        self.assertLessEqual({"ж53-94723ebc", "ж53-133535d6", "ж53-b3cacfba", "ж53-dc962411", "ж53-2c3233c2"}, сховані)
        self.assertNotIn("ж53-1a3117f1", сховані)

    def test_ширше_слово_є_в_спільній_таблиці(self):
        for ключ, пари in таблиця.ЧОЛОВІЧА.ширше.items():
            self.assertLessEqual(set(пари.values()), set(таблиця.слова(ключ)), ключ)
            self.assertFalse(set(пари) & set(таблиця.слова(ключ)), ключ)

    def test_кожне_слово_має_українське(self):
        for ключ, опис in таблиця.ЧОЛОВІЧА.ВІДПОВІДІ.items():
            for слово in set(опис["слова"]) - {"other"}:
                self.assertTrue(українською(ключ, слово), (ключ, слово))


class ЧоловічийЗапис(unittest.TestCase):
    def test_краватка_розміру_не_має(self):
        """Розмір — для шарфа; без «none» модель про кожну краватку питали б удруге."""
        запис = річ("place neckwear | kind necktie\naccessory; width narrow; size none; worn at neck")
        self.assertEqual((запис["accessory.size"].є("none"), [в.ключ for в in запис.вади if в.ключ.startswith("accessory")]), (True, []))

    def test_дербі_це_оксфорди_для_спільного_правила_але_не_навпаки(self):
        дербі, оксфорди = (річ(f"place shoes | kind {в}")["kind"] for в in ("derbies", "oxfords"))
        self.assertEqual((дербі.є("oxfords"), дербі.є("derbies"), дербі.є("monks")), (True, True, False))
        self.assertEqual((оксфорди.є("oxfords"), оксфорди.є("derbies")), (True, False))
        self.assertEqual((дербі.слова, дербі.точні), (("oxfords",), ("derbies",)))

    def test_назва_й_факт_кажуть_його_слово(self):
        р = річ("c base, main, navy, blue, dark, clear, cool: navy\nplace outer layer | kind tailored jacket")
        self.assertEqual((назва(р)["н"], слова(р["kind"], "kind")), ("темно-синій піджак", "піджак"))
        self.assertTrue(р["kind"].є("blazer"))
        self.assertIs(річ("place outer layer | kind coat")["kind"].є("blazer"), False)

    def test_місця_дрібних_речей(self):
        """Питання до них ті самі, що до ширшого місця, а в складанні місце своє: чужого вони не займають."""
        for місце, ширше in таблиця.ЧОЛОВІЧА.ширше["place"].items():
            р = річ(f"place {місце}")
            self.assertEqual((р.місця, за_записом(р)), ((ширше,), за_місцем_таблиці(місце)), місце)
            self.assertIn(за_записом(р), ЙОГО_СЛОТИ)
        self.assertEqual(за_записом(річ("place belt | kind braces")), "пояс")
        self.assertNotIn("necktie", таблиця.ЧОЛОВІЧА.ВИДИ["scarf"])

    def test_штани_тримає(self):
        self.assertEqual(річ("place bottom | kind chinos")["trousers held by"].слова, ("belt loops",))
        self.assertTrue(річ("place bottom | kind trousers | trousers held by side adjusters / buttons for braces")
                        ["trousers held by"].є("side adjusters"))
        self.assertEqual(річ("place bottom | kind skirt")["trousers held by"].стан, НЕ_ПИТАЛИ)

    def test_питання_сорочки(self):
        сорочка = річ("place top | kind shirt | collar type button-down | shirt hem to tuck in")
        self.assertTrue(сорочка["collar.type"].є("shirt"))
        self.assertEqual((сорочка["shirt cuff"].стан, сорочка["shirt cuff"].слова), (ЗВИЧНЕ, ("ordinary",)))
        self.assertTrue(сорочка["shirt hem"].є("to tuck in"))
        self.assertIn("shirt hem", [в.ключ for в in річ("place top | kind shirt").вади])
        светр = річ("place top | kind sweater")
        self.assertEqual((светр["shirt cuff"].стан, светр["shirt hem"].стан), (НЕ_ПИТАЛИ, НЕ_ПИТАЛИ))

    def test_два_його_слова_одного_роду_різні_відповіді(self):
        обидва = річ("place shoes | kind derbies / oxfords")["kind"]
        self.assertEqual((обидва.слова, обидва.є("oxfords"), обидва.є("derbies")), (("oxfords",), True, None))
        self.assertIn("two different answers: derbies / oxfords", запит_запису.бракує(
            Річ("1", "а", (ФОТО,)), {"редакція": ЙОГО, "рядки": "place shoes | kind derbies\nkind oxfords"}))

    def test_виправлена_словом_річ_лишається_в_своїй_таблиці(self):
        збережене = {"редакція": ЙОГО, "рядки": "place shoes | kind derbies\nc base, main, black, black: black"}
        нове = зі_збереженого(з_її_словом(збережене, колір="коричневий"))
        self.assertEqual((нове.редакція, нове["kind"].точні), (ЙОГО, ("derbies",)))


class ЧоловічийЗапит(unittest.TestCase):
    def test_стала_частина_має_його_правила_й_таблицю(self):
        його = стала_частина(ЧОЛОВІК)
        self.assertTrue(його.endswith(таблиця.текст(ЧОЛОВІК)))
        self.assertIn("K-MEN-10", його)
        self.assertNotIn("K-MEN-10", стала_частина())
        self.assertNotIn("Emily Post's ten codes", його)

    def test_запис_має_його_редакцію_а_слова_запиту_про_нього(self):
        виклики = []

        def спитати(стала, блоки):
            виклики.append((стала, "\n".join(б["text"] for б in блоки if б["type"] == "text")))
            return "= 1\nplace shoes | kind derbies"

        записи = записати([Річ("1", "Туфлі", (ФОТО,), "зручні", її=True, стать=ЧОЛОВІК)], спитати)
        self.assertEqual(записи["1"]["редакція"], ЙОГО)
        self.assertEqual({стала for стала, _ in виклики}, {стала_частина(ЧОЛОВІК)})
        self.assertIn("His words: зручні", виклики[0][1])
        self.assertNotRegex(виклики[0][1], re.compile(r"\b(she|her|woman)\b", re.I))

    def test_в_одному_запиті_речі_однієї_людини(self):
        with self.assertRaises(ValueError):
            записати([Річ("1", "а", ()), Річ("2", "б", (), стать=ЧОЛОВІК)], lambda *_: "")

    def test_покупка_за_його_фото(self):
        блоки = запис_покупки.запит([ФОТО], "чи пасує?", ЧОЛОВІК)
        self.assertNotRegex(блоки[0]["text"], re.compile(r"\b(she|her|woman)\b", re.I))
        знайдені = запис_покупки.прийняти("= 1\nname Дербі\nphotos show this item\nplace shoes | kind derbies", ЧОЛОВІК)
        self.assertEqual(знайдені["1"].запис["редакція"], ЙОГО)

    def test_міст_бере_стать_із_входу(self):
        def міст(**дані):
            return json.loads(річ_з_фото(json.dumps({"речі": [{"ід": "own-1", "назва": "дербі", "фото": ["ф1"]}], **дані})))

        for стать in (ЖІНКА, ЧОЛОВІК):
            for крок in ("запис", "правила"):
                self.assertEqual(міст(опис_фото=крок, sex=стать)["блоки"][0]["text"], стала_частина(стать))
        self.assertEqual(міст(опис_фото="запис")["блоки"][0]["text"], стала_частина())
        відповідь = міст(опис_фото="запис", sex=ЧОЛОВІК, відповідь_моделі="= 1\nphotos show this item\nplace shoes | kind derbies")
        self.assertEqual((відповідь["записи"]["own-1"]["редакція"], відповідь["назви"]["own-1"]), (ЙОГО, "дербі"))


if __name__ == "__main__":
    unittest.main()
