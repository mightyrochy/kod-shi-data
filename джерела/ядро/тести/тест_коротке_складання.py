"""Складання пише лише те, чого код не знає сам (#5652): як носити — у ремонті, шарф і сережки видно за договором,
колір доповнення — кодом."""
from unittest import TestCase

from ядро import пул, розбір, ситуація
from ядро.річ import названа
from ядро.тести.тест_н2 import _відповідь, _запис, _облік, _складений_каталог

_ВИДНО = {"near_face": "yes", "visible_under_coat": "yes"}


def _поля(вид, частина):
    return розбір.схема(вид)["properties"]["outfits"]["items"]["properties"][частина]["items"]["properties"]


class КороткеСкладання(TestCase):
    def setUp(self):
        день = ситуація.скласти(1, {}, None)
        self.добір = пул.зібрати(день, 1, 37, [
            *_складений_каталог(), _запис("scarf", "шарф"), _запис("studs", "сережки"), _запис("chain", "кольє")])
        self.адреси = _облік(self.добір)

    def _образ(self, *worn, вид="складання", образи=()):
        речі = [self.адреси[і] for і in ("dress", "boots", "scarf", "studs", "chain")]
        return розбір.прочитати(_відповідь(outfits=[{"id": "o1", "items": речі, "worn": list(worn)}]),
                                вид, self.добір, образи=образи)[0]

    def _носіння(self, образ):
        return {з["item"]: {к: в for к, в in з.items() if к != "item"} for з in розбір.записане_носіння(образ.носіння)}

    def test_схема_складання_не_просить_зайвого(self):
        self.assertNotIn("words", _поля("складання", "worn"))
        self.assertIn("words", _поля("ремонт", "worn"))
        self.assertEqual(set(_поля("складання", "additions")), {"name", "kind", "must_match"})
        for вид in ("складання", "ремонт"):
            for поле, опис in _поля(вид, "worn").items():
                self.assertIsInstance(опис["type"], str, поле)
                self.assertNotIn(None, опис.get("enum", ()), поле)

    def test_мовчання_про_шарф_і_сережки_означає_видно(self):
        self.assertEqual(self._носіння(self._образ()),
                         {self.адреси["scarf"]: _ВИДНО, self.адреси["studs"]: _ВИДНО})

    def test_її_ні_й_не_знаю_сильніші(self):
        а = self.адреси
        носіння = self._носіння(self._образ({"item": а["scarf"], "near_face": "no"},
                                            {"item": а["studs"], "visible_under_coat": None}))
        self.assertEqual(носіння[а["scarf"]], {**_ВИДНО, "near_face": "no"})
        self.assertIsNone(носіння[а["studs"]]["visible_under_coat"])

    def test_повторене_за_договором_образу_не_міняє(self):
        старий = self._образ()
        self.assertIs(self._образ({"item": self.адреси["scarf"], **_ВИДНО}, вид="ремонт", образи=(старий,)), старий)

    def test_самі_слова_ремонту_не_стирають_видимого(self):
        а = self.адреси
        старий = self._образ({"item": а["dress"], "hem_visible": "yes"}, {"item": а["scarf"], "near_face": "no"})
        новий = self._носіння(self._образ({"item": а["dress"], "words": "пояс зав'язати"},
                                          {"item": а["scarf"], "words": "кінці під пальто"},
                                          вид="ремонт", образи=(старий,)))
        self.assertEqual(новий[а["dress"]], {"hem_visible": "yes", "words": "пояс зав'язати"})
        self.assertEqual(новий[а["scarf"]], {**_ВИДНО, "near_face": "no", "words": "кінці під пальто"})

    def test_давня_відповідь_читається(self):
        а = self.адреси
        образ = self._образ({"item": а["dress"], "hem_visible": None, "words": "пояс зав'язати"})
        self.assertEqual(self._носіння(образ)[а["dress"]]["words"], "пояс зав'язати")

    def test_колір_колготок_без_товару_відомий(self):
        колготки = названа({"ід": "a1", "назва": "чорні щільні колготки", "коди_виду": ("tights",), "слот": "інше",
                            "ознаки": {"colour_family": "achromatic"}})
        self.assertEqual([б["родина"].слова for б in колготки.запис.кольори],
                         [("чорний", "білий", "сірий", "сріблястий")])
