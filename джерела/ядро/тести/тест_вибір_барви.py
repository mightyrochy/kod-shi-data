"""#7832. Вибір на «Барвах» після слів у розмові й навпаки."""
import json
import unittest

import conversation_tools
from ядро import запит, ситуація
from ядро.тести.ситуації import повна_відповідь


class БарваДня(unittest.TestCase):
    def словами(self, стать, сумка=False, роль="accent", попередня=None):
        текст = "хочу малинову сумку" if сумка else "яскравим хочу малиновий"
        запис = {"colours.family": ["pink"]}
        if сумка:
            запис["place"] = ["bag"]
        дані = {"record": запис, "words": [2, 3] if сумка else [3]}
        відповідь = {"reply": "Гаразд.", "need": "case", "named_items": [дані], "wishes": [дані],
                     "story": [{"text": "She wants a raspberry bag." if сумка else "She wants raspberry as the bright colour.",
                                "about": "other", "words": [1, 2, 3]}]}
        if not сумка:
            відповідь["app_action"] = {"intent": "requested", "words": [1, 2, 3],
                                      "tool": {"name": "set_palette", "args": {роль: "strong_purplish_red"}}}
        інструменти = conversation_tools.для_ядра({"палітра": [{"ід": "strong_purplish_red", "частина": роль}]})
        г = ситуація.хід({"сказано": "Гаразд.", "ситуація": попередня.в_json() if попередня else None, "профіль": {"sex": стать}, "дата": "2026-12-31", "інструменти": інструменти,
                          "репліки": [{"хто": "вона", "текст": текст}]})
        next(г)
        with self.assertRaises(StopIteration) as кінець:
            г.send({"текст": json.dumps(повна_відповідь(відповідь))})
        день, збій, частини = кінець.exception.value
        self.assertIsNone(збій)
        if not сумка:
            self.assertEqual(частини["tool"]["args"], {роль: "strong_purplish_red"})
        return ситуація.з_json(json.loads(json.dumps(день.в_json())))

    def перевірити(self, день, лишилось):
        self.assertEqual(день.сказала["названі_речі"] != ситуація.НЕВІДОМО, лишилось)
        self.assertEqual(день.сказала["бажання"].значення != ситуація.НЕВІДОМО, лишилось)
        self.assertEqual(день.сказала["опис_дня"].значення != ситуація.НЕВІДОМО, лишилось)
        дані = json.dumps([запит._випадок(день), запит._день(день), ситуація.картка_сценарію(день, [])], ensure_ascii=False)
        self.assertEqual("raspberry" in дані, лишилось)
        self.assertEqual("малинов" in дані, лишилось)

    def палітра(self, день, стать, акцент):
        from ядро import знання
        from ядро.тести.тест_взята_палітра import взяла, профіль, ТЕМНА

        _, п = взяла(dict(профіль(ТЕМНА), sex=стать), "нейтрали+акцент", акцент=акцент)
        риси, план = знання.портрет_і_палітра({"профіль": п}, день)
        день = ситуація.з_профілем(день, план, риси)
        дані = запит._палітра(день, "складання")
        self.assertIn(акцент, дані["value"]["palette_colours"]["accent"]["colour"])
        return день

    def test_слово_потім_дотик(self):
        for стать in ("woman", "man"):
            день = self.словами(стать)
            self.перевірити(день, True)
            після = ситуація.правка(день, "барви_набору", {"accent": "grayish_red"}, None)
            self.перевірити(self.палітра(після, стать, "grayish_red"), False)

    def test_дотик_потім_слово(self):
        for стать in ("woman", "man"):
            до = self.палітра(ситуація.порожня(None), стать, "grayish_red")
            день = self.словами(стать, попередня=до)
            після = ситуація.правка(день, "барви_набору", {"accent": "strong_purplish_red"}, None)
            self.перевірити(self.палітра(після, стать, "strong_purplish_red"), True)

    def test_окрема_річ(self):
        for стать in ("woman", "man"):
            день = self.словами(стать, сумка=True)
            після = ситуація.правка(день, "барви_набору", {"accent": "grayish_red"}, None)
            self.перевірити(self.палітра(після, стать, "grayish_red"), True)

    def test_інша_роль(self):
        for стать in ("woman", "man"):
            день = self.словами(стать)
            self.перевірити(ситуація.правка(день, "барви_набору", {"base": "grayish_red"}, None), True)

    def test_заміна_основи(self):
        for стать in ("woman", "man"):
            день = self.словами(стать, роль="base")
            день = ситуація.правка(день, "барви_набору", {"accent": "grayish_red"}, None)
            self.перевірити(день, True)
            self.перевірити(ситуація.правка(день, "барви_набору", {"base": "dark_blue"}, None), False)

    def test_не_застосовано(self):
        for стать in ("woman", "man"):
            self.перевірити(self.словами(стать), True)


class ДваЗапитиОдногоХоду(unittest.TestCase):
    """Перший запит лише готує перелік кольорів, роль кольорові дає другий: так іде кожне «яскравим хочу малиновий»."""
    МАЛИНОВИЙ, КАВОВИЙ = "strong_purplish_red", "dark_brown"

    def запит(self, стать, текст, відповідь, попередня, підготовлено):
        кольори = [{"ід": к, "частина": "hue"} for к in (self.МАЛИНОВИЙ, self.КАВОВИЙ)]
        екран = {"палітра": кольори if підготовлено else [{"ід": "середні", "частина": "gamut"}],
                 **({"палітра_підготовлена": True} if підготовлено else {})}
        г = ситуація.хід({"сказано": "Гаразд.", "ситуація": попередня.в_json() if попередня else None, "профіль": {"sex": стать},
                          "дата": "2026-12-31", "інструменти": conversation_tools.для_ядра(екран, стать),
                          "репліки": [{"хто": "вона", "текст": текст}]})
        запит_моделі = json.dumps(next(г).в_json(), ensure_ascii=False)
        self.assertEqual("recorded but not set yet" in запит_моделі, підготовлено)
        with self.assertRaises(StopIteration) as кінець:
            г.send({"текст": json.dumps(повна_відповідь({"reply": "Гаразд.", "need": "case", **відповідь}))})
        день, збій, _ = кінець.exception.value
        self.assertIsNone(збій)
        return ситуація.з_json(json.loads(json.dumps(день.в_json())))

    def хід(self, стать, текст, речі, опис, слова, аргументи):
        дія = {"intent": "requested", "words": слова}
        своя = "his" if стать == "man" else "hers"
        перша = self.запит(стать, текст, {
            "app_action": {**дія, "tool": {"name": "set_palette", "args": {"prepare_base": True}}},
            "named_items": [{"record": з, "words": н, своя: "no"} for з, н in речі] or None,
            "story": [{"text": т, "about": про, "words": н} for т, про, н in опис]}, None, False)
        return self.запит(стать, текст, {"app_action": {**дія, "tool": {"name": "set_palette", "args": аргументи}}}, перша, True)

    def назвали(self, день):
        речі = день.сказала["названі_речі"]
        return (() if речі == ситуація.НЕВІДОМО else tuple(р.уривок for р in речі),
                tuple(р["уривок"] for р in ситуація._речення(день.сказала["опис_дня"])))

    def test_один_колір(self):
        for стать in ("woman", "man"):
            день = self.хід(стать, "яскравим хочу малиновий", [({"colours.family": ["pink"]}, [1, 2, 3])],
                            [("Raspberry is the bright colour.", "named_items", [1, 2, 3])], [2, 3], {"accent": self.МАЛИНОВИЙ})
            self.assertEqual(self.назвали(день), (("яскравим хочу малиновий",),) * 2)
            for вибір, є in (({"base": "dark_gray"}, True), ({"accent": self.МАЛИНОВИЙ}, True), ({"accent": "grayish_red"}, False)):
                після = ситуація.правка(день, "барви_набору", вибір, None)
                self.assertEqual(self.назвали(після) != ((), ()), є, (стать, вибір))

    def test_основа_і_яскравий(self):
        for стать in ("woman", "man"):
            день = self.хід(стать, "основою хочу кавовий, а яскравим малиновий",
                            [({"colours.family": ["brown"]}, [1, 2, 3]), ({"colours.family": ["pink"]}, [2, 5, 6])],
                            [("Coffee is the base.", "named_items", [1, 2, 3]), ("Raspberry is the bright one.", "named_items", [2, 5, 6])],
                            [1, 2, 3, 4, 5, 6], {"base": self.КАВОВИЙ, "accent": self.МАЛИНОВИЙ})
            після = ситуація.правка(день, "барви_набору", {"accent": "grayish_red"}, None)
            self.assertEqual(self.назвали(після), (("основою хочу кавовий",),) * 2)

    def test_лише_реченням(self):
        for стать in ("woman", "man"):
            день = self.хід(стать, "яскравим хочу малиновий", [], [("Raspberry is the bright colour.", "palette", [1, 2, 3])],
                            [1, 2, 3], {"accent": self.МАЛИНОВИЙ})
            self.assertEqual(self.назвали(ситуація.правка(день, "барви_набору", {"accent": "grayish_red"}, None)), ((), ()))

    def test_річ_поруч_із_барвою(self):
        for стать in ("woman", "man"):
            день = self.хід(стать, "хочу малинову сумку, а яскравим малиновий",
                            [({"place": ["bag"], "colours.family": ["pink"]}, [1, 2, 3]), ({"colours.family": ["pink"]}, [1, 5, 6])],
                            [("A raspberry bag.", "named_items", [1, 2, 3]), ("Raspberry is the bright one.", "named_items", [5, 6])],
                            [1, 5, 6], {"accent": self.МАЛИНОВИЙ})
            після = ситуація.правка(день, "барви_набору", {"accent": "grayish_red"}, None)
            self.assertEqual(self.назвали(після), (("хочу малинову сумку",),) * 2)

    def test_побажання_зі_спільним_словом(self):
        """«Хочу» спільне, а комфорт не про колір: дотик до барви його не знімає."""
        for стать in ("woman", "man"):
            for речі in ([], [({"colours.family": ["pink"]}, [1, 4, 5])]):
                for слова in ([1, 4, 5], [1, 2, 3, 4, 5]):
                    день = self.хід(стать, "хочу комфортно і яскравим малиновий", речі,
                                    [("Comfort matters.", "other", [1, 2]), ("Raspberry is the bright one.", "named_items", [1, 4, 5])],
                                    слова, {"accent": self.МАЛИНОВИЙ})
                    після = ситуація.правка(день, "барви_набору", {"accent": "grayish_red"}, None)
                    self.assertEqual(self.назвали(після), ((), ("хочу комфортно",)), (стать, речі, слова))
