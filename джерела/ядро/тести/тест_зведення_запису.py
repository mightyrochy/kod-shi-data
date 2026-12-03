"""Запис одним читанням: те, що написала модель, лишається значенням запису; зведення двох проходів у записувачі
нема (рішення 03.12 (6), наряд `Каталог-прохід-Haiku`). Файл лишає назву зі списку тестів CI."""
import json
import re
import unittest

from ядро import відтінки, запис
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


СИНІЙ = [{"shade": "deep_grayish_blue"}]  # у сітці реєстру й синонімів нема: колір не повторюють


class СинонімиВиду(unittest.TestCase):
    """Назву виду, яку покриває один код того самого місця, читач зводить до коду (рішення 03.12 (10))."""

    def test_синонім_дає_код_виду_а_решта_назв_збій(self):
        for назва, код, місце in (("pumps", "shoes", "взуття"), ("ballet_flats", "shoes", "взуття"), ("jeans", "trousers", "низ"),
                                  ("shirt_dress", "dress", "сукня"), ("tote", "bag", "сумка"), ("Shoulder-Bag", "bag", "сумка")):
            self.assertEqual(запис.поле_запису("kind", назва, місце), (код, None), назва)
        for назва in ("necklace", "leggings", "coat_jacket", "top_vest", "shirt_dress_placeholder"):
            значення, збій = запис.поле_запису("kind", назва, "верх")
            self.assertEqual((значення, збій is not None), (НЕВІДОМО, True), назва)

    def test_вид_без_повтору_а_синонім_у_записі_не_лишає_збою(self):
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


class ПеречитатиПоле(unittest.TestCase):
    """Поле перечитується одним викликом, решта запису лишається (рішення 03.12 (9), (10))."""

    @staticmethod
    def готовий():
        р = запис._скласти("верх", запис.розібрати(відповідь(
            {"kind": "shirt", "fit": "regular", "colour": [{"shade": "deep_grayish_blue"}]}, "A shirt."), "верх"), 1)
        р.update({"картка": "abc", "фото_шт": 2})
        return р

    def test_прийняте_значення_міняє_лише_поле_і_знімає_його_збій(self):
        до = self.готовий()
        self.assertTrue(any(з.startswith("colour") for з in до["збої"]))
        виклики = []

        def модель(системний, текст, фото):
            виклики.append((системний, текст))
            return відповідь({"colour": [{"shade": "very_dark_blue", "share": 1}], "fit": "oversized"})
        після = запис.перечитати(до, "colour", {}, [], модель)
        self.assertEqual(після["код"]["colour"], [{"shade": "dark_blue", "share": 1}])
        self.assertFalse(any(з.startswith("colour") for з in після["збої"]), після["збої"])
        self.assertEqual((після["код"]["fit"], після["опис"], після["картка"], після["викликів"]), ("regular", "A shirt.", "abc", 2))
        self.assertEqual(len(виклики), 1)
        self.assertEqual(виклики[0][0], запис.підказка("верх"))  # той самий системний запит
        self.assertIn("answer only the field colour", виклики[0][1])
        self.assertNotIn("deep_grayish_blue", виклики[0][1])  # попереднє значення моделі не підказується

    def test_відмова_читача_чи_не_JSON_лишають_запис_і_дописують_збій(self):
        до = self.готовий()
        for відп in (відповідь({"colour": [{"shade": "deep_grayish_blue"}]}), "not json", відповідь({"fit": "relaxed"})):
            після = запис.перечитати(до, "colour", {}, [], lambda *_, в=відп: в)
            self.assertEqual(після["код"].get("colour", НЕВІДОМО), до["код"].get("colour", НЕВІДОМО))
            self.assertTrue(any("перечитування" in з for з in після["збої"]), після["збої"])
            self.assertEqual(після["код"]["fit"], "regular")


class СинонімиРеєстру(unittest.TestCase):
    """Назва «модифікатор_тон» зі слів реєстру, якої в ньому нема, читач зводить до блоку того самого тону (рішення
    03.12 (9)); решта назв — «невідомо» зі збоєм."""

    @staticmethod
    def колір(в):
        return запис.поле_запису("colour", в, "верх")

    def test_синонім_дає_код_блоку(self):
        for назва, блок in (("light_grayish_blue", "pale_blue"), ("very_dark_brown", "dark_brown"),
                            ("very_dark_reddish_brown", "dark_reddish_brown"), ("very_dark_blue", "dark_blue"),
                            ("very_dark_purplish_blue", "dark_purplish_blue"), ("light_grayish_yellow", "pale_yellow")):
            значення, збій = self.колір([{"shade": назва, "share": 1}])
            self.assertEqual((значення, збій), ([{"shade": блок, "share": 1}], None), назва)

    def test_блок_реєстру_лишається_собою_а_форма_назви_не_міняє_змісту(self):
        self.assertEqual(self.колір([{"shade": "dark_blue", "share": 1}])[0], [{"shade": "dark_blue", "share": 1}])
        self.assertEqual(self.колір([{"shade": "Very Dark-Blue", "share": 1}])[0], [{"shade": "dark_blue", "share": 1}])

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

    def test_запит_кольору_дозволяє_назву_зі_слів_реєстру_і_не_велить_брати_найближчий(self):
        текст = запис.підказка("верх")
        self.assertIn("<modifier>_<tone>", текст)
        self.assertIn("very_dark", текст)
        self.assertNotIn("nearest listed one", текст)


class ПовторНаВідмову(unittest.TestCase):
    """Поле, в якому читач відмовив через значення поза переліком, модель називає ще раз (рішення 03.12 (8)); колір —
    ні (рішення 03.12 (9))."""

    @staticmethod
    def модель(*відповіді):
        виклики = []

        def м(системний, текст, фото):
            виклики.append(текст)
            return відповіді[min(len(виклики), len(відповіді)) - 1]
        м.виклики = виклики
        return м

    def test_запит_повтору_називає_поле_відкинуте_значення_і_причину(self):
        м = self.модель(відповідь({"kind": "shirt", "fit": "very_baggy"}), відповідь({"fit": "oversized"}))
        запис.записати("верх", {}, [], м)
        self.assertEqual(len(м.виклики), 2)
        for слово in ("=== CORRECTION ===", "- fit:", "very_baggy", "not one of the codes listed"):
            self.assertIn(слово, м.виклики[1])
        self.assertTrue(м.виклики[1].startswith(м.виклики[0]))  # та сама річ: слова крамниці й кадри ті самі

    def test_повтор_із_кодом_переліку_дає_поле_а_решта_запису_та_сама(self):
        перше = відповідь({"kind": "shirt", "fit": "very_baggy", "warmth": "light"}, "A shirt.")
        до = запис.записати("верх", {}, [], self.модель(перше))
        м = self.модель(перше, відповідь({"fit": "oversized", "warmth": "heavy"}))
        після = запис.записати("верх", {}, [], м)
        self.assertEqual(після["код"]["fit"], "oversized")
        self.assertEqual((після["викликів"], після["опис"]), (2, "A shirt."))
        self.assertFalse(any(з.startswith("fit") for з in після["збої"]), після["збої"])
        self.assertEqual({п: в for п, в in після["код"].items() if п != "fit"},
                         {п: в for п, в in до["код"].items() if п != "fit"})  # warmth у повторі не просили — не береться

    def test_повтор_знову_поза_переліком_лишає_невідомо_і_збій(self):
        м = self.модель(відповідь({"kind": "shirt", "fit": "very_baggy"}), відповідь({"fit": "very_loose"}))
        р = запис.записати("верх", {}, [], м)
        self.assertEqual((len(м.виклики), р["код"].get("fit", НЕВІДОМО), р["викликів"]), (2, НЕВІДОМО, 2))
        self.assertTrue(any(з.startswith("fit: повтор") for з in р["збої"]), р["збої"])

    def test_повтору_нема_там_де_модель_сама_сказала_невідомо_чи_читач_відкинув_не_значення(self):
        for код in ({"kind": "shirt", "fit": "unknown"}, {"kind": "shirt", "details": [{"what": "unknown"}]},
                    {"kind": "shirt", "fit": []}):
            м = self.модель(відповідь(код))
            запис.записати("верх", {}, [], м)
            self.assertEqual(len(м.виклики), 1, код)

    def test_колір_поза_реєстром_повтору_не_має(self):
        м = self.модель(відповідь({"kind": "shirt", "colour": СИНІЙ}), відповідь({"colour": [{"shade": "deep_blue"}]}))
        р = запис.записати("верх", {}, [], м)
        self.assertEqual((len(м.виклики), р["код"].get("colour", НЕВІДОМО), р["викликів"]), (1, НЕВІДОМО, 1))
        self.assertTrue(any(з.startswith("colour") for з in р["збої"]), р["збої"])
        self.assertEqual(запис.відмови(р["збої"]), {})

    def test_вид_поза_переліком_повтору_не_має(self):
        м = self.модель(відповідь({"kind": "necklace"}), відповідь({"kind": "chain"}))
        р = запис.записати("кольє", {}, [], м)
        self.assertEqual((len(м.виклики), р["код"].get("kind", НЕВІДОМО)), (1, НЕВІДОМО))
        self.assertEqual(запис.відмови(р["збої"]), {})

    def test_відмова_кольору_не_заважає_повтору_іншого_поля(self):
        м = self.модель(відповідь({"kind": "shirt", "colour": СИНІЙ, "fit": "very_baggy"}), відповідь({"fit": "relaxed"}))
        р = запис.записати("верх", {}, [], м)
        self.assertEqual((len(м.виклики), р["код"]["fit"]), (2, "relaxed"))
        self.assertNotIn("colour:", м.виклики[1].split("=== CORRECTION ===")[1].split("Your previous")[1].split("Look at")[0])
        self.assertTrue(any(з.startswith("colour") for з in р["збої"]))

    def test_повтор_не_JSON_лишає_відкинуте_невідомим_і_не_тягне_третій_виклик(self):
        м = self.модель(відповідь({"kind": "shirt", "fit": "very_baggy"}), "not json")
        р = запис.записати("верх", {}, [], м)
        self.assertEqual((len(м.виклики), р["код"].get("fit", НЕВІДОМО)), (2, НЕВІДОМО))

    def test_дочитати_міняє_лише_відкинуті_поля_готового_запису(self):
        готовий = запис._скласти("верх", запис.розібрати(відповідь(
            {"kind": "shirt", "fit": "very_baggy", "warmth": "light"}, "A shirt."), "верх"), 1)
        м = self.модель(відповідь({"fit": "oversized"}))
        після = запис.дочитати(готовий, {}, [], м)
        self.assertEqual((len(м.виклики), після["викликів"], після["опис"]), (1, готовий["викликів"] + 1, "A shirt."))
        self.assertEqual(після["код"]["fit"], "oversized")
        self.assertEqual(після["код"]["warmth"], готовий["код"]["warmth"])
        self.assertFalse(any(з.startswith("fit") for з in після["збої"]), після["збої"])
        self.assertIs(запис.дочитати(після, {}, [], м), після)  # нема що повторювати — виклику й змін нема
        self.assertEqual(len(м.виклики), 1)

    def test_дочитати_зберігає_метадані_проходу(self):
        готовий = запис._скласти("верх", запис.розібрати(відповідь({"kind": "shirt", "fit": "very_baggy"}), "верх"), 1)
        готовий.update({"картка": "abc", "фото_шт": 2, "модель": "m", "дата": "2026-12-03"})
        після = запис.дочитати(готовий, {}, [], self.модель(відповідь({"fit": "oversized"})))
        self.assertEqual(після["код"]["fit"], "oversized")
        self.assertEqual({к: після[к] for к in ("картка", "фото_шт", "модель", "дата")},
                         {"картка": "abc", "фото_шт": 2, "модель": "m", "дата": "2026-12-03"})

    def test_відмова_самого_повтору_удруге_не_повторюється(self):
        р = запис.записати("верх", {}, [], self.модель(відповідь({"kind": "shirt", "fit": "very_baggy"})))
        м = self.модель(відповідь({"fit": "oversized"}))
        self.assertIs(запис.дочитати(р, {}, [], м), р)
        self.assertEqual(len(м.виклики), 0)


if __name__ == "__main__":
    unittest.main()
