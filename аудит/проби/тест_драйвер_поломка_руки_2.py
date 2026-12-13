"""Драйвер хмарного прогону кладе в результат сцени поломку руки 2 зі знімка збору (запис -2 і -4 — зразок входу)."""
import importlib.util, json, tempfile, unittest
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
спец = importlib.util.spec_from_file_location("драйвер", ТУТ / "драйвер_хмарного_прогону.py")
драйвер = importlib.util.module_from_spec(спец); спец.loader.exec_module(драйвер)


class ПоломкаРуки2(unittest.TestCase):
    def знімки(self, вироки):
        т = Path(tempfile.mkdtemp())
        (т / "вихід_збору_seed3.json").write_text(json.dumps({"вироки_ядра": вироки}), encoding="utf-8")
        return т

    def test_заява_ядра_доходить(self):
        т = self.знімки([{"заява": "pool_coverage", "рука": 1},
                         {"заява": "hand_2_breakage", "правила": ["K-MAT-03"], "коди": ["K-MAT-03"], "місця": ["pool"], "пул": "…"}])
        self.assertEqual(драйвер.поломка_руки_2(т), {"правила": ["K-MAT-03"], "коди": ["K-MAT-03"], "місця": ["pool"]})

    def test_записаний_прогін_2(self):
        т = ТУТ / "Прогін-пачки-1213-хмара-2" / "ж8_зима__ПІСЛЯ" / "знімки"
        self.assertEqual(драйвер.поломка_руки_2(т)["правила"], ["K-MAT-03", "K-PAL-18"])

    def test_нема_заяви_чи_знімка(self):
        self.assertIsNone(драйвер.поломка_руки_2(self.знімки([{"заява": "pool_coverage"}])))
        self.assertIsNone(драйвер.поломка_руки_2(Path(tempfile.mkdtemp())))


if __name__ == "__main__":
    unittest.main()
