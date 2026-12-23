"""Слова корпусу стилістці (`ядро/слова_правил`): правило доходить у запит, коли воно до речі, і мовчить, коли ні."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import запит, під_день, слова_правил  # noqa: E402
from ядро.слова_правил import умови  # noqa: E402
from ядро.поняття import Річ  # noqa: E402
from ядро.слова_правил import Позначка, Слово  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402


class _Річ:
    def __init__(self, слот, **код):
        self.слот, self.код = слот, код


class СловаПравил(unittest.TestCase):
    def setUp(self):
        self.мороз = під_день.день(ситуація("с8"))
        self.кафе = під_день.день(ситуація("ж3"))

    def test_умови_дня(self):
        self.assertTrue(умови.погода("deep_frost")(self.мороз, ()))
        self.assertFalse(умови.погода("warm")(self.мороз, ()))
        self.assertTrue(умови.опади("snow", "sleet")(self.мороз, ()))
        self.assertFalse(умови.опади("snow")(self.кафе, ()), "невідомі опади умови не виконують")
        self.assertTrue(умови.нагода("work")(self.мороз, ()))
        self.assertTrue(умови.виведено("світло", "evening")(self.кафе, ()))
        self.assertFalse(умови.сказала("мета")(self.мороз, ()), "мети вона не називала")

    def test_умови_речей(self):
        речі = (_Річ("взуття", heel_shape="stiletto"), _Річ("сумка", hardware_tones=("gold", "silver")))
        self.assertTrue(умови.є("взуття", "heel_shape", "stiletto")(None, речі))
        self.assertTrue(умови.є("сумка", "hardware_tones", "silver")(None, речі))
        self.assertFalse(умови.є("взуття", "heel_shape", "stiletto", скільки=2)(None, речі))
        self.assertFalse(умови.є("взуття", "tread", "deep")(None, речі), "мовчання запису умови не виконує")
        with self.assertRaises(ValueError):
            умови.є("чоботи")

    def test_слово_лише_коли_доречне(self):
        слова = (Слово("X-01", "Say it in frost.", умови.погода("deep_frost")),
                 Слово("X-02", "Say it about bags.", умови.є("сумка"), (слова_правил.РЕМОНТ,)))
        сумка, пальто = _Річ("сумка"), _Річ("верхній_шар")
        with patch.object(слова_правил, "СЛОВА", слова):
            self.assertEqual(слова_правил.для("складання", self.мороз, (сумка,)),
                             [{"id": "X-01", "rule": "Say it in frost."}])
            self.assertEqual(слова_правил.для("складання", self.кафе, (сумка,)), [])
            self.assertEqual(слова_правил.для_образів("ремонт", self.кафе, {"o1": [сумка], "o2": [пальто]}),
                             [{"id": "X-02", "rule": "Say it about bags.", "outfits": ["o1"]}])

    def test_позначка_стоїть_у_рядку_речі(self):
        позначка = Позначка("X-03", "slippery on ice", lambda д, річ: д.лід and річ.слот == "взуття")
        взуття, верх = (Річ(ід=слот, слот=слот) for слот in ("взуття", "верх"))
        лід = replace(self.мороз, лід=True)
        with patch.object(слова_правил, "ПОЗНАЧКИ", (позначка,)):
            self.assertEqual(запит._рядок(1, взуття, {"за": None}, лід)["notes"], ["slippery on ice"])
            self.assertEqual(запит._рядок(1, верх, {"за": None}, лід)["notes"], [])
            self.assertEqual(запит._рядок(1, взуття, {"за": None}, replace(self.мороз, лід=False))["notes"], [])

    def _англійське_й_коротке(self, код, текст):
        with self.subTest(код, текст=текст):
            self.assertTrue(текст.isascii() and текст.endswith("."), текст)
            self.assertLessEqual(len(текст), 260)

    def test_кожне_слово_корпусу(self):
        """Правило названо раз, речення — англійське й коротке: запит складання вже на межі вікна."""
        from ядро.знання import ПРАВИЛА

        коди = [с.код for с in слова_правил.СЛОВА]
        self.assertEqual(sorted(коди), sorted(set(коди)))
        самі = {код for код, п in ПРАВИЛА.items() if "опис" in п and not п.get("не_передавати")}
        # K-PAL-04 вже має слово, а рядок чекліста прибере #5652; доти текст в обох місцях той самий.
        перехідні = {"K-PAL-04"}
        for с in слова_правил.СЛОВА:
            if с.код in перехідні & самі:
                self.assertEqual(с.текст, ПРАВИЛА[с.код]["опис"])
        self.assertFalse(самі.intersection(коди) - перехідні, "те саме правило має слова ще й у дані/правила.json")
        for с in слова_правил.СЛОВА:
            for день in (self.мороз, self.кафе) if callable(с.текст) else ():
                if с.коли(день, ()):
                    self._англійське_й_коротке(с.код, с.мовити(день))
            with self.subTest(с.код):
                if not callable(с.текст):
                    self._англійське_й_коротке(с.код, с.текст)
                self.assertTrue(set(с.запити) <= {"складання", "ремонт", "вибір", "опис", "відбір", "розмова"})
                self.assertIsInstance(с.коли(self.мороз, ()), bool)
        for п in слова_правил.ПОЗНАЧКИ:
            with self.subTest(п.код):
                self.assertTrue(п.текст.isascii() and len(п.текст) <= 40, п.текст)


if __name__ == "__main__":
    unittest.main()
