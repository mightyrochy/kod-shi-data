"""K-PAL-07: вона просить колор-блок — добір, складання й вибір палітри дістають його як схему. Сам код і стилістка його
не обирають. Без моделі."""
import json
import unittest

import вибір_дня as ВД
from екран_палітри import опис_стану
from фід_каталог import каталог_на_диску
from ядро import готові_палітри as гп, картка, кольори_схеми as кс, придатність, протокол, під_день
from ядро.величини import річ_у_схемі
from ядро.річ import читати
from ядро.тести import ситуації, тест_взята_палітра as взята
from ядро.тести.тест_готові_палітри import СВІТЛА, профіль

клони = взята.ВзятаПалітраВДоборі.клони
зріз = взята.ВзятаПалітраВДоборі.зріз


class КолорБлок(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.жінка = профіль(СВІТЛА)
        д = під_день.день(взята.день(cls.жінка), профіль=cls.жінка)
        cls.верх = next(р for р in протокол._каталог({"каталог": каталог_на_диску("каталог_brief.xml")})
                        if р["слот"] == "верх" and isinstance(р["мітки_речі"]["код"].get("colour"), list)
                        and під_день.судити(читати(р), д).вирок == під_день.ТАК
                        and not придатність.нижній_шар(читати(р)))   # тонкий верх сам у мороз не йде

    def _каталог(self):
        return [к for код, скільки in (("black", 60), ("vivid_red", 6), ("strong_blue", 6), ("grayish_green", 6))
                for к in клони(self.верх, "colour", код, скільки)]

    def test_барвні_речі_ведуть_зріз_і_стилістка_знає_схему(self):
        _, рядки, палітра = зріз(self, self.жінка, self._каталог(), схема="color_block")
        класи = {код: р["scheme_colour"] for код, р in рядки}
        self.assertEqual(класи, {"vivid_red": "scheme", "strong_blue": "scheme", "grayish_green": "scheme",
                                 "black": "neutral"})
        self.assertEqual(sum(код != "black" for код, _ in рядки), 18, "жодної барвної не витіснили шістдесят чорних")
        self.assertEqual(палітра["scheme"], кс.КОЛОР_БЛОК)
        self.assertEqual(палітра["scheme_colours"], {"families": list(кс.СІМ_Ї), "neutrals": "after_scheme_colours"})

    def test_без_її_слова_порядок_той_самий(self):
        _, рядки, палітра = зріз(self, self.жінка, self._каталог())
        self.assertNotIn("scheme_colours", палітра if isinstance(палітра, dict) else {})
        self.assertFalse({"scheme", "accent"} & {р.get("scheme_colour") for _, р in рядки})

    def test_суд_не_лає_жодної_барви_а_її_гаму_тримає(self):
        план = кс.кольори_схеми(кс.КОЛОР_БЛОК, None)
        for код in ("vivid_red", "grayish_green", "black", "pale_blue"):
            self.assertNotEqual(кс.клас_коду(план, код), кс.РЕШТА, код)
        насичена = кс.кольори_схеми(кс.КОЛОР_БЛОК, None, гама="насичені")
        self.assertEqual([кс.клас_коду(насичена, к) for к in ("vivid_red", "grayish_green", "black")],
                         [кс.СХЕМА, кс.РЕШТА, кс.НЕЙТРАЛЬ])
        self.assertTrue(річ_у_схемі._судить(план))

    def test_вибір_палітри_тримає_її_колор_блок_і_не_пропонує_інших(self):
        готові = гп.для_неї(self.жінка, ситуації.ситуація("с8"))["готові"]
        self.assertTrue(готові)
        вхід = {"шкіра": ["#deb295"], "волосся": ["#e5cd99"], "очі": "#759087", "схема": кс.КОЛОР_БЛОК, "готові": готові}
        пер = ВД.перелік(вхід)
        self.assertEqual(ВД.дані_промпта(пер)["fixed"]["scheme"], "color_block")
        self.assertEqual(пер["готові"], [], "готові складено під інші схеми")
        self.assertTrue(all(о["families"] for о in пер["основи"]), "блок має бути кольором")
        вибір = ВД.прийняти(вхід, json.dumps({"scheme": "tonal", "base": "strong_blue"}))["вибір"]
        self.assertEqual((вибір["схема"], вибір["обрала"]["scheme"], вибір["вибір_кольору"]["база"]),
                         (кс.КОЛОР_БЛОК, "her", "strong_blue"))

    def test_стилістка_сама_колор_блоку_не_обирає(self):
        self.assertNotIn("color_block", ВД.схеми())
        р = ВД.прийняти({}, json.dumps({"scheme": "color_block", "base": "strong_blue"}))
        self.assertIsNone(р["вибір"]["схема"])
        self.assertIn("scheme_outside_list:color_block · taken=none", р["відхилено"])

    def test_екран_і_картка_називають_її_вибір(self):
        стан = опис_стану({"її": {"схема": "color_block", "автор_схеми": "conversation"}})
        self.assertEqual((стан["вибір"]["схема"], стан["вибір"]["обрала"]["scheme"]), (кс.КОЛОР_БЛОК, "conversation"))
        self.assertEqual(картка._слова_її_вибору({"scheme": "color_block"}), "ти сама обрала колор-блок")
        self.assertTrue(all(к in картка._СХЕМИ_ЇЇ for к in ВД._НА_ДРОТІ.values()))


if __name__ == "__main__":
    unittest.main()
