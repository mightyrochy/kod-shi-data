"""#7855. Лічба із двох прочитаних каталогів на c201c5867 та риси з четвертого прогону 10+10."""
import json
from dataclasses import replace
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import face_features
import екран_палітри
import колорит_коду
from ядро import готовий_каталог, готові_палітри as гп, кольори_каталогу, кольори_схеми as кс, ситуація
from ядро.слово_кольору import ТОЧНІ_БЛОКИ
from ядро.тести.тест_смужка_гардероба import НазванаРіч, смужка


ДАНІ = Path(__file__).parent / "фікстури" / "кольори_7855"


class НаявністьПалітри(TestCase):
    def setUp(self):
        файл = patch.object(кольори_каталогу, "ФАЙЛ", ДАНІ / "каталог_кольори.json")
        файл.start()
        self.addCleanup(файл.stop)
        self.addCleanup(кольори_каталогу._з_вантажу.cache_clear)

    def test_пасма_як_друга_основа(self):
        """#7869. Портрет 882 з проби #6853. Для світлих кінців у тлі місця немає."""
        from ядро.тести.тест_готові_палітри import палітри, профіль

        поля = dict(skin_depth="light", skin_undertone="olive", hair_depth="mid_deep", hair_tone="copper",
                    hair_grey="none", eye_depth="light", eye_family="grey", clarity="mid_chroma",
                    hair_more=[dict(depth="light", tone="golden", place="ends")])
        меню = палітри(профіль(поля, {"метал": "золото"}))["готові"]
        self.assertEqual(len(меню), 4)
        self.assertEqual(меню[0]["вибір"]["база"], "grayish_brown")
        self.assertEqual(меню[-1]["вибір"]["база"], "light_grayish_yellowish_brown")
        self.assertEqual(меню[-1]["вибір"]["схема"], кс.СХЕМА_АКЦЕНТ)
        self.assertEqual(меню[-1]["чому"][0]["код"], "palette_base_echoes_hair")

    def test_двадцятеро_з_прогону(self):
        портрети = json.loads((ДАНІ / "портрети.json").read_text(encoding="utf-8"))
        for хто, р in портрети.items():
            чоловік = хто.startswith("чо")
            колорит = колорит_коду.розібрати(р["колорит"], face_features.КОДИ_ОЧЕЙ)
            вхід = dict(колорит=колорит, колір_очей=р["колорит"]["eye_family"], sex="man" if чоловік else "woman",
                        шкіра=р["skin"], волосся=р["hair"], очі=р["eyes"], очі_кільце=р["ring"], для_чату=True)
            with self.subTest(хто=хто), patch.object(готовий_каталог, "чоловічий", return_value=чоловік):
                лічба = кольори_каталогу.наявність()
                готові = json.loads(екран_палітри.палітри(вхід))["готові"]
                self.assertGreaterEqual(len(готові), 4)
                від_очей = [н for н in готові if any(ч["код"] == "palette_accent_echoes_eyes" for ч in н["чому"])]
                for набір in готові:
                    вибір = набір["вибір"]
                    self.assertGreaterEqual(лічба[вибір["база"]].одяг, 10)
                    if акцент := вибір.get("акцент"):
                        if лічба[акцент].речей < 10:
                            # K-PAL-01: єдиний набір від очей лишається після звичайних порад.
                            self.assertEqual(від_очей, [набір])
                            self.assertIsNot(набір, готові[0])

    def test_названа_річ_на_роботу(self):
        дата = "2026-12-31"
        день = ситуація.правка(ситуація.порожня(дата), "нагода", "work", дата)
        for стать, вид in (("man", "suit"), ("woman", "dress")):
            for назва, родина, світлота, очікую in (
                    ("синє", "blue", None, {"dark_blue"}), ("бежеве", "beige", None, ТОЧНІ_БЛОКИ["beige"]),
                    ("бірюзове", "turquoise", None, ТОЧНІ_БЛОКИ["turquoise"]),
                    ("темно-синє", "blue", "dark", {"dark_blue"}), ("світло-рожеве", "pink", "light", {"light_pink"}),
                    ("чорне", "black", None, {"black"}), ("біле", "white", None, {"white"})):
                ознаки = {"kind": [вид], "colours.family": [родина]}
                if світлота:
                    ознаки["colours.lightness"] = [світлота]
                запит = replace(день, сказала={**день.сказала, "названі_речі": (НазванаРіч(назва, ознаки),)})
                with self.subTest(стать=стать, слово=назва), patch.object(готовий_каталог, "чоловічий", return_value=стать == "man"):
                    self.assertIn(смужка(стать, [], запит)[0]["вибір"]["база"], очікую)

    def test_без_уточнення_не_бліде_й_не_сірувате(self):
        дата = "2026-12-31"
        день = ситуація.правка(ситуація.порожня(дата), "нагода", "work", дата)
        for стать, вид in (("man", "suit"), ("woman", "dress")):
            for родина in ("green", "purple", "pink"):
                запит = replace(день, сказала={**день.сказала, "названі_речі": (
                    НазванаРіч(родина, {"kind": [вид], "colours.family": [родина]}),)})
                with self.subTest(стать=стать, родина=родина), patch.object(готовий_каталог, "чоловічий", return_value=стать == "man"):
                    основа = смужка(стать, [], запит)[0]["вибір"]["база"]
                    self.assertEqual(кс.тон_коду(основа), родина)
                    self.assertFalse(гп._блякле(основа), основа)
