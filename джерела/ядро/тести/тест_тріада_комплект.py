"""Тріада читає частини комплекту через той самий суд і його остаточну картку."""
from json import dumps, loads
from unittest import TestCase

from ядро import видимі_частини, запит, картка, річ, розбір, суд
from ядро.поняття import Вирок
from ядро.тести.тест_н2 import _облік, _запис
from ядро.тести.тест_величина_обіцянка_схеми import _тріада, _взуття, одяг, скласти
from ядро.величини.обіцянка_схеми import _рядки, виміряти, зберігає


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
            ([self.шапка, self.шарф], None, 3, False),
            ([], None, 2, True),
            ({"uncertain": [[self.сорочка], [self.шапка]]}, None, 3, False),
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
        self.assertEqual(max(map(len, вимір.покриття)), 3)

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
        self.assertIsNone(вимір.факти)
        self.assertTrue(вимір.брак_входу)
        self.assertNotIn("xx-105", вимір.іди)

    def test_невидимість_не_змінює_певно_іншу_родину(self):
        комплект = річ.читати(_комплект("xx-105", {"uncertain": [[self.сорочка], [
            self.шапка, self.сорочка]]}))
        пальто = річ.читати(_запис("xx-107", "верхній_шар", мітки_речі={
            "місце": "верхній_шар", "код": _частина("coat", "medium_gray")}))
        речі = (комплект, пальто)
        групи = self.день.вхід_схеми.схема.кольори["групи"]
        прочитання = [[р for р in _рядки(образ, групи) if р.ід == "xx-105"]
                      for образ in видимі_частини.прочитати(речі)]
        self.assertEqual(len(прочитання), 2)
        рядки = [р for ряд in прочитання for р in ряд]
        self.assertFalse(any(р.певний for р in рядки if р.частина.річ.слот != "головний_убір"))
        self.assertTrue(all(р.стани == (True, False, False) for р in рядки))
        сорочки = [р for р in рядки if р.частина.велика]
        self.assertEqual({р.видимі_стани for р in сорочки}, {(None, False, False)})

    def test_одна_барва_на_двох_адресах_не_дає_двох_полюсів(self):
        спільна = "light_yellowish_brown"
        взуття = _взуття(спільна)
        шарф = _запис("xx-110", "шарф", мітки_речі={
            "місце": "шарф", "код": _частина("scarf", спільна)})
        речі = tuple(map(річ.читати, (self.верх, взуття, шарф)))
        вимір = виміряти(речі, self.день)
        self.assertEqual(max(map(len, вимір.покриття)), 2)
        self.assertEqual(вимір.певний_брак, 1)

    def test_дві_частини_з_можливою_однаковою_барвою(self):
        межова = "light_yellowish_brown"
        комплект = _комплект("xx-105", [_частина("beanie", межова), {"kind": "scarf", "colour": [
            {"shade": межова, "share": 0.5}, {"shade": "vivid_orange", "share": 0.5}]}], [])
        речі = tuple(map(річ.читати, (self.верх, комплект)))
        вимір = виміряти(речі, self.день)
        self.assertEqual(max(map(len, вимір.покриття)), 2)
        self.assertIsNone(вимір.факти)
        self.assertTrue(вимір.брак_входу)
        self.assertEqual(max(map(len, виміряти((*речі, річ.читати(self.низ)), self.день).покриття)), 3)

    def test_недоведена_барва_смуги_не_дає_ані_збігу_ані_браку(self):
        чорна = {"shade": "black", "share": 0.99}
        смуга = {"shade": "vivid_orange", "share": 0.01}
        for барви in ([чорна, смуга], [смуга, чорна], [{"shade": "black", "share": 0.4}],
                      [{"shade": "black"}, {"shade": "vivid_orange"}],
                      [смуга], [{"shade": "black", "share": 0.2}, {"shade": "medium_gray", "share": 0.3}]):
            for пакування in (False, True):
                зразок = _комплект("xx-105", [{"kind": "scarf", "colour": барви}], []) if пакування else _запис(
                    "xx-105", "шарф", мітки_речі={"місце": "шарф", "код": {"kind": "scarf", "colour": барви}})
                речі = tuple(map(річ.читати, (self.верх, self.низ, зразок)))
                вимір = виміряти(речі, self.день)
                self.assertEqual(max(map(len, вимір.покриття)), 2)
                self.assertTrue(вимір.брак_входу)
                self.assertFalse(вимір.без_кольору)
                self.assertIsNone(вимір.факти)

    def test_неназвана_решта_менша_за_головну_барву_полюса_не_несе(self):
        """Запис каталогу часто каже «чорний 0,9»: шарф чорний, тож третього кольору тріади певно нема (#6768)."""
        for частка in (0.6, 0.9):
            шарф = _запис("xx-105", "шарф", мітки_речі={"місце": "шарф", "код": {
                "kind": "scarf", "colour": [{"shade": "black", "share": частка}]}})
            вимір = виміряти(tuple(map(річ.читати, (self.верх, self.низ, шарф))), self.день)
            self.assertFalse(вимір.брак_входу)
            self.assertEqual(вимір.факти["present"], 2)

    def test_одна_родина_для_всіх_барв_частини(self):
        частина = {"kind": "scarf", "colour": [
            {"shade": "vivid_orange", "share": 0.6}, {"shade": "strong_orange", "share": 0.4}]}
        речі = tuple(map(річ.читати, (self.верх, self.низ, _комплект("xx-105", [частина], []))))
        self.assertEqual(max(map(len, виміряти(речі, self.день).покриття)), 3)

    def test_заміна_на_видимий_жакет_без_кольору_адресує_брак_запису(self):
        from dataclasses import replace

        с = self.день.ситуація
        жакет = _запис("xx-110", "верхній_шар", мітки_речі={
            "місце": "верхній_шар", "код": _частина("jacket", "vivid_orange")})
        без_кольору = _запис("xx-111", "верхній_шар", мітки_речі={
            "місце": "верхній_шар", "код": {"kind": "jacket"}})
        взуття = _взуття("black")
        добір, образ = скласти(с, (self.верх, self.низ, взуття, жакет, без_кольору),
                               "xx-101", "xx-102", "туфлі", "xx-110")
        адреси = _облік(добір)
        зміна = розбір.замінити(образ, добір, адреси["xx-110"], адреси["xx-111"], "заміна")
        носіння = tuple({"item": адреси[ід], "visible_under_coat": "yes"} for ід in ("xx-101", "xx-102"))
        зміна = replace(зміна, носіння=носіння)
        вирок = суд.судити(зміна, с, добір, {})
        self.assertEqual(вирок.брак_схеми, {"речі": ("xx-111",)})
        показ = картка.зібрати(зміна, вирок, None, добір, (), ситуація=с)
        межа = запит.межа_картки(показ, с, записи=добір.записи)
        факт, = [ф for ф in межа.факти.values() if ф["state"] == "palette_scheme_item_colour_missing"]
        self.assertEqual(факт["items"], [межа.реєстр["xx-111"]])
        прихований = replace(зміна, носіння=(*носіння, {"item": адреси["xx-111"], "visible_under_coat": "no"}))
        self.assertIsNone(суд.судити(прихований, с, добір, {}).брак_схеми)
        уже_повна = tuple(map(річ.читати, (self.верх, self.низ, _взуття("vivid_orange"), без_кольору)))
        вдягнено = {р.ід: {"visible_under_coat": "yes"} for р in уже_повна[:-1]}
        повна = виміряти(уже_повна, self.день, вдягнено=вдягнено)
        self.assertEqual(max(map(len, повна.покриття)), 3)
        self.assertFalse(повна.без_кольору)

    def test_остаточний_суд_картка_і_заміна(self):
        с = self.день.ситуація
        добрий = _комплект("xx-105", [self.сорочка, self.шапка])
        поганий = _комплект("xx-106", [_частина("scarf", "black"), _частина("beanie", "black")],
                            [{"shade": "black", "share": 1}])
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
                self.assertNotIn("accessories_only", зауваження[0]["значення"])
                self.assertEqual(зауваження[0]["для_неї"], "в образі видно не всі кольори твоєї тріади")
                ремонт = запит.запит("ремонт", добір, с, {}, образи=(поточний,),
                                      вироки={поточний.ід: вирок}, без_фото=True)
                правила = loads(ремонт.модель["messages"][0]["content"])["task"]["rules"]
                self.assertTrue(any("Preserve the triad" in правило and "visible items and set parts" in правило
                                    for правило in правила))
                self.assertFalse(any("Preserve a scheme she explicitly chose on the large items" in правило
                                     for правило in правила))
