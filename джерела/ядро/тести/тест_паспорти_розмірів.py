"""Паспорти розмірів крамниць: кожен рядок файла читається, і таблиця речі, яку крамниця дає чужою, поступається паспорту."""
import io
import os
import unittest
import zipfile

import build_артефакт
import таблиці_картинок
from обхвати_крамниці import обхвати
from сітки_крамниць import _СТОВПЦІ, ФАЙЛ, паспорти, сітка
from фід_мірки import таблиця_крамниці

ЩО = {"тіло", "єдина", "комір", "зріст", "стопа", "долоня", "своя", "нема", "закрито"}


class ПаспортиРозмірів(unittest.TestCase):
    def test_кожен_рядок_читається(self):
        for (крамниця, стать), рядки in паспорти().items():
            загальних = [р.що for р in рядки if р.речі is None]
            self.assertEqual(len(загальних), len(set(загальних)), f"{крамниця}: два рядки на ті самі речі")
            for р in рядки:
                with self.subTest(крамниця=крамниця, стать=стать, що=р.що):
                    self.assertIn(стать, ("жіноче", "чоловіче"))
                    self.assertIn(р.що, ЩО)
                    self.assertTrue(р.де or р.що in ("тіло", "зріст"))
                    self.assertEqual(bool(р.таблиця), р.що not in ("своя", "нема", "закрито"))
                    if р.що not in ("тіло", "єдина", "комір"):
                        continue
                    мірки = р.мірки.split(", ")
                    таблиця = таблиця_крамниці(" ; ".join((" | ".join(("Розмір", *(_СТОВПЦІ[м] for м in мірки))), р.таблиця)))
                    self.assertEqual([од for _, од in таблиця["columns"]], ["size"] + ["cm"] * len(мірки))
                    for n in range(1, len(мірки) + 1):
                        найбільші = [max(к) if isinstance(к, (list, tuple)) else к for к in (ряд[n] for ряд in таблиця["rows"]) if к is not None]
                        self.assertEqual(len(найбільші), len(таблиця["rows"]))
                        від, до = (25, 65) if р.що == "комір" else (40, 160)
                        self.assertTrue(all(від <= см <= до for см in найбільші), найбільші)

    def test_рядок_за_видом_речі(self):
        def є(назва, місце, **параметри):
            return сітка({"назва": назва, "параметри": {"стать": "чоловіче", **параметри}}, місце)["rows"][0]
        self.assertEqual(є("Джинси", "низ", магазин="cultboutique.com.ua", розміри="30, 31")[1:], ([88, 90], [70, 74], [92, 94]))
        self.assertEqual(є("Штани", "низ", магазин="cultboutique.com.ua", розміри="48")[0], "44/XS")
        self.assertIsNone(сітка({"назва": "Сорочка", "параметри": {"стать": "чоловіче", "магазин": "minnim.ua"}}, "верх"))

    def test_чужа_таблиця_речі_не_чинна(self):
        купальники = таблиця_крамниці("Розмір | Обхват грудей, см ; S | 81-86 ; M | 88-91")
        for крамниця, груди in (("cultboutique.com.ua", 90), ("vovk.com", 86)):
            сукня = {"назва": "Сукня", "параметри": {"магазин": крамниця, "розміри": "S"}}
            self.assertEqual(max(до for _, _, зона, _, до, *_ in обхвати(сукня, "сукня", купальники) if зона == "bust"), груди)

    def test_файл_їде_у_вантаж_сторінки(self):
        сирі, _ = build_артефакт._зібрати_zip_показу(os.path.dirname(ФАЙЛ))
        for файл in (ФАЙЛ, таблиці_картинок.ФАЙЛ):
            with self.subTest(файл=файл), zipfile.ZipFile(io.BytesIO(сирі)) as вантаж, open(файл, "rb") as ф:
                self.assertEqual(вантаж.read(os.path.basename(файл)), ф.read())


if __name__ == "__main__":
    unittest.main()
