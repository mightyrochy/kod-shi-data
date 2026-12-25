"""Від записів рисунка й названого наміру до запиту та вироку (#5993)."""
import json
from unittest import TestCase

from ядро import запит, пул, суд
from ядро.поняття import Збій, Образ, Ситуація, Факт
from ядро.тести.записи_проб import барва, рядок_запису


def _візерунок(що, розмір, контраст):
    return f"pattern what {що}; size {розмір}; contrast {контраст}; density dense; where all over"


def _записи():
    """Дві клітинки із записаним класом масштабу та смужка поряд з іншим мотивом."""
    сукня = рядок_запису("ж-14863@wearme.ua", "place dress | kind dress | hem below calf | sleeve sleeveless\n"
                         + "\n".join((барва("black"), барва("white", "pattern", "noticeable"),
                                      барва("medium_gray", "pattern", "small"), _візерунок("check", "small", "sharp"))))
    жилет = рядок_запису("ж-01643@vilni.store", "place outer layer | kind vest | hem waist | sleeve sleeveless\n"
                         + "\n".join((барва("moderate_brown"), барва("light_grayish_brown", "pattern", "noticeable"),
                                      барва("white", "pattern", "small"), _візерунок("check", "small", "medium"))))
    комплект = рядок_запису("ж-04758@vmma.com.ua", "place set | kind matching set\n" + барва("dark_grayish_green")
                            + "\n" + _візерунок("stripe", "barely visible", "medium"))
    шапка = рядок_запису("ж53-b8285479d2f215de668d@honchstudio.com", "place headwear | kind knit hat\n"
                         + "\n".join((барва("moderate_olive_green"), барва("dark_olive_green", "pattern", "noticeable"),
                                      _візерунок("animal skin", "medium", "sharp"))))
    return сукня, жилет, комплект, шапка


class ПараРисунків(TestCase):
    def test_намір_для_свідомого_контрасту_не_підміняти_метою(self):
        _, _, комплект, шапка = _записи()
        for намір in (None, "conventional", "fashion_forward"):
            з = {"мета": Факт("express", "форма")}
            if намір:
                з["намір"] = (Факт(намір, "форма"),)
            день = Ситуація(1, з)
            добір = пул.зібрати(день, 1, 3, [комплект, шапка])
            тіло = json.loads(запит.запит("складання", добір, день, {}).модель["messages"][0]["content"])
            self.assertEqual([п["value"] for п in тіло["case"]["intent"]], [намір] if намір else [])

    def test_дві_клітинки_одного_класу_близькі_за_масштабом(self):
        """R-PRN-03: обидві small, тож «≥ ×2» між ними нема; домінанту стилістка не назвала."""
        сукня, жилет, _, _ = _записи()
        день = Ситуація(1)
        добір = пул.зібрати(день, 1, 3, [сукня, жилет])
        склад = tuple({"н": р["н"], "ід": р["ід"]} for р in добір.речі)
        self.assertEqual(len(склад), 2)
        номер = next(р["н"] for р in склад if р["ід"] == сукня["id"])
        for видно in ("yes", "no"):
            образ = Образ("o1", 1, "модель", день.версія, речі=склад,
                          носіння=({"item": номер, "visible_under_coat": видно},))
            вирок = суд.судити(образ, день, добір, {})
            self.assertNotIsInstance(вирок, Збій)
            пункт = вирок.чекліст["excess.print_budget"]
            if видно == "yes":
                self.assertEqual(пункт["стан"], "немає_входу")
                self.assertNotIn("результат", пункт)
                self.assertEqual(пункт["поле"], "домінанта рисунків")
                self.assertIn("print_family_close", [з.код for з in вирок.заяви])
            else:
                self.assertEqual(пункт, {"стан": "нема_чого"})
                self.assertNotIn("print_family_close", [з.код for з in вирок.заяви])

    def test_опора_пари_доходить_до_картки_без_згоди_з_зауваженням(self):
        from ядро import картка

        сукня, жилет, _, _ = _записи()
        день = Ситуація(1)
        добір = пул.зібрати(день, 1, 3, [сукня, жилет])
        склад = tuple({"н": р["н"], "ід": р["ід"]} for р in добір.речі)
        образ = Образ("o1", 1, "модель", день.версія, речі=склад,
                      носіння=tuple({"item": р["н"], "print_visible": "yes"} for р in склад))
        вирок = суд.судити(образ, день, добір, {})
        показ = картка.зібрати(образ, вирок, None, добір, {}, ситуація=день)
        відлуння, = [з for з in показ.заяви_картки if з["код"] == "print_colour_echo"]
        self.assertEqual(set(відлуння["речі"]), {сукня["id"], жилет["id"]})
        self.assertIn("спільний відтінок", відлуння["для_неї"])
        зауваження, опори = запит._заяви(вирок, {р["н"]: р["н"] for р in склад})
        self.assertIn("print_colour_echo", [з["code"] for з in опори])
        self.assertNotIn("print_colour_echo", [з["code"] for з in зауваження])
