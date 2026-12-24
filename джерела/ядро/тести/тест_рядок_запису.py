"""Рядок кандидата за новою таблицею: запис моделі дослівно, без окремих колонок тепла, рівня й стилю."""
import unittest
from dataclasses import replace

from читання_запису import прочитати

from ядро import запит, пул, рядок_запису
from ядро.річ_таблиці import Волокно, Крамниця
from ядро.тести.записи_проб import речі_проб, річ_запису

_КАНДИДАТ = {"за": None}


class РядокЗапису(unittest.TestCase):
    def test_усі_записи_проб_ідуть_дослівно(self):
        речі = речі_проб()
        # Білизна й інше поза місцями добору рядком кандидата не стають.
        кандидати = {ід: р for ід, р in речі.items() if р.слот in пул.СЛОТИ}
        інші = [ід for ід, р in кандидати.items() if запит._рядок(1, р, _КАНДИДАТ)["record"] != р.запис.рядки]
        self.assertEqual(інші, [])
        self.assertGreater(len(кандидати), 300)

    def test_відповідь_на_повторне_питання_теж_видно(self):
        річ = replace(річ_запису("place dress | kind dress"),
                      запис=прочитати("place dress | kind dress", 1, доповнення="warms slightly"))
        self.assertEqual(запит._рядок(7, річ, _КАНДИДАТ)["record"], "place dress | kind dress\nwarms slightly")

    def test_слова_крамниці_з_точних_даних(self):
        крамниця = Крамниця(склад=(Волокно("shell", "wool", 80), Волокно("shell", "polyester", 20),
                                   Волокно("lining", "viscose")),
                            наповнювач="none", підкладка="full", сезон=("winter",), водостійкість="not_protected",
                            підбор_до_см=4, підошва=("rubber",), ден=40)
        річ = річ_запису("place dress | kind dress", дані_крамниці=крамниця)
        self.assertEqual(запит._рядок(1, річ, _КАНДИДАТ)["shop"],
                         "80% wool, 20% polyester; lining: viscose; fully lined; rubber sole; season winter; "
                         "no insulation; not protected from water; heel up to 4 cm; 40 den")

    def test_другу_тканину_верху_названо_окремо(self):
        склад = (Волокно("shell", "cotton", 100), Волокно("shell", "polyester", 100))
        self.assertEqual(рядок_запису.слова_крамниці(Крамниця(склад=склад)),
                         ["100% cotton", "other fabric: 100% polyester"])
        self.assertEqual(рядок_запису.слова_крамниці(Крамниця()), [])

    def test_ключ_пояснює_шкали_й_звичне(self):
        ключ = запит._ключі_пулу(запит._КОЛОНКИ)["record"]
        self.assertIn("dressiness: home < everyday < neat < smart < formal < evening < ceremonial", ключ)
        self.assertIn("see-through — no", ключ)
        self.assertIn("collar type — none", ключ)
        self.assertNotIn("shoulder — ", ключ)  # у нинішній редакції пропуск уже не звичне


if __name__ == "__main__":
    unittest.main()
