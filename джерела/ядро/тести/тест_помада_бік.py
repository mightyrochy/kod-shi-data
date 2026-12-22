"""R-MUA-02: поділ помад бере бік жінки з того самого портрета, що й одяг (`ядро.її_барви`)."""
import json
import unittest

import портрет_вхід
from ядро import її_барви

ЖІНКА = {"шкіра": ["#deb295"], "волосся": ["#3a2618"], "очі": "#5a3a1e"}


class БікПомадиЗПортрета(unittest.TestCase):
    def _поділ(self, **самозвіт):
        return json.loads(портрет_вхід.помади({**ЖІНКА, "самозвіт": самозвіт}))["поділ"]

    def _підтон(self, **самозвіт):
        F = портрет_вхід.features(dict(ЖІНКА))[0]
        return її_барви.колорит(F, самозвіт)["undertone"]["class"]

    def test_відповіді_розійшлись_портрет_мовчить_і_помад_за_тоном_не_відкидає(self):
        слова = {"метал": "золото", "білий": "оптичний", "нейтралі": "холодні"}
        self.assertEqual(self._підтон(**слова), "not_asserted")
        self.assertEqual(self._поділ(**слова), self._поділ())

    def test_підтон_названо_помади_іншого_боку_у_решті(self):
        self.assertEqual(self._підтон(метал="срібло"), "cool")
        срібло, без_слова = self._поділ(метал="срібло"), self._поділ()
        самі = set(без_слова["рекомендовані"]) - set(срібло["рекомендовані"])
        self.assertTrue(самі)
        self.assertEqual({срібло["причини"][к]["statements"][0]["code"] for к in самі}, {"lipstick_warmer_than_undertone"})


if __name__ == "__main__":
    unittest.main()
