"""Зведення двох записів з частковим збігом вимірів і складу комплекту."""
import unittest

from ядро import запис
from ядро.поняття import НЕ_ПЕВНИЙ


class ЗведенняПереліків(unittest.TestCase):
    def test_мірка_тієї_самої_величини_розміру_і_числа(self):
        """Підтверджену мірку зберігає, розміри й різні числа не змішує."""
        довжина = {"what": "garment_length", "size": "M", "value": 72}
        груди = {"what": "chest", "size": "M", "value": 104}
        перший = [довжина, груди, {"what": "waist", "size": "M", "value": 76}]
        другий = [довжина, dict(груди, size="L"), {"what": "waist", "size": "M", "value": 77}]
        self.assertEqual(запис.звести_поле("shop_measurements", перший, другий), [довжина])

    def test_частина_комплекту_зберігає_спільний_вид_і_поля(self):
        """Різні описи тієї самої частини зводяться, одноразові частини відкидаються."""
        жакет = {"slot": "верхній_шар", "kind": "jacket", "silhouette": "straight"}
        штани = {"slot": "низ", "kind": "trousers"}
        перший = [dict(жакет, fit="relaxed"), dict(штани, rise="high"), {"slot": "верх", "kind": "top"}]
        другий = [dict(штани, fit="relaxed"), dict(жакет, fit="regular")]
        self.assertEqual(запис.звести_поле("parts", перший, другий), [жакет, штани])

    def test_повторені_частини_не_паруються_навмання(self):
        """Для однакових видів із кількома відповідниками зберігається тільки точний збіг."""
        верх = {"slot": "верх", "kind": "top"}
        спільний = dict(верх, fit="regular")
        перший = [спільний, dict(верх, fit="tight")]
        другий = [dict(верх, fit="relaxed"), спільний]
        self.assertEqual(запис.звести_поле("parts", перший, другий), [спільний])

    def test_довжина_рукава_сусідня_і_архівний_діапазон_читається(self):
        """Новий сусідній щабель зводиться в діапазон, старий порядок читається."""
        поле = "sleeve_length"
        self.assertEqual(запис.звести_поле(поле, "sleeveless", "shoulder"), "sleeveless–shoulder")
        self.assertEqual(запис.поле_запису(поле, "shoulder–sleeveless", "верх"), ("sleeveless–shoulder", None))
        self.assertIn(НЕ_ПЕВНИЙ, запис.звести_поле(поле, "sleeveless", "wrist"))
