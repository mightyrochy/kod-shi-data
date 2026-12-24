"""Прилад каталогу називає вид речі й тоді, коли запис каже його поза переліком (#6058)."""
import sys
import unittest
from pathlib import Path

ТЕКА = Path(__file__).resolve().parent
sys.path[:0] = [str(ТЕКА), str(ТЕКА.parent)]

from каталог_речей import вид  # noqa: E402
from читання_запису import прочитати  # noqa: E402

from ядро.питання_речі import РЕДАКЦІЯ  # noqa: E402


class ВидРечі(unittest.TestCase):
    def test_вид_поза_переліком(self):
        for слова, мають in (("bag", ("bag", "сумка")), ("other: bag strap", ("other", "bag strap")), ("other", ("other", None))):
            with self.subTest(слова):
                self.assertEqual(вид(прочитати(f"place bag | kind {слова}", РЕДАКЦІЯ)), мають)


if __name__ == "__main__":
    unittest.main()
