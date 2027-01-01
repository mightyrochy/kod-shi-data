"""Відтінок словника ↔ слова таблиці речі (`ядро/клітинка_кольору.py`, #6704, крок 3б)."""
import json
from pathlib import Path
import statistics
from types import SimpleNamespace
import unittest

from ядро import клітинка_кольору as К
from ядро.відтінки import ВІДТІНКИ
from ядро.вимір_кольору import de00
from ядро.кольори_схеми import несе_відтінок

# [назва, родина, світлота, чистота, тепло, Lab]: відповіді стилістки в пробах #6704 на речах, чий колір виміряно з фото.
_ВИМІРЯНІ = json.loads(Path(__file__).with_name("дані").joinpath("колір_словами.json").read_text(encoding="utf-8"))


def _найближчий(lab):
    return min(ВІДТІНКИ, key=lambda код: de00(tuple(lab), tuple(ВІДТІНКИ[код]["lab"])))


def _рядок(родина, світлота=(), чистота=(), тепло=()):
    """Рядок `кольори` запису: у кожній частині — слова відповіді; звичної назви він не каже."""
    частини = {"plain name": (), "family": родина, "lightness": світлота, "purity": чистота, "undertone": тепло}
    return {ч: SimpleNamespace(слова=tuple(с or ())) for ч, с in частини.items()}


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
        for родина in К.РОДИНИ + ("silver", "gold"):
            for світлота in К.СВІТЛОТИ + ("?", None):
                for чистота in К.ЧИСТОТИ + (None,):
                    self.assertIsNotNone(К.точка(родина, світлота, чистота), (родина, світлота, чистота))
        self.assertIsNone(К.точка("?", "dark"))
        self.assertIsNone(К.точка(None))

    def test_слова_блоку_ведуть_назад_до_нього(self):
        for код in ВІДТІНКИ:
            self.assertIn(код, К.відтінки(*К.клітинка(код)), код)

    def test_темнішою_за_словом_є_й_точка(self):
        for родина in ("red", "green", "blue", "brown", "beige", "grey"):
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


class НесеВідтінок(unittest.TestCase):
    def test_словами_несе_свій_відтінок(self):
        """Бордова річ, описана лише словами, — бордова: одна відповідь означає кілька відтінків, і це не «не знаю»."""
        for код in ВІДТІНКИ:
            self.assertTrue(несе_відтінок(код, _рядок(*(слова[:1] for слова in К.клітинка(код)))), код)

    def test_словами_чужого_не_несе(self):
        бордова = _рядок(("red",), ("dark",), ("muted",), ("cool",))
        for чужий in ("dark_green", "dark_blue", "vivid_red", "black"):
            self.assertIs(несе_відтінок(чужий, бордова), False, чужий)

    def test_без_родини_не_знаємо(self):
        self.assertIsNone(несе_відтінок("dark_red", _рядок((), ("dark",))))
        self.assertIsNone(несе_відтінок("dark_red"))

    def test_вимір_старший_за_слова(self):
        сині = _рядок(("blue",), ("dark",))
        self.assertTrue(несе_відтінок("dark_red", сині, lab=ВІДТІНКИ["dark_red"]["lab"]))
        self.assertFalse(несе_відтінок("dark_blue", сині, lab=ВІДТІНКИ["dark_red"]["lab"]))

    def test_нейтраль_лише_до_нейтралі(self):
        self.assertFalse(несе_відтінок("black", lab=ВІДТІНКИ["dark_gray"]["lab"]))
        self.assertFalse(несе_відтінок("light_gray", lab=ВІДТІНКИ["pale_blue"]["lab"]))

    def test_слова_й_вимір_тих_самих_речей(self):
        """Те, що каже вимір, слова тієї самої речі здебільшого підтверджують або лишають непевним."""
        ні = [назва for назва, *слова, lab in _ВИМІРЯНІ
              if несе_відтінок(_найближчий(lab), _рядок(*слова)) is False]
        self.assertLess(len(ні), len(_ВИМІРЯНІ) / 4, ні)


if __name__ == "__main__":
    unittest.main()
