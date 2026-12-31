"""Вид у назві: запис, що вагається між вужчим і ширшим словом, зветься ширшим; хибний вид виправлено за фото."""
import json
import unittest
from pathlib import Path

from читання_запису import зі_збереженого
from ядро import записи_речей, назва_речі, пошук_покупки, річ
from ядро.питання_речі import УСІ_СЛОВА

_ДАНІ = Path(назва_речі.__file__).with_name("дані")
_ОГЛЯД = json.loads((_ДАНІ / "записи_з_огляду.json").read_text(encoding="utf-8"))


def _запис(місце, вид, редакція=6):
    return зі_збереженого({"редакція": редакція, "рядки": f"place {місце} | kind {вид}"})


class НазваВиду(unittest.TestCase):
    def test_вагання_між_вужчим_і_ширшим_зветься_ширшим(self):
        for місце, вид, слово in (("bottom", "joggers / trousers", "штани"),
                                  ("bottom", "trousers / joggers", "штани"),
                                  ("bottom", "joggers", "джогери"),
                                  ("bag", "satchel / bag", "сумка"),
                                  ("shoes", "over-the-knee boots / tall boots", "чоботи"),
                                  ("shoes", "sheepskin boots / flat ankle boots", "черевики"),
                                  ("shoes", "sheepskin boots", "уги"),
                                  # жодне не ширше за друге — перше
                                  ("shoes", "loafers / moccasins", "лофери"),
                                  ("outer layer", "blazer / jacket", "жакет"),
                                  ("bottom", "jeans / trousers", "джинси"),
                                  ("shoes", "other / mules", "мюлі")):
            with self.subTest(вид):
                self.assertEqual(назва_речі.слово_виду_запису(_запис(місце, вид)), слово)

    def test_пошук_бере_річ_за_словом_якого_каже_картка(self):
        джогери = _запис("bottom", "joggers / trousers")
        self.assertTrue(пошук_покупки._зветься_видом(джогери, ["trousers"]))
        self.assertFalse(пошук_покупки._зветься_видом(джогери, ["joggers"]))

    def test_ширше_слово_є_в_переліку_видів(self):
        for вид, ширші in назва_речі._ДАНІ["ширше"].items():
            self.assertLessEqual({вид, *ширші}, set(УСІ_СЛОВА["kind"]) & назва_речі.ВИДИ.keys(), вид)

    def test_бордові_черевики_не_уги(self):
        ід = "ж53-06b830f6ed24d7937a12@welfare.ua"
        огляд = _ОГЛЯД[ід]
        фото = [огляд["кадр"]]
        запис = {"редакція": 6, "кадри": фото, "рядки": "photos show this item\n"
                 "c base, main, burgundy, red, dark, muted, cool: deep burgundy wine\n" + огляд["було"]}
        рядок, = записи_речей.вкласти([{"id": ід, "фото": фото}], записи={ід: запис})
        self.assertEqual(назва_речі.назвати(річ.читати(рядок))["м"], "бордових черевиках")

    def test_огляд_міняє_лише_те_що_бачив(self):
        for ід, огляд in _ОГЛЯД.items():
            with self.subTest(ід):
                було, стало = огляд["було"].split(" | "), огляд["стало"].split(" | ")
                self.assertEqual(len(було), len(стало))
                self.assertEqual(sum(a != b for a, b in zip(було, стало, strict=True)), 1)


if __name__ == "__main__":
    unittest.main()
