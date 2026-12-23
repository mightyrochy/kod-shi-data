"""Тема 11: як носять верхній шар, проходить від будови запису й слова стилістки до заяви."""

import unittest

from ядро import величини
from ядро.величини.носіння_верхнього_шару import має_пояс, поли_шару
from ядро.поняття import Ситуація
from ядро.правила_речі.основа import запис as запис_речі
from ядро.тести.величини_спільне import _погода, _р


class НосінняВерхньогоШару(unittest.TestCase):
    def test_знімний_капюшон(self):
        """K-OUT-40: знімний капюшон дає два способи носити; пояс і відкрите двобортне зауваження не дістають."""
        жилет = _р("жилет", "place outer layer | kind vest | closure front single-breasted | removable hood")
        куртка = _р("куртка", "place outer layer | kind jacket | closure front double-breasted | own belt is sewn on")
        адреси = {жилет.ід: "1", куртка.ід: "2"}
        носіння = [{"item": н, "unbuttoned": "yes"} for н in адреси.values()]
        заяви = {код: н for _, код, н, _ in величини.заяви(адреси, Ситуація(1), [жилет, куртка], носіння=носіння)}
        self.assertEqual(заяви["detachable_hood_configuration_axis"], ("1",))
        self.assertFalse([код for код in заяви if "belt" in код])

    def test_пояс_і_поли_за_новим_записом(self):
        """Слово стилістки, далі мороз (K-OUT-01), далі будова застібки (K-OUT-09); без відповіді запису — невідомо."""
        for пояс, є in (("removable", True), ("sewn on", True), ("none", False), ("?", None)):
            with self.subTest(пояс=пояс):
                річ = _р("п", "place outer layer | kind coat" + (f" | own belt is {пояс}" if пояс else ""))
                self.assertIs(має_пояс(запис_речі(річ)), є)
        for поли, смуга, слово, стан in (
                ("single-breasted", "cool", None, "open"), ("single-breasted", "frost", None, "closed"),
                ("single-breasted", "frost", "yes", "open"), ("double-breasted", "cool", None, "closed"),
                ("double-breasted", "cool", "yes", "open"), ("wrap", "mild", None, "closed"),
                ("does not meet", "frost", None, "open"), ("does not open", "cool", None, "closed"),
                ("", "cool", None, None), ("", "cold", None, None)):
            with self.subTest(поли=поли, смуга=смуга, слово=слово):
                річ = _р("п", "place outer layer | kind coat" + (f" | closure front {поли}" if поли else ""))
                self.assertEqual(поли_шару(запис_речі(річ), {"unbuttoned": слово}, _погода(смуга)), стан)
