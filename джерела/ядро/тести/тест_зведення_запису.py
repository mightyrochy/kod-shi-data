"""Зведення двох записів з частковим збігом вимірів і складу комплекту."""
import json
import unittest

from ядро import запис
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ


class ЗведенняПереліків(unittest.TestCase):
    def test_мірка_тієї_самої_величини_розміру_і_числа(self):
        """Підтверджену мірку зберігає, розміри й різні числа не змішує."""
        довжина = {"what": "garment_length", "size": "M", "value": 72}
        груди = {"what": "chest", "size": "M", "value": 104}
        перший = [довжина, груди, {"what": "waist", "size": "M", "value": 76}]
        другий = [довжина, dict(груди, size="L"), {"what": "waist", "size": "M", "value": 77}]
        self.assertEqual(запис.звести_поле("shop_measurements", перший, другий), [довжина])

    def test_частина_комплекту_зберігає_спільний_вид_і_поля(self):
        """Різні описи тієї самої частини зводяться, одноразові частини відкидаються."""
        жакет = {"slot": "верхній_шар", "kind": "jacket", "silhouette": "straight"}
        штани = {"slot": "низ", "kind": "trousers"}
        перший = [dict(жакет, fit="relaxed"), dict(штани, rise="high"), {"slot": "верх", "kind": "top"}]
        другий = [dict(штани, fit="relaxed"), dict(жакет, fit="regular")]
        self.assertEqual(запис.звести_поле("parts", перший, другий),
                         [dict(жакет, fit={НЕ_ПЕВНИЙ: ["relaxed", "regular"]}),
                          dict(штани, fit=НЕВІДОМО, rise=НЕВІДОМО)])

    def test_повторені_частини_не_паруються_навмання(self):
        """Для однакових видів із кількома відповідниками зберігається тільки точний збіг."""
        верх = {"slot": "верх", "kind": "top"}
        спільний = dict(верх, fit="regular")
        перший = [спільний, dict(верх, fit="tight")]
        другий = [dict(верх, fit="relaxed"), спільний]
        self.assertEqual(запис.звести_поле("parts", перший, другий), [спільний])

    def test_довжина_рукава_сусідня_і_архівний_діапазон_читається(self):
        """Новий сусідній щабель зводиться в діапазон, старий порядок читається."""
        поле = "sleeve_length"
        self.assertEqual(запис.звести_поле(поле, "sleeveless", "shoulder"), "sleeveless–shoulder")
        self.assertEqual(запис.поле_запису(поле, "shoulder–sleeveless", "верх"), ("sleeveless–shoulder", None))
        self.assertIn(НЕ_ПЕВНИЙ, запис.звести_поле(поле, "sleeveless", "wrist"))

    @staticmethod
    def _звести(перший, другий, місце):
        """Звести записи з двох відповідей моделі через звичайний розбір."""
        а = запис.розібрати(json.dumps({"code": перший}), місце)
        б = запис.розібрати(json.dumps({"code": другий}), місце)
        return запис.звести(а, б, місце)["код"]

    def test_неповний_склад_не_доводить_відсутність_еластану(self):
        """У записі лишається спільне волокно, а про розтяжність даних замало."""
        код = {"kind": "shirt", "construction": "woven", "material": "textile"}
        еластан = {"fiber": "elastane", "share": 5}
        поліестер = {"fiber": "polyester", "share": 5}
        for бавовна in ({"fiber": "cotton", "share": 95}, {"fiber": "cotton"}):
            with self.subTest(бавовна=бавовна):
                р = self._звести(dict(код, fiber=[бавовна, еластан]), dict(код, fiber=[бавовна, поліестер]), "верх")
                self.assertEqual([в["fiber"] for в in р["fiber"]], ["cotton"])
                self.assertEqual(р["stretch"], НЕВІДОМО)
                self.assertEqual(запис.розтяжність(р), НЕВІДОМО)
        повний = dict(код, fiber=[{"fiber": "cotton", "share": 95}, поліестер])
        self.assertEqual(self._звести(повний, повний, "верх")["stretch"], "no_stretch")

    def test_суперечлива_тканина_жакета_не_успадковує_тканину_комплекту(self):
        """Непевне перевизначення зберігається і не дає прізвиська «костюм»."""
        комплект = {"kind": "set", "fabric_type": "suiting", "colour": [{"shade": "deep_blue"}]}
        жакет, штани = {"kind": "jacket"}, {"kind": "trousers"}
        перший = dict(комплект, parts=[dict(жакет, fabric_type="denim"), штани])
        for тканина, стан in (({"fabric_type": "satin"}, {НЕ_ПЕВНИЙ: ["denim", "satin"]}), ({}, НЕВІДОМО)):
            with self.subTest(тканина=тканина):
                другий = dict(комплект, parts=[dict(жакет, **тканина), штани])
                р = self._звести(перший, другий, "комплект")
                self.assertEqual(р["parts"][0].get("fabric_type"), стан)
                self.assertNotIn("nickname", р)
        однаковий = dict(комплект, parts=[жакет, штани])
        self.assertEqual(self._звести(однаковий, однаковий, "комплект")["nickname"], "suit")


class ЗведенняОпису(unittest.TestCase):
    """Два описи двох проходів зводить третій текстовий виклик (наряд `Каталог-прохід-Haiku` #5206)."""

    def test_два_описи_йдуть_третім_викликом_без_фото(self):
        виклики = []

        def модель(системний, користувацький, фото):
            виклики.append((системний, користувацький, фото))
            return " Dress to mid-calf or floor length. \n"

        зведений = запис.звести_опис("Dress to the floor.", "Dress to mid-calf.", модель)
        self.assertEqual(зведений, "Dress to mid-calf or floor length.")
        self.assertEqual(len(виклики), 1)
        self.assertIs(виклики[0][0], запис.ЗВЕДЕННЯ_ОПИСУ)
        self.assertIn("Description 1:\nDress to the floor.", виклики[0][1])
        self.assertIn("Description 2:\nDress to mid-calf.", виклики[0][1])
        self.assertEqual(виклики[0][2], [])

    def test_нема_одного_опису_виклику_нема(self):
        def модель(*_):
            raise AssertionError("виклику бути не мало")

        self.assertEqual(запис.звести_опис("Only first.", НЕВІДОМО, модель), "Only first.")
        self.assertEqual(запис.звести_опис(НЕВІДОМО, "Only second.", модель), "Only second.")
        self.assertEqual(запис.звести_опис(НЕВІДОМО, НЕВІДОМО, модель), НЕВІДОМО)

    def test_порожнє_зведення_збій(self):
        with self.assertRaises(ValueError):
            запис.звести_опис("A.", "B.", lambda *_: "  ")

    def test_звести_без_моделі_бере_опис_першого_проходу(self):
        код = {"kind": "shirt", "construction": "woven", "material": "textile"}
        а = запис.розібрати(json.dumps({"code": код, "description": "First."}), "верх")
        б = запис.розібрати(json.dumps({"code": код, "description": "Second."}), "верх")
        self.assertEqual(запис.звести(а, б, "верх")["опис"], "First.")
        з = запис.звести(а, б, "верх", lambda *_: "Merged.")
        self.assertEqual(з["опис"], "Merged.")
        self.assertEqual(з["викликів"], 3)

    def test_зайве_у_зведенні_переписується(self):
        відповіді = ["Dark grey in one reading and charcoal in the other, worn with a belt.",
                     "Dark grey or charcoal."]
        виклики = []

        def модель(системний, користувацький, фото):
            виклики.append(користувацький)
            return відповіді[len(виклики) - 1]

        self.assertEqual(запис.звести_опис("A.", "B.", модель), "Dark grey or charcoal.")
        self.assertEqual(len(виклики), 2)
        self.assertIn("must not appear", виклики[1])
        self.assertIn("worn with", виклики[1])

    def test_зайве_лишається_після_трьох_спроб(self):
        self.assertEqual(запис.звести_опис("A.", "B.", lambda *_: "Casual dress."), "Casual dress.")
