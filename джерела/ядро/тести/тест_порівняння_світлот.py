"""K-CON-01: окремі глибини для однієї поради на екрані й у запиті."""
import json
from unittest import TestCase

import вибір_дня
from екран_палітри import палітри
from ядро.порівняння_світлот import підстава
from ядро.тести.тест_її_барви import _профіль


class ПорівнянняСвітлот(TestCase):
    def test_кожна_риса_міняє_пораду_однаково(self):
        світлі = dict.fromkeys(("skin_depth", "hair_depth", "eye_depth"), "light")
        for зміни, напрям in (
            ({}, "similar_first"),
            (dict.fromkeys(світлі, "deep"), "similar_first"),
            ({"skin_depth": "deep"}, "different_first"),
            ({"hair_depth": "deep"}, "different_first"),
            ({"eye_depth": "deep"}, "different_first"),
            ({"eye_depth": "mid_lightness"}, "compare"),
            ({"skin_depth": "mid_deep", "eye_depth": "deep"}, "different_first"),
        ):
            with self.subTest(зміни=зміни):
                вхід = _профіль(**{**світлі, **зміни}, hair_grey="none")["колір"]
                вхід["колорит"]["слово"] = ["eye_depth"] if "eye_depth" in зміни else []
                екран = json.loads(палітри(вхід))["порівняння_світлот"]
                дріт = json.loads(вибір_дня.промпт(вхід)["промпт"])["value_comparison"]
                self.assertEqual(екран, дріт)
                self.assertEqual(екран["direction"], напрям)
                автор = "self_report" if "eye_depth" in зміни else "model_code"
                self.assertEqual(екран["depths"]["eyes"]["source"], автор)
                self.assertEqual(екран["depths"]["hair"]["source"], "model_code")

    def test_відсутня_чи_слабка_риса_не_дає_висновку(self):
        запис = {"value": "light", "source": "model_code", "status": "estimate", "confidence": 0.9}
        портрет = {к: {"depth": запис} for к in ("eyes", "hair", "skin")}
        for зміна in (
            {}, {"contrast": 80, "lightness": 10},
            {"depth": {**запис, "status": "withheld"}},
            {"depth": {**запис, "confidence": 0}},
            {"depth": {**запис, "value": ["light", "deep"]}},
            {"depth": запис, "re_measure": "dyed"},
        ):
            self.assertIsNone(підстава({**портрет, "hair": зміна}))
        self.assertEqual(підстава({**портрет, "contrast": 80})["direction"], "similar_first")
