"""Слова й позначки погоди (`слова_правил/погода.py`): у який день і про яку річ вони доходять до стилістки."""
import unittest
from dataclasses import replace

from ядро import під_день, слова_правил
from ядро.поняття import Етап, Річ, Факт
from ядро.тести.ситуації import ситуація

СОНЦЕ, ПРИКРАСА = "hot in direct sun", "decorative, not warm"


def _річ(слот, колір="black", **код):
    барва = {"color": колір, "відтінки": [(колір, 1.0)]}
    return Річ(ід=f"{слот}-{колір}-{код}", слот=слот, код={п: Факт(в, "крамниця") for п, в in код.items()},
               поля={"колір": Факт(барва, "крамниця") if колір else Факт()})


def _день(погода=None, етапи=None, **сказала):
    с = ситуація("ж3")
    факти = {п: Факт(в, "форма") for п, в in сказала.items()}
    if погода is not None:
        факти["смуга_погоди"] = Факт(погода, "форма")
    if етапи is not None:
        факти["етапи"] = етапи
    return під_день.день(replace(с, сказала={**с.сказала, **факти}))


def _коди(день, *речі, вид="складання"):
    return {п["id"] for п in слова_правил.для(вид, день, речі)}


class ТемнеНаСонці(unittest.TestCase):
    """K-WEA-03: темне й облягле; число 55 і саме сонце — не для відсіву."""

    ОБЛЯГЛЕ = _річ("сукня", fit="tight")

    def test_позначка_й_слово_в_спеку(self):
        день = _день("hot", (Етап("парк", місце="park", надворі=True, частина_дня="day"),))
        self.assertEqual(слова_правил.позначки(день, self.ОБЛЯГЛЕ), [СОНЦЕ])
        self.assertIn("K-WEA-03", _коди(день, self.ОБЛЯГЛЕ))

    def test_вільне_світле_чи_невідоме_без_позначки(self):
        день = _день("hot")
        for річ in (_річ("сукня", fit="relaxed"), _річ("сукня", "white", fit="tight"), _річ("сукня"),
                    _річ("сукня", None, fit="tight"), _річ("взуття", fit="tight")):
            with self.subTest(річ=річ.ід):
                self.assertEqual(слова_правил.позначки(день, річ), [])
                self.assertNotIn("K-WEA-03", _коди(день, річ))

    def test_не_спека_або_лише_вечір_без_позначки(self):
        вечір = (Етап("увечері в парку", місце="park", надворі=True, частина_дня="evening"),)
        for день in (_день("warm"), _день("hot", вечір)):
            self.assertEqual(слова_правил.позначки(день, self.ОБЛЯГЛЕ), [])


class ШарНіг(unittest.TestCase):
    """K-WEA-07: під штани в мороз — теплі колготки; слово доходить у холод і лише коли є що вкривати ноги."""

    def test_у_холод_про_низ_сукню_й_комплект(self):
        for слот in ("низ", "сукня", "комплект"):
            for вид in ("складання", "ремонт", "вибір"):
                with self.subTest(слот=слот, вид=вид):
                    self.assertIn("K-WEA-07", _коди(_день("frost"), _річ(слот), вид=вид))
        self.assertNotIn("K-WEA-07", _коди(_день("frost"), _річ("верх")))
        self.assertNotIn("K-WEA-07", _коди(_день("mild"), _річ("низ")))


class ЛегкийШарф(unittest.TestCase):
    """K-WEA-08: легка хустка в холод — прикраса, а не тепло."""

    def test_легка_хустка_в_холод_прикраса(self):
        хустка, теплий = _річ("шарф", warmth="light"), _річ("шарф", warmth="warm")
        for смуга in ("cold", "frost", "deep_frost"):
            with self.subTest(смуга=смуга):
                день = _день(смуга)
                self.assertEqual(слова_правил.позначки(день, хустка), [ПРИКРАСА])
                self.assertEqual(слова_правил.позначки(день, теплий), [])
                self.assertIn("K-WEA-08", _коди(день, хустка, теплий))
                self.assertNotIn("K-WEA-08", _коди(день, теплий))

    def test_улітку_чи_без_запису_тепла_мовчить(self):
        self.assertEqual(слова_правил.позначки(_день("warm"), _річ("шарф", warmth="light")), [])
        self.assertEqual(слова_правил.позначки(_день("frost"), _річ("шарф")), [])


class СловаХолоду(unittest.TestCase):
    ПАЛЬТО = _річ("верхній_шар", kind="coat", warmth="warm")

    def test_мороз(self):
        self.assertIn("K-OUT-01", _коди(_день("frost"), self.ПАЛЬТО))
        self.assertNotIn("K-OUT-01", _коди(_день("frost"), _річ("верх")))
        self.assertNotIn("K-OUT-01", _коди(_день("cool"), self.ПАЛЬТО))
        self.assertIn("K-OUT-16", _коди(_день("frost"), вид="вибір"))
        self.assertNotIn("K-OUT-16", _коди(_день("mild"), вид="вибір"))

    def test_плащ_у_холод(self):
        плащ = _річ("верхній_шар", kind="coat", fabric_type="raincoat_fabric", insulation="none")
        self.assertIn("K-OUT-20", _коди(_день("cold"), плащ))
        self.assertNotIn("K-OUT-20", _коди(_день("cool"), плащ))
        self.assertNotIn("K-OUT-20", _коди(_день("cold"), self.ПАЛЬТО))

    def test_вітер_лише_коли_вона_сказала(self):
        self.assertIn("K-OUT-24", _коди(_день("frost", смуга_вітру="strong"), self.ПАЛЬТО))
        self.assertNotIn("K-OUT-24", _коди(_день("frost"), self.ПАЛЬТО))
        self.assertNotIn("K-OUT-24", _коди(_день("warm", смуга_вітру="strong"), self.ПАЛЬТО))

    def test_обсяг_слів_погоди_звичайного_дня(self):
        з_погоди = {с.код for с in слова_правил.ЧАСТИНИ["погода"].СЛОВА}
        речі = (self.ПАЛЬТО, _річ("шарф", warmth="light"), _річ("сукня", fit="tight"))
        for смуга in ("deep_frost", "frost", "cold", "cool", "mild", "warm", "hot"):
            слова = [с for с in слова_правил.для("складання", _день(смуга), речі) if с["id"] in з_погоди]
            self.assertLess(sum(len(с["rule"]) for с in слова), 800, смуга)


if __name__ == "__main__":
    unittest.main()
