"""Контроль приховування, одна річ без навчання, незмінність поділу та відтворюваність прогнозу."""
from collections import Counter
import json
import unittest

from приклади_деталей import приклади, з_дерева
from підказка import ТУТ, ознаки, прочитати, ризик


class Перевірка(unittest.TestCase):
    def test_приховане_речення(self):
        дерева = json.loads((ТУТ.parent / "належність/дерева.json").read_text())
        текст = "The coat is shown with a shirt with long sleeves."
        слова = дерева[текст]
        заміна = [с[:] for с in слова]
        н = next(н for н, с in enumerate(слова) if с[1] == "shirt")
        заміна[н][1:3] = ["jacket", "jacket"]
        перше, друге = [next(приклади("верхній_шар", в, {})) for в in (слова, заміна)]
        self.assertNotEqual(перше[3], друге[3])
        self.assertEqual(перше[2], [])
        self.assertEqual(ознаки("верхній_шар", *перше[1:3]), ознаки("верхній_шар", *друге[1:3]))

    def test_річ(self):
        дерева = json.loads((ТУТ.parent / "належність/дерева.json").read_text())
        текст = "The dress and a coat are pictured. It has long sleeves."
        запис, = з_дерева("сукня", дерева[текст])
        self.assertEqual(запис[:2], (текст.index("sleeves"), "sleeve"))
        self.assertEqual(запис[2], ризик("сукня", "sleeve", [[-1, ["верхній_шар", "сукня"]]]))

    def test_відкладені(self):
        навчальні, контрольні = set(), set()
        матриця = Counter()
        for і, група, місце, поч, лема, контекст, в, є in прочитати():
            self.assertTrue(all(н for н, _ in контекст))
            if група == "вчимо":
                навчальні.add(і.rsplit("@", 1)[-1])
            if група == "тест":
                контрольні.add(і.rsplit("@", 1)[-1])
                if є and в != "невідомо":
                    матриця[в, ризик(місце, лема, контекст) >= .5] += 1
        self.assertFalse(навчальні & контрольні)
        self.assertEqual(len(контрольні), 9)
        self.assertEqual(матриця, {("назва", False): 1229, ("назва", True): 22,
                                   ("інше місце", True): 53, ("інше місце", False): 47})


if __name__ == "__main__":
    unittest.main()
