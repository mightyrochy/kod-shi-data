"""Лічба суду в прогоні (`суд_у_прогоні.py`) на малому записі: суджено, нема чого, немає входу з полем."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import суд_у_прогоні as прилад


def _вердикт(рука, чекліст, образ="o1"):
    return {"рука": рука, "етапи": {"суд": {"образ": образ, "чекліст": чекліст}}}


def _запис(тека, сцена, вердикти):
    каталог = Path(тека) / f"{сцена}__ПІСЛЯ"
    каталог.mkdir(parents=True)
    (каталог / "вердикти.txt").write_text(json.dumps({"прогони": [{"вердикти": вердикти}]}, ensure_ascii=False),
                                          encoding="utf-8")


class СудУПрогоні(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.TemporaryDirectory()
        self.addCleanup(self.тека.cleanup)
        _запис(self.тека.name, "а", [
            _вердикт(1, {"K-WEA-01": {"стан": "немає_входу", "поле": "тепло шарів"},
                         "palette.scheme_chosen": {"стан": "суджено", "результат": 0},
                         "K-MAT-02": {"стан": "нема_чого"}}),
            _вердикт(2, {"K-WEA-01": {"стан": "суджено", "результат": 1},
                         "palette.scheme_chosen": {"стан": "немає_входу", "поле": "схема"},
                         "K-MAT-02": {"стан": "нема_чого"}}),
            _вердикт(3, {"K-WEA-01": {"стан": "суджено", "результат": 0}}),
        ])
        _запис(self.тека.name, "б_обірвано", [_вердикт(1, {"K-WEA-01": {"стан": "суджено", "результат": 0}})])

    def _лічба(self):
        образи = прилад.образи(прилад.файли_вердиктів([self.тека.name]))
        return образи, прилад.лічба(образи)

    def test_руки_три_й_чотири_та_обірвані_спроби_не_лічаться(self):
        образи, _ = self._лічба()
        self.assertEqual([м for м, _ in образи], ["а р1 o1", "а р2 o1"])

    def test_стани_й_поля_рахуються_по_образах(self):
        _, рядки = self._лічба()
        self.assertEqual(dict(рядки["K-WEA-01"]["стан"]), {"немає_входу": 1, "суджено": 1})
        self.assertEqual(dict(рядки["K-WEA-01"]["поля"]), {"тепло шарів": 1})
        self.assertEqual(dict(рядки["K-MAT-02"]["стан"]), {"нема_чого": 2})

    def test_підсумок_лічить_правила_що_судили_хоч_один_образ(self):
        _, рядки = self._лічба()
        підсумок = прилад.підсумок(рядки)
        self.assertEqual(підсумок["судили_хоч_раз"], ["K-WEA-01", "palette.scheme_chosen"])
        self.assertEqual(підсумок["суджено_випадків"], 2)
        self.assertEqual(підсумок["лише_нема_чого"], ["K-MAT-02"])
        self.assertEqual(підсумок["без_входу_ніде_не_судили"], [])

    def test_без_образів_код_виходу_два(self):
        порожня = tempfile.TemporaryDirectory()
        self.addCleanup(порожня.cleanup)
        self.assertEqual(прилад.головна([порожня.name]), 2)


if __name__ == "__main__":
    unittest.main()
