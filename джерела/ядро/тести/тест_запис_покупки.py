"""Речі, які вона думає купити, на її фото: модель сама їх знаходить, називає й записує (#6473)."""
import unittest

from запис_покупки import доповнені, запит, прийняти, чого_бракує
from ядро.тести.тест_одне_вікно import запис


class ЗаписПокупки(unittest.TestCase):
    def test_назва_номери_фото_й_мірки_окремо_від_запису(self):
        верх = ("photos show this item; numbers 1 / 3\nмірка Довжина виробу: 81\nмірка Довжина спідниці: 81 см\n"
                "мірка Довжина спідниці: 82 см")
        річ = прийняти(запис(1, photos=верх))["1"]
        self.assertEqual((річ.назва, річ.номери_фото(3)), ("Зелена сукня", (1, 3)))
        self.assertEqual(річ.мірки, {"Довжина виробу": "81"}, "два значення однієї позначки — невідомо, котре її")
        self.assertNotIn("мірка", річ.запис["рядки"])
        self.assertEqual(чого_бракує({"1": річ}, "123"), {})

    def test_без_номерів_річ_на_всіх_фото_а_чужого_номера_нема(self):
        self.assertEqual(прийняти(запис(1))["1"].номери_фото(2), (1, 2))
        чужий = прийняти(запис(1, photos="photos show this item; numbers 2 / 7"))
        self.assertEqual(чужий["1"].номери_фото(2), (2,))
        self.assertIn("this item has no photo 7", чого_бракує(чужий, "12")["1"])

    def test_речей_нема_і_не_за_формою(self):
        self.assertEqual(прийняти("Речей нема."), {})
        self.assertIsNone(прийняти("Гарна сукня!"))
        self.assertEqual(прийняти("= 1\nphotos show other item"), {})

    def test_обірвана_відповідь_лишає_цілі_речі(self):
        обірвана = f"{запис(1)}\n{запис(2)[:300]}"
        знайдені = прийняти(обірвана)
        self.assertEqual(list(знайдені), ["1", "2"])
        self.assertEqual(list(чого_бракує(знайдені, "1")), ["2"])
        self.assertEqual(доповнені(знайдені, "= 2\nmetal none")["2"].запис["доповнення"], "metal none")

    def test_фото_підписані_а_питання_її_словами(self):
        слова = [б.get("text") for б in запит([{"type": "image"}] * 2, "Яку брати?")]
        self.assertIn("Яку брати?", слова[0])
        self.assertEqual(слова[1:], ["Photo 1:", None, "Photo 2:", None])


if __name__ == "__main__":
    unittest.main()
