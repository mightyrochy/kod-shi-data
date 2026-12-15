"""Кольори схеми — одне визначення (`ядро/кольори_схеми`): сім'ї тону словника відтінків, нейтралі K-COL-06,
схеми на колі художника, гама, клас речі, порядок добору. Без моделі: вхід — блоки словника й записи речей."""
import unittest
from collections import Counter

from ядро import кольори_схеми as к
from ядро.відтінки import ВІДТІНКИ
from ядро.поняття import Факт
from ядро.річ import читати


def річ(*коди, слот="верх", ід="р"):
    колір = [{"shade": код, "share": round(1 / len(коди), 3)} for код in коди]
    return читати({"id": ід, "слот": слот, "ціна": 1, "назва": ід,
                   "мітки_речі": {"місце": слот, "код": {"kind": "blouse", "colour": колір}}})


def не_певна(*коди):
    return читати({"id": "н", "слот": "верхній_шар", "ціна": 1, "назва": "н", "мітки_речі": {
        "місце": "верхній_шар", "код": {"kind": "vest", "colour": {"не_певний": list(коди)}}}})


def тон(код):
    from колір_простір_перетворення import lch

    return lch(tuple(ВІДТІНКИ[код]["lab"]))[2]


class СімїТону(unittest.TestCase):
    def test_вісім_сімей_родини_злиті_за_корпусом(self):
        self.assertEqual(к.СІМ_Ї, ("blue", "blue_green", "green", "orange", "red", "violet", "yellow", "yellow_green"))
        # K-COL-11, K-COL-12: рожева — червона, бура — помаранчева, оливкова — жовта
        self.assertEqual({к.сім_я_родини(р) for р in ("pink", "red")}, {"red"})
        self.assertEqual({к.сім_я_родини(р) for р in ("brown", "orange")}, {"orange"})
        self.assertEqual({к.сім_я_родини(р) for р in ("olive", "yellow")}, {"yellow"})
        self.assertIsNone(к.сім_я_родини("achromatic"))

    def test_територія_замкнена_кожен_тон_має_сім_ю(self):
        порожні = [h / 2 for h in range(720) if not к.сім_ї_тону(h / 2)]
        self.assertEqual(порожні, [])

    def test_стик_належить_обом(self):
        # світло-жовтувато-бурий (беж, кемел) — на дузі помаранчевої й жовтої: K-COL-12, одна сім'я підтону
        self.assertEqual(к.тони_блоку("light_yellowish_brown"), {"orange", "yellow"})
        self.assertEqual(к.тони_блоку("dark_blue"), {"blue"})
        self.assertEqual(к.тони_блоку("moderate_brown"), {"orange"})
        self.assertEqual(к.тони_блоку("dark_olive_green"), {"yellow", "yellow_green"})


class Нейтраль(unittest.TestCase):
    def test_ахроматичні_блоки_й_нижче_воріт_тону(self):
        for код in ("black", "white", "pinkish_gray", "bluish_black"):
            self.assertTrue(к.нейтральний_блок(код), код)
        # барвні блоки словника, чия хрома нижче воріт тону K-COL-11 (C* 8)
        нижче = sorted(код for код, б in ВІДТІНКИ.items() if б["родина"] != "achromatic" and к.нейтральний_блок(код))
        self.assertEqual(нижче, ["blackish_blue", "blackish_green", "dark_grayish_green", "pale_pink"])
        self.assertEqual(к.ВОРОТА_ТОНУ, 8.0)

    def test_бурий_беж_і_олива_мають_тон_отже_не_нейтралі_без_тону(self):
        # тон у них є (сім'я помаранчева чи жовта): нейтралями їх робить назва (`НейтраліКорпусу`), а не відсутність тону
        for код in ("moderate_brown", "light_yellowish_brown", "dark_olive_green", "dark_brown"):
            self.assertFalse(к.нейтральний_блок(код), код)

    def test_нейтраль_без_сімей(self):
        self.assertEqual(к.тони_блоку("white"), frozenset())
        self.assertEqual(к.тони_блоку("pale_pink"), frozenset())


class НейтраліКорпусу(unittest.TestCase):
    """K-COL-06: кемел, беж, бурий, олива, хакі, нейві, крем — нейтралі за назвою блоку ISCC–NBS, хоч тон у них є."""

    def test_нейтралі_за_назвою_мають_тон_а_рудо_бурі_й_насичена_олива_ні(self):
        for код in ("light_yellowish_brown", "grayish_yellowish_brown", "moderate_brown", "dark_brown", "moderate_olive",
                    "grayish_olive", "dark_olive_brown", "dark_blue", "dark_grayish_blue", "pale_yellow",
                    # бурі за іменником «brown» хоч якої хроми; нейві; олива-хакі; крем (рішення в #6204)
                    "strong_brown", "deep_brown", "strong_yellowish_brown", "deep_yellowish_brown", "deep_blue",
                    "dark_purplish_blue", "moderate_olive_green", "dark_olive_green", "grayish_olive_green",
                    "dark_grayish_olive_green", "pale_orange_yellow"):
            self.assertTrue(к.нейтраль_за_назвою(код), код)
        # рудо-бурі й іржа — бордо, марсала (K-COL-13); насичені зелені; індиго; решта барвних
        for код in ("moderate_reddish_brown", "deep_reddish_brown", "brownish_orange", "strong_olive_green",
                    "deep_olive_green", "deep_purplish_blue", "vivid_yellow", "moderate_blue"):
            self.assertFalse(к.нейтраль_за_назвою(код), код)
        self.assertFalse(к._НЕЙТРАЛІ_ЗА_НАЗВОЮ & к._ЗА_НАЗВОЮ_БАРВНІ)

    def test_у_чужій_схемі_нейтраль_у_своїй_колір_схеми(self):
        синя = к.кольори_схеми("тональна", тон("dark_blue"))
        беж = к.кольори_схеми("тональна", тон("moderate_brown"))
        for код in ("light_yellowish_brown", "moderate_olive", "dark_brown"):
            self.assertEqual(к.клас_коду(синя, код), к.НЕЙТРАЛЬ, код)
        self.assertEqual(к.клас_коду(беж, "light_yellowish_brown"), к.СХЕМА)
        self.assertEqual(к.клас_коду(беж, "moderate_brown"), к.СХЕМА)
        # нейві — колір схеми синьої тональної, нейтраль в усіх інших
        self.assertEqual(к.клас_коду(синя, "dark_blue"), к.СХЕМА)
        self.assertEqual(к.клас_коду(беж, "dark_blue"), к.НЕЙТРАЛЬ)

    def test_рудо_бурий_і_насичена_олива_барвні_решта_поза_схемою(self):
        синя = к.кольори_схеми("тональна", тон("dark_blue"))
        for код in ("deep_olive_green", "moderate_reddish_brown", "brownish_orange"):
            self.assertEqual(к.клас_коду(синя, код), к.РЕШТА, код)

    def test_у_нейтралі_акцент_кемел_лишається_нейтраллю_а_не_акцентом(self):
        помаранчева = к.кольори_схеми("нейтрали+акцент", None, сім_я_акценту="orange")
        self.assertEqual(к.клас_коду(помаранчева, "light_yellowish_brown"), к.НЕЙТРАЛЬ)
        self.assertEqual(к.клас_коду(помаранчева, "vivid_orange"), к.АКЦЕНТ)
        self.assertEqual(к.клас_коду(помаранчева, "strong_brown"), к.НЕЙТРАЛЬ)   # бурий за іменником — нейтраль
        self.assertEqual(к.клас_коду(помаранчева, "brownish_orange"), к.АКЦЕНТ)   # іржа — барвна

    def test_нейтраль_за_назвою_не_акцент_у_тонах_речі(self):
        факт = річ("light_yellowish_brown").поля["колір"]
        self.assertEqual(к.тони_речі(факт), {"orange", "yellow"})
        self.assertEqual(к.тони_речі(факт, нейтралі_за_назвою=True), frozenset())

    def test_гама_не_відсікає_нейтраль_за_назвою(self):
        насичені = к.кольори_схеми("тональна", тон("moderate_brown"), гама="насичені")
        self.assertEqual(к.клас_коду(насичені, "light_yellowish_brown"), к.НЕЙТРАЛЬ)


class Схеми(unittest.TestCase):
    def test_тональна_лише_сім_я_основи(self):
        self.assertEqual(к.сім_ї_схеми("тональна", тон("dark_blue")), {"blue"})

    def test_аналогова_основа_й_сусідні_за_ходом_кола(self):
        self.assertEqual(к.сім_ї_схеми("аналогова", 167.1), {"yellow_green", "green", "blue_green"})
        # сусідня — не далі чверті кола від тону основи (K-COL-11)
        for h in range(0, 360, 5):
            основа = к.сім_ї_тону(h)
            for сусідня in к.сім_ї_схеми("аналогова", h) - основа:
                from колір_тон import відстань_тонів, у_коло_художника

                self.assertLess(відстань_тонів(у_коло_художника(h), к._ЦЕНТР[сусідня]), 90.0, (h, сусідня))

    def test_комплемент_нейві_кемел_за_корпусом(self):
        # K-COL-13: камел ↔ нейві на колі художника — протилежні сім'ї
        self.assertIn("orange", к.сім_ї_схеми("приглушена_комплементарна", тон("dark_blue")))
        self.assertIn("blue_green", к.сім_ї_схеми("приглушена_комплементарна", тон("moderate_brown")))
        self.assertEqual(к.сім_ї_схеми("приглушена_комплементарна", 167.1), {"green", "orange", "red"})

    def test_тріада_сім_ї_на_третинах_кола(self):
        self.assertEqual(к.сім_ї_схеми("тріада", 167.1), {"green", "orange", "red", "violet"})

    def test_нейтралі_акцент_лише_сім_я_акценту(self):
        самі = к.кольори_схеми("нейтрали+акцент", тон("vivid_red"), сім_я_акценту="green")
        self.assertEqual((самі["сім_ї"], самі["акцент"], самі["нейтралі_в_схемі"]), (("green",), ("green",), True))

    def test_стик_блоку_не_втрачається_між_переліком_і_планом(self):
        from вибір_дня import блок_дротом
        from ядро.палітра_дня import кольори_вибору

        for код in ВІДТІНКИ:
            вибір = {"база": код, "база_hex": ВІДТІНКИ[код]["hex"]}
            with self.subTest(код):
                self.assertEqual(list(кольори_вибору("тональна", вибір)["сім_ї"]), блок_дротом(код)["families"])
                self.assertEqual(кольори_вибору("нейтрали+акцент", вибір)["акцент"], ())

    def test_акценту_нема_частина_акценту_порожня(self):
        самі = к.кольори_схеми("нейтрали+акцент", None)
        self.assertEqual((самі["сім_ї"], самі["акцент"], самі["нейтралі_в_схемі"]), ((), (), True))

    def test_тону_нема_схема_без_кольорів(self):
        for схема in ("тональна", "аналогова", "приглушена_комплементарна", "тріада"):
            self.assertIsNone(к.кольори_схеми(схема, None), схема)
        self.assertIsNone(к.кольори_схеми("не_схема", 10.0))

    def test_нейтральна_основа_тональної_нейтралі_самі_кольори_схеми(self):
        план = к.кольори_схеми("тональна", 167.1, основа_нейтраль=True)
        self.assertEqual((план["сім_ї"], план["нейтралі_в_схемі"], план["акцент"]), ((), True, None))
        self.assertEqual(к.клас_речі(план, річ("black").поля["колір"]), к.НЕЙТРАЛЬ)
        self.assertEqual(к.клас_речі(план, річ("vivid_red").поля["колір"]), к.РЕШТА)
        self.assertEqual(к.клас_речі(план, річ("dark_blue").поля["колір"]), к.НЕЙТРАЛЬ)   # нейві — K-COL-06
        self.assertEqual(к.щабель(план, к.НЕЙТРАЛЬ), 0)

    def test_нейтральна_основа_інших_схем_бере_тон_риси(self):
        план = к.кольори_схеми("аналогова", 167.1, основа_нейтраль=True)
        self.assertEqual(план["сім_ї"], ("blue_green", "green", "yellow_green"))
        self.assertFalse(план["нейтралі_в_схемі"])


class КласРечі(unittest.TestCase):
    def setUp(self):
        self.тональна = к.кольори_схеми("тональна", тон("dark_blue"))
        self.акцентна = к.кольори_схеми("нейтрали+акцент", None, сім_я_акценту="red")

    def клас(self, план, *коди):
        return к.клас_речі(план, річ(*коди).поля["колір"])

    def test_колір_схеми_нейтраль_решта(self):
        self.assertEqual(self.клас(self.тональна, "dark_blue"), к.СХЕМА)
        self.assertEqual(self.клас(self.тональна, "light_blue"), к.СХЕМА)  # світлоти пул не відсікає
        self.assertEqual(self.клас(self.тональна, "black"), к.НЕЙТРАЛЬ)
        self.assertEqual(self.клас(self.тональна, "vivid_red"), к.РЕШТА)

    def test_у_нейтралі_акцент_акцент_і_нейтраль(self):
        self.assertEqual(self.клас(self.акцентна, "vivid_red"), к.АКЦЕНТ)
        self.assertEqual(self.клас(self.акцентна, "white"), к.НЕЙТРАЛЬ)
        self.assertEqual(self.клас(self.акцентна, "dark_blue"), к.НЕЙТРАЛЬ)   # нейві — нейтраль K-COL-06
        self.assertEqual(self.клас(self.акцентна, "vivid_blue"), к.РЕШТА)

    def test_гама_частина_кольору_схеми_нейтралей_не_стосується(self):
        приглушена = к.кольори_схеми("тональна", тон("dark_blue"), гама="приглушені")
        self.assertEqual(self.клас(приглушена, "dark_grayish_blue"), к.СХЕМА)
        self.assertEqual(self.клас(приглушена, "vivid_blue"), к.РЕШТА)   # та сама сім'я, інша гама
        self.assertEqual(self.клас(приглушена, "black"), к.НЕЙТРАЛЬ)
        самі = к.кольори_схеми("тональна", тон("dark_blue"), гама="насичені")
        self.assertEqual(self.клас(самі, "vivid_blue"), к.СХЕМА)
        self.assertEqual(self.клас(самі, "dark_grayish_blue"), к.НЕЙТРАЛЬ)   # інша гама, але нейві — нейтраль K-COL-06

    def test_гама_за_модифікатором_словника(self):
        групи = Counter(к.гама_коду(код) for код in ВІДТІНКИ)
        self.assertEqual(set(групи) - {None}, {"насичені", "середні", "приглушені"})
        self.assertEqual({к.гама_коду(код) for код in ("vivid_red", "strong_blue", "deep_green")}, {"насичені"})
        self.assertEqual({к.гама_коду(код) for код in ("moderate_blue", "light_blue", "dark_blue")}, {"середні"})
        self.assertEqual({к.гама_коду(код) for код in ("grayish_blue", "pale_pink", "dark_grayish_blue")},
                         {"приглушені"})
        self.assertIsNone(к.гама_коду("white"))

    def test_не_певний_колір_бере_кращий_з_двох_кодів(self):
        self.assertEqual(к.клас_речі(self.тональна, не_певна("dark_blue", "vivid_red").поля["колір"]), к.СХЕМА)
        self.assertEqual(к.клас_речі(self.тональна, не_певна("vivid_red", "black").поля["колір"]), к.НЕЙТРАЛЬ)

    def test_колір_невідомий(self):
        self.assertEqual(к.клас_речі(self.тональна, Факт()), "невідомо")
        self.assertIsNone(к.клас_речі(None, річ("black").поля["колір"]))

    def test_річ_на_стику_належить_обом_сім_ям(self):
        беж = к.кольори_схеми("тональна", тон("moderate_brown"))
        жовта = к.кольори_схеми("тональна", тон("vivid_yellow"))
        for план in (беж, жовта):
            self.assertEqual(self.клас(план, "light_yellowish_brown"), к.СХЕМА)

    def test_несе_сім_ю_лише_певно(self):
        факт = річ("dark_blue").поля["колір"]
        self.assertIs(к.несе_сім_ю(факт, "blue"), True)
        self.assertIs(к.несе_сім_ю(факт, "red"), False)
        self.assertIsNone(к.несе_сім_ю(Факт(), "blue"))
        self.assertIsNone(к.несе_сім_ю(не_певна("dark_blue", "vivid_red").поля["колір"], "blue"))
        self.assertIs(к.несе_сім_ю(річ("black").поля["колір"], "blue"), False)


class ПорядокДобору(unittest.TestCase):
    @staticmethod
    def жереб(ключ):
        return ключ

    def порядок(self, *кандидати):
        return к.порядок_за_кольором(list(кандидати), self.жереб)

    def test_колір_схеми_нейтралі_решта(self):
        вихід = self.порядок((1, к.РЕШТА, 2), (2, к.НЕЙТРАЛЬ, 1), (3, к.СХЕМА, 0), (4, "невідомо", 2),
                             (5, к.СХЕМА, 0), (6, к.НЕЙТРАЛЬ, 1))
        self.assertEqual(вихід, [3, 5, 2, 6, 1, 4])

    def test_у_нейтралі_акцент_один_акцент_на_три_нейтралі(self):
        нейтралі = [(н, к.НЕЙТРАЛЬ, 0) for н in range(10, 20)]
        акценти = [(н, к.АКЦЕНТ, 0) for н in range(1, 4)]
        решта = [(100, к.РЕШТА, 2)]
        вихід = self.порядок(*нейтралі, *акценти, *решта)
        self.assertEqual(вихід[:8], [1, 10, 11, 12, 2, 13, 14, 15])
        self.assertEqual(к.ЧАСТКА_АКЦЕНТУ, (1, 4))
        # коли одна частина скінчилась — решта іншої, а решта-колір стоїть останньою
        self.assertEqual(вихід[-1], 100)
        self.assertEqual(sorted(вихід), sorted(н for н, *_ in нейтралі + акценти + решта))

    def test_нема_акценту_самі_нейтралі(self):
        вихід = self.порядок((3, к.НЕЙТРАЛЬ, 0), (1, к.НЕЙТРАЛЬ, 0), (2, к.РЕШТА, 2))
        self.assertEqual(вихід, [1, 3, 2])

    def test_жереб_рівний_у_щаблі(self):
        вихід = к.порядок_за_кольором([(н, к.СХЕМА, 0) for н in (5, 3, 9)], lambda н: -н)
        self.assertEqual(вихід, [9, 5, 3])


if __name__ == "__main__":
    unittest.main()
