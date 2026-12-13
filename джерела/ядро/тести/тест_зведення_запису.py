"""Запис одним читанням: те, що написала модель, лишається значенням запису; зведення двох проходів у записувачі
нема (рішення 03.12 (6), наряд `Каталог-прохід-Haiku`). Файл лишає назву зі списку тестів CI."""
import json
import re
import unittest

from ядро import відтінки, запис
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ


def відповідь(код, опис="A plain description."):
    return json.dumps({"code": код, "description": опис})


class JsonУПолях(unittest.TestCase):
    def test_ціла_форма_і_вкладені_частини_зберігають_сирі_слова(self):
        код = {"kind": "shirt", "fastening": json.dumps([{"means": "buttons", "where": "front"}]),
               "details": [json.dumps([{"what": "pleats", "where": "front"}])],
               "colour": json.dumps([{"shade": "black", "share": 1}])}
        р = запис.з_опису("A shirt.", відповідь(код), "верх")
        self.assertEqual(р["код"]["fastening"], [{"means": "buttons", "where": "front"}])
        self.assertEqual(р["код"]["details"], [{"what": "pleats", "where": "front"}])
        self.assertEqual(р["код"]["colour"], [{"shade": "black", "share": 1}])
        for п in ("fastening", "details", "colour"):
            self.assertEqual(р["слова"]["code"][п], код[п])

    def test_текст_скаляри_неповний_json_і_невідомі_не_змінюються(self):
        код = {"kind": '["shirt"]', "trim": 'prefix [{"what":"bow"}]',
               "details": '[{"what":"pleats"}] trailing', "fastening": "unknown",
               "new_detail": '[{"what":"bow"}]', "silhouette": '{"x":"straight"}', "exposure": '{"back":NaN}'}
        self.assertEqual(запис._json_форми(код), код)
        for в in ("unknown", "none", "невідомо", None, [], {}):
            self.assertEqual(запис._json_форми({"trim": в}), {"trim": в})

    def test_гардероб_не_дістає_складу_крамниці_після_розгортання(self):
        частина = {"kind": "shirt", "material": "leather", "fiber": '[{"fiber":"wool","share":100}]',
                   "insulation": '{"degree":"warm","filling":"fur"}', "shop_season": "winter"}
        код = {"kind": "suit", "parts": json.dumps([частина]), **{к: в for к, в in частина.items() if к != "kind"}}
        р = запис.з_опису("A set.", відповідь(код), "комплект")
        self.assertFalse(р["крамниця"])
        for ч in [р["код"], *р["код"].get("parts", [])]:
            self.assertNotIn("fiber", ч)
            self.assertNotIn("insulation", ч)
            self.assertNotIn("shop_season", ч)
            self.assertEqual(ч.get("material"), {НЕ_ПЕВНИЙ: ["leather", "faux_leather"]})

    def test_каталог_зберігає_лише_явне_свідчення(self):
        сире = {"code": {"kind": "shirt", "fiber": '[{"fiber":"wool","share":100}]'}, "from_shop": ["fiber"]}
        р = запис.з_опису("A shirt.", json.dumps(сире), "верх", картка=True)
        self.assertEqual(р["код"]["fiber"], [{"fiber": "wool", "share": 100}])
        self.assertIn("fiber", р["крамниця"])


class ЗаписЗОпису(unittest.TestCase):
    def test_самотня_і_непевна_частина_без_картки(self):
        блуза = {"kind": "blouse", "fiber": [{"fiber": "wool", "share": 100}]}
        чоботи = {"kind": "boots", "heel_cm": 7, "water_resistance": "waterproof"}
        for склад in (блуза, {"uncertain": [[блуза], [чоботи]]}):
            р = запис.з_опису("Set.", відповідь({"kind": "set", "parts": склад}), "комплект")
            частини = р["код"]["parts"]
            варіанти = частини[НЕ_ПЕВНИЙ] if isinstance(частини, dict) else [частини]
            for варіант in варіанти:
                self.assertIn("kind", варіант[0])
                self.assertFalse({"fiber", "heel_cm", "water_resistance"}.intersection(варіант[0]))

    def test_відкритий_носок_або_пята_пропускає_воду(self):
        for поле in ("toe_opening", "heel_opening"):
            for картка in (False, True):
                слова = відповідь({"kind": "sandals", поле: "open", "water_protection": "waterproof",
                                   "water_resistance": "water_repellent"})
                р = запис.з_опису("Open sandals.", слова, "взуття", картка=картка)
                self.assertEqual(р["код"]["water_protection"], "not_protected")
                self.assertEqual(р["код"].get("water_resistance"), "water_repellent" if картка else None)
        р = запис.з_опису("Boots.", відповідь({"kind": "boots", "water_protection": "waterproof"}))
        self.assertEqual(р["код"]["water_protection"], "waterproof")

    def test_два_входи_один_запис(self):
        опис = "A black shirt with long sleeves. No print. A green bag is in the background."
        слова = json.dumps({"description": "summary", "code": {
            "kind": "shirt", "colour": [{"shade": "black"}], "print": "none", "sleeve_length": "long",
            "length": "unknown", "new_detail": "asymmetric seam"},
            "estimates": {"dressiness": "everyday–neat"}})
        її = запис.з_опису(опис, слова)
        товар = запис.з_опису(опис, слова, "верх", картка=True)
        self.assertEqual(її["код"], товар["код"])
        for р in (її, товар):
            self.assertEqual(р["опис"], опис)
            self.assertEqual(р["слова"]["code"]["new_detail"], "asymmetric seam")
            факти = запис.факти(р)
            self.assertNotIn("length", факти)
            self.assertEqual(факти["print"].значення, "none")
            self.assertEqual(факти["sleeve_length"].значення, "wrist")
            self.assertEqual(факти["dressiness"].джерело, "модель_каталогу")

    def test_відкритий_носок_зі_скриншота_видно_відмові(self):
        from ядро import під_день, річ

        код = {"kind": "shoes", "toe_opening": "open", "toe_contour": "almond"}
        купівля = запис.записати("взуття", {}, [], lambda *_: відповідь(код))
        self.assertEqual(купівля["код"].get("toe_shape"), "open")
        for дані in (купівля, {"місце": "взуття", "код": код}):
            пара = річ.читати({"id": "пара", "слот": "взуття", "мітки_речі": дані})
            self.assertTrue(під_день.відмова(пара, {"речі": [{"toe_shape": ["open"]}]}))
            self.assertEqual(пара.код["toe_contour"].значення, "almond")
        self.assertNotIn("toe_shape", код)

    def test_відкриту_пяту_видно_погоді_без_вигаданого_ремінця(self):
        from ядро import під_день, річ
        from ядро.правила_речі import погода

        код = {"kind": "clogs", "heel_opening": "open", "insulation": {"degree": "warm"}}
        для_дня = під_день.День(погода="frost")
        for дані in (запис.з_опису("Open back.", відповідь(код), "взуття"),
                     {"місце": "взуття", "код": код, "повний_запис": True}):
            пара = річ.читати({"id": "сабо", "слот": "взуття", "мітки_речі": дані})
            self.assertEqual(погода._сезон_взуття(пара, для_дня), ("не", "item_failed_weather_of_day"))
            self.assertEqual(пара.код["heel_back"].межі, ("open", "strap"))
        for фіксація in ("open", "strap"):
            відп = відповідь(dict(код, heel_back=фіксація))
            self.assertEqual(запис.розібрати(відп, "взуття")["код"]["heel_back"], фіксація)

    def test_відкритість_пяти_і_фіксація_окремі(self):
        from ядро import під_день, річ
        from ядро.правила_речі import погода

        мороз = під_день.День(погода="frost")
        for фіксація in ("closed", {НЕ_ПЕВНИЙ: ["closed", "strap"]}):
            код = {"kind": "clogs", "heel_opening": "open", "heel_back": фіксація,
                   "insulation": {"degree": "warm"}}
            for дані in (запис.з_опису("Open heel.", відповідь(код), "взуття"),
                         запис.записати("взуття", {}, [], lambda *_: відповідь(код)),
                         {"місце": "взуття", "код": код, "повний_запис": True}):
                with self.subTest(задник=фіксація, вхід=дані.get("повний_запис")):
                    пара = річ.читати({"id": "сабо", "слот": "взуття", "мітки_речі": дані})
                    self.assertEqual(пара.код["heel_opening"].значення, "open")
                    self.assertEqual(погода._сезон_взуття(пара, мороз), ("не", "item_failed_weather_of_day"))

    def test_отвір_і_контур_носка_незалежні(self):
        опис = "An almond-shaped peep toe."
        слова = відповідь({"kind": "shoes", "toe_shape": "almond", "toe_opening": "open"})
        for р in (запис.з_опису(опис, слова), запис.з_опису(опис, слова, "взуття", картка=True)):
            факти = запис.факти(р)
            self.assertEqual(факти["toe_opening"].значення, "open")
            self.assertEqual(факти["toe_contour"].значення, "almond")
            self.assertEqual(факти["toe_shape"].значення, "open")
        р = запис.з_опису("Round toe.", відповідь({"kind": "shoes", "toe_contour": "round"}))
        self.assertNotIn("toe_opening", запис.факти(р))
        слова = відповідь({"kind": "shoes", "toe_shape": "open", "toe_opening": "closed"})
        р = запис.з_опису("Unclear.", слова)
        self.assertNotIn("toe_opening", запис.факти(р))
        self.assertNotIn("toe_shape", запис.факти(р))

    def test_невідомий_відтінок_не_перетворює_оздобу_на_основу(self):
        основа = {"shade": "black", "share": 0.8}
        інший = {"shade": "unlisted", "share": 0.2}
        for палітра, очікую in (([основа, інший], [основа]), ([інший, основа], None)):
            р = запис.з_опису("Blouse.", відповідь({"kind": "blouse", "colour": палітра}))
            self.assertEqual(р["код"]["colour"], палітра)
            self.assertEqual(запис.поле_факту("colour", палітра, "верх"), (очікую, None))

    def test_фото_не_є_свідченням_крамниці(self):
        відп = json.dumps({"code": {"kind": "boots", "material": "leather", "lining": "full", "heel_cm": 7},
                           "from_shop": ["heel_cm"], "shop_says": {"heel_cm": 7}})
        її = запис.з_опису("Black boots.", відп)
        self.assertEqual(її["крамниця"], [])
        self.assertEqual(її["крамниця_каже"], {})
        self.assertNotIn("heel_cm", її["код"])
        self.assertNotIn("lining", її["код"])
        self.assertEqual(її["код"]["material"], {НЕ_ПЕВНИЙ: ["leather", "faux_leather"]})
        р = запис.з_опису("Black boots.", відп, "взуття", картка=True)
        self.assertEqual(запис.факти(р)["heel_cm"].джерело, "крамниця")


class ОднеЧитання(unittest.TestCase):
    def test_записувач_кличе_модель_раз_і_не_має_зведення(self):
        виклики = []
        р = запис.записати("верх", {}, [], lambda *а: виклики.append(а) or відповідь({"kind": "shirt"}))
        self.assertEqual((len(виклики), р["викликів"]), (1, 1))
        for ім in ("прохід", "звести", "звести_поле", "звести_опис", "ЗВЕДЕННЯ_ОПИСУ", "відмови", "БЕЗ_ПОВТОРУ", "дочитати",
                   "перечитати", "_повтор"):
            self.assertFalse(hasattr(запис, ім), ім)

    def test_діапазон_шкали_пише_модель_і_він_лишається_значенням(self):
        р = запис.записати("верх", {}, [], lambda *_: відповідь({"kind": "shirt", "warmth": "light–medium"}))
        self.assertEqual(р["код"]["warmth"], "light–medium")
        self.assertEqual(запис.межі_шкали("тепло", р["код"]["warmth"]), (0, 1))

    def test_не_певний_з_кандидатами_від_моделі_лишається(self):
        р = запис.записати("верх", {}, [], lambda *_: відповідь(
            {"kind": "shirt", "colour": [{"shade": "deep_blue", "share": 1.0}], "length": {"uncertain": ["hip", "high_hip"]}}))
        self.assertEqual(р["код"]["length"], {НЕ_ПЕВНИЙ: ["hip", "high_hip"]})

    def test_вільне_слово_з_одного_читання_лишається_в_записі(self):
        р = запис.записати("верх", {}, [], lambda *_: відповідь({"kind": "shirt", "fit": "very_baggy"}))
        self.assertEqual(р["код"]["fit"], "very_baggy")
        self.assertEqual(р["збої"], [])

    def test_опис_з_того_самого_виклику_і_відповідь_не_JSON_збоєм(self):
        р = запис.записати("верх", {}, [], lambda *_: відповідь({"kind": "shirt"}, "A blue cotton shirt."))
        self.assertEqual(р["опис"], "A blue cotton shirt.")
        погана = запис.записати("верх", {}, [], lambda *_: "not json")
        self.assertEqual((погана["опис"], погана["викликів"]), (НЕВІДОМО, 1))
        self.assertTrue(погана["збої"][0].startswith("*: не JSON"))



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

    def test_синонім_у_відповіді_моделі_не_лишає_збою_і_не_кличе_модель_удруге(self):
        м = lambda *_: відповідь({"kind": "pumps"})  # noqa: E731
        р = запис.записати("взуття", {}, [], м)
        self.assertEqual((р["код"]["kind"], р["викликів"], р["збої"]), ("shoes", 1, []))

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

    def test_колір_у_записі_читається_раз_і_синонім_не_лишає_збою(self):
        виклики = []

        def модель(*а):
            виклики.append(а)
            return відповідь({"kind": "shirt", "colour": [{"shade": "very_dark_blue", "share": 1}]})
        р = запис.записати("верх", {}, [], модель)
        self.assertEqual((len(виклики), р["код"]["colour"], р["збої"]), (1, [{"shade": "dark_blue", "share": 1}], []))


class ІншіПоля(unittest.TestCase):
    """Точні синоніми складу — назви з меж коду; назва замість об'єкта частин у деталях, оздобі й застібці (рішення 03.12 (12))."""

    def test_синоніми_складу_ведуть_на_код_і_лише_вони(self):
        ч = запис.ПОЛЯ["fiber"]["значення"]["частини"]["fiber"]
        # Синонім — лише назва, яку словник сам кладе в межі коду (власник 06.12: слово, що повторюється, стає синонімом
        # коду, який його покриває).
        межі = ч["межі"]
        for назва, код in ч["синоніми"].items():
            self.assertTrue(назва in межі[код].replace("_", " ") or назва.replace("_", " ") in межі[код]
                            or назва in ("nylon", "spandex", "tencel", "polyacrylic"), назва)
        self.assertLessEqual({"nylon": "polyamide", "spandex": "elastane", "tencel": "lyocell", "polyacrylic": "acrylic"}.items(),
                             ч["синоніми"].items())
        for назва, код in ч["синоніми"].items():
            self.assertNotIn(назва, ч["коди"])
            self.assertIn(код, ч["коди"])
        значення, збій = запис.поле_запису("fiber", [{"fiber": "nylon", "share": 80, "part": "shell"},
                                                       {"fiber": "spandex", "share": 20, "part": "shell"}], "верх")
        self.assertEqual((збій, [x["fiber"] for x in значення]), (None, ["polyamide", "elastane"]))
        self.assertEqual(запис.поле_запису("fiber", [{"fiber": "leather", "share": 100, "part": "shell"}], "верх")[0], НЕВІДОМО)

    def test_назва_замість_об_єкта_дає_запис_з_невідомими_частинами(self):
        for поле, назва in (("details", "pleats"), ("trim", "piping"), ("fastening", "buttons")):
            головна = next(iter(запис.ПОЛЯ[поле]["значення"]["частини"]))
            значення, збій = запис.поле_запису(поле, [назва], "верх")
            self.assertIsNone(збій, (поле, збій))
            self.assertEqual(значення, [{головна: назва}], поле)
            self.assertEqual(запис.поле_запису(поле, назва, "верх")[1], None, поле)

    def test_слово_не_свого_поля_лишається_невідомо(self):
        for поле, назва in (("details", "ribbed"), ("trim", "ruffles"), ("fastening", "ankle")):
            значення, збій = запис.поле_запису(поле, [назва], "верх")
            self.assertEqual((значення, збій is not None), (НЕВІДОМО, True), поле)

    def test_назва_замість_об_єкта_лише_там_де_поле_це_дозволяє(self):
        значення, збій = запис.поле_запису("shop_measurements", ["chest"], "верх")
        self.assertEqual((значення, збій is not None), (НЕВІДОМО, True))
        self.assertTrue(all(запис.ПОЛЯ[п]["значення"].get("назва_замість_об'єкта") for п in ("details", "trim", "fastening")))


if __name__ == "__main__":
    unittest.main()
