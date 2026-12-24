"""РП-32. Які саме речі пов'язані кольором."""
from unittest import TestCase

from ядро.відтінки import факт
from ядро.величини.схема import Схема
from ядро.кольори_схеми import кольори_схеми
from ядро.опори import опори
from ядро.поняття import НЕ_ПЕВНИЙ, Річ
from ядро.тести.записи_проб import місце_слота, річ_запису


def _річ(слот, код="light_pink"):
    колір = факт({"значення": [{"код": код, "частка": 1}], "джерело": "фото"}, "")
    return Річ(слот, слот, поля={"колір": колір})


def _опори(*речі, носіння=None, схема=None):
    return list(опори(речі, {р.ід: н for н, р in enumerate(речі, 1)}, носіння, схема=схема))


class ПовторАкценту(TestCase):
    """K-COMP-05: акцент плану дня на двох окремих місцях (#6768)."""
    СХЕМА = Схема("neutrals_plus_accent", кольори=кольори_схеми("нейтрали+акцент", None, сім_я_акценту="red"))

    def акцент(self, *речі, схема=СХЕМА, **к):
        return [(іди, дані["факти"]) for правило, код, іди, дані in _опори(*речі, схема=схема, **к)
                if (правило, код) == ("K-COMP-05", "scheme_accent_repeated")]

    def test_два_місця_опора(self):
        сірий = _річ("верх", "medium_gray")
        self.assertEqual(self.акцент(сірий, _річ("сумка", "vivid_red"), _річ("взуття", "deep_red")),
                         [((2, 3), {"families": ["red"]})])
        self.assertEqual([з[0] for з in self.акцент(_річ("сукня", "vivid_red"), _річ("сумка", "vivid_red"))], [(1, 2)])

    def test_самотній_чужий_чи_без_плану_мовчить(self):
        сірий, сумка = _річ("верх", "medium_gray"), _річ("сумка", "vivid_red")
        self.assertFalse(self.акцент(сірий, сумка))
        self.assertFalse(self.акцент(сумка, _річ("взуття", "vivid_blue")))
        self.assertFalse(self.акцент(_річ("сумка", "dark_reddish_brown"), _річ("взуття", "dark_reddish_brown")), "бурі")
        self.assertFalse(self.акцент(сумка, _річ("взуття", "vivid_red"), схема=None))
        self.assertFalse(self.акцент(сумка, _річ("взуття", "vivid_red"), схема=Схема("tonal", кольори=кольори_схеми(
            "тональна", 30))))

    def test_невидиме_чи_непевне_місце_не_лічиться(self):
        сумка, сукня, шар = _річ("сумка", "vivid_red"), _річ("сукня", "vivid_red"), _річ("верхній_шар", "black")
        self.assertFalse(self.акцент(сумка, сукня, шар))
        self.assertTrue(self.акцент(сумка, сукня, шар, носіння={"сумка": {"visible_under_coat": "yes"},
                                                               "сукня": {"visible_under_coat": "yes"}}))
        колір = факт({"значення": НЕ_ПЕВНИЙ, "межі": ["vivid_red", "vivid_orange"], "джерело": "фото"}, "")
        self.assertFalse(self.акцент(сумка, Річ("взуття", "взуття", поля={"колір": колір})))

    def test_ті_самі_речі_не_називає_двічі(self):
        опори_ = _опори(_річ("сумка", "vivid_red"), _річ("взуття", "vivid_red"), схема=self.СХЕМА)
        self.assertEqual([о[0] for о in опори_], ["K-COMP-05"])


class СпільнийВідтінок(TestCase):
    def test_видимість_кожного_аксесуара(self):
        речі = tuple(map(_річ, ("сумка", "пояс", "сережки", "взуття", "верхній_шар", "сукня")))
        носіння = {"сумка": {"visible_under_coat": "yes"}, "взуття": {"visible_under_coat": "yes"},
                   "пояс": {"visible_under_coat": "no"}, "верхній_шар": {"unbuttoned": "yes"},
                   "сукня": {"visible_under_coat": "yes"}}
        опора, = _опори(*речі, носіння=носіння)
        self.assertEqual(опора[:3], ("РП-32", "accessories_share_shade", (1, 4)))
        self.assertEqual(опора[3]["факти"], {"shade": "light_pink", "match": "same"})
        носіння["сумка"]["visible_under_coat"] = "no"
        self.assertFalse(_опори(*речі, носіння=носіння))

    def test_певний_код_а_не_родина_чи_можливість(self):
        сумка = _річ("сумка")
        колір = факт({"значення": НЕ_ПЕВНИЙ, "межі": ["light_pink", "deep_pink"], "джерело": "фото"}, "")
        сережки = Річ("сережки", "сережки", поля={"колір": колір})
        self.assertFalse(_опори(сумка, сумка, _річ("взуття", "deep_pink"), сережки))
        self.assertFalse(_опори(_річ("сумка", "dark_gray"), _річ("взуття", "dark_gray")))

    def test_R_COL_02_різні_блоки_близькі_а_не_одні(self):
        from ядро.оцінка_фото import СЛОВА as слова_фото

        опора, = _опори(_річ("сумка", "moderate_yellow"), _річ("взуття", "grayish_yellow"))
        self.assertEqual(опора[3]["факти"]["match"], "close")
        поле, слова = слова_фото["accessories_share_shade"]
        self.assertNotIn("одного", слова[опора[3]["факти"][поле]])

    def test_повтор_у_рисунку(self):
        for частка in (0, 0.1):
            колір = факт({"значення": [{"код": "dark_gray", "частка": 1 - частка},
                                       {"код": "light_pink", "частка": частка}], "джерело": "фото"}, "")
            сумка = Річ("сумка", "сумка", поля={"колір": колір})
            self.assertEqual(bool(_опори(сумка, _річ("взуття"))), частка > 0)


class СпільнийВідтінокЗаНовимЗаписом(TestCase):
    """Слово покриває кілька блоків, тож «той самий відтінок» з нього не випливає; вимір із фото дає один блок."""

    def _аксесуар(self, слот, вимір=None, колір="red, red, medium, clear, warm"):
        поля = {} if вимір is None else {"колір": факт({"значення": вимір, "джерело": "фото"}, "")}
        місце = місце_слота(слот)
        return річ_запису(f"place {місце} | kind {місце}\nc base, main, {колір}: {колір.split(',')[0]}",
                          слот, поля=поля)

    def test_однакові_слова_опора_без_точного_збігу(self):
        опора, = _опори(self._аксесуар("сумка"), self._аксесуар("пояс"))
        self.assertEqual(опора[:3], ("РП-32", "accessories_share_shade", (1, 2)))
        self.assertEqual(опора[3]["факти"], {"shade": "strong_red", "match": "close"})

    def test_тепло_сусіднє_не_розводить(self):
        речі = (self._аксесуар("сумка"), self._аксесуар("пояс", колір="red, red, medium, clear, ?"))
        опора, = _опори(*речі)
        self.assertEqual(опора[3]["факти"], {"shade": "strong_red", "match": "close"})

    def test_різні_слова_нейтралі_й_неповні_мовчать(self):
        for перший, другий in (
                ("red, red, medium, clear, warm", "red, red, dark, clear, warm"),
                ("red, red, medium, clear, warm", "red, red, medium, clear, cool"),
                ("red, red, medium, clear, warm", "raspberry, red, medium, clear, warm"),
                ("red, red, ?, clear, warm", "red, red, ?, clear, warm"),
                ("black, black, very dark, ?, neutral", "black, black, very dark, ?, neutral")):
            with self.subTest(перший=перший, другий=другий):
                self.assertFalse(_опори(self._аксесуар("сумка", колір=перший), self._аксесуар("пояс", колір=другий)))
