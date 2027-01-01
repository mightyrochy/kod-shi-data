"""Чого запис крамниці певно не каже, про те модель чує у відповіді пошуку; чого річ не має — серед точних її нема.

Три записи каталогу, з якими розмова помилялася: платформа на «без підборів», штучний шовк на «натуральну тканину»,
сумка «small / medium» на «маленьку»."""
import json
import unittest
from pathlib import Path

import паспорт_нагоди
from ядро import договір_розмови, пошук_покупки
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести.тест_до_речі import _до

ЗАПИСИ = json.loads((Path(__file__).parent / "фікстури/пошук_7785.json").read_text("utf-8"))
СУМКА = {"kind": ["bag", "bucket bag"], "bag.size": ["small"]}


def _знайти(назви, запис, відмови=None, **опис):
    речі = [ЗАПИСИ[н] if isinstance(н, str) else н for н in назви]
    точні, ближчі, лічба = пошук_покупки.знайти(речі, {"record": запис, **опис}, відмови)
    return точні, ближчі, лічба


def _маленька():
    запис = dict(ЗАПИСИ["сумка"]["запис"])
    запис["рядки"] = запис["рядки"].replace("bag size small / medium", "bag size small")
    return {**ЗАПИСИ["сумка"], "id": "маленька", "назва": "Маленька сумка", "запис": запис}


class ЗнайденеЯкПросила(unittest.TestCase):
    def test_без_підборів_платформи_серед_точних_нема(self):
        без = {"without": [{"place": ["shoes"], "shoe.heel": ["wedge", "block", "tapered", "stiletto", "even platform"]}]}
        for ще in ({}, без):
            запис = {"place": ["shoes"], "warms": ["well", "strongly"], **({} if ще else {"shoe.heel": ["none"]})}
            with self.subTest(ще=ще):
                точні, _, _ = _знайти(["чоботи"], запис, **ще)
                self.assertEqual(точні, [])

    def test_про_штучний_шовк_склад_не_сказано(self):
        точні, ближчі, _ = _знайти(["шовк"], {"kind": ["blouse"], "composition": ["silk", "cotton", "linen", "wool"]})
        self.assertEqual((точні, [з.непевне for з in ближчі]), ([], [("composition",)]))

    def test_розмір_двома_словами_вагання_а_не_інше(self):
        точні, ближчі, _ = _знайти(["сумка", _маленька()], СУМКА)
        self.assertEqual({з.рядок["id"]: (з.непевне, з.певна) for з in точні},
                         {"маленька": ((), True), ЗАПИСИ["сумка"]["id"]: (("bag.size",), False)})
        self.assertEqual(ближчі, [])

    def test_обидва_слова_названі_вагання_нема(self):
        точні, _, _ = _знайти(["сумка"], {**СУМКА, "bag.size": ["small", "medium"]})
        self.assertEqual([з.непевне for з in точні], [()])

    def test_модель_чує_про_розмір_у_відповіді_а_певна_стоїть_першою(self):
        for каталог, чекаємо in (([ЗАПИСИ["сумка"]], [["bag.size"]]), ([_маленька()], [None]),
                                 ([ЗАПИСИ["сумка"], _маленька()], [None, ["bag.size"]])):
            with self.subTest(чекаємо=чекаємо):
                модель, _, збій, _ = _до({"record": СУМКА}, кого=lambda р: р["items"][:1], каталог=каталог)
                self.assertIsNone(збій)
                self.assertEqual([р.get("not_stated") for р in модель.результат["items"]], чекаємо)

    def test_до_її_речі_теж(self):
        модель, _, збій, _ = _до({"record": СУМКА, "goes_with_photos": ["ф1"]}, каталог=[ЗАПИСИ["сумка"], _маленька()])
        self.assertIsNone(збій)
        self.assertEqual([р.get("not_stated") for р in модель.результат["matches"]], [None, ["bag.size"]])


class КарткаДня(unittest.TestCase):
    def test_концерт_не_звичайний_день(self):
        """Куди класти концерт, модель читає в схемі розмови — однаково для жінки й чоловіка."""
        for стать in (ЖІНКА, ЧОЛОВІК):
            with self.subTest(стать=стать):
                схема = json.dumps(договір_розмови.схема(None, стать), ensure_ascii=False)
                self.assertIn("theatre: also a concert or show; celebration: also a night out or a dance, wherever it is; "
                              "everyday: only when no other fits", схема)

    def test_боулінг_і_базар_не_тренування(self):
        self.assertEqual(паспорт_нагоди.ПІДПИСИ_НЕ_ПЛИТКИ["місця"]["спорт"][0], "Спорт, активний відпочинок")


if __name__ == "__main__":
    unittest.main()
