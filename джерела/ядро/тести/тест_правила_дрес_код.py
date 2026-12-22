"""K-KOH-05 (`правила_речі/дрес_код.py`): складники письмового дрес-коду — поділ і закрите взуття, м'яка вісь."""
import unittest

from ядро import під_день
from ядро.поняття import Факт, Ситуація
from ядро.правила_речі import М_ЯКІ, дрес_код
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.тести.тест_правила_рух import _річ


def _вирок(річ, код):
    день = під_день.день(Ситуація(1, {"письмовий_код": Факт(код, "форма")} if код else {}))
    вирок = дрес_код._дрес_код(річ, день)
    return вирок and вирок[:2]


КОРОТКА = (НЕ, "hem_too_short_for_dress_code")


class ДресКод(unittest.TestCase):
    def test_м_яка_вісь(self):
        self.assertIn("K-KOH-05", М_ЯКІ)

    def test_поділ_за_кодом(self):
        for код, поділ, очікувано in (("cocktail", "above_knee", КОРОТКА), ("cocktail", "knee", (ТАК, None)),
                                      ("cocktail", "floor", (ТАК, None)), ("black_tie", "knee", КОРОТКА),
                                      ("black_tie", "mid_calf", (ТАК, None)), ("white_tie", "mid_calf", КОРОТКА),
                                      ("white_tie", "floor", (ТАК, None)), ("smart_casual", "mid_thigh", None),
                                      (None, "mid_thigh", None)):
            with self.subTest(код=код, поділ=поділ):
                self.assertEqual(_вирок(_річ("сукня", "dress", length=поділ), код), очікувано)

    def test_штани_й_річ_без_довжини_мовчать(self):
        self.assertIsNone(_вирок(_річ("низ", "trousers", length="mid_calf"), "white_tie"))
        self.assertIsNone(_вирок(_річ("сукня", "dress"), "white_tie"))

    def test_закрите_взуття_лише_для_ділового_коду(self):
        відкрите, закрите = (_річ("взуття", "shoes", toe_shape=н) for н in ("open", "almond"))
        self.assertEqual(_вирок(відкрите, "business_formal"), (НЕ, "open_toe_against_dress_code"))
        self.assertEqual(_вирок(закрите, "business_formal"), (ТАК, None))
        self.assertIsNone(_вирок(відкрите, "cocktail"))
        self.assertIsNone(_вирок(_річ("взуття", "shoes"), "business_formal"))


if __name__ == "__main__":
    unittest.main()
