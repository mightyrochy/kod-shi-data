"""Запис одним читанням: те, що написала модель, лишається значенням запису; зведення двох проходів у записувачі
нема (рішення 03.12 (6), наряд `Каталог-прохід-Haiku`). Файл лишає назву зі списку тестів CI."""
import json
import unittest

from ядро import запис
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ


def відповідь(код, опис="A plain description."):
    return json.dumps({"code": код, "description": опис})


class ОднеЧитання(unittest.TestCase):
    def test_записувач_кличе_модель_раз_і_не_має_зведення(self):
        виклики = []
        р = запис.записати("верх", {}, [], lambda *а: виклики.append(а) or відповідь({"kind": "shirt"}))
        self.assertEqual((len(виклики), р["викликів"]), (1, 1))
        for ім in ("прохід", "звести", "звести_поле", "звести_опис", "ЗВЕДЕННЯ_ОПИСУ"):
            self.assertFalse(hasattr(запис, ім), ім)

    def test_діапазон_шкали_пише_модель_і_він_лишається_значенням(self):
        р = запис.записати("верх", {}, [], lambda *_: відповідь({"kind": "shirt", "warmth": "light–medium"}))
        self.assertEqual(р["код"]["warmth"], "light–medium")
        self.assertEqual(запис.межі_шкали("тепло", р["код"]["warmth"]), (0, 1))

    def test_не_певний_з_кандидатами_від_моделі_лишається(self):
        р = запис.записати("верх", {}, [], lambda *_: відповідь(
            {"kind": "shirt", "colour": [{"shade": "deep_blue", "share": 1.0}], "length": {"uncertain": ["hip", "high_hip"]}}))
        self.assertEqual(р["код"]["length"], {НЕ_ПЕВНИЙ: ["hip", "high_hip"]})

    def test_значення_поза_переліком_не_входить_і_збій_названо(self):
        р = запис.записати("верх", {}, [], lambda *_: відповідь({"kind": "shirt", "fit": "very_baggy"}))
        self.assertEqual(р["код"].get("fit", НЕВІДОМО), НЕВІДОМО)
        self.assertTrue(any(з.startswith("fit") for з in р["збої"]), р["збої"])

    def test_опис_з_того_самого_виклику_і_відповідь_не_JSON_збоєм(self):
        р = запис.записати("верх", {}, [], lambda *_: відповідь({"kind": "shirt"}, "A blue cotton shirt."))
        self.assertEqual(р["опис"], "A blue cotton shirt.")
        погана = запис.записати("верх", {}, [], lambda *_: "not json")
        self.assertEqual((погана["опис"], погана["викликів"]), (НЕВІДОМО, 1))
        self.assertTrue(погана["збої"][0].startswith("*: не JSON"))


if __name__ == "__main__":
    unittest.main()
