"""Рядок кандидата за новою таблицею: запис моделі дослівно, без окремих колонок тепла, рівня й стилю."""
import json
import unittest
from dataclasses import replace
from pathlib import Path

from читання_запису import прочитати
from ядро import запит, рядок_запису
from ядро.річ_таблиці import Волокно, Крамниця
from ядро.поняття import Річ

_ЗАПИСИ = json.loads(Path(__file__).with_name("фікстури").joinpath("записи_300.json").read_text(encoding="utf-8"))
_КАНДИДАТ = {"за": None}


def _річ(ід):
    return Річ(ід, "сукня")


def _зі_записом(рядки, крамниця=Крамниця(), доповнення=""):
    return replace(_річ("р1"), запис=прочитати(рядки, 1, крамниця, доповнення))


class РядокЗапису(unittest.TestCase):
    def test_запис_іде_дослівно_і_без_старих_колонок(self):
        рядки = next(iter(_ЗАПИСИ.values()))["запис"]
        рядок = запит._рядок(7, _зі_записом(рядки), _КАНДИДАТ)
        self.assertEqual(рядок["description"], рядки)
        колонки = запит._колонки_з_фактом(запит._КОЛОНКИ, [рядок])
        self.assertFalse({"warmth", "dressiness", "register"} & set(колонки))

    def test_відповідь_на_повторне_питання_теж_видно(self):
        рядок = запит._рядок(7, _зі_записом("місце сукня | вид сукня", доповнення="гріє трохи"), _КАНДИДАТ)
        self.assertEqual(рядок["description"], "місце сукня | вид сукня\nгріє трохи")

    def test_усі_записи_проб_читаються_в_рядок(self):
        for ід, запис in _ЗАПИСИ.items():
            with self.subTest(ід):
                self.assertIn(запис["запис"], запит._рядок(1, _зі_записом(запис["запис"]), _КАНДИДАТ)["description"])

    def test_слова_крамниці_з_точних_даних(self):
        крамниця = Крамниця(склад=(Волокно("shell", "wool", 80), Волокно("shell", "polyester", 20),
                                   Волокно("lining", "viscose")),
                            наповнювач="none", підкладка="full", сезон=("winter",), водостійкість="not_protected",
                            підбор_до_см=4, підошва=("rubber",), ден=40)
        self.assertEqual(запит._рядок(1, _зі_записом("місце сукня", крамниця), _КАНДИДАТ)["shop"],
                         "80% wool, 20% polyester; lining: viscose; fully lined; rubber sole; season winter; "
                         "no insulation; not protected from water; heel up to 4 cm; 40 den")
        self.assertEqual(рядок_запису.слова_крамниці(Крамниця()), [])

    def test_ключ_пояснює_шкали_й_звичне_лише_для_нової_таблиці(self):
        нова, стара = _зі_записом("місце сукня"), _річ("р2")
        ключ = запит._ключі_пулу(запит._КОЛОНКИ, записи=[нова])["description"]
        self.assertIn("рівень: домашнє < буденне < охайне < ошатне < парадне < вечірнє < урочисте", ключ)
        self.assertIn("просвічує — ні", ключ)
        self.assertNotIn("плече — ", ключ)  # у нинішній редакції пропуск уже не звичне
        self.assertNotIn("рівень", запит._ключі_пулу(запит._КОЛОНКИ, записи=[стара])["description"])


if __name__ == "__main__":
    unittest.main()
