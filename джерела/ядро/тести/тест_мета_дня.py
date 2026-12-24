"""Мета дня й намір: одне прочитання для запиту, добору й суду (#6438, група B)."""
from unittest import TestCase

from ядро import намір, силует, теми_поради
from ядро.мета_дня import ТИПОВА, мета_дня
from ядро.поняття import Факт, Ситуація

ВАЖЛИВЕ = "what_matters_to_her_that_day_and_what_she_will_not_wear"


def _сит(**поля):
    return Ситуація(1, поля)


def _слова(значення, уривок="так"):
    return Факт(значення, "її_слова", уривок)


def _плитка(значення):
    return Факт(значення, "форма")


class МетаДня(TestCase):
    def test_не_казала_нічого_не_відома_а_для_очей_типова(self):
        м = мета_дня(_сит())
        self.assertEqual((м.мета, м.зони, м.важливо, м.відома), (None, (), (), False))
        self.assertEqual(м.для_очей, ТИПОВА)

    def test_відома_за_метою_чи_зонами_з_будь_якого_джерела(self):
        for поля in ({"мета": _слова("conceal")}, {"мета_зони": _плитка(("hips",))}):
            with self.subTest(поля=поля):
                self.assertTrue(мета_дня(_сит(**поля)).відома)

    def test_мета_яку_лише_вивела_модель_її_метою_не_є(self):
        """Паспорт «Посадка», п.7: напрям — лише з її слів чи плитки; добір, суд і підписи читають те саме."""
        from ядро.величини.розміщення import зони_мети
        from ядро.правила_речі.постать_і_силует import факти_дня

        день = _сит(мета=Факт("conceal", "вивела", "ховаю"), мета_зони=Факт(("hips", "bust"), "вивела", "стегна"),
                    мета_важливо=Факт(("taller",), "вивела", "вища"))
        м = мета_дня(день)
        self.assertEqual((м.мета, м.зони, м.важливо, м.відома, м.для_очей), (None, (), (), False, ТИПОВА))
        self.assertFalse(м.вище)
        self.assertEqual(зони_мети(день), ())
        self.assertEqual(факти_дня(день, None), {"краї": {}, "груди": False, "зони": (), "вище": False,
                                                   "рух": (), "сидить": False, "сходи_коліна": False})
        self.assertEqual(силует.мета(день), {})
        self.assertIn(ВАЖЛИВЕ, теми_поради.теми(день))
        self.assertFalse(намір.прочитати(день).тихо)

    def test_лише_важливе_мету_не_робить_відомою(self):
        м = мета_дня(_сит(мета_важливо=_плитка(("taller",))))
        self.assertFalse(м.відома)
        self.assertTrue(м.вище)

    def test_названа_мета_для_очей_словом_плитки(self):
        self.assertEqual(мета_дня(_сит(мета=_слова("conceal"))).для_очей, "приховати")

    def test_тема_запрошення_про_мету_питає_лише_коли_нема_ні_мети_ні_зон(self):
        """Питання одне — про мету й про те, чого вона не вдягне, — тож мовчить воно, коли є і те, і те (#7295)."""
        межі = {"відмови": Факт((), "її_слова", "без обмежень")}
        self.assertIn(ВАЖЛИВЕ, теми_поради.теми(_сит(**межі)))
        self.assertNotIn(ВАЖЛИВЕ, теми_поради.теми(_сит(мета_зони=_плитка(("hips",)), **межі)))
        self.assertNotIn(ВАЖЛИВЕ, теми_поради.теми(_сит(мета=_слова("flatter"), **межі)))

    def test_підписи_силуету_бачать_зони_з_плитки_так_само_як_добір(self):
        зони = _плитка(("hips",))
        в = силует.мета(_сит(мета_зони=зони, мета=_слова("conceal", "щоб не видно")))
        self.assertEqual(в["zones"], {"value": ("hips",), "source": "hand"})
        self.assertEqual(в["goal"], {"value": "conceal", "quote": "щоб не видно", "source": "her_words"})
        self.assertEqual(силует.мета(_сит()), {})


class Наміри(TestCase):
    @staticmethod
    def _історія(*коди):
        return tuple(_слова(к, "слова") for к in коди)

    def _задум(self, *коди, **поля):
        return намір.прочитати(_сит(намір=self._історія(*коди), **поля))

    def test_наміри_однієї_групи_діють_разом_головний_той_що_додає_своє(self):
        з = self._задум("comfort_first", "conventional")
        self.assertEqual(з.наміри, ("comfort_first", "conventional"))
        self.assertEqual(з.намір, "comfort_first")

    def test_новий_намір_іншої_групи_знімає_попередні(self):
        з = self._задум("statement", "comfort_first")
        self.assertEqual((з.наміри, з.намір, з.помітно), (("comfort_first",), "comfort_first", False))
        з = self._задум("conventional", "statement")
        self.assertEqual((з.наміри, з.намір, з.помітно), (("statement",), "statement", True))

    def test_невідомий_код_у_кінці_не_стирає_відомого(self):
        з = self._задум("statement", "grunge")
        self.assertEqual((з.намір, з.помітно), ("statement", True))

    def test_мета_тихо_сильніша_за_намір(self):
        з = self._задум("statement", мета=_слова("conceal"))
        self.assertTrue(з.тихо)

    def test_без_наміру_задуму_нема(self):
        з = намір.прочитати(_сит())
        self.assertEqual((з.намір, з.наміри, з.увага), (None, (), None))
