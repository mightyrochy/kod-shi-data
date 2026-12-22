"""Барви видимих частин образу разом: гучні тони (K-COL-02), протилежна пара (R-CHEV-10), спільний тон (R-COL-14) і крок
світлоти (R-CHEV-03) — діють, мовчать, не знають (#6768)."""
import unittest
from types import SimpleNamespace

from ядро import під_день, річ
from ядро.величини import барви_образу as б
from ядро.величини.схема import ВхідСхеми, Схема
from ядро.поняття import НЕВІДОМО, Факт
from ядро.тести.тест_н2 import _запис
from ядро.тести.тест_стани_пар import _одяг
from ядро.тести.тест_величина_кольори import _вікно


def _річ(слот, *коди, частки=None, **код):
    частки = частки or [1] if len(коди) == 1 else частки
    мітки = {"місце": слот, "код": {**код, **({"colour": [
        {"shade": к, "share": ч} for к, ч in zip(коди, частки, strict=True)]} if коди else {})}}
    return річ.читати(_запис(слот, слот, мітки_речі=мітки))


def _комплект(**частини):
    склад = [{"slot": слот, "kind": "shirt" if слот == "верх" else "skirt", "surface": "smooth",
              "colour": [{"shade": код, "share": 1}]} for слот, код in частини.items()]
    return річ.читати(_запис("комплект", "комплект", мітки_речі={"місце": "комплект", "код": {"parts": склад}}))


ПОМІТНА, ТИХА = "statement", "conceal"


def _день(увага=None, просила=None, схема=None):
    """`увага`: помітний намір або прохання сховати — тихий день (`намір.прочитати`)."""
    сказала = {"намір": (Факт(увага, "форма"),) if увага == ПОМІТНА else (), "схема": Факт(просила, "форма"),
               "мета": Факт(увага if увага == ТИХА else None, "форма")}
    день = під_день.День(погода=НЕВІДОМО, опади=НЕВІДОМО, сіль=False,
                         ситуація=SimpleNamespace(план_палітри=None, сказала=сказала, виведено={}))
    день.__dict__["вхід_схеми"] = ВхідСхеми(схема)
    return день


class Основа(unittest.TestCase):
    def міряти(self, *речі, день=None, вдягнено=None, поза=0):
        return б.виміряти(list(речі), день or _день(), поза, вдягнено)

    def заява(self, вимір, код):
        знайдені = [з for з in вимір.заяви if з[0] == код]
        self.assertLessEqual(len(знайдені), 1)
        return знайдені[0] if знайдені else None


class ГучніТони(Основа):
    def стан(self, *речі, **к):
        вимір = self.міряти(*речі, **к)
        return вимір.гучні, б.стани(вимір)["K-COL-02"]["стан"], self.заява(вимір, б.ГУЧНІ)

    def test_три_різні_гучні_тони(self):
        речі = [_річ("верх", "vivid_red"), _річ("низ", "vivid_green"), _річ("сумка", "vivid_yellow")]
        гучні, стан, (_, факти, іди, особливе) = self.стан(*речі)
        self.assertEqual((гучні, стан, іди), ("так", "суджено", ("верх", "низ", "сумка")))
        self.assertEqual(факти, {"families": ["red", "green", "yellow"]})
        self.assertEqual(особливе, {"регістр": "репліка", "сила": "default"})
        вимір = self.міряти(*речі)
        self.assertEqual(б.причини(речі, _день(), вимір=вимір), (((б.ГУЧНІ, факти, іди, 3),), frozenset()))

    def test_дві_гучні_повтор_тону_й_нейтраль_не_вада(self):
        for речі in ((_річ("верх", "vivid_red"), _річ("низ", "vivid_green"), _річ("сумка", "vivid_red")),
                     (_річ("верх", "vivid_red"), _річ("низ", "dark_blue"), _річ("сумка", "vivid_green")),
                     (_річ("верх", "grayish_red"), _річ("низ", "grayish_green"), _річ("сумка", "vivid_yellow"))):
            with self.subTest([р.поля["колір"].значення["color"] for р in речі]):
                self.assertEqual(self.стан(*речі), ("ні", "суджено", None))

    def test_її_вибір_сильніший(self):
        речі = (_річ("верх", "vivid_red"), _річ("низ", "vivid_green"), _річ("сумка", "vivid_yellow"))
        self.assertEqual(self.стан(*речі, день=_день(просила="color_block"))[::2], ("ні", None))
        self.assertEqual(self.стан(*речі, день=_день(схема=Схема("triad", автор="her")))[::2], ("ні", None))
        self.assertEqual(self.стан(*речі, день=_день(схема=Схема("triad", автор="stylist")))[0], "так")

    def test_невідоме_чесно_невідоме(self):
        верх, низ, сумка = _річ("верх", "vivid_red"), _річ("низ", "vivid_green"), _річ("сумка", "vivid_yellow")
        невідома = _річ("сумка")
        for речі, к in (((верх, низ, невідома), {}), ((верх, низ), {"поза": 1}),
                        ((верх, низ, сумка, _річ("верхній_шар", "black")), {})):
            with self.subTest(len(речі), **к):
                self.assertEqual(self.стан(*речі, **к), ("невідомо", "немає_входу", None))
        закрито = {"верх": {"visible_under_coat": "no"}}
        self.assertEqual(self.стан(верх, низ, сумка, _річ("верхній_шар", "black"), вдягнено=закрито)[0], "ні")
        self.assertEqual(self.стан(верх, низ, поза=0)[0], "ні")

    def test_частини_комплекту_лічаться_окремо(self):
        гучні, _, (_, _, іди, _) = self.стан(_комплект(верх="vivid_red", низ="vivid_green"), _річ("сумка", "vivid_yellow"))
        self.assertEqual((гучні, іди), ("так", ("комплект", "сумка")))


class ПротилежнаПара(Основа):
    ПАРА = ("vivid_orange", "vivid_blue")

    def пара(self, намір=None, коди=ПАРА, слоти=("верх", "низ"), **к):
        return self.заява(self.міряти(*(_річ(с, к_) for с, к_ in zip(слоти, коди)), день=_день(намір, **к)), б.ПРОТИЛЕЖНІ)

    def test_помітній_опора_а_тихій_зауваження(self):
        _, факти, іди, особливе = self.пара(ПОМІТНА)
        self.assertEqual((факти, іди), ({"families": ["orange", "blue"], "attention": "noticeable"}, ("верх", "низ")))
        self.assertEqual(особливе, {"ролі": ("colour", "colour")})
        self.assertEqual(self.пара(ТИХА)[3], {"регістр": "репліка", "сила": "default"})

    def test_мовчить(self):
        self.assertIsNone(self.пара(), "вона про увагу не казала")
        self.assertIsNone(self.пара(ПОМІТНА, слоти=("верх", "сумка")), "велика річ одна")
        self.assertIsNone(self.пара(ПОМІТНА, коди=("vivid_orange", "grayish_blue")), "друга приглушена")
        self.assertIsNone(self.пара(ПОМІТНА, коди=("vivid_orange", "vivid_red")), "сусідні")
        self.assertIsNone(self.пара(ТИХА, схема=Схема("muted_complementary", автор="her")), "схему обрала вона")

    def test_невидиме_не_свідчить(self):
        речі = [_річ("верх", "vivid_orange"), _річ("низ", "vivid_blue"), _річ("верхній_шар", "black")]
        self.assertIsNone(self.заява(self.міряти(*речі, день=_день(ПОМІТНА)), б.ПРОТИЛЕЖНІ))


class СпільнийТон(Основа):
    def тон(self, *коди, **к):
        return self.заява(self.міряти(*(_річ(с, к_) for с, к_ in zip(("верх", "низ", "верхній_шар"), коди)), **к), б.ТОН)

    def test_різні_родини_одного_тону(self):
        _, факти, іди, особливе = self.тон("grayish_red", "grayish_blue")
        self.assertEqual((факти, іди), ({"families": ["red", "blue"], "lightness": "medium", "saturation": "muted"},
                                        ("верх", "низ")))
        self.assertIn("ролі", особливе)

    def test_брак_тону_не_вада_і_не_опора(self):
        for коди in (("grayish_red", "vivid_blue"), ("grayish_red", "grayish_red"), ("black", "white"),
                     ("grayish_red", "black")):
            with self.subTest(коди):
                self.assertIsNone(self.тон(*коди))
        self.assertIsNone(self.тон("grayish_red", "grayish_blue", поза=1), "решти речей не видно")


class КрокСвітлоти(Основа):
    def setUp(self):
        self.темна = _одяг("верх", "верх", _вікно(20, 24, 0, 1))
        self.світла = _одяг("низ", "низ", _вікно(80, 84, 0, 1))

    def крок(self, намір=None, **к):
        return self.заява(self.міряти(self.темна, self.світла, день=_день(намір), **к), б.КРОК)

    def test_до_її_наміру(self):
        self.assertEqual(self.крок(ПОМІТНА)[1:], ({"attention": "noticeable"}, ("верх", "низ"),
                                                  {"ролі": ("colour", "colour")}))
        self.assertEqual(self.крок(ТИХА)[3], {})
        self.assertIn(б.КРОК, б.ПІДКАЗКИ)
        self.assertIsNone(self.крок())

    def test_ремонту_не_дає(self):
        речі = [self.темна, self.світла]
        self.assertEqual(б.причини(речі, _день(ТИХА)), ((), frozenset()))


if __name__ == "__main__":
    unittest.main()
