"""Чого бракує правилам і який на речі метал — за записом нової таблиці, а не за старими кодами (`ядро/знання.py`)."""
import unittest
from dataclasses import replace

from ядро import знання
from ядро.поняття import Факт
from ядро.тести.записи_проб import річ_запису


def _бракує(рядки, **поля):
    полів, коду = знання._вади_речі(річ_запису(рядки, **поля), {})
    return set(полів | коду)


class Метал(unittest.TestCase):
    def test_метал_прикраси_каже_питання_метал(self):
        for слова, метал in (("gold", "золото"), ("silver", "срібло"), ("rose gold", "рожеве_золото"),
                             ("copper or bronze", "мідь"), ("gold / silver", "двотонний"), ("dark", None),
                             ("none", None), ("?", None)):
            with self.subTest(слова):
                self.assertEqual(знання.метал_речі(річ_запису(f"place earrings | kind hoops | metal {слова}")), метал)
        self.assertIsNone(знання.метал_речі(річ_запису("place belt | kind ремінь із пряжкою | metal gold")))

    def test_старий_код_поруч_із_записом_нічого_не_каже(self):
        річ = річ_запису("place earrings | kind hoops | metal silver")
        self.assertEqual(знання.метал_речі(replace(річ, код={"metal_tone": Факт("yellow", "фото")})), "срібло")


class Вади(unittest.TestCase):
    def test_правила_поза_днем_питають_лише_переведені_поля(self):
        """Правило дня судить своя вісь; решта питає про колір, рисунок і блиск — їх каже запис."""
        for код, правило in знання.ПРАВИЛА.items():
            if код not in знання.ПРАВИЛА_ДНЯ:
                self.assertLessEqual({*правило.get("річ", ()), *правило.get("код", ())}, {"колір", "візерунок", "shine"}, код)

    def test_бракує_лише_того_чого_запис_не_каже(self):
        спідниця = "place bottom | kind skirt | "
        self.assertEqual(_бракує(спідниця + "shine amount ?"), {"колір", "візерунок", "shine"})
        self.assertEqual(_бракує("c base, main, blue, blue, dark, clear, cool: синій\n"
                                 + спідниця + "pattern none | shine amount matte"), set())

    def test_металева_прикраса_без_кольорів_барву_має(self):
        self.assertEqual(_бракує("place earrings | kind hoops | metal gold | shine amount shiny"), set())


if __name__ == "__main__":
    unittest.main()
