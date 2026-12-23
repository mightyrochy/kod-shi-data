"""Одна барва відмови, прохання і суду. Рішення про основний колір 07.12 (2)."""
from unittest import TestCase

from ядро import придатність, під_день, річ
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import Ситуація, Факт
from ядро.слово_кольору import звірити
from ядро.тести.тест_величина_прохання import _для_прохання, _річ
from ядро.тести.тест_н2 import _запис


def _барва(родина, скільки="main", де="base"):
    return f"c {де}, {скільки}, {родина}, medium, ?, neutral: барва"


class СловоКольору(TestCase):
    def test_відмова_і_доказ_у_суді(self):
        """Непевний колір має зупинити добір, але не доводить, що жінка порушила межу."""
        чорне = {"colours.family": ("black",)}
        день = Ситуація(1, {"відмови": Факт({"речі": (чорне,)}, "її_слова", "без чорного")})
        for рядки, зняти, сказати in (
            ([_барва("black, black")], True, True),
            ([_барва("white, white")], False, False),
            ([_барва("black, black / blue")], True, False),
            ([_барва("white, white"), _барва("black, black", "noticeable", "second base")], True, True),
        ):
            with self.subTest(рядки=рядки):
                верх = _річ("top", "верх", "place top | kind cami or bandeau", *рядки, kind="top")
                self.assertEqual(bool(під_день.відмова(верх, день.сказала["відмови"].значення)), зняти)
                self.assertEqual("outfit_contains_refused_item" in _для_прохання([верх], день), сказати)

    def test_точна_назва_і_колір(self):
        """Дві речі однієї назви: та, що її кольору."""
        речі = []
        for ід, родина in (("чорна", "black"), ("біла", "white")):
            рядок = _запис(ід, "верх", назва="Топ «Ода»", мітки_речі={"місце": "верх", "код": {"kind": "top"}})
            рядок["запис"] = {"редакція": РЕДАКЦІЯ, "рядки": "place top | kind cami or bandeau\n" + _барва(f"{родина}, {родина}")}
            речі.append((рядок, річ.читати(рядок)))
        for родина, знайдена in (("black", речі[0][1]), ("white", речі[1][1]), ("blue", None)):
            with self.subTest(родина):
                запит = {"name": "Топ «Ода»", "her_wish": {"colours.family": (родина,)}}
                self.assertIs(придатність.зіставити_названу(запит, речі), знайдена)

    def test_частковий_вимір_не_є_точкою(self):
        self.assertIsNone(звірити("мокко", межі=(90, 95, 0, 2, None)))
        self.assertIs(звірити("чорний", межі=(90, 95, 0, 2, None)), False)
        self.assertIsNone(звірити("чорний"))

    def test_дріж_кадру_не_доводить_збігу(self):
        from ядро.вимір_кольору import lab_з_lch
        from ядро.слово_кольору import вікно
        from ядро.вжиток_кольору import ДРІЖ_AB, ТОН_ВІД_C, допуск_тону

        L1, L2, _, _, (початок, _) = вікно("синій")
        C = (ДРІЖ_AB + ТОН_ВІД_C) / 2
        L = (L1 + L2) / 2
        h = початок - допуск_тону(C) / 2
        self.assertIsNone(звірити("синій", lab_з_lch(L, C, h)))
        self.assertIs(звірити("синій", lab_з_lch(L, ТОН_ВІД_C, h)), False)
