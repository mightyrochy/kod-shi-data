"""Відтінок словника ↔ слова таблиці речі (`ядро/клітинка_кольору.py`, #6704, крок 3б)."""
import json
from pathlib import Path
import statistics
import unittest

from ядро import клітинка_кольору as К
from ядро.відтінки import ВІДТІНКИ
from ядро.вимір_кольору import de00

# [назва, родина, світлота, чистота, тепло, Lab]: відповіді стилістки в пробах #6704 на речах, чий колір виміряно з фото.
_ВИМІРЯНІ = json.loads(Path(__file__).with_name("дані").joinpath("колір_словами.json").read_text(encoding="utf-8"))


def _найближчий(lab):
    return min(ВІДТІНКИ, key=lambda код: de00(tuple(lab), tuple(ВІДТІНКИ[код]["lab"])))


class Клітинка(unittest.TestCase):
    def test_кожен_відтінок_має_слова(self):
        шкали = К.РОДИНИ, К.СВІТЛОТИ, К.ЧИСТОТИ, К.ТЕПЛОТИ
        for код in ВІДТІНКИ:
            к = К.клітинка(код)
            with self.subTest(код):
                for слова, шкала in zip(к, шкали):
                    self.assertLessEqual(set(слова), set(шкала))
                self.assertTrue(к.родина and к.світлота and к.тепло)
                self.assertEqual(not к.чистота, set(к.родина) <= К.БЕЗ_ЧИСТОТИ)

    def test_кожна_відповідь_має_точку(self):
        for родина in К.РОДИНИ + ("сріблястий", "золотистий"):
            for світлота in К.СВІТЛОТИ + ("?", None):
                for чистота in К.ЧИСТОТИ + (None,):
                    self.assertIsNotNone(К.точка(родина, світлота, чистота), (родина, світлота, чистота))
        self.assertIsNone(К.точка("?", "темний"))
        self.assertIsNone(К.точка(None))

    def test_слова_блоку_ведуть_назад_до_нього(self):
        for код in ВІДТІНКИ:
            self.assertIn(код, К.відтінки(*К.клітинка(код)), код)

    def test_темнішою_за_словом_є_й_точка(self):
        for родина in ("червоний", "зелений", "синій", "коричневий", "бежевий", "сірий"):
            L = [К.точка(родина, світлота)[0] for світлота in К.СВІТЛОТИ]
            self.assertEqual(L, sorted(L), родина)

    def test_слова_сходяться_з_виміром(self):
        """Відповіді й колір із фото: світлота — не далі сусідньої сходинки, точка відповіді — поруч із виміром."""
        далі, відстані = [], []
        for назва, родина, світлота, чистота, тепло, lab in _ВИМІРЯНІ:
            к = К.клітинка(_найближчий(lab))
            if світлота and min(abs(К.СВІТЛОТИ.index(а) - К.СВІТЛОТИ.index(б)) for а in світлота for б in к.світлота) > 1:
                далі.append(назва)
            відстані.append(de00(К.точка(родина, світлота, чистота, тепло), tuple(lab)))
        self.assertLessEqual(len(далі), 3, далі)
        self.assertLess(statistics.median(відстані), 7)


if __name__ == "__main__":
    unittest.main()
