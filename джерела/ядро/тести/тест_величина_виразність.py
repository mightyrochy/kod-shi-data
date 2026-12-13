"""Свідчення виразності за записом речі й носінням (тема 4, X.2, XII.2–3, тема 10, K-ACC-06)."""

import unittest

from ядро.тести.величини_спільне import _одяг
from ядро.виразність import прочитати


class Виразність(unittest.TestCase):
    def test_розстебнутий_шар_і_видимість_сукні(self):
        """Розстебнуте пальто засвідчує жест, видима сукня додає фактуру, колір і оздоблення."""
        пальто = _одяг("пальто", "верхній_шар", kind="coat", surface="smooth", print="none",
                       colour=[{"shade": "dark_gray", "share": 1}])
        сукня = _одяг("сукня", "сукня", kind="dress", surface="ribbed", print="none",
                      colour=[{"shade": "strong_blue", "share": 1}], details=[{"what": "embroidery", "where": "hem"}])
        речі = (пальто, сукня)
        розстебнуто = {пальто.ід: {"unbuttoned": "yes"}}
        невідомо = прочитати(речі, розстебнуто, 0)
        self.assertEqual(невідомо.джерела, {"i7"})
        self.assertEqual(невідомо.ролі, (True, None))
        self.assertFalse(невідомо.фактури)

        сховано = прочитати(речі, {**розстебнуто, сукня.ід: {"visible_under_coat": "no"}}, 0)
        self.assertEqual(сховано.джерела, {"i7"})
        self.assertEqual(сховано.ролі, (True,))
        self.assertIsNone(сховано.колір)

        видно = прочитати(речі, {**розстебнуто, сукня.ід: {"visible_under_coat": "yes"}}, 0)
        self.assertEqual(видно.джерела, {"i1", "i3", "i4", "i7"})
        self.assertTrue(видно.фактури)
        self.assertEqual(видно.колір, сукня.ід)
        for задум in ("conventional", "comfort_first", "context_optimal"):
            with self.subTest(задум=задум):
                self.assertIs(видно.достатньо(задум), True)
        for задум in ("fashion-forward", None, "невідомо"):
            with self.subTest(задум=задум):
                self.assertIsNone(видно.достатньо(задум))

    def test_певний_контраст_фактур_при_неповному_складі(self):
        """Друга певна фактура засвідчує контраст, навіть коли є доповнення без запису."""
        верх = _одяг("сорочка", "верх", kind="shirt", surface="smooth")
        непевна = _одяг("спідниця", "низ", kind="skirt", surface={"не_певний": ["smooth", "short_pile"]})
        нижня = прочитати((верх, непевна), {}, 1)
        self.assertFalse(нижня.джерела)
        self.assertFalse(нижня.фактури)
        self.assertIsNone(нижня.достатньо("conventional"))

        певна = _одяг("спідниця", "низ", kind="skirt", surface="short_pile")
        нижня = прочитати((верх, певна), {}, 1)
        self.assertEqual(нижня.джерела, {"i1"})
        self.assertTrue(нижня.фактури)
        self.assertIs(нижня.достатньо("conventional"), True)

    def test_місце_аксесуара_в_образі_невідоме(self):
        """Запис аксесуара сам по собі не повідомляє, як він розміщений на людині."""
        сукня = _одяг("сукня", "сукня", surface="smooth", print="none",
                      colour=[{"shade": "dark_gray", "share": 1}])
        шарф = _одяг("шарф", "шарф", surface="smooth", print="none",
                     colour=[{"shade": "dark_gray", "share": 1}])
        ознаки = прочитати((сукня, шарф), {}, 0)
        self.assertEqual(ознаки.ролі, (True, True))
        self.assertNotIn("i6", ознаки.джерела)
        self.assertIsNone(ознаки.достатньо("conventional"))

    def test_видимий_виразний_принт(self):
        """Тема 10, K-ACC-06 прямо називає принт джерелом виразності."""
        сукня = _одяг("сукня", "сукня", print=[
            {"motif": "stripes", "placement": "all_over", "scale": "large", "contrast": "high"},
        ])
        ознаки = прочитати((сукня,), {}, 0)
        self.assertTrue(ознаки.формула)
        self.assertIs(ознаки.достатньо("conventional"), True)

    def test_фактури_видимих_частин_комплекту(self):
        """Запис комплекту може дати певний контраст фактур у полях його частин."""
        комплект = _одяг("комплект", "комплект", parts=[
            {"slot": "верх", "kind": "shirt", "surface": "smooth"},
            {"slot": "низ", "kind": "trousers", "surface": "ribbed"},
        ])
        ознаки = прочитати((комплект,), {}, 0)
        self.assertIn("i1", ознаки.джерела)
        self.assertTrue(ознаки.фактури)
