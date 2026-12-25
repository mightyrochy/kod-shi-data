"""Входи аксесуарів від запису через суд до запиту ремонту й картки."""
import json
import unittest
from dataclasses import replace
from pathlib import Path

from ядро import знання, картка, пул, річ, розбір, суд
from ядро.поняття import Збій, Ситуація, Факт
from ядро.тести.записи_проб import збережений, рядок_запису
from ядро.тести.тест_н2 import _збір


_ФІКСТУРИ = Path(__file__).with_name("фікстури")
_ЧОРНА_ОПРАВА = "\nc base, main, black, black, very dark, ?, ?: чорний"


def _фікстура(імʼя):
    return json.loads((_ФІКСТУРИ / імʼя).read_text(encoding="utf-8"))


# Склад `метал_прохання_ж2`: сукня, ремінь зі сріблястою пряжкою, човники без металу й золотисті сережки.
_РЕМІНЬ = "place belt | kind buckle belt\nd buckle at front, at once: пряжка"
_СКЛАД = {"ж53-966f9172413225a20210@morandi.ua": "place dress | kind dress | metal none",
          "ж53-fcca880d0b7aafec4711@welfare.ua": _РЕМІНЬ + "\nmetal silver",
          "ж-10389@giardini-shoes.com": "place shoes | kind moccasins | metal none",
          "ж-13265@nyni.shop": "place earrings | kind drops | metal gold"}


def _рядок(ід, рядки):
    return рядок_запису(ід, рядки, ціна=900)


def _нема():
    return {"стан": "нема_чого"}


def _брак(*поля):
    return {"стан": "немає_входу", "поле": ", ".join(поля)}


def _суджено(скільки):
    return {"стан": "суджено", "результат": скільки}


class ЧеклістАксесуарів(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.речі = [_рядок(ід, рядки) for ід, рядки in _СКЛАД.items()]
        cls.записи = _фікстура("чекліст_аксесуарів_5949.json")["записи"]
        cls.день = Ситуація(1)

    def _суд_і_картка(self, речі):
        кандидати = пул.зібрати(self.день, 1, 37, речі)
        образи = розбір.прочитати(_збір(кандидати, *(р["id"] for р in речі)), "складання", кандидати)
        self.assertNotIsInstance(образи, Збій)
        образ, = образи
        вирок = суд.судити(образ, self.день, кандидати, {})
        self.assertNotIsInstance(вирок, Збій)
        картка_ = картка.зібрати(образ, вирок, None, кандидати, (), ситуація=self.день)
        return вирок.чекліст, картка_

    def _зі_запису(self, ключ):
        return _рядок(ключ, self.записи[ключ])

    def test_тон_прикраси_і_пряжки_доходить_до_суду_і_картки(self):
        чекліст, картка_ = self._суд_і_картка(self.речі)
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
        for метал, очікується in (("?", _брак("metal_tone")), ("none", _нема())):
            with self.subTest(метал=метал):
                речі = self.речі.copy()
                речі[1] = _рядок(ремінь["id"], f"{_РЕМІНЬ}\nmetal {метал}")
                чекліст, картка_ = self._суд_і_картка(речі)
                self.assertEqual(чекліст["excess.one_metal"], очікується)
                self.assertFalse(any(з["код"] == "outfit_metal_tone_unrepeated" for з in картка_.заяви_картки))

    def test_колготки_й_край_сумки_не_пункти_чекліста_а_слово_стилістці(self):
        чекліст, _ = self._суд_і_картка([*self.речі, self._зі_запису("ж-08138@welfare.ua")])
        self.assertFalse({"accessories.accessory_edge_placement", "accessories.tights_density",
                          "accessories.tights_link", "accessories.glove_sleeve_length"} & set(чекліст))

    def test_вид_оправи_читається_записом(self):
        рукавички = self._зі_запису("ж53-eb51032b81c884853cb7@nyni.shop")
        речі = (річ.читати(рукавички), self._оправа(_ЧОРНА_ОПРАВА))
        стани = знання.стан_правил(self.день, речі, {})
        пункти = знання.стани_чекліста(self.день, речі, {}, стани)
        self.assertEqual(пункти["accessories.glasses_in_chroma"],
                         _брак("носіння оправи біля обличчя", "видима площа оправи"))

    def _оправа(self, барви):
        рядок = self._зі_запису("ж53-efd19870990d765bccac@gepur.com")
        return річ.читати({**рядок, "запис": збережений("place glasses | kind glasses" + барви)})

    def test_світлоту_оправи_каже_слово_запису(self):
        for барви, поле in (("", "колір оправи, "), (_ЧОРНА_ОПРАВА, "")):
            with self.subTest(барви=барви):
                оправа = self._оправа(барви)
                оправа = replace(оправа, поля={**оправа.поля, "колір": Факт()})
                пункти = знання.стани_чекліста(self.день, (оправа,), {}, знання.стан_правил(self.день, (оправа,), {}))
                self.assertEqual(пункти["accessories.glasses_in_chroma"]["поле"],
                                 поле + "носіння оправи біля обличчя, видима площа оправи")

    def test_чекліст_не_чекає_досвіду_носіння_якого_ніхто_не_пише(self):
        """K-END-02: чому річ не підійшла, вона каже словами заміни; в образі, який ще складають, такого входу нема."""
        чекліст, _ = self._суд_і_картка(self.речі)
        self.assertFalse([к for к, стан in чекліст.items() if "досвід носіння" in стан.get("поле", "")])

