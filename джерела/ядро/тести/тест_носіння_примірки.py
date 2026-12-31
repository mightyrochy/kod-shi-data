"""Та сама заміна взуття у пропозиції, на картці й у відповіді ремонту."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from ядро import величини, пул, розбір, руки, суд
from ядро.поняття import Вирок, Ситуація, Факт
from ядро.тести.записи_проб import збережений
from ядро.тести.тест_н2 import _відповідь, _облік, _запис


class НосінняПримірки(TestCase):
    def setUp(self):
        self.день = Ситуація(1, {"смуга_погоди": Факт("cool", "форма")})
        self.каталог = [_запис(ід, місце, запис=збережений(рядки)) for ід, місце, рядки in (
            ("item-top", "верх",
             "place top | kind sweater | fit top voluminous; waist loose | sleeve elbow | warms slightly"),
            ("item-bottom", "низ",
             "place bottom | kind trousers | fit hips loose | toward hem flares | hem ankle | warms slightly"),
            # Оболонка закриває потрібне місце, але не усуває зауваження про тепло.
            ("item-coat", "верхній_шар", "place outer layer | kind coat | material raincoat fabric; where outside"),
            ("item-shoes", "взуття", "place shoes | kind pumps | shoe top ends at foot"),
            ("item-boots", "взуття", "place shoes | kind tall boots | shoe top ends at below knee"))]
        self.добір = пул.зібрати(self.день, 1, 37, self.каталог)
        адреси = _облік(self.добір)
        self.верх = адреси["item-top"]
        self.низ = адреси["item-bottom"]
        self.туфлі = адреси["item-shoes"]
        self.чоботи = адреси["item-boots"]
        оболонка = адреси["item-coat"]
        self.новий_склад = [self.верх, self.низ, self.чоботи, оболонка]
        відповідь = _відповідь(outfits=[{"id": "o1", "items": [self.верх, self.низ, self.туфлі, оболонка], "worn": [
            {"item": self.верх, "visible_line": "exposed_wrist", "visible_under_coat": "yes", "hem_visible": "yes"},
            {"item": self.низ, "visible_under_coat": "yes"},
        ]}])
        self.старий, = розбір.прочитати(відповідь, "складання", self.добір)

    def _суд(self, образ):
        вирок = суд.судити(образ, self.день, self.добір, {}, каталог=self.каталог)
        self.assertIsInstance(вирок, Вирок, вирок)
        return вирок

    def _спостерігати(self, дія):
        виміри = []
        виміряти = величини.виміри

        def спостерігати(речі, день, поза_каталогом=0, вдягнено=None, **решта):
            рахунок = виміряти(речі, день, поза_каталогом, вдягнено, **решта)
            if {р.ід for р in речі} == {"item-top", "item-bottom", "item-coat", "item-boots"}:
                носіння = {ід: {к: в for к, в in як.items() if к != "item"} for ід, як in (вдягнено or {}).items()}
                силует = рахунок[величини.ВЕЛИЧИНИ["обсяг_силуету"]]
                виміри.append((носіння, силует.стан, силует.брак))
            return рахунок

        with patch.object(величини, "виміри", side_effect=спостерігати):
            результат = дія()
        self.assertTrue(виміри, "Новий склад має дійти до справжнього виміру")
        return результат, виміри

    def _заміна_з_картки(self):
        модель = {"мова_картки": "uk"}
        обмін = руки.заміна(self.старий, self.день, 37, self.каталог, {}, модель, [], "item-shoes", ())
        try:
            вибір = next(обмін)
            self.assertIn(self.чоботи, вибір.номери)
            опис = обмін.send(_відповідь(item=self.чоботи))
            self.assertEqual(опис.вид, "опис")
        finally:
            обмін.close()

    def _ремонт(self, вирок, **дані):
        обмін = руки._обмін("ремонт", self.добір, self.день, {}, {}, [], образи=(self.старий,),
                            вироки={self.старий.ід: вирок})
        запит = next(обмін)
        self.assertIn(self.чоботи, запит.номери)
        відповідь = _відповідь(outfits=[{"id": self.старий.номер, "items": self.новий_склад, **дані}])
        with self.assertRaises(StopIteration) as кінець:
            обмін.send(відповідь)
        (образ,), *_ = кінець.exception.value
        після = self._суд(образ)
        прийнятий = руки._прийнятий_ремонт(self.старий, образ, {self.старий.ід: вирок, образ.ід: після},
                                            [], 1, self.день, self.добір, {}, (), self.каталог)
        self.assertEqual(прийнятий, образ)

    def test_пропозиція_заміна_і_ремонт_міряють_ті_самі_відомості(self):
        старе_носіння = розбір.носіння_за_номером(self.старий.носіння)
        self.assertEqual(старе_носіння[self.верх]["visible_line"], "exposed_wrist")
        вирок, пропозиція = self._спостерігати(lambda: self._суд(self.старий))
        причина, = (з for з in вирок.заяви if з.код == "outfit_lighter_than_weather")
        self.assertEqual(причина.дії, ({"item": self.туфлі, "options": [self.чоботи]},))
        _, заміна = self._спостерігати(self._заміна_з_картки)
        _, ремонт = self._спостерігати(lambda: self._ремонт(вирок))
        очікуване = ({"item-top": {"visible_under_coat": "yes", "hem_visible": "yes"},
                      "item-bottom": {"visible_under_coat": "yes"}}, "немає_входу", "visible_line")
        for шлях, виміри in (("пропозиція", пропозиція), ("заміна", заміна), ("ремонт", ремонт)):
            with self.subTest(шлях=шлях):
                for вимір in виміри:
                    self.assertEqual(вимір, очікуване)

    def test_явне_носіння_ремонту_дає_нову_видиму_лінію(self):
        вирок = self._суд(self.старий)
        як = [
            {"item": self.верх, "visible_line": "defined_waist", "visible_under_coat": "yes", "hem_visible": "no"},
            {"item": self.низ, "visible_under_coat": "yes"},
        ]
        _, виміри = self._спостерігати(lambda: self._ремонт(вирок, worn=як))
        очікуване = ({"item-top": {"visible_line": "defined_waist", "visible_under_coat": "yes", "hem_visible": "no"},
                      "item-bottom": {"visible_under_coat": "yes"}}, "суджено", None)
        self.assertEqual(виміри, [очікуване])

    def test_зміна_за_її_словом_лишає_видиме_а_поради_словами_знімає(self):
        """«Трохи розстебни комір» лишалося під метеликом, що став замість краватки (#7742)."""
        образ = replace(self.старий, носіння=(
            {"item": self.верх, "hem_visible": "yes", "visible_under_coat": "yes", "words": "комір трохи розстебни"},
            {"item": self.низ, "words": "підкоти на раз"}), додатки=({"ід": "a1", "н": "a1"},))
        заміна = розбір.замінити(образ, self.добір, self.туфлі, self.чоботи, "заміна")
        зняття = розбір.без_доповнення(образ, "a1")
        for новий in (заміна, зняття):
            with self.subTest(ід=новий.ід, речі=len(новий.речі)):
                self.assertEqual(розбір.записане_носіння(новий.носіння),
                                 ({"item": self.верх, "hem_visible": "yes", "visible_under_coat": "yes"},))
        ремонт = розбір.замінити(образ, self.добір, self.туфлі, self.чоботи, "вибір")
        self.assertIn("words", розбір.носіння_за_номером(ремонт.носіння)[self.низ])
