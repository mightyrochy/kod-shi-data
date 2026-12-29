"""#7683. Борода й вуса можуть відрізнятись за кольором від волосся. Підказки залежать від видимого."""
from unittest import TestCase

from ядро import готові_палітри, палітра_дня, під_день, ситуація, слова_правил
from ядро.поняття import Ситуація, Факт
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести.тест_без_волосся import _колір, _портрет


def _профіль(чому=None, стать=ЧОЛОВІК, слово=(), **поля):
    колір = _колір(_портрет(чому, **поля))
    колір["колорит"]["слово"] = list(слово)
    return {"sex": стать, "колір": колір}


def _прочитати(профіль):
    с = ситуація.порожня(None)
    риси, план = палітра_дня.портрет_і_палітра({"профіль": профіль}, с)
    с = ситуація.з_профілем(с, план, риси)
    день = під_день.день(с, профіль=профіль)
    слова = {р["id"]: р["rule"] for р in слова_правил.для("складання", день, ())}
    return палітра_дня.портрет_для_стилістки(с), палітра_дня.контраст_для_стилістки(с), слова


def _меню(профіль):
    return готові_палітри.для_неї(профіль, ситуація.порожня(None))["готові"]


class Борода(TestCase):
    def test_без_бороди_як_раніше_жінці_чужі_коди_не_шкодять(self):
        for стать, риса in ((ЧОЛОВІК, "none"), (ЖІНКА, "long")):
            with self.subTest(стать=стать):
                до = _профіль(стать=стать)
                з = _профіль(стать=стать, beard=риса, beard_depth="very_light", beard_tone="silver")
                self.assertEqual(_прочитати(до), _прочитати(з))
                self.assertEqual(_меню(до), _меню(з))

    def test_приховане_чи_невідоме_без_підставленого_кольору(self):
        for код in (None, "unknown", "none"):
            з = _профіль(beard=код, beard_depth="very_light", beard_tone="silver")
            self.assertNotIn("борода", з["колір"])
            self.assertEqual(_прочитати(з), _прочитати(_профіль()))
        з = _профіль(beard="full", beard_depth="darkish", beard_tone="unknown")
        self.assertNotIn("борода", з["колір"])
        особа, _, слова = _прочитати(з)
        self.assertEqual(особа["facial_hair"], {"style": {"value": "full", "source": "model_code"}})
        self.assertIn("collar", слова["K-MEN-71"])
        self.assertNotIn("tie knot", слова["K-MEN-71"])

    def test_вуса_й_коротка_борода_мають_колір_але_не_чіпляють_комір(self):
        for форма in ("moustache", "short"):
            з = _профіль(слово=["beard_tone"], beard=форма, beard_depth="very_deep", beard_tone="copper", hair_depth="light")
            self.assertNotEqual(з["колір"]["волосся"], з["колір"]["борода"])
            особа, к, слова = _прочитати(з)
            self.assertEqual(к, ["high"])
            self.assertEqual(особа["facial_hair"]["tone"], {"value": "copper", "source": "self_report"})
            self.assertEqual(особа["facial_hair"]["depth"], {"value": "very_deep", "source": "model_code"})
            self.assertNotIn("collar", слова["K-MEN-71"])
            self.assertIn("only if asked", слова["K-MEN-71"])

    def test_світла_борода_при_темному_волоссі_не_розширює_розмах(self):
        # Вхід з приймання #6704. Сива борода світліша навіть за шкіру, але близька до неї.
        поля = dict(skin_depth="light", hair_depth="very_deep", eye_depth="deep")
        _, без, слова = _прочитати(_профіль(**поля))
        self.assertEqual(без, ["medium", "high"])
        self.assertNotIn("K-CON-01", слова)
        for форма, тон in (("full", "silver"), ("short", "golden")):
            with self.subTest(форма=форма):
                з = _профіль(**поля, beard=форма, beard_depth="very_light", beard_tone=тон)
                _, класи, слова = _прочитати(з)
                self.assertEqual(класи, ["low", *без])
                self.assertNotIn("K-CON-01", слова)
                self.assertFalse(any(ч["риса"] == "борода" and ч["роль"] == "світле" for п in _меню(з) for ч in п["чому"]))

    def test_сива_борода_на_світлій_і_темній_шкірі(self):
        борода = dict(beard="full", beard_depth="very_light", beard_tone="silver")
        for шкіра, без, з in (("very_light", ["high"], ["low", "high"]), ("very_deep", ["low", "medium"], ["high"])):
            with self.subTest(шкіра=шкіра):
                риси = dict(skin_depth=шкіра, hair_depth="very_deep", eye_depth="deep")
                особа, початковий, _ = _прочитати(_профіль(**риси))
                портрет, контраст, слова = _прочитати(_профіль(**риси, **борода))
                self.assertEqual((початковий, контраст), (без, з))
                self.assertEqual(особа["undertone"], портрет["undertone"])
                self.assertEqual("K-CON-01" in слова, з == ["high"])

    def test_борода_на_голеній_голові_не_стає_волоссям(self):
        for глибина, тон, клас in (("very_deep", "neutral", ["medium", "high"]), ("light", "silver", ["low"])):
            з = _профіль("none", beard="long", beard_depth=глибина, beard_tone=тон)
            self.assertIsNone(з["колір"]["волосся"])
            self.assertTrue(з["колір"]["борода"])
            self.assertEqual(_прочитати(з)[1], клас)
            self.assertTrue(_меню(з))

    def test_тон_бороди_у_темній_барві_палітри(self):
        def темне(тон):
            з = _профіль(beard="full", beard_depth="deep", beard_tone=тон, hair_depth="light", hair_grey="full")
            # Порівнюємо при тій самій обраній схемі й тій самій основі, незалежно від порядку палітр дня.
            с = Ситуація(1, {"схема": Факт("приглушена_комплементарна", "форма")})
            меню = готові_палітри.для_неї(з, с)["готові"]
            return {п["вибір"]["база"]: п["вибір"]["темне"] for п in меню
                    if any(ч["риса"] == "борода" and ч["роль"] == "темне" for ч in п["чому"])}

        попіл, мідь = темне("ash"), темне("copper")
        self.assertTrue(any(попіл[основа] != мідь[основа] for основа in попіл.keys() & мідь.keys()))
