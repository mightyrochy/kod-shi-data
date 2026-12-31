"""Форма рядка англійського запису: що читач розуміє прямо, а що ставить на місце сам (#6473)."""
import unittest

import запит_запису
from внутрішня_мова import ТАБЛИЦЯ
from відтінки_кольорів import ВІДТІНКИ
from читання_запису import з_її_кольором, з_її_словом, прочитати, слово_запису
from ядро import питання_речі as таблиця
from ядро.річ_таблиці import ЗВИЧНЕ, НЕ_ЗНАЄМО, ПОЗА_ПЕРЕЛІКОМ
from ядро.відтінки import ЗВИЧНІ_НАЗВИ
from ядро.слова_запису import українською
from ядро.слово_кольору import блоки_коду


def річ(рядки, **ще):
    return прочитати(рядки, таблиця.РЕДАКЦІЯ, **ще)


def деталь(рядок):
    д, = річ(f"{рядок}\nplace dress | kind dress").деталі
    return д["what"].слова, д["where"].слова, д["seen"].слова, д.назва


def колір(рядок):
    к, = річ(f"{рядок}\nplace shoes | kind pumps").кольори
    return к


class Деталь(unittest.TestCase):
    def test_спершу_що_потім_де(self):
        self.assertEqual(деталь("d pleats at waist, at once: deep pleats at the side"),
                         (("pleats",), ("waist",), ("at once",), "deep pleats at the side"))
        self.assertEqual(деталь("d bow / tie or cord at back / waist, main: long bow")[:2],
                         (("bow", "tie or cord"), ("back", "waist")))

    def test_слова_навпаки_стають_на_місце(self):
        """Читач міняє їх місцями, лише коли кожне є тільки в чужому переліку."""
        self.assertEqual(деталь("d waist at pleats, at once: deep pleats")[:2], (("pleats",), ("waist",)))
        self.assertEqual(деталь("d pocket at chain, up close: charm")[:2], (("pocket",), ("chain",)))

    def test_помітність_після_двокрапки(self):
        """Коли річ у запиті одна, модель буває дописує назву частини."""
        self.assertEqual(деталь("d slit at front, seen: at once: high slit"),
                         (("slit",), ("front",), ("at once",), "high slit"))

    def test_своє_слово_замість_переліку(self):
        р = річ("d other: strap bar at heel back, up close: metal bar, main: thin\nplace shoes | kind pumps")
        д, = р.деталі
        self.assertEqual((д["what"].слова, д["what"].своє, д["where"].слова, д.назва),
                         (("other",), ("strap bar",), ("heel back",), "metal bar, main: thin"))

    def test_слово_поза_обома_переліками_перепитуємо(self):
        р = річ("d sparkle at waist, at once: glitter\nplace dress | kind dress")
        self.assertEqual(р.деталі[0]["where"].слова, ("waist",))
        self.assertIn(("details.what", ПОЗА_ПЕРЕЛІКОМ, "sparkle"), {(в.ключ, в.чому, в.слово) for в in р.вади})


class Колір(unittest.TestCase):
    def test_частини_й_родина(self):
        к = колір("c base, main, navy, blue, dark, muted, cool: inky navy")
        self.assertEqual([к[ч].слова for ч in ("plain name", "family", "lightness", "purity", "undertone")],
                         [("navy",), ("blue",), ("dark",), ("muted",), ("cool",)])
        чорний = колір("c sole, small, black, , very dark, , neutral: black")["family"]
        self.assertEqual((чорний.стан, чорний.слова), (ЗВИЧНЕ, ("black",)))
        self.assertEqual(колір("c base, main, navy, , dark: navy")["family"].стан, НЕ_ЗНАЄМО)

    def test_своє_слово_має_свою_двокрапку(self):
        к = колір("c base, main, other: oxblood, red, dark: deep oxblood")
        self.assertEqual((к["plain name"].слова, к["plain name"].своє, к["family"].слова, к["lightness"].слова, к.назва),
                         (("other",), ("oxblood",), ("red",), ("dark",), "deep oxblood"))

    def test_її_слово_про_інший_колір(self):
        збережене = {"редакція": таблиця.РЕДАКЦІЯ, "рядки": "c base, main, black: black\nplace shoes | kind pumps"}
        for слово, *чекаємо in (
                ("червоний", "red", ("red",), ()), ("бордовий", "burgundy", ("red",), ("dark",)),
                ("кемел", "camel", ("brown",), ("medium",)), ("теракотовий", "terracotta", ("orange",), ("medium",)),
                ("петроль", "other", ("turquoise",), ("dark",)), ("темний петроль", "other", ("turquoise",), ("very dark",)),
                ("світло-сірий", "grey", ("grey",), ("light",)), ("кавовий", "other", ("brown",), ("very dark",))):
            with self.subTest(слово):
                к, = річ(з_її_кольором(збережене, слово)["рядки"]).кольори
                self.assertEqual([к["plain name"].слова[0], к["family"].слова, к["lightness"].слова], чекаємо)

    def test_кожна_назва_кольору_застосунку_має_родину(self):
        """Назва зі смужки палітри, з екрана «Барви», з переліку запису чи з розмови, вписана у форму речі, не лишає річ без кольору."""
        назви = {*ВІДТІНКИ.values(), *ЗВИЧНІ_НАЗВИ.values(), *(українською("colours.plain name", к) for к in таблиця.слова("colours.plain name")),
                 *(н for к, н in ТАБЛИЦЯ["color_name"].items() if блоки_коду(к))}
        збережене = {"редакція": таблиця.РЕДАКЦІЯ, "рядки": "c base, main, black: black\nplace shoes | kind pumps"}
        for назва in sorted(назви):
            with self.subTest(назва):
                self.assertIsNotNone(слово_запису(назва))
                к, = річ(з_її_кольором(збережене, назва)["рядки"]).кольори
                self.assertTrue(к["family"].знаємо and к["family"].слова)

    def test_власна_назва_не_ховає_її_слова(self):
        """Обидві назви поза переліком — `other`, та кольори різні; її слово заступає й колір, родини якого не знаємо."""
        for давнє in ("other: denim blue, blue, medium, muted, cool: denim blue", "other: антрацит: антрацит"):
            збережене = {"редакція": таблиця.РЕДАКЦІЯ, "рядки": f"c base, main, {давнє}\nplace shoes | kind pumps"}
            for слово, родина in (("ягідний", ("red",)), ("сапфіровий", ())):
                with self.subTest(давнє, слово=слово):
                    к, = річ(з_її_кольором(збережене, слово)["рядки"]).кольори
                    self.assertEqual(к["family"].слова, родина)
                    self.assertNotIn(к["plain name"].своє[0], давнє)

    def test_та_сама_назва_побаченого_не_міняє(self):
        збережене = {"редакція": таблиця.РЕДАКЦІЯ, "рядки": "c base, main, burgundy, red, medium, clear, cool: wine\nplace shoes | kind pumps"}
        self.assertEqual(з_її_кольором(збережене, "бордовий")["рядки"], збережене["рядки"])

    def test_невідоме_слово_не_лишає_давнього_кольору(self):
        збережене = {"редакція": таблиця.РЕДАКЦІЯ, "рядки": "c base, main, black: black\nplace shoes | kind pumps"}
        к, = річ(з_її_кольором(збережене, "антрацит")["рядки"]).кольори
        self.assertEqual((к["plain name"].своє, к["family"].слова), (("антрацит",), ()))

    def test_її_колір_міняє_саму_річ_а_смужки_й_ґудзики_лишає(self):
        збережене = {"редакція": таблиця.РЕДАКЦІЯ, "рядки": "\n".join((
            "c base, main, black, black, very dark, , neutral: deep black", "c pattern, noticeable, white: white stripes",
            "c trim, small, black: ribbed cuffs", "c trim, small, gold: buttons", "place top | kind long-sleeve tee",
            "pattern stripe; size medium", "more: sailor top"))}
        нове = з_її_словом(збережене, "темно-синя")
        self.assertEqual([(к["where"].слова, к["plain name"].слова) for к in річ(нове["рядки"]).кольори],
                         [(("base",), ("navy",)), (("pattern",), ("white",)), (("trim",), ("gold",))])
        self.assertIn("she corrects the photo: navy; sailor top", нове["рядки"], "стилістка знає, чиє слово старше")
        self.assertEqual(з_її_словом(нове, "темно-синій"), нове, "вдруге міняти нічого")
        self.assertEqual(з_її_словом(збережене, "чорний")["рядки"], збережене["рядки"], "те саме слово точного не стирає")

    def test_колір_вона_каже_в_будь_якій_формі(self):
        for слово, чекаємо in (("темно-сині", ("navy", None)), ("Темно-коричневі", ("brown", "dark")), ("світло-сіра", ("grey", "light")),
                               ("м’ятне", ("mint", None)), ("айворі", ("off-white", None)), ("нісенітниця", None)):
            with self.subTest(слово):
                self.assertEqual(слово_запису(слово), чекаємо)

    def test_її_слово_заступає_відповідь_запису(self):
        збережене = {"редакція": таблиця.РЕДАКЦІЯ, "рядки": "\n".join((
            "c base, main, grey: grey", "c pattern, small, blue: dots", "place dress | kind dress | warms slightly",
            "material fine jersey; where outside | material mesh; where inside | origin ? ", "pattern dots; size small"))}
        нове = з_її_словом(збережене, умови={"kind": ["tunic"], "warms": ["well"], "material.what": ["wool suiting"],
                                            "origin": ["natural"], "pattern": ["none"]})
        р = річ(нове["рядки"])
        self.assertEqual((р["place"].слова, р["kind"].слова, р["warms"].слова), (("top",), ("tunic",), ("well",)))
        self.assertEqual([м["what"].слова for м in р.матеріали], [("mesh",), ("wool suiting",)])
        self.assertEqual((р.походження["wool"].слова, р.рисунки, len(р.кольори)), (("natural",), (), 1))


class Питання(unittest.TestCase):
    def test_крапка_з_комою_після_назви_питання(self):
        р = річ("place shoes | kind pumps | shine; amount faint")
        self.assertEqual((р["shine.amount"].слова, [в for в in р.вади if not в.ключ]), (("faint",), []))

    def test_повторна_відповідь_що_кольорів_нема(self):
        рядки = "photos show this item\nplace necklace | kind pendant | metal gold"
        ключі = [{в.ключ for в in річ(рядки, доповнення=ще).вади} for ще in ("", "colours none")]
        self.assertIn("colours", ключі[0])
        self.assertNotIn("colours", ключі[1])

    def test_стала_частина_англійською(self):
        """Українською лишаються тільки розділи корпусу."""
        своє = запит_запису._ПРАВИЛА["woman"]["вступ"] + таблиця.текст() + запит_запису.ЩЕ_РАЗ
        self.assertNotRegex(своє, "[а-яіїєґА-ЯІЇЄҐ]")

    def test_інше_на_шкалі_сходинки_не_називає(self):
        р = річ("place set | kind matching set\npurpose other: table decor\nsleeve other: none, bottoms only")
        self.assertEqual((р["sleeve"].стан, р["sleeve"].слова, р["sleeve"].своє), (НЕ_ЗНАЄМО, (), ("none, bottoms only",)))
        self.assertEqual([в for в in р.вади if в.ключ == "sleeve"], [])


if __name__ == "__main__":
    unittest.main()
