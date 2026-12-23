"""Читання давнього запису (`запис.факти`, `запис.поле_запису`, `запис.поле_факту`): значення, яке написала модель,
лишається значенням запису; назви-синоніми й форми читач зводить до коду. Файл лишає назву зі списку тестів CI."""
import re
import unittest

from ядро import відтінки, запис
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ
from ядро.тести.записи_проб import збережений

САБО = збережений("місце взуття | вид сабо | взуття верх кінчається стопа; п'ята відкрита | гріє добре")


class ЧитанняВзуттяЙКольору(unittest.TestCase):
    @staticmethod
    def пара(код, місце="взуття"):
        return {"місце": місце, "код": код, "повний_запис": True}

    def test_відкритий_носок_або_пята_пропускає_воду(self):
        for поле in ("toe_opening", "heel_opening"):
            факти = запис.факти(self.пара({"kind": "sandals", поле: "open", "water_protection": "waterproof"}))
            self.assertEqual(факти["water_protection"].значення, "not_protected")
        факти = запис.факти(self.пара({"kind": "boots", "water_protection": "waterproof"}))
        self.assertEqual(факти["water_protection"].значення, "waterproof")

    def test_відкритий_носок_видно_відмові(self):
        from ядро import під_день, річ

        код = {"kind": "shoes", "toe_opening": "open", "toe_contour": "almond"}
        пара = річ.читати({"id": "пара", "слот": "взуття", "мітки_речі": {"місце": "взуття", "код": код},
                           "запис": {"редакція": РЕДАКЦІЯ,
                                     "рядки": "місце взуття | вид туфлі | взуття носок мигдалевий; пальці відкриті"}})
        self.assertTrue(під_день.відмова(пара, {"речі": [{"взуття.пальці": ["відкриті"]}]}))
        self.assertEqual(пара.код["toe_contour"].значення, "almond")
        self.assertNotIn("toe_shape", код)

    def test_відкриту_пяту_видно_погоді_без_вигаданого_ремінця(self):
        from ядро import під_день, річ
        from ядро.правила_речі import погода

        код = {"kind": "clogs", "heel_opening": "open"}
        пара = річ.читати({"id": "сабо", "слот": "взуття", "мітки_речі": self.пара(код), "запис": САБО})
        self.assertEqual(погода._сезон_і_будова(пара, під_день.День(погода="frost")),
                         ("не", "item_failed_weather_of_day"))
        self.assertEqual(пара.код["heel_back"].межі, ("open", "strap"))

    def test_відкритість_пяти_і_фіксація_окремі(self):
        from ядро import під_день, річ
        from ядро.правила_речі import погода

        мороз = під_день.День(погода="frost")
        for фіксація in ("closed", {НЕ_ПЕВНИЙ: ["closed", "strap"]}):
            with self.subTest(задник=фіксація):
                код = {"kind": "clogs", "heel_opening": "open", "heel_back": фіксація}
                пара = річ.читати({"id": "сабо", "слот": "взуття", "мітки_речі": self.пара(код), "запис": САБО})
                self.assertEqual(пара.код["heel_opening"].значення, "open")
                self.assertEqual(погода._сезон_і_будова(пара, мороз), ("не", "item_failed_weather_of_day"))

    def test_отвір_і_контур_носка_незалежні(self):
        факти = запис.факти(self.пара({"kind": "shoes", "toe_contour": "almond", "toe_opening": "open"}))
        self.assertEqual(факти["toe_opening"].значення, "open")
        self.assertEqual(факти["toe_contour"].значення, "almond")
        self.assertEqual(факти["toe_shape"].значення, "open")
        self.assertNotIn("toe_opening", запис.факти(self.пара({"kind": "shoes", "toe_contour": "round"})))

    def test_невідомий_відтінок_не_перетворює_оздобу_на_основу(self):
        основа = {"shade": "black", "share": 0.8}
        інший = {"shade": "unlisted", "share": 0.2}
        for палітра, очікую in (([основа, інший], [основа]), ([інший, основа], None)):
            self.assertEqual(запис.поле_факту("colour", палітра, "верх"), (очікую, None))


class СинонімиВиду(unittest.TestCase):
    """Назву виду, яку покриває один код того самого місця, читач зводить до коду (рішення 03.12 (10))."""

    def test_синонім_дає_код_виду_а_решта_назв_збій(self):
        for назва, код, місце in (("pumps", "shoes", "взуття"), ("ballet_flats", "shoes", "взуття"), ("jeans", "trousers", "низ"),
                                  ("shirt_dress", "dress", "сукня"), ("tote", "bag", "сумка"), ("shoulder_bag", "bag", "сумка"),
                                  # крок 6 #5657: назви з проходу каталогу; «легінси» — прізвисько штанів (`прізвисько`)
                                  ("pants", "trousers", "низ"), ("leggings", "trousers", "низ"), ("bomber_jacket", "outer_jacket", "верхній_шар"),
                                  ("trench_coat", "coat", "верхній_шар"), ("sundress", "dress", "сукня"), ("sweatshirt", "pullover", "верх")):
            self.assertEqual(запис.поле_запису("kind", назва, місце), (код, None), назва)
        for назва in ("necklace", "bottoms", "coat_jacket", "top_vest", "shirt_dress_placeholder"):
            значення, збій = запис.поле_запису("kind", назва, "верх")
            self.assertEqual((значення, збій is not None), (НЕВІДОМО, True), назва)

    def test_словник_синонімів_виду_веде_на_код_і_не_збігається_з_кодом(self):
        сп = запис.ПОЛЯ["kind"]["значення"]
        коди = {к for з in сп["за_місцем"].values() for к in з["коди"]}
        self.assertGreater(len(сп["синоніми"]), 15)
        for назва, код in сп["синоніми"].items():
            self.assertNotIn(назва, коди, назва)
            self.assertIn(код, коди, назва)
            self.assertEqual(len(запис.місця_виду(код)), 1, назва)  # код одного місця: синонім не гадає місце

    def test_кожен_вид_у_означеннях_vs_є_у_словнику(self):
        сп = запис.ПОЛЯ["kind"]["значення"]["за_місцем"]
        коди = {к for з in сп.values() for к in з["коди"]}
        for місце, з in сп.items():
            for код, текст in з["межі"].items():
                for названий in re.findall(r"vs ([a-z_]+)(?=[:;,]|$)", текст):
                    self.assertIn(названий, коди, f"{місце}/{код}: «vs {названий}»")


class СинонімиРеєстру(unittest.TestCase):
    """Назва «модифікатор_тон» зі слів реєстру, якої в ньому нема, читач зводить до блоку того самого тону (рішення
    03.12 (9)); решта назв — «невідомо» зі збоєм."""

    @staticmethod
    def колір(в):
        return запис.поле_запису("colour", в, "верх")

    def test_синонім_дає_код_блоку(self):
        for назва, блок in (("light_grayish_blue", "pale_blue"), ("very_dark_brown", "dark_brown"),
                            ("very_dark_reddish_brown", "dark_reddish_brown"), ("very_dark_blue", "dark_blue"),
                            ("very_dark_purplish_blue", "dark_purplish_blue")):
            значення, збій = self.колір([{"shade": назва, "share": 1}])
            self.assertEqual((значення, збій), ([{"shade": блок, "share": 1}], None), назва)

    def test_пара_без_синоніма_бо_модель_називає_нею_і_білі_й_сірі_речі_невідомо(self):
        значення, збій = self.колір([{"shade": "light_grayish_yellow", "share": 1}])
        self.assertEqual((значення, збій is not None), (НЕВІДОМО, True))

    def test_блок_реєстру_лишається_собою_а_форма_писання_не_тлумачиться(self):
        self.assertEqual(self.колір([{"shade": "dark_blue", "share": 1}])[0], [{"shade": "dark_blue", "share": 1}])
        self.assertIsNotNone(self.колір([{"shade": "Very Dark-Blue", "share": 1}])[1])  # п.12: слова читач не тлумачить
        self.assertEqual(запис.поле_запису("kind", "Shoulder-Bag", "сумка")[0], НЕВІДОМО)

    def test_два_синоніми_одного_блоку_чи_синонім_і_блок_зливаються_в_одну_частку(self):
        значення, збій = self.колір([{"shade": "light_grayish_blue", "share": 0.6}, {"shade": "pale_blue", "share": 0.3}])
        self.assertEqual((значення, збій), ([{"shade": "pale_blue", "share": 1}], None))

    def test_назва_поза_сіткою_невідомо_і_збій_названо(self):
        for назва in ("deep_grayish_blue", "greyish_blue", "very_dark_blue_placeholder", "very_dark_purplish_red_x", "shade"):
            значення, збій = self.колір([{"shade": назва, "share": 1}])
            self.assertEqual((значення, збій is not None), (НЕВІДОМО, True), назва)
            self.assertIn("поза словником", збій)

    def test_та_сама_назва_двічі_збій(self):
        self.assertIsNotNone(self.колір([{"shade": "light_grayish_blue", "share": 0.5},
                                         {"shade": "light_grayish_blue", "share": 0.5}])[1])

    def test_не_певний_і_форма_без_часток_зводять_синонім_так_само(self):
        значення, збій = self.колір({"uncertain": ["very_dark_blue", "dark_gray"]})
        self.assertEqual((значення, збій), ({НЕ_ПЕВНИЙ: ["dark_blue", "dark_gray"]}, None))
        self.assertEqual(self.колір(["very_dark_brown", "black"])[0], [{"shade": "dark_brown"}, {"shade": "black"}])

    def test_словник_синонімів_веде_лише_на_блок_того_самого_тону(self):
        блоки, мод = відтінки.ВІДТІНКИ, sorted(відтінки.МОДИФІКАТОРИ, key=len, reverse=True)

        def тон(код):
            for м in мод:
                if код.startswith(м + "_"):
                    return код[len(м) + 1:]
            return код
        self.assertGreater(len(відтінки.СИНОНІМИ), 150)
        for назва, блок in відтінки.СИНОНІМИ.items():
            self.assertNotIn(назва, блоки, назва)  # синонім — не код блоку
            self.assertIn(блок, блоки, назва)
            self.assertEqual(тон(назва), тон(блок), назва)  # той самий тон
            self.assertTrue(назва.startswith(tuple(м + "_" for м in мод)), назва)  # зі слів реєстру

    def test_список_кольору_в_зайвій_обгортці_читається_як_список(self):
        в = {"list": [{"shade": "pale_yellowish_pink", "share": 0.9}, {"shade": "yellowish_white", "share": 0.1}]}
        значення, збій = self.колір(в)
        self.assertEqual((значення, збій), ([{"shade": "pale_yellowish_pink", "share": 0.9},
                                             {"shade": "yellowish_white", "share": 0.1}], None))
        self.assertEqual(self.колір({"list": ["very_dark_brown", "black"]})[0], [{"shade": "dark_brown"}, {"shade": "black"}])
        self.assertIsNotNone(self.колір({"list": [], "x": 1})[1])  # інша обгортка — не список
        значення, збій = self.колір({"list": []})  # порожній список у обгортці — як порожній список: «невідомо» зі збоєм
        self.assertEqual((значення, збій is not None), (НЕВІДОМО, True))


class ІншіПоля(unittest.TestCase):
    """Три точні синоніми складу; назва замість об'єкта частин у деталях, оздобі й застібці (рішення 03.12 (12))."""

    def test_синоніми_складу_ведуть_на_код_і_лише_вони(self):
        ч = запис.ПОЛЯ["fiber"]["значення"]["частини"]["fiber"]
        self.assertEqual(ч["синоніми"], {"nylon": "polyamide", "spandex": "elastane", "tencel": "lyocell", "polyacrylic": "acrylic"})
        for назва, код in ч["синоніми"].items():
            self.assertNotIn(назва, ч["коди"])
            self.assertIn(код, ч["коди"])
        значення, збій = запис.поле_запису("fiber", [{"fiber": "nylon", "share": 80, "part": "shell"},
                                                       {"fiber": "spandex", "share": 20, "part": "shell"}], "верх")
        self.assertEqual((збій, [x["fiber"] for x in значення]), (None, ["polyamide", "elastane"]))
        self.assertEqual(запис.поле_запису("fiber", [{"fiber": "leather", "share": 100, "part": "shell"}], "верх")[0], НЕВІДОМО)

    def test_назва_замість_об_єкта_дає_запис_з_невідомими_частинами(self):
        for поле, назва in (("details", "pleats"), ("details", "piping"), ("fastening", "buttons")):
            головна = next(iter(запис.ПОЛЯ[поле]["значення"]["частини"]))
            значення, збій = запис.поле_запису(поле, [назва], "верх")
            self.assertIsNone(збій, (поле, збій))
            self.assertEqual(значення, [{головна: назва}], поле)
            self.assertEqual(запис.поле_запису(поле, назва, "верх")[1], None, поле)

    def test_слово_не_свого_поля_лишається_невідомо(self):
        for поле, назва in (("details", "ribbed"), ("fastening", "ankle")):
            значення, збій = запис.поле_запису(поле, [назва], "верх")
            self.assertEqual((значення, збій is not None), (НЕВІДОМО, True), поле)

    def test_назва_замість_об_єкта_лише_там_де_поле_це_дозволяє(self):
        значення, збій = запис.поле_запису("shop_measurements", ["chest"], "верх")
        self.assertEqual((значення, збій is not None), (НЕВІДОМО, True))
        self.assertTrue(all(запис.ПОЛЯ[п]["значення"].get("назва_замість_об'єкта") for п in ("details", "fastening")))


if __name__ == "__main__":
    unittest.main()
