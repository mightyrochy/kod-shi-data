"""Готові палітри (#6708): палітру для неї складено з її рис і слів, кожна підстава — її, схема лишається цілою.

Без моделі. Вхід — профіль із записаним колоритом, як його віддає фото.
"""
import copy
import unittest

import внутрішня_мова as вм
from колір_простір_перетворення import de00
from ядро import готові_палітри as гп, кольори_схеми as кс
from ядро.відтінки import ВІДТІНКИ
from ядро.поняття import Ситуація, Факт

СВІТЛА = {"skin_depth": "light", "skin_undertone": "warm", "hair_depth": "light", "hair_tone": "golden",
          "hair_grey": "none", "eye_family": "blue", "eye_depth": "light", "clarity": "soft"}
ТЕМНА = {"skin_depth": "mid_light", "skin_undertone": "cool", "hair_depth": "deep", "hair_tone": "neutral",
         "hair_grey": "none", "eye_family": "brown", "eye_depth": "deep", "clarity": "mid_chroma"}
ЗЕЛЕНООКА = {"skin_depth": "very_light", "skin_undertone": "neutral", "hair_depth": "very_deep", "hair_tone": "ash",
             "hair_grey": "none", "eye_family": "green", "eye_depth": "mid_lightness", "clarity": "clear"}


def профіль(поля, драп=None, **інше):
    поля = {**поля, **інше}
    return {"колір": {"шкіра": ["#e2b898"], "волосся": ["#c0a070"], "очі": "#7090a0", "колір_очей": поля["eye_family"],
                      "колорит": {"поля": поля, "слово": [],
                                  "невідомо": {к: "hidden" for к, в in поля.items() if в is None}}},
            "драп": драп or {}}


def палітри(п, **сказане):
    return гп.для_неї(п, Ситуація(1, {к: Факт(в, "форма") for к, в in сказане.items()}))


def кольори(палітра):
    return {к["роль"]: к["ключ"] for к in палітра["кольори"]}


def риси(відповідь):
    return {(ч["роль"], ч["код"], ч["риса"]) for п in відповідь["готові"] for ч in п["чому"]}


class ПалітраЇї(unittest.TestCase):
    def test_різні_жінки_дістають_різні_палітри_з_власних_рис(self):
        одна, друга = палітри(профіль(СВІТЛА, {"метал": "золото"})), палітри(профіль(ТЕМНА, {"метал": "срібло"}))
        самі = [{frozenset(кольори(п).items()) for п in в["готові"]} for в in (одна, друга)]
        self.assertFalse(самі[0] & самі[1])
        # Друга сказала «срібло»: підтон холодний проти теплого тону волосся, тож від волосся — лише світлота.
        for в, сім_я, метал, основа in ((одна, "blue", "gold", "palette_base_echoes_hair"),
                                        (друга, "orange", "silver", "palette_base_hair_lightness_undertone")):
            перша = в["готові"][0]
            self.assertEqual(перша["вибір"]["сім_я_акценту"], сім_я)
            self.assertEqual({п["вибір"]["метал"] for п in в["готові"]}, {метал})
            self.assertIn(("основа", основа, "волосся"), риси(в))
            self.assertIn(("акцент", "palette_accent_echoes_eyes", "очі"), риси(в))
            self.assertIsNone(в["готові_брак"])

    def test_основа_найближча_до_її_волосся(self):
        for поля in (СВІТЛА, ТЕМНА, ЗЕЛЕНООКА):
            основа = палітри(профіль(поля))["готові"][0]["вибір"]["база"]
            волосся = гп._Вона(_портрет(профіль(поля)).риси, {}).волосся.lab
            нейтралі = [к for к in ВІДТІНКИ if кс.нейтраль_коду(к).роль == "так"]
            self.assertEqual(основа, min(нейтралі, key=lambda к: de00(волосся, tuple(ВІДТІНКИ[к]["lab"]))))

    def test_K_TIME_01_сиве_волосся_дає_сіру_основу(self):
        в = палітри(профіль(СВІТЛА, hair_grey="full", hair_tone=None))
        self.assertIn("gray", в["готові"][0]["вибір"]["база"])
        self.assertIn(("основа", "palette_base_grey_hair", "волосся"), риси(в))

    def test_K_CON_01_на_межі_контрасту_обидві_гілки(self):
        межа = профіль({**СВІТЛА, "skin_depth": "very_light", "eye_family": "brown", "eye_depth": "mid_lightness"})
        вона = гп._Вона(_портрет(межа).риси, {})
        self.assertGreater(len(вона.контраст), 1)
        гілки = {п["вибір"]["схема"] for п in палітри(межа)["готові"]
                 if any(ч["код"] == "palette_contrast_boundary" for ч in п["чому"])}
        self.assertEqual(гілки, {кс.СХЕМА_АКЦЕНТ, "тональна"})


def _портрет(п):
    from ядро.її_барви import прочитати

    return прочитати(п, Ситуація(1))


class ЇїСловоЙДень(unittest.TestCase):
    def test_назвала_срібло_міняється_лише_метал(self):
        п = профіль(СВІТЛА, {"метал": "золото"})
        до, після = палітри(п), палітри(п, прикраси="silver")
        self.assertEqual({г["вибір"]["метал"] for г in до["готові"]}, {"gold"})
        self.assertEqual({г["вибір"]["метал"] for г in після["готові"]}, {"silver"})
        self.assertIn(("метал", "palette_metal_her_word", "її_слово"), риси(після))
        без_металу = [[{к: v for к, v in кольори(г).items() if к != "метал"} for г in в["готові"]] for в in (до, після)]
        self.assertEqual(*без_металу)

    def test_колір_від_якого_відмовилась_у_палітру_не_йде(self):
        from ядро.слово_кольору import блоки_коду

        п = профіль(ЗЕЛЕНООКА)
        без = set(блоки_коду("black"))
        self.assertTrue(без & {к for г in палітри(п)["готові"] for к in кольори(г).values()})
        в = палітри(п, відмови={"колір": ["black"]})
        self.assertTrue(в["готові"])
        for г in в["готові"]:
            self.assertFalse(без & set(кольори(г).values()))
            self.assertFalse(без & {к for перелік in г["заміни"].values() for к in перелік})

    def test_її_білий_сильніший_за_підтон(self):
        в = палітри(профіль(ТЕМНА, {"метал": "срібло", "білий": "вершковий"}))
        self.assertEqual({г["вибір"]["білий"] for г in в["готові"]}, {"yellowish_white"})
        self.assertIn(("білий", "palette_white_her_word", "її_слово"), риси(в))

    def test_названа_схема_й_основа_ведуть_усі_палітри(self):
        п = профіль(ТЕМНА)
        в = палітри(п, схема="тріада")
        self.assertEqual({г["вибір"]["схема"] for г in в["готові"]}, {"тріада"})
        р = _портрет(п)
        в = гп.зібрати(р.риси, р.самозвіт, гп.День(основа="strong_red"))
        self.assertTrue(в["готові"])
        for г in в["готові"]:
            self.assertIn("strong_red", (г["вибір"]["база"], г["вибір"].get("акцент")))

    def test_слова_що_не_сходяться_названо_а_не_зведено_до_браку_рис(self):
        р = _портрет(профіль(ТЕМНА))
        в = гп.зібрати(р.риси, р.самозвіт, гп.День(схема="аналогова", основа="black"))
        self.assertEqual((в["готові"], в["готові_брак"]["код"]), ([], "palette_words_conflict"))


class ЧогоНеЗнаємо(unittest.TestCase):
    def test_без_рис_палітр_нема_і_названо_чого_бракує(self):
        в = палітри({"колір": {}})
        self.assertEqual(в["готові"], [])
        self.assertEqual(в["готові_брак"]["код"], "palette_traits_missing")
        self.assertEqual({р["риса"] for р in в["готові_брак"]["риси"]}, {"очі", "волосся", "підтон"})

    def test_невідомого_підтону_не_вигадує(self):
        """Підтон із фото — не твердження: без її слова білого й металу нема."""
        в = палітри(профіль(СВІТЛА))
        self.assertTrue(в["готові"])
        for г in в["готові"]:
            self.assertFalse({"білий", "метал"} & (set(г["вибір"]) | set(кольори(г)) | set(г["заміни"])))
        брак, = в["готові_брак"]["риси"]
        self.assertEqual((брак["код"], брак["ролі"]), ("palette_undertone_unknown", ["білий", "метал"]))

    def test_без_очей_нема_акценту_за_очима(self):
        в = палітри(профіль(СВІТЛА, eye_family=None, eye_depth=None))
        self.assertNotIn(кс.СХЕМА_АКЦЕНТ, {г["вибір"]["схема"] for г in в["готові"]})
        self.assertNotIn("очі", {р for _, _, р in риси(в)})
        self.assertIn("palette_eyes_unknown", {р["код"] for р in в["готові_брак"]["риси"]})


class ФормаЙЦілість(unittest.TestCase):
    def test_палітр_три_пʼять_різних_сталих_і_за_надійністю_схеми(self):
        for поля in (СВІТЛА, ТЕМНА, ЗЕЛЕНООКА):
            в = палітри(профіль(поля, {"метал": "золото"}))
            готові = в["готові"]
            self.assertTrue(гп.НАЙМЕНШЕ <= len(готові) <= гп.НАЙБІЛЬШЕ)
            self.assertEqual(len({г["ід"] for г in готові}), len(готові))
            self.assertEqual(len({(г["вибір"]["база"], г["вибір"].get("акцент")) for г in готові}), len(готові))
            схеми = [list(кс.СХЕМИ).index(г["вибір"]["схема"]) for г in готові]
            self.assertEqual(схеми, sorted(схеми))
            self.assertEqual(палітри(профіль(copy.deepcopy(поля), {"метал": "золото"})), в)

    def test_кожен_колір_має_заміну_і_вона_палітри_не_ламає(self):
        for поля in (СВІТЛА, ТЕМНА, ЗЕЛЕНООКА):
            for г in палітри(профіль(поля, {"метал": "золото"}))["готові"]:
                є, гама = кольори(г), г["вибір"].get("гама")
                self.assertEqual(set(г["заміни"]), set(є))
                склад = {р: к for р, к in є.items() if р not in ("білий", "метал")}
                self.assertTrue(гп.ціла(г["вибір"]["схема"], склад, гама))
                for роль, перелік in г["заміни"].items():
                    self.assertTrue(перелік, (г["ід"], роль))
                    self.assertNotIn(є[роль], перелік)
                    if роль in склад:
                        for ключ in перелік:
                            новий = {**склад, роль: ключ}
                            self.assertTrue(гп.ціла(г["вибір"]["схема"], новий, гама)
                                            or гп.ціла(г["вибір"]["схема"], новий), (г["ід"], роль, ключ))

    def test_кожна_підстава_має_визначення_й_речення(self):
        сцени = [палітри(профіль(поля, драп)) for поля in (СВІТЛА, ТЕМНА, ЗЕЛЕНООКА)
                 for драп in ({}, {"метал": "обидва"}, {"білий": "не бачу різниці"})]
        сцени.append(палітри({"колір": {}}))
        for в in сцени:
            for ч in [ч for г in в["готові"] for ч in г["чому"]]:
                self.assertIn(ч["код"], вм.ПІДСТАВИ_ПАЛІТРИ)
                self.assertEqual(ч["речення"], вм.речення_палітри(ч["код"], ч["риса"]))
                self.assertNotIn("{", ч["речення"])
                self.assertTrue(ч["джерело"], ч)
            брак = в["готові_брак"]
            for б in [брак, *брак["риси"]] if брак else ():
                self.assertIn(б["код"], вм.БРАК_ПАЛІТРИ)
                self.assertTrue(б["речення"])


if __name__ == "__main__":
    unittest.main()
