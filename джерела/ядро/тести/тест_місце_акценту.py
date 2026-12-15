"""Місце акценту K-PAL-18 — лише з `accent_place`, яке назвала вона чи стилістка; ролей за видом речі в ядрі нема."""
import re
import unittest
from pathlib import Path

from паспорт_поля import ПОЛЯ_ПАСПОРТА
from вибір_дня import прийняти
from ядро.величини.схема import місця_акценту as місця_схеми
from ядро.місце_речі import СЛОТИ_ЗАПИСУ, _МІСЦЯ_АКЦЕНТУ, місця_акценту
from ядро.палітра_дня import з_вибором, портрет_і_палітра
from ядро.поняття import Ситуація


class Відображення(unittest.TestCase):
    def test_кожен_код_вибору_відображений_і_лише_в_місця_ядра(self):
        self.assertEqual(set(_МІСЦЯ_АКЦЕНТУ), set(ПОЛЯ_ПАСПОРТА["місце_акценту"]["значення"]))
        for код, місця in _МІСЦЯ_АКЦЕНТУ.items():
            with self.subTest(код=код):
                self.assertLessEqual(set(місця), set(СЛОТИ_ЗАПИСУ))
                self.assertEqual(місця_акценту(код), місця)
        self.assertEqual(місця_акценту("none"), ())

    def test_код_що_не_відображається_мовчання(self):
        for код in (None, "", "на_шиї", "Jewellery", 7, ["jewellery"]):
            with self.subTest(код=код):
                self.assertEqual(місця_акценту(код), ())


class ВідПлануДоСхеми(unittest.TestCase):
    def _план(self, місце):
        колір = {"шкіра": ["#dbab95"], "волосся": ["#473227"], "очі": "#625448"}
        палітра = {"схема": "нейтрали+акцент"}
        if місце is not None:
            палітра["місце_акценту"] = місце
        вхід = {"профіль": {"колір": колір, "палітра": палітра}}
        return портрет_і_палітра(вхід, Ситуація(1))[1]

    def test_місце_акценту_доходить_до_плану_і_схеми(self):
        for код in ("jewellery", "clothing", "other_accessories"):
            with self.subTest(код=код):
                план = self._план(код)
                self.assertEqual(план["місце_акценту"], код)
                self.assertEqual(місця_схеми(план), frozenset(місця_акценту(код)))
                self.assertTrue(місця_схеми(план))

    def test_без_місця_або_з_none_схема_мовчить(self):
        for код in (None, "none", "на_шиї"):
            with self.subTest(код=код):
                план = self._план(код)
                self.assertEqual(місця_схеми(план), frozenset())

    def test_вибір_стилістки_кладе_місце_у_профіль_збору(self):
        вхід = {"профіль": {"палітра": {}}}
        відповідь = '{"scheme":"triad","base":"moderate_blue","accent_place":"jewellery"}'
        вибір = прийняти({}, відповідь)
        палітра = з_вибором(вхід, вибір)["профіль"]["палітра"]
        self.assertEqual(палітра["місце_акценту"], "jewellery")
        вибір = прийняти({}, '{"scheme":"triad","base":"moderate_blue"}')
        self.assertNotIn("місце_акценту", з_вибором(вхід, вибір)["профіль"]["палітра"])


class ЗапитБезРолей(unittest.TestCase):
    """Запит складання без ролей — у `тест_н2` (`test_ч4_джерельні_ролі_та_нейтральна_основа`)."""

    def test_описи_полів_і_слова_моделі_без_ролей_за_видом_речі(self):
        текст = (Path(__file__).parents[2] / "пакет_моделі.py").read_text(encoding="utf-8")
        self.assertNotIn("person.palette.slot_roles", текст)
        self.assertNotIn("person.palette.kind_colours", текст)
        схема = (Path(__file__).parents[2] / "внутрішня_мова.schema.json").read_text(encoding="utf-8")
        for код in ("scheme_colours_by_kind", "scheme_no_kind_colours"):
            self.assertNotIn(код, схема)


class ЯдроНеЧитаєРолейМісць(unittest.TestCase):
    # «роль» тут — не роль місця: основа палітри, сімʼя схеми великих поверхонь, роль кольору в палітрі профілю
    ІНША_РОЛЬ = {"палітра_дня.py", "запит.py", "величини/обіцянка_схеми.py", "ситуація.py"}

    def test_жоден_модуль_ядра_не_читає_ролі_місць_зі_специфікації(self):
        корінь = Path(__file__).parents[1]
        хиби = []
        for файл in sorted(корінь.rglob("*.py")):
            назва = файл.relative_to(корінь).as_posix()
            if "тести" in файл.parts:
                continue
            текст = файл.read_text(encoding="utf-8")
            if "ДЕФОЛТ_РОЛЕЙ" in текст or (назва not in self.ІНША_РОЛЬ
                                           and re.search(r"""\[["']роль["']\]|get\(["']роль["']\)""", текст)):
                хиби.append(назва)
        self.assertEqual(хиби, [])


if __name__ == "__main__":
    unittest.main()
