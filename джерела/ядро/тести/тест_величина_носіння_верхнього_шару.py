"""Тема 11: як носять верхній шар, проходить від будови запису й слова стилістки до заяви."""

import unittest

from ядро import величини
from ядро.величини.носіння_верхнього_шару import стан_піл
from ядро.поняття import Ситуація
from ядро.тести.величини_спільне import _одяг, _погода

_ПОЯС = "double_breasted_belt_hangs_when_open"


class НосінняВерхньогоШару(unittest.TestCase):
    def test_пояс_і_капюшон_записаних_речей(self):
        """K-OUT-35: суперечність лише там, де двобортне з незнімним поясом заявлено відкритим. K-OUT-40: знімний капюшон."""
        жилет = _одяг("ж-04643@wearme.ua", "верхній_шар", kind="vest", hood="detachable",
                      front_closure="single_breasted", extras=[{"what": "pouch", "detachable": "no"}])
        пальто = _одяг("ж-04759@feelyou.com.ua", "верхній_шар", kind="coat", hood="none",
                       front_closure="double_breasted", extras=[{"what": "belt", "detachable": "yes"}])
        куртка = _одяг("ж-02759@sunwin-store.com", "верхній_шар", kind="jacket", hood="none",
                       front_closure="double_breasted", extras=[{"what": "belt", "detachable": "no"}])
        речі = [жилет, пальто, куртка]
        адреси = {р.ід: str(i) for i, р in enumerate(речі, 1)}
        for відкрито, пояс in (("yes", ("3",)), ("no", None), (None, None)):
            with self.subTest(відкрито=відкрито):
                носіння = [{"item": н, "unbuttoned": відкрито} for н in адреси.values()]
                заяви = {код: н for _, код, н, _ in величини.заяви(адреси, Ситуація(1), речі, носіння=носіння)}
                self.assertEqual(заяви["detachable_hood_configuration_axis"], ("1",))
                self.assertEqual(заяви.get(_ПОЯС), пояс)

    def test_стан_піл(self):
        """Слово стилістки, далі мороз (K-OUT-01), далі будова застібки (K-OUT-09); без запису — невідомо."""
        for застібка, смуга, слово, стан in (
                ("single_breasted", "cool", None, "open"), ("single_breasted", "frost", None, "closed"),
                ("single_breasted", "frost", "yes", "open"), ("double_breasted", "cool", None, "closed"),
                ("double_breasted", "cool", "yes", "open"), ("wrap", "mild", None, "closed"),
                ("open", "frost", None, "open"), ("невідомо", "cool", None, None), ("невідомо", "cold", None, "closed")):
            with self.subTest(застібка=застібка, смуга=смуга, слово=слово):
                річ = _одяг("п", "верхній_шар", kind="coat", front_closure=застібка)
                self.assertEqual(стан_піл(річ, {"unbuttoned": слово}, _погода(смуга)), стан)
