"""K-PAL-17, т6 §3.6a: яких ролей її палітри нема в «Моїх речах» і що з наявного носити біля обличчя."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import готові_палітри, ситуація as ситуація_м  # noqa: E402
from ядро.питання_речі import РЕДАКЦІЯ  # noqa: E402
from ядро.тести.записи_проб import барва  # noqa: E402
from ядро.шафа_і_палітра import звірити  # noqa: E402

ДЕНЬ = ситуація_м.порожня("2026-12-22")
# Світла шкіра, золотаве волосся, блакитні очі, м'яка ясність; метал — золото.
МʼЯКА = {"колір": {"шкіра": ["#e2b898"], "волосся": ["#c0a070"], "очі": "#7090a0", "колір_очей": "blue", "колорит": {
    "поля": {"hair_grey": "none", "skin_depth": "light", "skin_undertone": "warm", "hair_depth": "light", "hair_tone": "golden",
             "eye_family": "blue", "eye_depth": "light", "clarity": "soft"}, "невідомо": {}, "слово": []}},
    "драп": {"метал": "золото"}}


МІСЦЯ = {"top": ("top", "shirt"), "bottom": ("bottom", "trousers"), "dress": ("dress", "dress"),
         "coat": ("outer layer", "coat"), "shoes": ("shoes", "pumps")}


def _зі_записом(рядок, рядки):
    """Рядок «Моїх речей» із записом за таблицею."""
    return {**рядок, "запис": {"id": рядок["name"], "record": {"редакція": РЕДАКЦІЯ, "рядки": рядки}}}


def _річ(назва, місце, *відтінки, вид=None, слово=None, барви=None):
    """Рядок «Моїх речей»; `відтінки` — блоки її кольорів (перший основний, другий помітний), `барви` — готові рядки
    кольору. Без кольору запису нема."""
    рядок = {"name": назва, "slot": місце, "hue": слово}
    барви = барви or "".join(барва(код, скільки="main" if not н else "noticeable") for н, код in enumerate(відтінки))
    if not барви:
        return рядок
    місце_запису, звичний = МІСЦЯ[місце]
    return _зі_записом(рядок, f"place {місце_запису} | kind {вид or звичний}\n{барви}")


def _ролі(факт, ключ="roles_missing"):
    return {р["role"] for р in факт.get(ключ, ())}


class Ролі(unittest.TestCase):
    def test_нестача_і_заповнене(self):
        факт = звірити([_річ("Штани", "bottom", "grayish_yellow"), _річ("Блуза", "top", "pale_blue")], МʼЯКА, ДЕНЬ)
        self.assertLessEqual({"base", "accent"}, set(факт["roles_filled"]))
        self.assertIn("white", _ролі(факт))
        повний = звірити([_річ("Штани", "bottom", "grayish_yellow"), _річ("Молочна", "top", "yellowish_white")], МʼЯКА, ДЕНЬ)
        self.assertIn("white", повний["roles_filled"])

    def test_колір_речі_із_запису_за_таблицею(self):
        """Роль закриває колір самої речі, а не її оздоби."""
        def річ(де, скільки):
            return _річ("Блуза", "top", барви=f"c {де}, {скільки}, off-white, white, very light, , warm: колір\n",
                        вид="blouse")

        self.assertNotIn("Блуза", звірити([річ("base", "main")], МʼЯКА, ДЕНЬ).get("colour_not_known", ()))
        факт = звірити([_річ("Штани", "bottom", "grayish_yellow"), річ("base", "main")], МʼЯКА, ДЕНЬ)
        self.assertNotIn("white", _ролі(факт))

    def test_її_білий_саме_її(self):
        """K-PC-01: теплій — молочний; оптично-біла сорочка її білого не закриває."""
        self.assertIn("white", _ролі(звірити([_річ("Біла", "top", "white")], МʼЯКА, ДЕНЬ)))

    def test_основу_тримає_велика_поверхня(self):
        self.assertIn("base", _ролі(звірити([_річ("Туфлі", "shoes", "grayish_yellow")], МʼЯКА, ДЕНЬ)))

    def test_узята_палітра_замість_готових(self):
        готова = готові_палітри.для_неї(МʼЯКА, ДЕНЬ)["готові"][0]["вибір"]
        база = готова["база"]
        яскравий = готові_палітри.ВІДТІНКИ[готова["акцент"]]["uk"]
        for автор in ("her", "conversation", "stylist"):
            взяла = {"палітра": {**{к: в for к, в in готова.items() if к != "база"}, "вибір_кольору": {
                "база": база, "база_hex": готові_палітри.ВІДТІНКИ[база]["hex"], "обрала": {"base": автор}}}}
            факт = звірити([_річ("Червона", "top", "vivid_red")], {**МʼЯКА, **взяла}, ДЕНЬ)
            акцент, = (р["colours"] for р in факт["roles_missing"] if р["role"] == "accent")
            with self.subTest(автор=автор):
                if автор == "stylist":
                    self.assertGreater(len(акцент), 1, "вибір стилістки не її: лишаються всі готові")
                else:
                    self.assertEqual(акцент, [яскравий])


class БіляОбличчя(unittest.TestCase):
    def test_місце_кольору(self):
        шафа = [_річ("Блакитна блуза", "top", "pale_blue"), _річ("Коралова блуза", "top", "vivid_yellowish_pink"),
                _річ("Зелені штани", "bottom", "deep_green"), _річ("Чорна сорочка", "top", "black")]
        факт = звірити(шафа, МʼЯКА, ДЕНЬ)
        self.assertEqual((факт["near_face"], факт["outside_near_face"], факт["away_from_face"]),
                         (["Блакитна блуза"], ["Коралова блуза", "Чорна сорочка"], ["Зелені штани"]),
                         "світлі очі й близькі світлотою риси чорного не тримають")

    def test_темна_заміна_не_її_колір_біля_обличчя(self):
        """Чорне світлій м'якій не її (K-PAL-01): його нема й у замінах, а біля обличчя воно не «відомо, що їй»."""
        сіроока = {**МʼЯКА, "колір": {**МʼЯКА["колір"], "колір_очей": "gray", "колорит": {
            **МʼЯКА["колір"]["колорит"], "поля": {**МʼЯКА["колір"]["колорит"]["поля"], "eye_family": "gray"}}}}
        заміни = {к for п in готові_палітри.для_неї(сіроока, ДЕНЬ)["готові"] for ряд in п["заміни"].values() for к in ряд}
        факт = звірити([_річ("Чорна", "top", "black"), _річ("Чорнувата", "top", "brownish_black")], сіроока, ДЕНЬ)
        self.assertTrue(заміни)
        self.assertNotIn("black", заміни)
        self.assertNotIn("near_face", факт)

    def test_без_відтінку_каже_те_що_знаємо(self):
        """R-CHEV-04: чорне, яке її обличчя тримає, — біля нього; нейтраль поза палітрою — проти світлоти її шкіри, а з
        відтінком — ще й проти її боку тепла (K-COL-06)."""
        поля = {**МʼЯКА["колір"]["колорит"]["поля"], "hair_depth": "very_deep", "eye_family": "brown", "eye_depth": "deep"}
        темноока = {**МʼЯКА, "колір": {**МʼЯКА["колір"], "колір_очей": "brown",
                                       "колорит": {**МʼЯКА["колір"]["колорит"], "поля": поля}}}
        self.assertIn("Чорна", звірити([_річ("Чорна", "top", "black")], темноока, ДЕНЬ)["near_face"])
        факт = звірити([_річ("Світлий беж", "top", "yellowish_gray"), _річ("Графітова", "top", "dark_gray"),
                        _річ("Бурувата", "top", "grayish_brown")], МʼЯКА, ДЕНЬ)
        self.assertEqual((факт["near_face"], факт["neutral_near_face"]), (["Світлий беж"], {
            "darker than her skin": ["Графітова"], "warm like her, darker than her skin": ["Бурувата"]}),
                         "світлий беж — колір її палітри")
        self.assertNotIn("near_face_not_known", факт)
        for метал, слова in (({"метал": "срібло"}, "warm, not her side, "), ({}, "warm, ")):
            факт = звірити([_річ("Бурувата", "top", "grayish_brown")], {**МʼЯКА, "драп": метал}, ДЕНЬ)
            self.assertEqual(факт["neutral_near_face"], {f"{слова}darker than her skin": ["Бурувата"]}, метал)

    def test_багатобарвну_судить_колір_біля_шиї(self):
        """R-COL-10: чорна сукня з блакитним верхом і блакитна з кораловим — за верхом, а не за рештою."""
        def сукня(назва, тулуб, шия):
            return _річ(назва, "dress", барви=барва(тулуб) + барва(шия, "collar", "noticeable"))

        факт = звірити([сукня("Блакитний верх", "black", "pale_blue"), сукня("Кораловий верх", "pale_blue", "vivid_yellowish_pink")],
                       МʼЯКА, ДЕНЬ)
        self.assertEqual((факт["near_face"], факт["outside_near_face"]), (["Блакитний верх"], ["Кораловий верх"]))


class НеЗнаємо(unittest.TestCase):
    def test_шафи_не_прочитано(self):
        for шафа in (None, []):
            self.assertEqual(звірити(шафа, МʼЯКА, ДЕНЬ), {"not_known": ["her_clothes"]})

    def test_її_палітри_нема(self):
        факт = звірити([_річ("Блуза", "top", "pale_blue")], {}, ДЕНЬ)
        self.assertEqual(факт, {"not_known": ["her_palette", "her_colours_by_the_face"]})

    def test_річ_без_кольору_названо(self):
        шафа = [_річ("Сорочка", "top"), {"name": "Лише назва", "slot": "other", "hue": None}]
        факт = звірити(шафа, МʼЯКА, ДЕНЬ)
        self.assertEqual(факт["colour_not_known"], ["Сорочка", "Лише назва"])
        self.assertNotIn("roles_missing", факт, "кольору не знаємо в жодної — ролі непевні, а не відсутні")
        self.assertIn("base", _ролі(факт, "roles_unclear"))

    def test_її_слово_про_колір(self):
        """Запису нема, а вона назвала колір: річ не «без кольору», а роль, яку слово може нести, — непевна."""
        факт = звірити([_річ("Сорочка", "top", слово="білий")], МʼЯКА, ДЕНЬ)
        self.assertNotIn("colour_not_known", факт)
        self.assertIn("white", _ролі(факт, "roles_unclear"))

    def test_давній_запис(self):
        """Доки екран не переписав речі з фото, колір каже давній код."""
        річ = {"name": "Блуза", "slot": "top", "hue": None, "запис": {"id": "own-1", "record": {
            "slot": "top", "complete": True, "code": {"kind": "blouse", "colour": [{"shade": "moderate_brown", "share": 1}]}}}}
        факт = звірити([річ], МʼЯКА, ДЕНЬ)
        self.assertNotIn("colour_not_known", факт)
        self.assertIn("dark", факт["roles_filled"])


if __name__ == "__main__":
    unittest.main()
