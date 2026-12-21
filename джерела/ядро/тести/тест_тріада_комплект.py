"""Тріада читає частини комплекту через той самий суд і його остаточну картку."""
from json import dumps, loads
from unittest import TestCase

from ядро import картка, полюси_комплекту, поверхні, річ, розбір, суд
from ядро.поняття import Вирок
from ядро.тести.тест_н2 import _облік, _запис
from ядро.тести.тест_величина_обіцянка_схеми import _тріада, _взуття, одяг, скласти
from ядро.величини.обіцянка_схеми import виміряти, зберігає


def _частина(вид, відтінок):
    return {"kind": вид, "colour": [{"shade": відтінок, "share": 1}]}


def _комплект(ід, частини, барви=None):
    return _запис(ід, "комплект", мітки_речі={"місце": "комплект", "повний_запис": True, "код": {
        "kind": "set", "colour": барви if барви is not None else _частина("set", "vivid_orange")["colour"],
        "parts": частини}})


class ТріадаКомплекту(TestCase):
    день = _тріада("vivid_yellowish_pink")
    сорочка = _частина("shirt", "vivid_orange")
    шапка = _частина("beanie", "vivid_orange")
    шарф = _частина("scarf", "vivid_orange")
    верх = одяг("xx-101", "верх", "grayish_blue")
    низ = одяг("xx-102", "низ", "vivid_yellow")

    def test_різні_склади_і_видимість(self):
        інша = _частина("dress", "vivid_orange")
        for частини, видно, є, непевно in (
            ([self.сорочка, self.шапка], "yes", 3, False),
            ([self.сорочка, self.шапка], "no", 2, False),
            ([self.шапка, self.шарф], None, 2, False),
            ([], None, 2, True),
            ({"uncertain": [[self.сорочка], [self.шапка]]}, None, 2, True),
            ({"uncertain": [[self.сорочка, self.шапка], [інша]]}, None, 3, False),
            ({"uncertain": [[інша], [self.шапка, self.сорочка]]}, None, 3, False),
        ):
            with self.subTest(частини=частини, видно=видно):
                речі = tuple(map(річ.читати, (self.верх, self.низ, _комплект("xx-105", частини))))
                вимір = виміряти(речі, self.день, вдягнено={"xx-105": {"visible_under_coat": видно}})
                self.assertEqual(max(map(len, вимір.покриття)), є)
                self.assertEqual(bool(вимір.брак_входу), непевно)
                if є == 2:
                    self.assertNotIn("xx-105", вимір.іди)
        речі = tuple(map(річ.читати, (self.верх, _комплект("xx-105", [
            self.сорочка, _частина("trousers", "vivid_yellow")], []))))
        вимір = виміряти(речі, self.день)
        self.assertEqual(max(map(len, вимір.покриття)), 2)

    def test_суперечливий_повний_колір_і_прихована_частина(self):
        пальто = _частина("coat", "vivid_orange")
        частини = [self.сорочка, пальто]
        for барви, є in (([{"shade": "medium_gray", "share": 1}], 2),
                        ([{"shade": "medium_gray", "share": 0.7}, {"shade": "black", "share": 0.3}], 2),
                        ([{"shade": "medium_gray", "share": 0.7}, {"shade": "vivid_orange", "share": 0.3}], 3)):
            речі = tuple(map(річ.читати, (self.верх, self.низ, _комплект("xx-105", частини, барви))))
            вимір = виміряти(речі, self.день, вдягнено={"xx-101": {"visible_under_coat": "yes"},
                                                      "xx-102": {"visible_under_coat": "yes"}})
            self.assertEqual(max(map(len, вимір.покриття)), є)
            if є == 2:
                self.assertIsNone(вимір.факти)
        речі = tuple(map(річ.читати, (self.верх, self.низ, _комплект("xx-105", [
            self.сорочка, _частина("coat", "medium_gray")], []))))
        вимір = виміряти(речі, self.день, вдягнено={"xx-101": {"visible_under_coat": "yes"},
                                                  "xx-102": {"visible_under_coat": "yes"}})
        self.assertTrue(вимір.брак_входу)
        self.assertEqual(max(map(len, вимір.покриття)), 2)

    def test_суперечлива_барва_аксесуару_не_потрапляє_в_заяву(self):
        комплект = _комплект("xx-105", [self.шарф, self.шапка], [{"shade": "black", "share": 1}])
        речі = tuple(map(річ.читати, (self.верх, self.низ, комплект)))
        вимір = виміряти(речі, self.день)
        self.assertNotIn("accessories_only", вимір.факти)
        self.assertNotIn("xx-105", вимір.іди)

    def test_невидимість_не_змінює_певно_іншу_родину(self):
        комплект = річ.читати(_комплект("xx-105", {"uncertain": [[self.сорочка], [
            self.шапка, self.сорочка]]}))
        пальто = річ.читати(_запис("xx-107", "верхній_шар", мітки_речі={
            "місце": "верхній_шар", "код": _частина("coat", "medium_gray")}))
        речі = (комплект, пальто)
        вигляд = поверхні.прочитати(речі)
        групи = self.день.вхід_схеми.схема.кольори["групи"]
        self.assertEqual(полюси_комплекту.рядок(комплект, речі, вигляд, {}, групи),
                         ((None, False, False), False))

    def test_остаточний_суд_картка_і_заміна(self):
        с = self.день.ситуація
        добрий = _комплект("xx-105", [self.сорочка, self.шапка])
        поганий = _комплект("xx-106", [self.шарф, self.шапка])
        взуття = _взуття("medium_gray")
        добір, образ = скласти(с, (self.верх, self.низ, взуття, добрий, поганий),
                               "xx-101", "xx-102", "туфлі", "xx-105")
        адреси = _облік(добір)
        заміна = розбір.замінити(образ, добір, адреси["xx-105"], адреси["xx-106"], "заміна")
        назад = розбір.замінити(заміна, добір, адреси["xx-106"], адреси["xx-105"], "заміна")
        виміри = [виміряти(tuple(добір.записи[р["н"]] for р in о.речі), self.день)
                  for о in (образ, заміна, назад)]
        self.assertFalse(зберігає(виміри[0], виміри[1], None, None))
        self.assertTrue(зберігає(виміри[0], виміри[2], None, None))
        for поточний, є in ((образ, False), (заміна, True), (назад, False)):
            вирок = суд.судити(поточний, с, добір, {})
            вирок = Вирок.з_json(loads(dumps(вирок.в_json())))
            показ = картка.зібрати(поточний, вирок, None, добір, (), ситуація=с)
            зауваження = [з for з in показ.заяви_картки if з["код"] == "scheme_families_missing_on_big_items"]
            self.assertEqual(bool(зауваження), є)
            if є:
                self.assertNotIn("xx-106", зауваження[0]["речі"])
                self.assertEqual(зауваження[0]["значення"]["accessories_only"], ["orange"])
