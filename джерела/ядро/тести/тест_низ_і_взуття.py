"""K-SHO-01 і K-SHO-02 у суді фото за записами речей і носіння."""
import unittest

from ядро import річ, суд
from ядро.поняття import Ситуація, Вирок


_ПРОПОРЦІЯ = "K-SHO-01"
_МАСА = "K-SHO-02"
_ЛЕГШЕ = "outfit_footwear_lighter_than_bottom"
_ВАЖЧЕ = "outfit_footwear_heavier_than_bottom"
_ТВІД = {"fabric_type": "tweed", "thickness": "thick", "surface": "textured"}
_ШИФОН = {"fabric_type": "chiffon", "thickness": "thin", "surface": "smooth"}


def _запис(ід, місце, **код):
    return річ.з_фото({"ід": ід, "фото": "ф1", "слот": місце,
                      "мітки_речі": {"місце": місце, "код": код}})


def _сукня(**поля):
    return _запис("низ", "сукня", kind="dress", **{"length": "below_knee", **поля})


def _човники():
    return _запис("взуття", "взуття", kind="shoes", fastening="none", heel_cm=6, shoe_height="foot")


def _чоботи(**поля):
    return _запис("взуття", "взуття", kind="boots", **{"shoe_height": "knee", **поля})


class НизІВзуття(unittest.TestCase):
    def _суд(self, речі, носіння=()):
        вирок = суд.судити_фото(речі, Ситуація(1), {}, носіння=носіння)
        self.assertIsInstance(вирок, Вирок, вирок)
        return вирок

    def _стан_пропорції(self, вирок):
        return вирок.чекліст[_ПРОПОРЦІЯ]["стан"]

    def _заяви_маси(self, вирок):
        return [(з.код, з.речі) for з in вирок.заяви if з.правило == _МАСА]

    def test_видимий_поділ_без_взуття_не_має_входу(self):
        вирок = self._суд({"низ": _сукня()}, ({"item": "низ", "hem_visible": "yes"},))
        self.assertEqual(self._стан_пропорції(вирок), "немає_входу")
        self.assertEqual(self._заяви_маси(вирок), [])

    def test_видимий_поділ_невідомої_довжини_не_має_входу(self):
        речі = {"низ": _сукня(length="невідомо"), "взуття": _човники()}
        вирок = self._суд(речі, ({"item": "низ", "hem_visible": "yes"},))
        self.assertEqual(self._стан_пропорції(вирок), "немає_входу")
        self.assertEqual(self._заяви_маси(вирок), [])

    def test_видимість_подолу_має_значення_на_фото(self):
        речі = {"низ": _сукня(**_ТВІД), "взуття": _човники()}
        видимий = self._суд(речі, ({"item": "низ", "hem_visible": "yes"},))
        self.assertEqual(self._стан_пропорції(видимий), "суджено")
        self.assertEqual(self._заяви_маси(видимий), [(_ЛЕГШЕ, ("низ", "взуття"))])
        for видно in ("no", "unknown"):
            with self.subTest(видно=видно):
                прихований = self._суд(речі, ({"item": "низ", "hem_visible": видно},))
                self.assertNotEqual(self._стан_пропорції(прихований), "суджено")
                self.assertEqual(self._заяви_маси(прихований), [])

    def test_розстебнутий_шар_відкриває_низ_а_закритий_ховає(self):
        пальто = _запис("шар", "верхній_шар", kind="coat", length="ankle", front_closure="single_breasted")
        речі = {"низ": _сукня(**_ТВІД), "взуття": _човники(), "шар": пальто}
        відкрито = self._суд(речі, ({"item": "шар", "unbuttoned": "yes"},
                                    {"item": "низ", "hem_visible": "yes", "visible_under_coat": "yes"}))
        закрито = self._суд(речі, ({"item": "шар", "unbuttoned": "no"},
                                  {"item": "низ", "hem_visible": "no", "visible_under_coat": "no"}))
        self.assertEqual(self._стан_пропорції(відкрито), "суджено")
        self.assertEqual(self._заяви_маси(відкрито), [(_ЛЕГШЕ, ("низ", "взуття"))])
        self.assertNotEqual(self._стан_пропорції(закрито), "суджено")
        self.assertEqual(self._заяви_маси(закрито), [])

    def test_верхній_шар_вище_обох_країв_не_ховає_стик_без_даних_носіння(self):
        основа = {"низ": _сукня(**_ТВІД), "взуття": _човники()}
        for застібка in ("single_breasted", "open", "невідомо"):
            with self.subTest(застібка=застібка):
                шар = _запис("шар", "верхній_шар", kind="coat", length="hip", front_closure=застібка)
                вирок = self._суд({**основа, "шар": шар})
                self.assertEqual(self._стан_пропорції(вирок), "суджено")
                self.assertEqual([(з.код, з.речі) for з in вирок.заяви if з.правило == _ПРОПОРЦІЯ],
                                 [("outfit_gap_between_hem_and_shoes", ("низ", "взуття"))])
                self.assertEqual(self._заяви_маси(вирок), [(_ЛЕГШЕ, ("низ", "взуття"))])

    def test_явна_невидимість_важливіша_за_короткий_верхній_шар(self):
        шар = _запис("шар", "верхній_шар", kind="coat", length="hip", front_closure="single_breasted")
        речі = {"низ": _сукня(**_ТВІД), "взуття": _човники(), "шар": шар}
        for носіння in ({"item": "низ", "hem_visible": "no"},
                        {"item": "взуття", "visible_under_coat": "no"}):
            with self.subTest(носіння=носіння):
                вирок = self._суд(речі, (носіння,))
                self.assertNotEqual(self._стан_пропорції(вирок), "суджено")
                self.assertFalse(any(з.правило == _ПРОПОРЦІЯ for з in вирок.заяви))
                self.assertEqual(self._заяви_маси(вирок), [])

    def test_непевне_перекриття_верхнім_шаром_лишає_стик_невідомим(self):
        шар = _запис("шар", "верхній_шар", kind="coat", length={"не_певний": ["hip", "floor"]},
                     front_closure="single_breasted")
        вирок = self._суд({"низ": _сукня(**_ТВІД), "взуття": _човники(), "шар": шар})
        self.assertEqual(self._стан_пропорції(вирок), "немає_входу")
        self.assertFalse(any(з.правило == _ПРОПОРЦІЯ for з in вирок.заяви))
        self.assertEqual(self._заяви_маси(вирок), [])

    def test_один_низ_комплекту_має_адресу_комплекту(self):
        комплект = _запис("комплект", "комплект", kind="set", parts=[
            {"slot": "верх", "kind": "blouse"},
            {"slot": "низ", "kind": "skirt", "length": "below_knee", **_ШИФОН},
        ])
        речі = {"комплект": комплект, "взуття": _чоботи()}
        вирок = self._суд(речі, ({"item": "комплект", "hem_visible": "yes"},))
        self.assertEqual(self._стан_пропорції(вирок), "суджено")
        self.assertEqual(self._заяви_маси(вирок), [(_ВАЖЧЕ, ("комплект", "взуття"))])

    def test_два_напрямки_невідповідності_маси_з_адресами(self):
        for низ, взуття, код in (
            (_ТВІД, _човники(), _ЛЕГШЕ),
            (_ШИФОН, _чоботи(), _ВАЖЧЕ),
        ):
            with self.subTest(код=код):
                вирок = self._суд({"низ": _сукня(**низ), "взуття": взуття},
                                  ({"item": "низ", "hem_visible": "yes"},))
                self.assertEqual(self._заяви_маси(вирок), [(код, ("низ", "взуття"))])

    def test_непевна_маса_будь_якого_учасника_не_дає_зауваження(self):
        for низ, взуття in (
            ({**_ТВІД, "thickness": "невідомо"}, _човники()),
            ({**_ШИФОН, "thickness": "thick"}, _чоботи()),
            (_ШИФОН, _чоботи(shoe_height="невідомо")),
        ):
            with self.subTest(низ=низ, взуття=взуття.код):
                вирок = self._суд({"низ": _сукня(**низ), "взуття": взуття},
                                  ({"item": "низ", "hem_visible": "yes"},))
                self.assertEqual(self._заяви_маси(вирок), [])


if __name__ == "__main__":
    unittest.main()
