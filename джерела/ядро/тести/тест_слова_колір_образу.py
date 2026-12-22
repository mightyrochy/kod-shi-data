"""Слова про колір складеного (`слова_правил/колір_образу.py`) доходять того дня й до тих речей, яких стосуються."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import під_день, слова_правил  # noqa: E402
from ядро.кольори_схеми import кольори_схеми  # noqa: E402
from ядро.поняття import Факт  # noqa: E402
from ядро.слова_правил import колір_образу  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402
from ядро.тести.тест_слова_барви import _річ  # noqa: E402

СВОЇ = {с.код for с in колір_образу.СЛОВА}
ГУЧНІ = (_річ("верх", "vivid_red"), _річ("низ", "vivid_green"), _річ("сумка", "vivid_blue"))


def _день(план=None, **сказала):
    с = ситуація("ж3")
    с = replace(с, сказала={**с.сказала, "намір": (), **{п: в if isinstance(в, tuple) else Факт(в, "форма")
                                                          for п, в in сказала.items()}})
    if план:
        object.__setattr__(с, "план_палітри", {"дані": {"scheme": план}, "кольори": кольори_схеми(
            план, None if план == "нейтрали+акцент" else 30, сім_я_акценту="red")})
    return під_день.день(с)


def _коди(день, *речі):
    return {п["id"] for п in слова_правил.для("складання", день, речі)} & СВОЇ


class СловаКольоруОбразу(unittest.TestCase):
    def test_звичайний_день_без_гучних_речей_мовчить(self):
        self.assertEqual(_коди(_день(), _річ("верх", "white"), _річ("низ", "dark_blue")), set())

    def test_кожна_схема_має_свої_слова(self):
        for схема, код in (("тональна", "K-COL-03"), ("приглушена_комплементарна", "K-PAL-05"),
                           ("тріада", "K-PAL-05"), ("нейтрали+акцент", "K-COMP-05"), ("аналогова", None)):
            with self.subTest(схема):
                self.assertEqual(_коди(_день(схема), _річ("верх", "white")), {код} - {None})

    def test_три_гучні_кольори_в_пулі(self):
        self.assertIn("K-COL-02", _коди(_день(), *ГУЧНІ))
        self.assertNotIn("K-COL-02", _коди(_день(), *ГУЧНІ[:2]))
        self.assertNotIn("K-COL-02", _коди(_день(), *ГУЧНІ[:2], _річ("сумка", "vivid_red")), "повтор тону")
        self.assertNotIn("K-COL-02", _коди(_день(схема="колор_блок"), *ГУЧНІ), "колор-блок просила вона")

    def test_колор_блок_лише_за_її_словом(self):
        спокійні = (_річ("верх", "white"), _річ("низ", "dark_blue"))
        self.assertEqual(_коди(_день(схема="колор_блок"), *спокійні), {"K-PAL-07"})
        self.assertNotIn("K-PAL-07", _коди(_день(намір=(Факт("statement", "форма"),)), *ГУЧНІ), "сам код не радить")

    def test_протилежні_речі_лише_до_її_наміру(self):
        пара = (_річ("верх", "vivid_orange"), _річ("низ", "vivid_blue"))
        self.assertNotIn("R-CHEV-10", _коди(_день(), *пара), "про увагу вона не казала")
        помітна = _день(намір=(Факт("statement", "форма"),))
        self.assertIn("R-CHEV-10", _коди(помітна, *пара))
        self.assertNotIn("R-CHEV-10", _коди(помітна, пара[0], _річ("сумка", "vivid_blue")), "велика річ одна")

    def test_на_звичайний_день_слів_небагато(self):
        слова = [с for с in колір_образу.СЛОВА if с.коли(_день(намір=(Факт("statement", "форма"),)), ГУЧНІ)]
        self.assertLessEqual(sum(len(с.текст) for с in слова), 800)


if __name__ == "__main__":
    unittest.main()
