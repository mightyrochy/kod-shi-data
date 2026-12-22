"""Танці (корпус, т6 §3.7a): взуття, що злітає, — межа K-PUR-03, вузький крок і верх без опори — K-P0-01 того самого дня.
Записи одягу — речей каталогу під їхніми ід."""
import unittest

from ядро import під_день, суд
from ядро.поняття import Збій, Факт, Ситуація
from ядро.правила_речі import рух
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.річ import читати
from ядро.тести.тест_н2 import _запис


def _річ(слот, вид, ід="р", **код):
    return читати(_запис(ід, слот, мітки_речі={"місце": слот, "код": {"kind": вид, **код}}))


def _день(що="dance", джерело="форма"):
    return під_день.день(Ситуація(1, {"рух": Факт(що, джерело, "весілля")} if що else {}))


def _вирок(річ, що="dance"):
    вирок = рух._взуття_в_танці(річ, _день(що))
    return вирок and вирок[:2]


class Танці(unittest.TestCase):
    def test_взуття_що_злітає_не_під_танці(self):
        for що in ("dance", ("walk", "dance")):
            with self.subTest(рух=що):
                self.assertEqual(_вирок(_річ("взуття", "mules", hold_security="may_slip"), що),
                                 (НЕ, "may_slip_while_dancing"))
        self.assertEqual(_вирок(_річ("взуття", "pumps", hold_security="secure")), (ТАК, None))

    def test_без_запису_не_знає(self):
        self.assertIsNone(_вирок(_річ("взуття", "mules")))

    def test_не_танцює_мовчить(self):
        for що in (None, "sit", "walk"):
            self.assertIsNone(_вирок(_річ("взуття", "mules", hold_security="may_slip"), що))
        виведене = _день(джерело="вивела")
        self.assertIsNone(рух._взуття_в_танці(_річ("взуття", "mules", hold_security="may_slip"), виведене))

    def test_одяг_на_вечорі_з_танцями_судить_одне_правило(self):
        випадки = (
            (_річ("верх", "pullover", "ж-01738@wearme.ua", hold_security="may_slip", stride_room="free",
                  sleeve_length="wrist", neckline={"shape": "collar", "depth": "neck"}), None),
            (_річ("верх", "shirt", "сорочка з рукавом", hold_security="may_slip", sleeve_length="wrist"), None),
            (_річ("низ", "trousers", "ж-05550@alot.com.ua", stride_room="restricted", length="ankle"), None),
            (_річ("сукня", "dress", "ж-00012@likeangel.com.ua", stride_room="restricted", hold_security="secure",
                  length="floor", sleeve_length="straps"), "narrow_step_on_active_day"),
            (_річ("верх", "top", "бюстьє без бретель", hold_security="may_slip", sleeve_length="sleeveless",
                  neckline={"shape": "sweetheart", "depth": "bust"}), "may_slip_on_active_day"),
        )
        for що in ("dance", ("walk", "dance")):
            for річ, причина in випадки:
                with self.subTest(рух=що, ід=річ.ід):
                    вирок = під_день.судити(річ, _день(що))
                    self.assertNotIn("K-PUR-03", вирок.свідчення)
                    self.assertEqual(вирок.свідчення["K-P0-01"][:2], (НЕ, причина) if причина else (ТАК, None))
                    if причина:
                        self.assertEqual(вирок.вирок, НЕ)

    def test_суд_несе_всі_активні_рухи(self):
        """Рух дня — перелік кодів: заява суду несе всі активні, а суд речі відбувається."""
        топ = _річ("верх", "top", "бюстьє без бретель", hold_security="may_slip", sleeve_length="sleeveless",
                   neckline={"shape": "sweetheart", "depth": "bust"})
        for що, рухи in (("walk_a_lot", ["walk_a_lot"]), (("walk_a_lot", "dance"), ["dance", "walk_a_lot"])):
            with self.subTest(рух=що):
                вирок = суд.судити_річ(топ, Ситуація(1, {"рух": Факт(що, "форма", "день")}), {})
                self.assertNotIsInstance(вирок, Збій)
                заява = next(з for з in вирок.заяви if з.правило == "K-P0-01")
                self.assertEqual((заява.код, sorted(заява.значення["факти"]["movement"])), ("may_slip_on_active_day", рухи))


if __name__ == "__main__":
    unittest.main()
