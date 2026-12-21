"""Танці (корпус, т6 §3.7a): тісний крок і слабка тримкість — межа того дня, де вона танцює."""
import unittest

from ядро import під_день
from ядро.поняття import Факт, Ситуація
from ядро.правила_речі import рух
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.річ import читати
from ядро.тести.тест_н2 import _запис


def _річ(слот, вид, **код):
    return читати(_запис("р", слот, мітки_речі={"місце": слот, "код": {"kind": вид, **код}}))


def _вирок(річ, що="dance"):
    день = під_день.день(Ситуація(1, {"рух": Факт(що, "форма")} if що else {}))
    вирок = рух._танці(річ, день)
    return вирок and вирок[:2]


class Танці(unittest.TestCase):
    def test_тісна_сукня_й_взуття_що_злітає_не_під_танці(self):
        self.assertEqual(_вирок(_річ("сукня", "dress", stride_room="restricted")), (НЕ, "step_too_narrow_to_dance"))
        self.assertEqual(_вирок(_річ("взуття", "mules", hold_security="may_slip")), (НЕ, "may_slip_while_dancing"))

    def test_вільна_річ_під_танці(self):
        self.assertEqual(_вирок(_річ("сукня", "dress", stride_room="free")), (ТАК, None))

    def test_без_запису_не_знає(self):
        self.assertIsNone(_вирок(_річ("сукня", "dress")))

    def test_не_танцює_мовчить(self):
        for що in (None, "sit", "walk"):
            self.assertIsNone(_вирок(_річ("сукня", "dress", stride_room="restricted"), що))


if __name__ == "__main__":
    unittest.main()
