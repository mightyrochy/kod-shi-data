"""K-KOH-05 (`правила_речі/дрес_код.py`): складники письмового дрес-коду — поділ і закрите взуття, м'яка вісь."""
import unittest

from ядро import записи_речей, під_день
from ядро.поняття import Етап, Факт, Ситуація
from ядро.правила_речі import М_ЯКІ, дрес_код
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.річ import читати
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


def _на_роботі(ід, *, код=None, **етап):
    """Вирок K-KOH-05 справжньому запису каталогу в день з етапом роботи."""
    запис = записи_речей.записи()[ід]
    річ = читати({"id": ід, "слот": запис["місце"], "назва": ід, "мітки_речі": запис})
    поля = {"етапи": (Етап(уривок="робота", частина_дня="day", **{"місце": "office", "подія": "work", **етап}),)}
    день = під_день.день(Ситуація(1, {**поля, **({"письмовий_код": Факт(код, "форма")} if код else {})}))
    вирок = дрес_код._дрес_код(річ, день)
    return вирок and вирок[:2]


class ДіловийДень(unittest.TestCase):
    """Тема 5 §1.1: business casual — «no spaghetti straps, no décolletage»; звична норма офісу письмового коду не має."""

    ЗАВІДКРИТЕ = (НЕ, "straps_or_low_neckline_at_work")
    САРАФАН, ЛІТНЯ, НА_БРЕТЕЛЯХ = "ж-15407@wearme.ua", "ж-16292@wearme.ua", "ж-00026@wearme.ua"

    def test_відкрите_для_офісу_нижче(self):
        for ід in (self.САРАФАН, self.ЛІТНЯ, self.НА_БРЕТЕЛЯХ):
            with self.subTest(ід):
                self.assertEqual(_на_роботі(ід), self.ЗАВІДКРИТЕ)
                self.assertEqual(_на_роботі(ід, гілка_ошатності="business", місце="cafe"), self.ЗАВІДКРИТЕ)
                self.assertEqual(_на_роботі(ід, код="business_casual", місце="cafe"), self.ЗАВІДКРИТЕ)

    def test_закрите_й_офісне_з_вирізом_лишається(self):
        for ід in ("ж53-31d3767a1b1616eae163@dolcedonna.com.ua", "ж53-7199f4c7287f7969cbaa@feelyou.com.ua",
                   "ж-02645@sunwin-store.com"):  # останній — светр із вирізом до грудей, який запис призначає для офісу
            with self.subTest(ід):
                self.assertEqual(_на_роботі(ід), (ТАК, None))

    def test_не_діловий_день_правила_не_вмикає(self):
        self.assertIsNone(_на_роботі(self.САРАФАН, подія="everyday", місце="cafe"))
        self.assertIsNone(_на_роботі(self.САРАФАН, гілка_ошатності="social"))
        self.assertIsNone(_на_роботі(self.САРАФАН, ошатність=(3, 4)), "її робота вдягається буденно")
        self.assertNotEqual(_на_роботі(self.САРАФАН, код="cocktail"), self.ЗАВІДКРИТЕ)


if __name__ == "__main__":
    unittest.main()
