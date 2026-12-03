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
