"""Шлях підтверджених ознак від запису до відмови й запиту стилістки."""
import unittest
from copy import deepcopy
from dataclasses import replace

from фід_мірки import мірки_крамниці
from читання_запису import зі_збереженого
from ядро import запит, під_день, річ
from ядро.записи_речей import вкласти
from ядро.поняття import Факт, НЕ_ПЕВНИЙ
from ядро.правила_речі.основа import збіг
from ядро.тести.тест_правила_погода import _нова


def _товар(місце, рядки, номери, мірки=None):
    картка = {"id": "123", "слот": місце, "мірки_крамниці": мірки or {}}
    запис = {"місце": місце, "код": {"shop_measurements": рядки},
             "крамниця": ["shop_measurements"], "свідчення": {"shop_measurements": {"рядки": номери}}}
    копія = deepcopy((картка, запис))
    товар, = вкласти([картка], {"123": запис})
    assert копія == (картка, запис)
    return річ.читати(товар)


def _мірки(товар):
    return запит._компактні_мірки(товар)


class Свідчення(unittest.TestCase):
    def test_взуття_не_приписувати_всім_розмірам_одне_число(self):
        рядки = [{"what": "insole_length", "value": 23, "size": "36"},
                 {"what": "insole_length", "value": 23.5, "size": "37"},
                 {"what": "platform_height", "value": 2},
                 {"what": "insole_length", "value": 29, "size": "49"}]
        товар = _товар("взуття", рядки, [[3], [4], [5]])
        мірки = _мірки(товар)
        self.assertEqual(мірки["устілка"], {"by_size": {"36": 23, "37": 23.5}, "value": [23, 23.5],
                                             "source": "крамниця", "unit": "cm", "джерело": "параметр"})
        self.assertEqual(мірки["платформа"]["value"], 2)
        self.assertCountEqual(запит._слова_крамниці(товар).split("; "),
                              ["insole length 23 (36), 23.5 (37) cm", "platform height 2 cm"])

    def test_кілька_значень_без_привязки_до_розміру(self):
        числа = [23, 23.5, 25.5]
        рядки = [{"what": "insole_length", "value": в} for в in числа]
        фіду, = мірки_крамниці({"параметри": {"Довжина устілки": "25.5 см"}}, "взуття").values()
        self.assertEqual("параметр", фіду["джерело"])
        товар = _товар("взуття", рядки, [[2], [3], [4]], {"устілка": фіду})
        self.assertEqual(_мірки(товар)["устілка"], {"values": числа, "value": [23, 25.5],
                                                   "source": "крамниця", "unit": "cm", "джерело": "параметр"})
        self.assertEqual(запит._слова_крамниці(товар), "insole length 23, 23.5, 25.5 cm")

    def test_сумка_лише_підтверджені_рядки(self):
        рядки = [{"what": "depth", "value": 7, "to_value": 9}, {"what": "width", "value": 25},
                 {"what": "height", "value": 18}]
        ширина = {"value": 26, "source": "крамниця", "unit": "cm"}
        товар = _товар("сумка", рядки, [[3], [4]], {"ширина": ширина})
        self.assertEqual(_мірки(товар), {"глибина": {"value": [7, 9], "source": "крамниця", "unit": "cm", "джерело": "параметр"},
                                         "ширина": ширина})
        self.assertCountEqual(запит._слова_крамниці(товар).split("; "), ["depth 7–9 cm", "width 26 cm"])

    def test_непевні_рядки_не_стають_заявою_крамниці(self):
        рядки = [{"what": "insole_length", "value": 23, "size": "36"},
                 {"what": "insole_length", "value": 25, "size": "36"},
                 {"what": "platform_height", "value": -1}]
        for номери in ([[2], [3], [4]], [[]], [[True]], [[-1]], [[2], [3], [4], [5]]):
            self.assertEqual(_мірки(_товар("взуття", рядки, номери)), {})

    def test_відмова_за_обрисом_і_відкритістю(self):
        носок = {"shoe.toe shape": ["square"]}
        пара = replace(_товар("взуття", [], []), код={"toe_contour": Факт("square", "фото")}, запис=зі_збереженого(
            _нова("heeled sandals", "shoe toes open; toe shape square")))
        for умови in ({"shoe.toes": ["open"]}, носок):
            self.assertTrue(під_день.відмова(пара, {"речі": [умови]}))
        self.assertFalse(під_день.відмова(пара, {"речі": [{**носок, "material.what": ["suede"]}]}))
        self.assertFalse(збіг(пара, {"toe_shape": ["square"], "material": ["suede"]}))
        межі = Факт(НЕ_ПЕВНИЙ, "фото", межі=("round", "square"))
        пара = replace(пара, код={"toe_contour": межі})
        self.assertFalse(збіг(пара, {"toe_shape": ["square"]}))
        self.assertTrue(збіг(пара, {"toe_shape": ["round", "square"]}))

    def test_окремий_контур_заміщає_застарілу_форму(self):
        пара = _товар("взуття", [], [])
        код = {"toe_shape": Факт("round", "фото"), "toe_contour": Факт("square", "фото")}
        пара = replace(пара, код=код)
        self.assertTrue(збіг(пара, {"toe_shape": ["square"]}))
        self.assertFalse(збіг(пара, {"toe_shape": ["round"]}))
        self.assertFalse(збіг(пара, {"toe_shape": ["open"]}))
