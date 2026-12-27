"""#7493. Волосся нема — теж відповідь: палітра, портрет і помади рахуються зі шкіри й очей, а «не видно» ще питаємо."""
import json
from unittest import TestCase

import bridge
import колорит_коду
from портрет_вхід import прийняти_колір
from ядро import знання, ситуація, її_барви

_ВОЛОССЯ = ("hair_depth", "hair_tone", "hair_grey")


def _портрет(чому=None, **поля):
    """Прочитане з фото; `чому` — причина, з якої волосся не названо."""
    волосся = dict.fromkeys(_ВОЛОССЯ) if чому else {"hair_depth": "deep", "hair_tone": "neutral", "hair_grey": "none"}
    return прийняти_колір(json.dumps({
        "photo": "usable", "skin_depth": "light", "skin_undertone": "neutral", "eye_family": "blue", "eye_depth": "light",
        "clarity": "clear", **волосся, "unknown": dict.fromkeys(_ВОЛОССЯ, чому) if чому else {}, **поля}))


def _колір(портрет):
    return {**портрет["зразки"], "колір_очей": портрет["колорит"]["поля"]["eye_family"],
            "колорит": {**портрет["колорит"], "слово": []}}


class БезВолосся(TestCase):
    def test_нема_це_відповідь_а_не_видно_ще_питаємо(self):
        портрет = _портрет("none")
        self.assertEqual((портрет["стан"], портрет["повтор"], портрет["зразки"]["волосся"]), ("готово", None, None))
        self.assertEqual({портрет["колорит"]["невідомо"][п] for п in _ВОЛОССЯ}, {"none"})
        self.assertEqual(_портрет("hidden")["стан"], "частково")
        # шкіра без причини «нема» не буває
        без_шкіри = _портрет("none", skin_depth=None, unknown={"skin_depth": "none", "hair_depth": "none"})
        self.assertEqual((без_шкіри["колорит"]["невідомо"]["skin_depth"], без_шкіри["стан"]), ("hidden", "частково"))
        # шкіри не видно з названої причини, а волосся нема: удруге читати нічого
        темно = _портрет("none", skin_depth=None, unknown={"skin_depth": "light", **dict.fromkeys(_ВОЛОССЯ, "none")})
        self.assertEqual((темно["стан"], темно["повтор"]), ("частково", None))

    def test_моделі_що_читає_жінку_причини_нема(self):
        self.assertNotIn(колорит_коду.НЕМА_ВОЛОССЯ, колорит_коду.ПРИЧИНИ)

    def test_палітри_й_портрет_без_волосся(self):
        for чому in (None, "none"):
            with self.subTest(чому=чому):
                колір = _колір(_портрет(чому))
                меню = json.loads(bridge.виклик("палітри", json.dumps(колір, ensure_ascii=False)))
                self.assertGreaterEqual(len(меню["готові"]), 3)
                риси = {к.get("риса") for п in меню["готові"] for к in п["чому"]}
                self.assertEqual(("очі" in риси, "волосся" in риси), (True, чому is None))
                портрет = знання.портрет_і_палітра({"профіль": {"колір": колір}}, ситуація.порожня(None))[0]
                self.assertEqual(портрет["шкіра"]["depth_band"], "light")
                self.assertTrue(її_барви.колір_профілю({"колір": колір})[1])
                self.assertTrue(json.loads(bridge.виклик("помади", json.dumps(колір)))["поділ"]["є"])
