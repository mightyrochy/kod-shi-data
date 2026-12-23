"""K-PAL-17, т6 §3.6a: яких ролей її палітри нема в «Моїх речах» і що з наявного носити біля обличчя."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import готові_палітри, ситуація as ситуація_м  # noqa: E402
from ядро.шафа_і_палітра import звірити  # noqa: E402

ДЕНЬ = ситуація_м.порожня("2026-12-22")
# Світла шкіра, золотаве волосся, блакитні очі, м'яка ясність; метал — золото.
МʼЯКА = {"колір": {"шкіра": ["#e2b898"], "волосся": ["#c0a070"], "очі": "#7090a0", "колір_очей": "blue", "колорит": {
    "поля": {"hair_grey": "none", "skin_depth": "light", "skin_undertone": "warm", "hair_depth": "light", "hair_tone": "golden",
             "eye_family": "blue", "eye_depth": "light", "clarity": "soft"}, "невідомо": {}, "слово": []}},
    "драп": {"метал": "золото"}}


def _річ(назва, місце, *відтінки, вид=None, слово=None):
    види = {"top": "shirt", "bottom": "trousers", "dress": "dress", "coat": "coat", "shoes": "pumps"}
    код = {"kind": вид or види[місце]}
    if відтінки:
        код["colour"] = [{"shade": в, "share": round(1 / len(відтінки), 2)} for в in відтінки]
    return {"name": назва, "slot": місце, "hue": слово, "code": код}


def _ролі(факт, ключ="roles_missing"):
    return {р["role"] for р in факт.get(ключ, ())}


class Ролі(unittest.TestCase):
    def test_нестача_і_заповнене(self):
        факт = звірити([_річ("Штани", "bottom", "light_yellowish_brown"), _річ("Блуза", "top", "pale_blue")], МʼЯКА, ДЕНЬ)
        self.assertLessEqual({"base", "accent"}, set(факт["roles_filled"]))
        self.assertIn("white", _ролі(факт))
        повний = звірити([_річ("Штани", "bottom", "light_yellowish_brown"), _річ("Молочна", "top", "yellowish_white")], МʼЯКА, ДЕНЬ)
        self.assertIn("white", повний["roles_filled"])

    def test_колір_речі_із_запису_за_таблицею(self):
        """Роль закриває колір самої речі, а не її оздоби."""
        def річ(де, скільки):
            рядки = f"к {де}, {скільки}, молочний, білий, дуже світлий, , теплий: колір\nмісце верх | вид блуза"
            return {**_річ("Блуза", "top"), "запис": {"id": "1", "record": {"редакція": 3, "рядки": рядки}}}

        self.assertNotIn("Блуза", звірити([річ("основа", "основний")], МʼЯКА, ДЕНЬ).get("colour_not_known", ()))
        факт = звірити([{**_річ("Штани", "bottom", "light_yellowish_brown")}, річ("основа", "основний")], МʼЯКА, ДЕНЬ)
        self.assertNotIn("white", _ролі(факт))

    def test_її_білий_саме_її(self):
        """K-PC-01: теплій — молочний; оптично-біла сорочка її білого не закриває."""
        self.assertIn("white", _ролі(звірити([_річ("Біла", "top", "white")], МʼЯКА, ДЕНЬ)))

    def test_основу_тримає_велика_поверхня(self):
        self.assertIn("base", _ролі(звірити([_річ("Туфлі", "shoes", "light_yellowish_brown")], МʼЯКА, ДЕНЬ)))

    def test_узята_палітра_замість_готових(self):
        готова = готові_палітри.для_неї(МʼЯКА, ДЕНЬ)["готові"][0]["вибір"]
        база = готова["база"]
        взяла = {"палітра": {**{к: в for к, в in готова.items() if к != "база"}, "вибір_кольору": {
            "база": база, "база_hex": готові_палітри.ВІДТІНКИ[база]["hex"], "обрала": {"base": "her"}}}}
        факт = звірити([_річ("Червона", "top", "vivid_red")], {**МʼЯКА, **взяла}, ДЕНЬ)
        акцент, = (р["colours"] for р in факт["roles_missing"] if р["role"] == "accent")
        self.assertEqual(акцент, [готові_палітри.ВІДТІНКИ[готова["акцент"]]["uk"]])


class БіляОбличчя(unittest.TestCase):
    def test_місце_кольору(self):
        шафа = [_річ("Блакитна блуза", "top", "pale_blue"), _річ("Коралова блуза", "top", "vivid_pink"),
                _річ("Зелені штани", "bottom", "deep_green"), _річ("Чорна сорочка", "top", "black")]
        факт = звірити(шафа, МʼЯКА, ДЕНЬ)
        self.assertEqual((факт["near_face"], факт["outside_near_face"], факт["away_from_face"]),
                         (["Блакитна блуза"], ["Коралова блуза"], ["Зелені штани"]))
        self.assertEqual(факт["near_face_not_known"], ["Чорна сорочка"], "про нейтраль біля обличчя сказано, а не змовчано")

    def test_багатобарвну_судить_колір_біля_шиї(self):
        """R-COL-10: чорна сукня з блакитним верхом і блакитна з кораловим — за верхом, а не за рештою."""
        def сукня(назва, тулуб, шия):
            річ = _річ(назва, "dress", тулуб, шия)
            річ["code"]["colour"][0]["share"], річ["code"]["colour"][1]["share"] = 0.6, 0.4
            річ["code"]["colour_placements"] = [{"role": "ground", "shade": тулуб, "share": 0.6},
                                                {"role": "ground", "part": "collar", "shade": шия, "share": 0.4}]
            return річ

        факт = звірити([сукня("Блакитний верх", "black", "pale_blue"), сукня("Кораловий верх", "pale_blue", "vivid_pink")],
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
        шафа = [_річ("Сорочка", "top"), {"name": "Лише назва", "slot": "other", "hue": None, "code": None}]
        факт = звірити(шафа, МʼЯКА, ДЕНЬ)
        self.assertEqual(факт["colour_not_known"], ["Сорочка", "Лише назва"])
        self.assertNotIn("roles_missing", факт, "кольору не знаємо в жодної — ролі непевні, а не відсутні")
        self.assertIn("base", _ролі(факт, "roles_unclear"))

    def test_її_слово_про_колір(self):
        """Запису нема, а вона назвала колір: річ не «без кольору», а роль, яку слово може нести, — непевна."""
        факт = звірити([_річ("Сорочка", "top", слово="білий")], МʼЯКА, ДЕНЬ)
        self.assertNotIn("colour_not_known", факт)
        self.assertIn("white", _ролі(факт, "roles_unclear"))


if __name__ == "__main__":
    unittest.main()
