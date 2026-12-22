"""Товар у кількох кольорах зі спільною галереєю: котрий кадр якого кольору й запис кожної речі — одним читанням кадрів."""
import json
import unittest

from ядро import картка_речі as К, прийом_запису as П
from ядро.тести.картки import відповідь

КАДРИ = ("к1", "к2", "к3", "к4")
ТОВАР = П.Товар("Сукня", КАДРИ, ("Чорний", "Білий", "Бордо"), {"Чорний": "ч", "Білий": "б"}, {"опис": "Сатин"})


def галерея(чиї, **описи):
    return json.dumps({"photos": [{"photo": н, "looks": "-", "colour": к} for н, к in enumerate(чиї, 1)],
                       "descriptions": {н[1:]: опис for н, опис in описи.items()}})


def картка(запит):
    return json.dumps({"items": [відповідь("dress", "dress", "black" if "A black dress." in запит else "white")]})


class ЗаписТовару(unittest.TestCase):
    def записати(self, з_фото, запитати=картка, товар=ТОВАР):
        self.бачив = []

        def подивитись(запит, кадри):
            self.бачив.append((запит, кадри))
            if isinstance(з_фото, Exception):
                raise з_фото
            return з_фото
        return П.записати_товар(П.крок_товару(подивитись, запитати), товар)

    def test_одне_читання_дає_кожній_речі_її_кадри_й_запис(self):
        речі = self.записати(галерея([1, 2, 3, 1], _1="A black dress.", _2="A white dress.", _3="A burgundy dress."))
        self.assertEqual({ід: кадри for ід, (кадри, _) in речі.items()}, {"ч": ("к1", "к4"), "б": ("к2",)})
        self.assertEqual([речі[ід][1].запис["опис"] for ід in ("ч", "б")], ["A black dress.", "A white dress."])
        self.assertEqual([речі[ід][1].запис["код"]["colour"][0]["name"] for ід in ("ч", "б")], ["black", "white"])
        (запит, кадри), = self.бачив
        self.assertEqual(кадри, КАДРИ)
        self.assertIn("1. Чорний\n2. Білий\n3. Бордо\n", запит)  # і колір, що має своє фото

    def test_колір_якого_не_видно_має_запис_що_показати_нема_чим(self):
        кадри, читання = self.записати(галерея([1, 1, None, 3], _1="A black dress.", _3="A burgundy dress."))["б"]
        self.assertEqual((кадри, читання.запис), ((), {"без_показу": П.НЕ_ВИДНО}))

    def test_відповідь_не_за_формою_не_дає_запису_нікому_й_лишається_поруч(self):
        for вада, зіпсована in (("кадр пропущено", галерея([1, 2, 3], _1="A.", _2="B.", _3="C.")),
                                ("чужий номер кольору", галерея([1, 2, 3, 4], _1="A.", _2="B.", _3="C.")),
                                ("колір без опису", галерея([1, 2, 1, 1], _1="A.")),
                                ("номер кольору списком", галерея([1, 2, 1, [1]], _1="A.", _2="B.")),
                                ("не JSON", "I cannot see.")):
            with self.subTest(вада):
                for кадри, читання in self.записати(зіпсована).values():
                    self.assertEqual((кадри, читання.запис, читання.відповідь, читання.спроба), ((), None, зіпсована, True))

    def test_збій_однієї_картки_решти_не_чіпає(self):
        речі = self.записати(галерея([1, 2, None, None], _1="A black dress.", _2="A white dress."),
                             lambda запит: картка(запит) if "A black dress." in запит else "no")
        self.assertIsNotNone(речі["ч"][1].запис)
        self.assertEqual((речі["б"][0], речі["б"][1].запис), (("к2",), None))
        self.assertEqual(речі["б"][1].відповідь["опис"], "A white dress.")

    def test_без_відповіді_це_не_спроба_а_ліміт_спиняє_чергу(self):
        self.assertFalse(self.записати(TimeoutError("мережа"))["ч"][1].спроба)
        with self.assertRaises(П.КрокСпинився):
            self.записати(П.КрокСпинився("ліміт"))

    def test_опис_просимо_тими_самими_словами_що_й_для_однієї_речі(self):
        for речення in ("Describe only this item and only what you see. Write in English, in plain prose",):
            self.assertIn(речення, К.запит_опису(""))
            self.assertIn(речення, К.запит_описів("", ()))


if __name__ == "__main__":
    unittest.main()
