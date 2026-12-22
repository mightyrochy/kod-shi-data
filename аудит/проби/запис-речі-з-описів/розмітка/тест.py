"""Перевірки на збережених даних не запускають мовної моделі."""
import unittest
from розмітка import вставити, прочитати, з_номерів
from підказки import відтворити, ТУТ, читати


class Розмітка(unittest.TestCase):
    def test_символи(self):
        текст = "  The  coat.\nNo zipper.  "
        ділянки = вставити(текст, "[T]The coat. [!a]No zipper.")
        self.assertEqual(list(прочитати(текст, ділянки)), [(2, 12, "T", "+", "The  coat."),
                                                         (13, 23, "a", "!", "No zipper.")])
        with self.assertRaises(ValueError):
            list(прочитати(текст+"!", ділянки))

    def test_втрата(self):
        for відповідь in ("[T]The.", "[T]Thecoat.", "[T]The co[a]at.", "[T]The [a]coat", "[T]The grey coat.",
                          "[a]The [T][X]coat.", "The [T]coat."):
            with self.subTest(рядок=відповідь), self.assertRaises(ValueError):
                вставити("The coat.", відповідь)

    def test_три_стани(self):
        стани = [вставити("zipper", f"[{знак}a]zipper")["ділянки"][0][3] for знак in ("!", "~", "?")]
        self.assertEqual(стани, ["!", "~", "?"])

    def test_граф(self):
        for рядок in ("T:7", "T:1-0", "0>1: 1>0:", "2>1:", "T:green"):
            with self.subTest(рядок=рядок), self.assertRaises(ValueError):
                з_номерів("", range(3), рядок)

    def test_знімок(self):
        self.assertEqual(list(відтворити()), list(читати(ТУТ / "прив’язки.jsonl.gz")))


if __name__ == "__main__":
    unittest.main()
