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
        г = ситуація.хід({"ситуація": попередня.в_json() if попередня else None, "профіль": {"sex": стать}, "дата": "2026-12-31", "інструменти": інструменти,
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
