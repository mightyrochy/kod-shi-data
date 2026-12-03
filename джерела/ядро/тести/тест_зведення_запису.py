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


СИНІЙ = [{"shade": "very_dark_blue"}]  # назви в реєстрі нема: Haiku складає її тими самими словами, що й реєстр


class ПовторНаВідмову(unittest.TestCase):
    """Поле, в якому читач відмовив через значення поза переліком, модель називає ще раз (рішення 03.12 (8))."""

    @staticmethod
    def модель(*відповіді):
        виклики = []

        def м(системний, текст, фото):
            виклики.append(текст)
            return відповіді[min(len(виклики), len(відповіді)) - 1]
        м.виклики = виклики
        return м

    def test_запит_повтору_називає_поле_відкинуте_значення_і_причину(self):
        м = self.модель(відповідь({"kind": "shirt", "colour": СИНІЙ}), відповідь({"colour": [{"shade": "deep_blue"}]}))
        запис.записати("верх", {}, [], м)
        self.assertEqual(len(м.виклики), 2)
        for слово in ("=== CORRECTION ===", "- colour:", "very_dark_blue", "not in the shade register"):
            self.assertIn(слово, м.виклики[1])
        self.assertTrue(м.виклики[1].startswith(м.виклики[0]))  # та сама річ: слова крамниці й кадри ті самі

    def test_повтор_із_кодом_реєстру_дає_колір_а_решта_запису_та_сама(self):
        перше = відповідь({"kind": "shirt", "fit": "regular", "colour": СИНІЙ}, "A blue shirt.")
        до = запис.записати("верх", {}, [], self.модель(перше))
        м = self.модель(перше, відповідь({"colour": [{"shade": "deep_blue"}], "fit": "very_baggy"}))
        після = запис.записати("верх", {}, [], м)
        self.assertEqual(після["код"]["colour"], [{"shade": "deep_blue"}])
        self.assertEqual((після["викликів"], після["опис"]), (2, "A blue shirt."))
        self.assertFalse(any(з.startswith("colour") for з in після["збої"]), після["збої"])
        self.assertEqual({п: в for п, в in після["код"].items() if п != "colour"},
                         {п: в for п, в in до["код"].items() if п != "colour"})  # fit у повторі не просили — не береться

    def test_повтор_знову_поза_реєстром_лишає_невідомо_і_збій(self):
        м = self.модель(відповідь({"kind": "shirt", "colour": СИНІЙ}), відповідь({"colour": [{"shade": "very_dark_navy"}]}))
        р = запис.записати("верх", {}, [], м)
        self.assertEqual((len(м.виклики), р["код"].get("colour", НЕВІДОМО), р["викликів"]), (2, НЕВІДОМО, 2))
        self.assertTrue(any(з.startswith("colour: повтор") for з in р["збої"]), р["збої"])

    def test_повтору_нема_там_де_модель_сама_сказала_невідомо_чи_читач_відкинув_не_значення(self):
        for код in ({"kind": "shirt", "colour": "unknown"}, {"kind": "shirt", "details": [{"what": "unknown"}]},
                    {"kind": "shirt", "fit": []}):
            м = self.модель(відповідь(код))
            запис.записати("верх", {}, [], м)
            self.assertEqual(len(м.виклики), 1, код)

    def test_повтор_не_JSON_лишає_відкинуте_невідомим_і_не_тягне_третій_виклик(self):
        м = self.модель(відповідь({"kind": "shirt", "colour": СИНІЙ}), "not json")
        р = запис.записати("верх", {}, [], м)
        self.assertEqual((len(м.виклики), р["код"].get("colour", НЕВІДОМО)), (2, НЕВІДОМО))

    def test_дочитати_міняє_лише_відкинуті_поля_готового_запису(self):
        готовий = запис.записати("верх", {}, [], self.модель(відповідь({"kind": "shirt", "fit": "regular", "colour": СИНІЙ}, "A shirt.")))
        м = self.модель(відповідь({"colour": [{"shade": "deep_blue"}]}))
        після = запис.дочитати(готовий, {}, [], м)
        self.assertEqual((len(м.виклики), після["викликів"], після["опис"]), (1, готовий["викликів"] + 1, "A shirt."))
        self.assertEqual(після["код"]["colour"], [{"shade": "deep_blue"}])
        self.assertEqual(після["код"]["fit"], готовий["код"]["fit"])
        self.assertIs(запис.дочитати(після, {}, [], м), після)  # нема що повторювати — виклику й змін нема
        self.assertEqual(len(м.виклики), 1)


if __name__ == "__main__":
    unittest.main()
