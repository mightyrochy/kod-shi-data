"""Входи аксесуарів від запису через суд до запиту ремонту й картки."""
import json
import unittest
from pathlib import Path

from ядро import запит, знання, картка, пул, річ, розбір, суд
from ядро.поняття import Збій, Ситуація, Факт
from ядро.тести.тест_н2 import _збір


_ФІКСТУРИ = Path(__file__).with_name("фікстури")


def _фікстура(імʼя):
    return json.loads((_ФІКСТУРИ / імʼя).read_text(encoding="utf-8"))


def _рядок(ід, запис):
    return {"id": ід, "назва": ід, "слот": запис["місце"], "мітки_речі": запис, "ціна": 900}


def _нема():
    return {"стан": "нема_чого"}


def _брак(*поля):
    return {"стан": "немає_входу", "поле": ", ".join(поля)}


def _суджено(скільки):
    return {"стан": "суджено", "результат": скільки}


class ЧеклістАксесуарів(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        запис = _фікстура("метал_прохання_ж2.json")
        cls.речі = [_рядок(р["id"], р["запис"]) for р in запис["речі"]]
        cls.записи = _фікстура("чекліст_аксесуарів_5949.json")["записи"]
        cls.день = Ситуація(1)

    def _запит_і_картка(self, речі):
        кандидати = пул.зібрати(self.день, 1, 37, речі)
        образи = розбір.прочитати(_збір(кандидати, *(р["id"] for р in речі)), "складання", кандидати)
        self.assertNotIsInstance(образи, Збій)
        образ, = образи
        вирок = суд.судити(образ, self.день, кандидати, {})
        self.assertNotIsInstance(вирок, Збій)
        зап = запит.запит("ремонт", кандидати, self.день, {}, образи=(образ,), вироки={образ.ід: вирок})
        self.assertNotIsInstance(зап, Збій)
        дріт = json.loads(зап.модель["messages"][0]["content"])["verdict"][0]
        картка_ = картка.зібрати(образ, вирок, None, кандидати, (), ситуація=self.день)
        return дріт, картка_

    def _зі_запису(self, ключ):
        запис = self.записи[ключ]
        return _рядок(ключ, запис)

    def test_тон_прикраси_і_пряжки_доходить_до_ремонту_і_картки(self):
        дріт, картка_ = self._запит_і_картка(self.речі)
        чекліст = дріт["checklist"]
        self.assertEqual(чекліст["excess.one_metal"], _суджено(1))
        self.assertEqual(чекліст["accessories.metal_is_surface"], _брак("частка_металу"))
        адреси = {р["ід"] for р in картка_.речі}
        заяви_металу = [з for з in картка_.заяви_картки if з["код"] == "outfit_metal_tone_unrepeated"]
        self.assertEqual(len(заяви_металу), 1)
        self.assertEqual(set(заяви_металу[0]["речі"]), {self.речі[1]["id"], self.речі[3]["id"]})
        self.assertTrue(set(заяви_металу[0]["речі"]) <= адреси)
        self.assertNotIn("частка_металу", {з.get("поле") for з in картка_.невідоме})

    def test_невідомий_тон_і_відсутній_метал_різні(self):
        ремінь = self.речі[1]
        for тон, очікується in (("невідомо", _брак("metal_tone")), ("none", _нема())):
            with self.subTest(тон=тон):
                запис = ремінь["мітки_речі"]
                код = {**запис["код"], "metal_tone": тон}
                речі = self.речі.copy()
                речі[1] = {**ремінь, "мітки_речі": {**запис, "код": код}}
                дріт, картка_ = self._запит_і_картка(речі)
                self.assertEqual(дріт["checklist"]["excess.one_metal"], очікується)
                self.assertFalse(any(з["код"] == "outfit_metal_tone_unrepeated" for з in картка_.заяви_картки))

    def test_мірка_ременя_не_вказує_де_видно_край_сумки(self):
        дріт, _ = self._запит_і_картка([*self.речі, self._зі_запису("ж-08138@welfare.ua")])
        self.assertEqual(дріт["checklist"]["accessories.accessory_edge_placement"],
                         _брак("точка й спосіб виміру ременя", "фактичне носіння сумки", "видимий край і рівні тіла"))
        self.assertEqual(дріт["checklist"]["accessories.glove_sleeve_length"], _нема())
        self.assertEqual(дріт["checklist"]["accessories.tights_density"], _нема())

    def test_вид_рукавички_й_оправи_читається_записом(self):
        речі = tuple(річ.читати(self._зі_запису(ід)) for ід in
                     ("ж53-eb51032b81c884853cb7@nyni.shop", "ж53-efd19870990d765bccac@gepur.com"))
        стани = знання.стан_правил(self.день, речі, {})
        пункти = знання.стани_чекліста(self.день, речі, {}, стани)
        self.assertEqual(пункти["accessories.glove_sleeve_length"],
                         _брак("shop_measurements.glove_length", "носіння рукавичок і край рукава"))
        self.assertEqual(пункти["accessories.glasses_in_chroma"],
                         _брак("носіння оправи біля обличчя", "видима площа оправи"))
        self.assertEqual(пункти["accessories.tights_link"], _нема())

    def test_відома_неремонтопридатність_і_здогад_про_шов(self):
        for ід, стан in (("ж-10498@cultboutique.com.ua", None),
                        ("ж-09845@emmeliedelage.com", _брак("resoleable"))):
            with self.subTest(ід=ід):
                речі = [*self.речі[:2], self._зі_запису(ід), self.речі[3]]
                дріт, _ = self._запит_і_картка(речі)
                if стан is None:
                    self.assertNotIn("accessories.repairable_shoes", дріт["checklist"])
                else:
                    self.assertEqual(дріт["checklist"]["accessories.repairable_shoes"], стан)

    def test_дорога_живить_час_від_дня_але_досвід_її(self):
        self.день = Ситуація(1, {"пішки_хв": Факт(20, "форма")})
        дріт, _ = self._запит_і_картка(self.речі)
        self.assertEqual(дріт["checklist"]["accessories.refusal_reason_physical"], _брак("її досвід носіння"))

    def test_відомі_den_і_колір_не_дають_покривності_колготок(self):
        чорний = {"shade": "black", "share": 1}
        взуття = річ.читати(_рядок("взуття", {"місце": "взуття", "код": {"kind": "pumps", "colour": [чорний]}}))
        низ = річ.читати(_рядок("низ", {"місце": "низ", "код": {"kind": "skirt", "colour": [чорний],
                                                             "thickness": "medium"}}))
        колготи = річ.читати(_рядок("колготки", {"місце": "інше", "код": {"kind": "tights", "colour": [чорний],
                                                                      "denier": 60}}))
        речі = (колготи, взуття, низ)
        стани = знання.стан_правил(self.день, речі, {})
        пункти = знання.стани_чекліста(self.день, речі, {}, стани)
        self.assertEqual(пункти["accessories.tights_density"], _брак("sheerness", "fiber"))
        self.assertEqual(пункти["accessories.tights_link"], _брак("sheerness"))
