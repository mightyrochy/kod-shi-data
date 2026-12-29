"""Назва крамниці на картці — без її службових позначок."""
import unittest

import назва_речі


class ЧисткаНазви(unittest.TestCase):
    def test_позначка_в_квадратних_дужках(self):
        for сира, чиста in (("[gb] Чоловіча парка WINTER RAINCOAT [gb] | хакі 4/24", "Чоловіча парка WINTER RAINCOAT"),
                            ("Зимова куртка [gb] X - MOD | чорний - чорний 4/25", "Зимова куртка"),
                            ("Сукня (чорна)", "Сукня (чорна)"), ("[gb]", "[gb]")):
            self.assertEqual(назва_речі.почистити(сира), чиста)


if __name__ == "__main__":
    unittest.main()
