"""Підстава вибору відтінку і повторна звірка збереженої причини."""
import json
from unittest import TestCase
from unittest.mock import patch

import вибір_дня
from ядро import палітра_дня
from ядро.її_барви import Вікна
from ядро.поняття import Ситуація
from ядро.тести.тест_її_барви import _профіль

_ПРИЧИНА = "why_her_undertone"
_ТЕПЛИЙ = {"метал": "золото", "білий": "вершковий", "нейтралі": "теплі"}
_ХОЛОДНИЙ = {"метал": "срібло", "білий": "оптичний", "нейтралі": "холодні"}


def _вхід(драп, палітра=None):
    профіль = _профіль(skin_depth="light", hair_depth="light", eye_depth="light", hair_grey="none")
    профіль.update(драп=драп, палітра=палітра or {})
    return {"профіль": профіль}


def _відповідь(вхід, код):
    день = палітра_дня.вхід_вибору(вхід, Ситуація(1, {}))
    гама = вибір_дня.блок_дротом(код)["saturation"]
    return вибір_дня.прийняти(день, json.dumps({
        "scheme": "tonal", "base": код, "saturation": "medium" if гама == "any" else гама,
        "base_reasons": [_ПРИЧИНА, "why_her_metal"], "scheme_reasons": [_ПРИЧИНА]}))


class ПідтонОснови(TestCase):
    def test_зіставляє_зразок_без_зміни_вибору(self):
        for драп, код, прийнято in (
            (_ТЕПЛИЙ, "light_purplish_blue", False), (_ХОЛОДНИЙ, "light_purplish_blue", True),
            (_ТЕПЛИЙ, "vivid_orange", True), ({}, "light_purplish_blue", False),
            (_ХОЛОДНИЙ, "white", False), (_ХОЛОДНИЙ, "moderate_brown", False),
        ):
            with self.subTest(драп=драп, код=код):
                результат = _відповідь(_вхід(драп), код)["вибір"]
                self.assertEqual(результат["вибір_кольору"]["база"], код)
                self.assertEqual(результат["обрала"]["base"], "stylist")
                self.assertEqual(_ПРИЧИНА in результат["причини"]["base"], прийнято)
                self.assertEqual(_ПРИЧИНА in результат["причини"]["scheme"], bool(драп))
                if драп:
                    self.assertIn("why_her_metal", результат["причини"]["base"])

    def test_нейтральний_оливковий_і_відкриті_боки(self):
        for клас in ("neutral", "olive"):
            особа = {"undertone": {"class": клас, "available": True}}
            self.assertTrue(вибір_дня.підстава_підтону("scheme", None, особа, None, None)[0])
            self.assertFalse(вибір_дня.підстава_підтону("base", "light_purplish_blue", особа, None, None)[0])
        особа = {"undertone": {"class": "cool", "available": True}}
        with patch("ядро.її_барви.вікна", return_value=Вікна({"боки_сімей": ("тепла", "холодна")}, True)):
            self.assertFalse(вибір_дня.підстава_підтону("base", "light_purplish_blue", особа, {}, {})[0])

    def test_старе_рішення_при_замінах_звіряється_з_чинним_планом(self):
        запис = _відповідь(_вхід(_ХОЛОДНИЙ), "light_purplish_blue")
        for драп, власна, чинна in (
            (_ХОЛОДНИЙ, False, True), (_ТЕПЛИЙ, False, False), ({}, False, False), (_ХОЛОДНИЙ, True, False),
        ):
            with self.subTest(драп=драп, власна=власна):
                вхід = палітра_дня.з_вибором(_вхід(драп), запис)
                if власна:
                    пал = вхід["профіль"]["палітра"]
                    вибір = пал["вибір_кольору"]
                    пал["вибір_кольору"] = {**вибір, "база_стилістки": False, "обрала": {"base": "her"}}
                риси, план = палітра_дня.портрет_і_палітра(вхід, Ситуація(1, {}))
                план = палітра_дня.з_рішенням(план, запис, риси=риси)
                self.assertEqual(_ПРИЧИНА in план["дані"]["choice_reasons"]["base"], чинна)
                заява = any(з["code"] == _ПРИЧИНА and з["part"] == "base"
                            for з in план["повідомлення"]["statements"])
                self.assertEqual(заява, чинна)
                self.assertIn("why_her_metal", план["дані"]["choice_reasons"]["base"])
        self.assertIn(_ПРИЧИНА, запис["вибір"]["причини"]["base"])
