"""Точка перевірки складеного (`ядро/вади.py`): теми знаходяться самі, вада тримає форму, чужої речі не бере.

Тести тем — `тести/тест_вади_<тема>.py`: їх додає `load_tests` цього модуля, тож CI кличе один модуль, а тема
додає свій тест, не чіпаючи ні CI, ні чужих файлів."""
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

import ядро
from ядро import вади
from ядро.поняття import Ситуація, Факт

ТЕКА = os.path.dirname(os.path.abspath(__file__))
ТЕМИ_ТЕСТІВ = "тест_вади_"


def load_tests(loader, тести, _шаблон):
    """Додає до цього модуля тести тем із `тести/тест_вади_<тема>.py`."""
    for ім in sorted(os.listdir(ТЕКА)):
        if ім.startswith(ТЕМИ_ТЕСТІВ) and ім.endswith(".py"):
            тести.addTests(loader.loadTestsFromName(f"{__package__}.{ім[:-3]}"))
    return тести


class Теми(unittest.TestCase):
    """Модулі тем — у тимчасовій теці, доданій до шляху пакета `ядро`, як лежали б поруч із `вади.py`; справжні
    теми на речах-заглушках не судять (`лише`)."""

    def setUp(self):
        self.тека = tempfile.TemporaryDirectory()
        ядро.__path__.append(self.тека.name)
        self.addCleanup(self._прибрати)

    def _прибрати(self):
        ядро.__path__.remove(self.тека.name)
        for ім in [ім for ім in sys.modules if ім.startswith("ядро.вади_")]:
            del sys.modules[ім]
        self.тека.cleanup()

    def _тема(self, модуль, текст):
        with open(os.path.join(self.тека.name, модуль + ".py"), "w", encoding="utf-8") as ф:
            ф.write(текст)

    def _склад(self, *ід):
        return вади.Склад(речі=tuple(SimpleNamespace(ід=і) for і in ід), ситуація=None, профіль={}, день=None)

    def test_тема_знаходиться_сама_і_дає_вади(self):
        self._тема("вади_проба", "from ядро.вади import Вада\nТЕМА = 'проба'\n"
                   "def вади(склад):\n    return [Вада('K-TEST-01', (склад.речі[0].ід,), 'суть', 'strong')]\n")
        self.assertIn("проба", вади.теми())
        вих = вади.усі(self._склад("a", "b"), лише={"проба"})
        self.assertEqual(вих["проба"], (вади.Вада("K-TEST-01", ("a",), "суть", "strong"),))
        self.assertNotIn("проба", вади.усі(self._склад("a"), лише={"інша"}))

    def test_модуль_без_теми_чи_вад_помилка(self):
        self._тема("вади_тиха", "def вади(склад):\n    return []\n")
        with self.assertRaises(TypeError):
            вади.теми()

    def test_дві_теми_з_однією_назвою_помилка(self):
        for м in ("вади_перша", "вади_друга"):
            self._тема(м, "ТЕМА = 'одна'\ndef вади(склад):\n    return []\n")
        with self.assertRaises(ValueError):
            вади.теми()

    def test_вада_на_речі_поза_складом_помилка(self):
        self._тема("вади_чужа", "from ядро.вади import Вада\nТЕМА = 'чужа'\n"
                   "def вади(склад):\n    return [Вада('K-TEST-01', ('z',), 'суть', 'hard')]\n")
        with self.assertRaises(ValueError):
            вади.усі(self._склад("a"), лише={"чужа"})


class Форма(unittest.TestCase):
    def test_сила_з_переліку_й_речі_кортежем(self):
        with self.assertRaises(ValueError):
            вади.Вада("K-TEST-01", ("a",), "суть", "сильно")
        with self.assertRaises(ValueError):
            вади.Вада("K-TEST-01", (), "суть", "hard")

    def test_склад_рахує_день_раз(self):
        с = Ситуація(1, {"смуга_погоди": Факт("deep_frost", "її_слова", "мінус десять"),
                         "опади": Факт("snow", "її_слова", "сніг")}, {})
        склад = вади.склад([SimpleNamespace(ід="a")], с, None)
        self.assertEqual((склад.день.погода, склад.день.опади), ("deep_frost", "snow"))
        self.assertEqual(склад.профіль, {})


if __name__ == "__main__":
    unittest.main()
