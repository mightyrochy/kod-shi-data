"""R-MUA-02: помади судить та сама палітра, з якої радять одяг (`ядро.її_барви.вікна`, `готові_палітри`)."""
import json
import unittest

import колір_річ
import помада
import портрет_вхід
from ядро import готові_палітри, кольори_схеми, її_барви
from ядро.барви_складу import відтінок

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


class ПомадаЗЇїПалітри(unittest.TestCase):
    """Жодна порада не лежить у блоці назви, який палітра одягу їй заперечує гамою чи версією сім'ї."""
    М_ЯКА = ({"skin_depth": "light", "skin_undertone": "warm", "hair_depth": "light", "hair_tone": "golden",
              "eye_family": "blue", "eye_depth": "light", "clarity": "soft"}, {"метал": "золото"})
    ХОЛОДНА = ({"skin_depth": "mid_light", "skin_undertone": "cool", "hair_depth": "deep", "hair_tone": "neutral",
                "eye_family": "brown", "eye_depth": "deep", "clarity": "mid_chroma"}, {"метал": "срібло", "білий": "оптичний"})
    ЯСНА = ({"skin_depth": "very_light", "skin_undertone": "neutral", "hair_depth": "very_deep", "hair_tone": "ash",
             "eye_family": "green", "eye_depth": "mid_lightness", "clarity": "clear"}, {})

    @staticmethod
    def _вхід(жінка):
        поля, самозвіт = жінка
        return {"шкіра": ["#e2b898"], "волосся": ["#c0a070"], "очі": "#7090a0", "колір_очей": поля["eye_family"],
                "колорит": {"поля": {"hair_grey": "none", **поля}, "невідомо": {}, "слово": []}, "самозвіт": самозвіт}

    def _поділ(self, жінка):
        поділ = json.loads(портрет_вхід.помади(self._вхід(жінка)))["поділ"]
        return поділ["рекомендовані"], {к: п["statements"][0]["code"] for к, п in поділ["причини"].items()}

    def _вікна(self, жінка):
        return її_барви.вікна(портрет_вхід.features(self._вхід(жінка))[0], жінка[1])

    def test_порада_не_суперечить_вікнам_одягу(self):
        hexи = {с["ключ"]: с["hex"] for с in помада.сходинки()}
        for жінка in (self.М_ЯКА, self.ХОЛОДНА, self.ЯСНА):
            її = self._вікна(жінка)
            self.assertTrue(її.відомі)
            радимо, _ = self._поділ(жінка)
            self.assertTrue(радимо)
            for ключ in радимо:
                блок = готові_палітри.блок_кольору(hexи[ключ])
                if кольори_схеми.нейтраль_коду(блок).роль == "ні":
                    вікна = {**її.вікна, "L": (-float("inf"), float("inf"))}
                    self.assertNotEqual(колір_річ.у_вікнах_палітри(відтінок(блок), вікна), "ні", (жінка[0], ключ))

    def test_гама_помади_з_її_палітри(self):
        """Класична червона насичена: м'якій палітрі — у решту з причиною, ясній — порада; приглушена троянда навпаки."""
        мяка, ясна = self._поділ(self.М_ЯКА), self._поділ(self.ЯСНА)
        self.assertEqual(мяка[1]["класична червона"], "lipstick_brighter_than_her_palette")
        self.assertIn("світла троянда", мяка[0])
        self.assertIn("класична червона", ясна[0])
        self.assertEqual(ясна[1]["світла троянда"], "lipstick_softer_than_her_palette")

    def test_підтону_палітра_не_знає_і_помаді_його_не_приписують(self):
        """Доти бік очей відкидав їй теплі помади, хоч палітра одягу бере обидві версії сімей."""
        self.assertIsNone(self._вікна(self.ЯСНА).осі["hue"])
        self.assertFalse(set(self._поділ(self.ЯСНА)[1].values())
                         & {"lipstick_warmer_than_undertone", "lipstick_cooler_than_undertone"})


if __name__ == "__main__":
    unittest.main()
