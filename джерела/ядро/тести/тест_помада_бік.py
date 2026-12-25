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

    def test_підтон_названо_помади_іншого_боку_поради_з_приміткою(self):
        """R-MUA-03: підтон не відкидає помади, а каже, чим вона інша: срібній цегляна тепліша, золотій ягідна холодніша."""
        self.assertEqual(self._підтон(метал="срібло"), "cool")
        срібло, золото, без_слова = self._поділ(метал="срібло"), self._поділ(метал="золото"), self._поділ()
        self.assertEqual(срібло["рекомендовані"], без_слова["рекомендовані"])
        self.assertLessEqual({"цегляна", "теракота", "какао"}, set(срібло["тепліші"]))
        self.assertLessEqual({"рожева", "ягідна", "холодна червона", "вишнева"}, set(золото["холодніші"]))
        self.assertIn("коралова", срібло["тепліші"])
        self.assertFalse({"тепла троянда"} & set(золото["холодніші"] + срібло["тепліші"]),
                         "точка холодна, назва тепла: бік невідомий")
        self.assertFalse({"слива", "темна слива"} & set(золото["холодніші"] + срібло["тепліші"]),
                         "боку фіолетового корпус не називає")
        self.assertFalse(срібло["холодніші"] + золото["тепліші"] + без_слова["холодніші"] + без_слова["тепліші"])


class ПомадаЗЇїПалітри(unittest.TestCase):
    """Порада з версії сім'ї, якої палітра одягу їй не дає, завжди має примітку про бік."""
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
        коди = {к: п["statements"][0]["code"] for к, п in поділ["причини"].items()}
        self.assertEqual(set(поділ["решта"]), set(коди), "причину має кожна з решти й лише вона")
        for група, код in помада._ГРУПИ_ПРИМІТОК.items():
            self.assertLessEqual(set(поділ[група]), set(поділ["рекомендовані"]))
            коди.update(dict.fromkeys(поділ[група], код))
        return поділ["рекомендовані"], коди

    def _вікна(self, жінка):
        return її_барви.вікна(портрет_вхід.features(self._вхід(жінка))[0], жінка[1])

    def test_порада_не_суперечить_вікнам_одягу(self):
        hexи = {с["ключ"]: с["hex"] for с in помада.сходинки()}
        for жінка in (self.М_ЯКА, self.ХОЛОДНА, self.ЯСНА):
            її = self._вікна(жінка)
            self.assertTrue(її.відомі)
            радимо, коди = self._поділ(жінка)
            self.assertTrue(радимо)
            for ключ in радимо:
                if коди.get(ключ) in ("lipstick_cooler_than_undertone", "lipstick_warmer_than_undertone"):
                    continue   # про бік сказано приміткою
                блок = готові_палітри.блок_кольору(hexи[ключ])
                if кольори_схеми.нейтраль_коду(блок).роль == "ні":
                    вікна = {**її.вікна, "L": помада._БЕЗ_МЕЖ, "C": помада._БЕЗ_МЕЖ}
                    self.assertNotEqual(колір_річ.у_вікнах_палітри(відтінок(блок), вікна), "ні", (жінка[0], ключ))

    def test_гама_її_одягу_для_губ_примітка_а_не_відмова(self):
        """R-MUA-03: золотоволосій м'якій — і цегляна з класичною червоною; що вони яскравіші за її одяг, каже примітка."""
        гучніша, тихіша = "lipstick_brighter_than_her_palette", "lipstick_softer_than_her_palette"
        (мяка, про_мяку), (ясна, про_ясну) = self._поділ(self.М_ЯКА), self._поділ(self.ЯСНА)
        for ключ in ("цегляна", "класична червона", "теракота"):
            self.assertIn(ключ, мяка)
            self.assertEqual(про_мяку[ключ], гучніша)
        self.assertIn("світла троянда", мяка)
        self.assertEqual(про_мяку["світла троянда"], "lipstick_cooler_than_undertone", "бузково-рожева: бік каже відтінок")
        self.assertIn("класична червона", ясна)
        self.assertNotIn("класична червона", про_ясну)
        self.assertIn("світла троянда", ясна)
        self.assertEqual(про_ясну["світла троянда"], тихіша)

    def test_примітка_за_насиченістю_самої_помади(self):
        """R-MUA-02: з двох відтінків одного боку гучнішим за палітру не зветься той, що тихіший за іншу пораду без примітки."""
        хроми = {с["ключ"]: с["C"] for с in помада.сходинки()}
        for жінка in (self.М_ЯКА, self.ХОЛОДНА, self.ЯСНА):
            радимо, коди = self._поділ(жінка)
            гучні = [хроми[к] for к in радимо if коди.get(к) == "lipstick_brighter_than_her_palette"]
            self.assertLess(max(хроми[к] for к in радимо if к not in коди), min(гучні, default=float("inf")))

    def test_підтону_палітра_не_знає_і_помаді_його_не_приписують(self):
        """Доти бік очей відкидав їй теплі помади, хоч палітра одягу бере обидві версії сімей."""
        self.assertIsNone(self._вікна(self.ЯСНА).осі["hue"])
        self.assertFalse(set(self._поділ(self.ЯСНА)[1].values())
                         & {"lipstick_warmer_than_undertone", "lipstick_cooler_than_undertone"})


class ПомадаПротиШкіри(unittest.TestCase):
    """R-MUA-03: «a deliberate lightness/chroma contrast against the complexion»; «a warm brick or orange red … sits
    particularly well on golden and olive complexions»; оливі заважає «a bright carnation pink», а не тепла червона."""

    @staticmethod
    def _поділ(глибина, підтон, **самозвіт):
        поля = {"skin_depth": глибина, "skin_undertone": підтон, "hair_depth": "deep", "hair_tone": "neutral",
                "eye_family": "brown", "eye_depth": "deep", "clarity": "mid_chroma"}
        return ПомадаЗЇїПалітри()._поділ((поля, самозвіт))

    def test_цегляна_добра_золотавій_й_оливковій(self):
        for глибина, підтон in (("mid_deep", "warm"), ("mid_light", "olive"), ("mid_deep", "olive")):
            with self.subTest(глибина=глибина, підтон=підтон):
                радимо, чому = self._поділ(глибина, підтон, метал="золото")
                self.assertLessEqual({"цегляна", "світла теракота"}, set(радимо), чому)

    def test_оливі_гучна_лише_яскрава_рожева(self):
        for глибина in ("mid_light", "mid_deep"):
            _, чому = self._поділ(глибина, "olive")
            self.assertEqual({к for к, код in чому.items() if код == "lipstick_too_loud_for_olive_skin"} & {
                "яскраво-рожева", "ягідна", "цегляна", "класична червона"}, {"яскраво-рожева", "ягідна"})

    def test_дитяча_рожева_лише_дуже_світлій_за_кодом_глибини(self):
        """Зразок коду `light` сам читається «дуже світлою» за ITA — судить код, а не зразок."""
        for глибина, гасимо in (("very_light", False), ("light", True)):
            _, чому = self._поділ(глибина, "cool", метал="срібло")
            with self.subTest(глибина=глибина):
                self.assertEqual(чому.get("світла пудрова") == "lipstick_too_much_white_pigment", гасимо, чому)

    def test_нюд_кольору_шкіри_кроку_не_дає(self):
        """Близька і світлотою, і насиченістю — лишається у решті."""
        радимо, чому = self._поділ("light", "neutral")
        self.assertNotIn("нюд", радимо)
        self.assertIn(чому["нюд"], ("lipstick_too_close_to_skin", "lipstick_lighter_than_skin"))


if __name__ == "__main__":
    unittest.main()
