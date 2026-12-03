"""Ці ж випадки тримає Посадка_ОдинКрай через міст і готову картку руки 1."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "джерела"))
from ядро.тести import тест_силует


class СилуетКартки(unittest.TestCase):
    setUp = тест_силует.СилуетКартки.setUp
    _картка = тест_силует.СилуетКартки._картка

    def test_особисте_речення_має_номери_крою_чи_краю_і_мірок(self):
        профіль = {"мірки": {"зріст": 163, "обхвати": {"талія": 71, "стегна": 97}}, "висоти": {"талія": 99}}
        факти, опис = self._картка(профіль, ("f1", "f2", "f3"))
        self.assertEqual(факти["f2"], {"state": "known", "items": ["f1"], "field": "length",
                                      "value": "міді", "source": "фото"})
        self.assertEqual(факти["f3"]["value"], {"height_cm": 163, "girths_cm": {"waist": 71, "hips": 97}})
        self.assertEqual(факти["f4"]["value"], {"goal": {"value": "conceal", "quote": "хочу приховати живіт"},
                                               "zones": {"value": ["belly"], "quote": ["живіт"]}})
        self.assertEqual(опис.розбіжності, ())
        self.assertEqual(опис.речення["text"][0]["about"], {"f1": "item", "f2": "known", "f3": "known"})

    def test_без_мірок_нема_факту_про_її_пропорції(self):
        факти, опис = self._картка({"мірки": {}, "зріст": 168}, ("f1", "f2", "f3"))
        self.assertNotIn("silhouette_measurements", {ф.get("field") for ф in факти.values()})
        self.assertEqual(факти["f3"]["field"], "silhouette_goal")
        self.assertEqual(опис.розбіжності, ())


if __name__ == "__main__":
    unittest.main(verbosity=2)
