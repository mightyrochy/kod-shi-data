"""K-KOH-06. Від записаної речі до пояснення без примусового ремонту."""
from dataclasses import replace
from unittest import TestCase

from ядро import запит, картка, розбір, суд
from ядро.тести import тест_н2
from ядро.тести.записи_проб import рядок_запису

# Склад сцени `БлискУдень` (рука 1 ж8_зима): пальто, черевики, спідниця, костюм у паєтки й дзеркальна сережка.
_КАТАЛОГ = [рядок_запису(ід, рядки) for ід, рядки in (
    ("пальто", "place outer layer | kind coat | shine amount matte"),
    ("черевики", "place shoes | kind heeled ankle boots | shine amount matte"),
    ("спідниця", "place bottom | kind skirt | shine amount faint"),
    ("костюм", "place set | kind matching set | shine sparkles yes"),
    ("сережка", "place earrings | kind studs | shine amount mirror"))]


class ДеннеСвітло(TestCase):
    def test_репліка_за_дня_йде_у_текст_і_не_кличе_заміни(self):
        сцена = тест_н2.БлискУдень()
        вирок, іди = сцена._вирок("іду на роботу вдень", сцена._НАЗВАНО_ДЕНЬ, _КАТАЛОГ)
        заява, = (з for з in вирок.заяви if з.правило == "K-KOH-06")
        образ, кандидати, день = сцена.склад
        опис = розбір.прочитати(тест_н2._опис(образ), "опис", кандидати, образ=образ)
        склад = картка.зібрати(образ, вирок, опис, кандидати, ())
        межа = запит.межа_картки(склад, день, записи=кандидати.записи)
        with self.subTest(крок="ремонт"):
            self.assertFalse(суд.потребує_ремонту(replace(вирок, заяви=(заява,))))
        with self.subTest(крок="пояснення"):
            факти = [ф for ф in межа.факти.values() if ф["state"] == заява.код]
            self.assertEqual(len(факти), 1)
            self.assertEqual(факти[0]["items"], [межа.реєстр[іди[заява.речі[0]]]])
            self.assertIn("блиск", факти[0]["label"])
