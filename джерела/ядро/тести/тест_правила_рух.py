"""Танці (корпус, т6 §3.7a): взуття, що злітає, — межа K-PUR-03, вузький крок і верх без опори — K-P0-01 того самого дня.
Записи — речей каталогу під їхніми ід."""
import unittest

from ядро import під_день, суд
from ядро.поняття import Збій, Річ, Ситуація, Факт
from ядро.правила_речі import рух
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.річ import читати
from ядро.тести.записи_проб import речі_проб, рядок_запису, річ_запису

БЮСТЬЄ = "place top | kind cami or bandeau | sleeve strapless | neckline shape серцем; lowest upper chest | stays put may slip"


def _річ(рядки, ід="р"):
    return читати(рядок_запису(ід, рядки))


def _пара(тримається):
    return річ_запису(f"place shoes | kind mules | stays put {тримається}")


def _день(що="dance", джерело="форма"):
    return під_день.день(Ситуація(1, {"рух": Факт(що, джерело, "весілля")} if що else {}))


def _вирок(річ, що="dance"):
    вирок = рух._взуття_в_танці(річ, _день(що))
    return вирок and вирок[:2]


class Танці(unittest.TestCase):
    def test_взуття_що_злітає_не_під_танці(self):
        мюлі = речі_проб()["ж53-802eb3ad409dd63f1065@theoriginals.com.ua"]
        for що in ("dance", ("walk", "dance")):
            with self.subTest(рух=що):
                self.assertEqual(_вирок(мюлі, що), (НЕ, "may_slip_while_dancing"))
        self.assertEqual(_вирок(_пара("securely")), (ТАК, None))
        self.assertEqual(_вирок(_пара("securely / may slip")), (ТАК, None))

    def test_без_запису_не_знає(self):
        self.assertIsNone(_вирок(_пара("?")))
        self.assertIsNone(_вирок(Річ("р", "взуття")))

    def test_не_танцює_мовчить(self):
        for що in (None, "sit", "walk"):
            self.assertIsNone(_вирок(_пара("may slip"), що))
        виведене = _день(джерело="вивела")
        self.assertIsNone(рух._взуття_в_танці(_пара("may slip"), виведене))

    def test_одяг_на_вечорі_з_танцями_судить_одне_правило(self):
        випадки = (
            (_річ("place top | kind sweater | sleeve wrist | neckline shape round; lowest neck | stays put may slip",
                  "светр"), None),
            (_річ("place bottom | kind trousers | hem ankle | stride restricted", "штани"), None),
            (_річ("place dress | hem floor | sleeve straps | stride restricted | stays put securely", "вузька сукня"),
             "narrow_step_on_active_day"),
            (_річ(БЮСТЬЄ, "бюстьє"), "may_slip_on_active_day"),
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
        топ = _річ(БЮСТЬЄ)
        for що, рухи in (("walk_a_lot", ["walk_a_lot"]), (("walk_a_lot", "dance"), ["dance", "walk_a_lot"])):
            with self.subTest(рух=що):
                вирок = суд.судити_річ(топ, Ситуація(1, {"рух": Факт(що, "форма", "день")}), {})
                self.assertNotIsInstance(вирок, Збій)
                заява = next(з for з in вирок.заяви if з.правило == "K-P0-01")
                self.assertEqual((заява.код, sorted(заява.значення["факти"]["movement"])), ("may_slip_on_active_day", рухи))


if __name__ == "__main__":
    unittest.main()
