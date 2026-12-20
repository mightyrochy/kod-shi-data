"""K-PAL-02: одне свідчення для зразків екрана й порівняння стилістки."""
import json
from unittest import TestCase

import вибір_дня
from екран_палітри import палітри
from ядро import нейтралі_волосся
from ядро.тести.тест_її_барви import _профіль


class НейтраліВолосся(TestCase):
    def test_спільні_відтінки_і_атрибуція(self):
        for глибина, напрям, англійською in (
            ("light", "світлі", "light"), ("very_light", "світлі", "light"),
            ("deep", "темні", "dark"), ("very_deep", "темні", "dark"),
        ):
            for автор in ("model_code", "self_report"):
                with self.subTest(глибина=глибина, автор=автор):
                    вхід = _профіль(hair_depth=глибина, hair_grey="none")["колір"]
                    if автор == "self_report":
                        вхід["колорит"]["слово"] = ["hair_depth"]
                    екран = json.loads(палітри(вхід))
                    промпт = json.loads(вибір_дня.промпт(вхід)["промпт"])
                    порада = екран["нейтралі_волосся"]
                    зразки = {о["ключ"] for о in екран["основи"]["нейтралі"] if о.get("світлота") == напрям}
                    self.assertTrue(зразки)
                    self.assertNotIn("black", зразки)
                    дріт = промпт["hair_neutral_comparison"]
                    self.assertEqual((порада["lightness"], дріт["lightness"]), (напрям, англійською))
                    self.assertEqual(дріт["depth"], порада["depth"])
                    self.assertEqual(дріт["depth"]["source"], автор)
                    self.assertEqual(set(дріт["neutral_examples"]), зразки)

    def test_середня_непевна_та_потреба_переміряти(self):
        глибина = {"value": "deep", "status": "estimate", "source": "model_code", "confidence": 0.9}
        for запис in (
            {"available": True, "lightness": 15},
            {"status": "withheld", "estimate_hex": "#401237"},
            {"depth": {**глибина, "status": "withheld"}},
            {"available": True, "depth": {**глибина, "confidence": 0}},
            {"available": False, "depth": глибина},
            {"available": True, "status": "withheld", "depth": глибина},
            {"available": True, "depth": {**глибина, "value": "mid_deep"}},
            {"depth": глибина, "re_measure": "dyed"}, {"depth": глибина, "re_measure": "grey"},
        ):
            self.assertIsNone(нейтралі_волосся.підстава({"hair": запис}))
        власна = {**глибина, "source": "self_report", "status": "self_report"}
        self.assertIsNotNone(нейтралі_волосся.підстава({"hair": {"available": False, "depth": власна}}))
        self.assertTrue(вибір_дня.ЗВІРКА_ПРИЧИН["why_her_hair"](
            "base", None, {"особа": {"hair": {"available": True, "families": []}}})[0])
        self.assertFalse(вибір_дня.ЗВІРКА_ПРИЧИН["why_her_hair"](
            "base", None, {"особа": {"hair": {"available": False, "families": []}}})[0])

    def test_задана_схема_обмежує_лише_зразки_порівняння(self):
        from ядро.кольори_схеми import СХЕМИ, СХЕМА_АКЦЕНТ

        for глибина, напрям, звичайно, за_тоном in (
            ("light", "світлі", 10, 9), ("deep", "темні", 18, 15),
        ):
            вхід = _профіль(hair_depth=глибина, hair_grey="none")["колір"]
            меню = json.loads(палітри(вхід))
            нейтралі = меню["основи"]["нейтралі"]
            всі = {ч["ключ"] for ч in нейтралі if ч.get("світлота") == напрям}
            self.assertEqual(len(всі), звичайно)
            for схема in (None, *СХЕМИ):
                with self.subTest(глибина=глибина, схема=схема):
                    пер = вибір_дня.перелік(dict(вхід, схема=схема))
                    дріт = вибір_дня.дані_промпта(пер)["hair_neutral_comparison"]
                    екран = {ч["ключ"] for ч in нейтралі if ч["ключ"] in всі
                             and (not схема or схема in ч["схеми_нейтралі"])}
                    self.assertEqual(set(дріт["neutral_examples"]), екран)
                    self.assertEqual(len(екран), звичайно if схема in (None, СХЕМА_АКЦЕНТ, "тональна") else за_тоном)
                    self.assertEqual(json.loads(палітри(dict(вхід, схема=схема)))["основи"], меню["основи"])
