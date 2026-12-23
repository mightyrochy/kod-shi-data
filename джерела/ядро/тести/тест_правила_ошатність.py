"""K-KOH-07 (ошатність речі проти смуги дня) — `правила_речі/ошатність.py` і межа над смугою `драбина.стеля_норми`.
Без мовної моделі: день — щабель, речі — записи з діапазоном ошатності, як у каталозі."""
import unittest

from ядро import під_день
from ядро.драбина import НОМЕР, ЩАБЛІ, стеля_норми
from ядро.правила_речі import ошатність as правило
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.тести.величини_спільне import _день, _річ


def _вирок(щаблі, щабель_дня, слот="комплект"):
    return dict(правило.ПРАВИЛА)["K-KOH-07"](_річ("р", слот, щаблі), _день(щабель_дня))


class МежаНадСмугою(unittest.TestCase):
    def test_буденний_день_приймає_річ_на_щабель_ошатнішу(self):
        """Костюм, човники, блуза з каталогу (#7023): найбуденніший щабель запису — neat."""
        for слот, щаблі in (("комплект", "neat–formal"), ("взуття", "neat–very_smart"), ("верх", "neat–smart"),
                            ("сумка", "neat")):
            with self.subTest(слот=слот):
                self.assertEqual(_вирок(щаблі, "everyday", слот), (ТАК, None))
                self.assertEqual(під_день.судити(_річ("р", слот, щаблі), _день("everyday")).щаблів, 0)

    def test_далі_ніж_на_щабель_буденний_день_не_приймає(self):
        вирок = _вирок("smart–formal", "everyday")
        self.assertEqual((вирок[:2], під_день.судити(_річ("р", "сукня", "smart–formal"), _день("everyday")).щаблів),
                         ((НЕ, "above_event_level"), 2))

    def test_де_норму_ставить_нагода_межа_точна(self):
        for щаблі, день in (("smart", "neat"), ("formal", "smart"), ("ceremonial", "very_smart"), ("everyday", "home")):
            with self.subTest(день=день):
                self.assertEqual(_вирок(щаблі, день)[:2], (НЕ, "above_event_level"))

    def test_простішого_за_смугу_межа_не_торкається(self):
        self.assertEqual(_вирок("home", "everyday")[:2], (НЕ, "below_event_level"))
        self.assertEqual(_вирок("everyday", "neat")[:2], (НЕ, "below_event_level"))

    def test_стеля_вища_за_норму_лише_для_буденного(self):
        self.assertEqual([щ for і, щ in enumerate(ЩАБЛІ) if стеля_норми(і) != і], ["everyday"])
        self.assertEqual(стеля_норми(НОМЕР["everyday"]), НОМЕР["neat"])


if __name__ == "__main__":
    unittest.main()
