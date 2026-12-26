"""K-KOH-05 (`правила_речі/дрес_код.py`): складники письмового дрес-коду — поділ і закрите взуття, м'яка вісь."""
import unittest

from ядро import під_день
from ядро.поняття import Етап, Річ, Ситуація, Факт
from ядро.правила_речі import М_ЯКІ, дрес_код
from ядро.правила_речі.основа import МОВЧИТЬ, НЕ, ТАК
from ядро.тести.записи_проб import день_прохання, речі_проб, річ_запису

СУКНЯ = "place dress | kind dress | "


def _вирок(рядки, код, **прохання):
    день = під_день.день(Ситуація(1, {"письмовий_код": Факт(код, "форма")} if код else {}))
    вирок = дрес_код._дрес_код(річ_запису(рядки), день_прохання(день, **прохання) if прохання else день)
    return вирок and вирок[:2]


КОРОТКА = (НЕ, "hem_too_short_for_dress_code")


class ДресКод(unittest.TestCase):
    def test_м_яка_вісь(self):
        self.assertIn("K-KOH-05", М_ЯКІ)

    def test_поділ_за_кодом(self):
        for код, край, очікувано in (
                ("cocktail", "above knee", КОРОТКА), ("cocktail", "knee", (ТАК, None)),
                ("cocktail", "above knee / knee", (ТАК, None)), ("cocktail", "floor", (ТАК, None)),
                ("black_tie", "knee", КОРОТКА), ("black_tie", "widest calf", (ТАК, None)),
                ("white_tie", "widest calf", КОРОТКА), ("white_tie", "floor", (ТАК, None)),
                ("white_tie", "ankle", КОРОТКА), ("white_tie", "ankle / floor", (ТАК, None)),
                ("black_tie", "ankle", (ТАК, None)),
                ("cocktail", "?", None), ("smart_casual", "mid-thigh", None), (None, "mid-thigh", None)):
            with self.subTest(код=код, край=край):
                self.assertEqual(_вирок(f"{СУКНЯ}hem {край}", код), очікувано)

    def test_спідниця_як_сукня_а_штани_комбінезон_і_річ_без_краю_мовчать(self):
        self.assertEqual(_вирок("place bottom | kind skirt | hem mid-thigh", "cocktail"), КОРОТКА)
        for рядки in ("place bottom | kind trousers | hem ankle", "place jumpsuit | kind jumpsuit | hem knee",
                      "place dress | kind dress"):
            with self.subTest(рядки=рядки):
                self.assertIsNone(_вирок(рядки, "white_tie"))

    def test_прохану_довжину_пропускає(self):
        self.assertEqual(_вирок(f"{СУКНЯ}hem mid-thigh", "cocktail", край=["mid-thigh"]), (ТАК, None))

    def test_поділ_комплекту_в_його_речах(self):
        комплект = річ_запису("place set | kind matching set\n+\nplace outer layer | kind blazer\n+\n"
                              "place bottom | kind skirt | hem mid-thigh")
        день = під_день.день(Ситуація(1, {"письмовий_код": Факт("cocktail", "форма")}))
        self.assertEqual(дрес_код._дрес_код(комплект, день)[0], МОВЧИТЬ)
        self.assertEqual(dict(під_день.ОСІ)["K-KOH-05"](комплект, день)[:2], КОРОТКА)

    def test_закрите_взуття_лише_для_ділового_коду(self):
        відкрите, закрите = (f"place shoes | kind pumps | shoe toes {п}" for п in ("open", "closed"))
        self.assertEqual(_вирок(відкрите, "business_formal"), (НЕ, "open_toe_against_dress_code"))
        self.assertEqual(_вирок(закрите, "business_formal"), (ТАК, None))
        self.assertIsNone(_вирок(відкрите, "cocktail"))
        self.assertIsNone(_вирок("place shoes | kind pumps", "business_formal"))
        self.assertEqual(_вирок(відкрите, "business_formal", **{"shoe.toes": ["open"]}), (ТАК, None))


def _на_роботі(річ, *, код=None, **етап):
    """Вирок K-KOH-05 речі (рядки запису чи ід речі проб) у день з етапом роботи."""
    річ = річ_запису(річ) if " " in річ else речі_проб()[річ]
    поля = {"етапи": (Етап(уривок="робота", частина_дня="day", **{"місце": "office", "подія": "work", **етап}),)}
    день = під_день.день(Ситуація(1, {**поля, **({"письмовий_код": Факт(код, "форма")} if код else {})}))
    вирок = дрес_код._дрес_код(річ, день)
    return вирок and вирок[:2]


class ДіловийДень(unittest.TestCase):
    """Тема 5 §1.1: business casual — «no spaghetti straps, no décolletage»; звична норма офісу письмового коду не має."""

    ЗАВІДКРИТЕ = (НЕ, "straps_or_low_neckline_at_work")
    САРАФАН, ТОП = "ж-00435@morandi.ua", "ж-03928@likeangel.com.ua"

    def test_відкрите_для_офісу_нижче(self):
        for ід in (self.САРАФАН, self.ТОП):
            with self.subTest(ід):
                self.assertEqual(_на_роботі(ід), self.ЗАВІДКРИТЕ)
                self.assertEqual(_на_роботі(ід, гілка_ошатності="business", місце="cafe"), self.ЗАВІДКРИТЕ)
                self.assertEqual(_на_роботі(ід, код="business_casual", місце="cafe"), self.ЗАВІДКРИТЕ)

    def test_закрите_й_стримане_з_вирізом_лишається(self):
        for рядки in ("sleeve sleeveless | neckline shape round; lowest upper chest", "sleeve cap",
                      "character restrained | neckline shape V; lowest bust", "neckline shape V; lowest upper chest / bust"):
            with self.subTest(рядки=рядки):
                self.assertEqual(_на_роботі("place top | kind blouse | " + рядки), (ТАК, None))
        self.assertEqual(_на_роботі("place top | kind cami or bandeau | character restrained | sleeve straps"), self.ЗАВІДКРИТЕ,
                         "стриманість знімає виріз, а не бретелі")

    def test_комплект_із_верхнім_шаром_і_річ_без_запису_не_судить(self):
        топ, жакет, штани = ("place top | kind cami or bandeau | sleeve straps", "place outer layer | kind blazer",
                             "place bottom | kind trousers")
        комплект = "place set | kind matching set"
        self.assertEqual(_на_роботі("\n+\n".join((комплект, топ, штани))), self.ЗАВІДКРИТЕ)
        self.assertIsNone(_на_роботі("\n+\n".join((комплект, жакет, топ, штани))))
        день = під_день.день(Ситуація(1, {"письмовий_код": Факт("business_casual", "форма")}))
        self.assertIsNone(дрес_код._дрес_код(Річ("р", "верх"), день))

    def test_не_діловий_день_правила_не_вмикає(self):
        self.assertIsNone(_на_роботі(self.САРАФАН, подія="everyday", місце="cafe"))
        self.assertIsNone(_на_роботі(self.САРАФАН, гілка_ошатності="social"))
        self.assertIsNone(_на_роботі(self.САРАФАН, ошатність=(3, 4)), "її робота вдягається буденно")
        self.assertNotEqual(_на_роботі(self.САРАФАН, код="cocktail"), self.ЗАВІДКРИТЕ)


if __name__ == "__main__":
    unittest.main()
