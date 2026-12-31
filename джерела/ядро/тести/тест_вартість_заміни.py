"""#7861. Справжній запит кнопки до стилістки, без моделі."""
from unittest import TestCase

from .тест_заміна_на_інший_вид import _заміна, _рядок, _тіло


class Вартість(TestCase):
    def test_вибір_взуття(self):
        for скільки in (20, 2, 0):
            with self.subTest(скільки=скільки):
                каталог = [_рядок("d", "сукня", "dress"), *[
                    dict(_рядок(f"s-{і}", "взуття", "shoes"), ціна=(і or 123) * 100) for і in range(скільки + 1)]]
                з, хід, номери = _заміна(("d", "s-0"), "s-0", None, каталог)
                if not скільки:
                    self.assertIsNone(хід)
                    self.assertEqual(з.вид, "заміни_нема")
                    continue
                тіло = _тіло(з)
                в = тіло["candidates"]
                ряд = [р[в["cols"].index("n")] for р in в["rows"]]
                self.assertEqual(len(ряд), min(8, скільки))
                self.assertEqual(len(set(ряд)), len(ряд))
                self.assertIn(номери["s-1"], ряд)
                self.assertNotIn(номери["s-0"], ряд)
                self.assertIn("budget", " ".join(тіло["task"]["rules"]))

    def test_мінімум_суми(self):
        каталог = [_рядок("d", "сукня", "dress"), _рядок("s", "взуття", "shoes"), _рядок("j", "верхній_шар", "jacket")]
        for слот, вид in (("верх", "shirt"), ("низ", "trousers")):
            каталог.extend(dict(_рядок(f"{вид}-{і}", слот, вид), ціна=і*100) for і in range(1, 13))
        з, _, номери = _заміна(("d", "s", "j"), "d", "низ", каталог)
        пари = _тіло(з)["completing"]["fits"]
        self.assertEqual(len(пари), 8)
        self.assertIn(номери["shirt-1"], пари[номери["trousers-1"]])

    def test_відмова_наявність_ціна_й_невідоме(self):
        from types import SimpleNamespace
        from ..зміна_образу import _для_кнопки

        записи = {н: SimpleNamespace(ціна=ціна) for н, ціна in enumerate([None, 50, 40, 30, 10, 20])}
        ряд = [0, 1, 2, 3, 4, 5]
        вибір, дешева = _для_кнопки(ряд, None, lambda н: н != 3, записи, {4: 1}, {5})
        self.assertEqual(вибір, (0, 1, 2, 4))
        self.assertEqual(дешева, 2)
        вибір, дешева = _для_кнопки(ряд, None, lambda н: н == 5, записи, {}, {5})
        self.assertEqual((вибір, дешева), ((5,), 5))
        self.assertEqual(_для_кнопки(ряд, None, lambda н: н == 0, записи, {}, set()), ((0,), None))

    def test_сума_лише_сумісної_пари(self):
        from types import SimpleNamespace
        from ..зміна_образу import _для_кнопки

        записи = {н: SimpleNamespace(ціна=ціна) for н, ціна in enumerate([10, 20, 15, 100, 30, 5])}
        пари, дешева = _для_кнопки([0, 1, 2], [3, 4, 5], lambda а, б: а + 3 == б, записи, {}, {5})
        self.assertEqual(пари, {0: (3,), 1: (4,)})
        self.assertEqual(дешева, 1)
