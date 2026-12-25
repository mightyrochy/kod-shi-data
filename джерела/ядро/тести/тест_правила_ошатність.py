"""K-KOH-07 (ошатність речі проти смуги дня) — `правила_речі/ошатність.py` і межа над смугою `драбина.стеля_норми`.
Без мовної моделі: день — щабель, речі — записи з відповіддю «рівень»."""
import unittest
from dataclasses import replace

from ядро import під_день
from ядро.драбина import НОМЕР, ЩАБЛІ, стеля_дня, стеля_норми
from ядро.поняття import Етап, Ситуація
from ядро.правила_речі import ошатність as правило
from ядро.правила_речі.основа import МОВЧИТЬ, НЕ, ТАК
from ядро.тести.величини_спільне import _день
from ядро.тести.записи_проб import річ_запису


def _річ(слот, рівень):
    return річ_запису(f"dressiness {рівень}" if рівень else "kind dress", слот=слот)


def _вирок(рівень, щабель_дня, слот="комплект"):
    return dict(правило.ПРАВИЛА)["K-KOH-07"](_річ(слот, рівень), _день(щабель_дня))


class ЩабліРечі(unittest.TestCase):
    def test_слова_рівня_це_щаблі_драбини(self):
        self.assertEqual(len(правило.НОМЕР_РІВНЯ), len(ЩАБЛІ))
        for рівень, щаблі in (("home", (0, 0)), ("neat / smart", (2, 3)), ("smart / neat", (2, 3)),
                              ("ceremonial", (6, 6)), ("adapts", None), ("neat / adapts", (2, 2)), ("", None)):
            with self.subTest(рівень=рівень):
                self.assertEqual(правило.щаблі_речі(_річ("сережки", рівень)), щаблі)

    def test_не_задає_під_кожен_день_а_без_відповіді_мовчить(self):
        for день in ЩАБЛІ:
            for рівень in ("adapts", "neat / adapts"):
                self.assertEqual(_вирок(рівень, день, "сережки"), (ТАК, None))
        self.assertEqual(_вирок("", "smart"), (МОВЧИТЬ, "dressiness_unknown"))
        self.assertEqual(_вирок("?", "smart"), (МОВЧИТЬ, "dressiness_unknown"))


class МежаНадСмугою(unittest.TestCase):
    def test_буденний_день_приймає_річ_на_щабель_ошатнішу(self):
        """Костюм, човники, блуза (#7023): найбуденніший щабель запису — охайне."""
        for слот, щаблі in (("комплект", "neat / smart"), ("взуття", "neat"), ("верх", "neat / smart"),
                            ("сумка", "everyday / neat")):
            with self.subTest(слот=слот):
                self.assertEqual(_вирок(щаблі, "everyday", слот), (ТАК, None))
                self.assertEqual(під_день.судити(_річ(слот, щаблі), _день("everyday")).щаблів, 0)

    def test_далі_ніж_на_щабель_буденний_день_не_приймає(self):
        вирок = _вирок("smart / formal", "everyday")
        self.assertEqual((вирок[:2], під_день.судити(_річ("сукня", "smart / formal"), _день("everyday")).щаблів),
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

    def test_на_дорогу_буденне_доречне_хоч_нагода_тренування(self):
        """Йога в мороз (огляд прогону 22.12, #5652): зимові черевики («everyday») стояли після капців на хутрі."""
        for слот in правило.НА_ДОРОГУ:
            with self.subTest(слот=слот):
                self.assertEqual(_вирок("everyday", "home", слот), (ТАК, None))
                self.assertEqual(_вирок("neat", "home", слот)[:2], (НЕ, "above_event_level"))
        # те, у чому вона займається, міряє сама нагода
        self.assertEqual(_вирок("everyday", "home", "низ")[:2], (НЕ, "above_event_level"))
        # увесь день удома — вулиці нема
        вдома = replace(_день("home"), ситуація=Ситуація(1, {"етапи": (Етап("вдома", місце="home", надворі=False),)}))
        взуття = _річ("взуття", "everyday")
        self.assertEqual(dict(правило.ПРАВИЛА)["K-KOH-07"](взуття, вдома)[:2], (НЕ, "above_event_level"))

    def test_вулиця_піднімає_лише_норму_нижчу_за_неї(self):
        self.assertEqual([щ for і, щ in enumerate(ЩАБЛІ) if стеля_дня(і, True) != стеля_норми(і)], ["home"])
        self.assertEqual([стеля_дня(і, False) for і in range(len(ЩАБЛІ))], [стеля_норми(і) for і in range(len(ЩАБЛІ))])


if __name__ == "__main__":
    unittest.main()
