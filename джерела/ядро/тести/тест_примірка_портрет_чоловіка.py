"""Примірка й читання портрета про чоловіка (#7493, крок 8): той самий запит, його займенник, борода на місці."""
import json
import re
from unittest import TestCase

import міст_вхід
import приміряння
from ядро.місце_речі import ЙОГО_СЛОТИ

_ЖІНОЧЕ = re.compile(r"(?<![A-Za-z])(she|her|hers|herself|wom[ae]n)(?![A-Za-z])", re.IGNORECASE)
_ВХІД = {"з_фото": [{"назва": "піджак", "власна": True}], "без_фото": [{"назва": "туфлі"}], "як_носити": ["не застібай"],
         "обличчя": True, "повтор": True}


def _примірка(**ще):
    return json.loads(приміряння.приміряння({**_ВХІД, **ще}))["промпт"]


class Примірка(TestCase):
    def test_без_статі_запит_жінки(self):
        self.assertEqual(_примірка(), _примірка(sex="woman"))
        self.assertIn("Photo 1 is a woman", _примірка())
        self.assertNotIn("beard", _примірка())

    def test_запит_чоловіка_каже_про_нього_і_лишає_бороду(self):
        for макіяж in (None, {"рівень": "нюд"}):
            запит = json.loads(_примірка(sex="man", макіяж=макіяж))
            self.assertEqual(запит["task"]["role"], "Photo 1 is a man. Dress him in the outfit below.")
            self.assertIn("beard", запит["task"]["rules"][0])
            self.assertIsNone(_ЖІНОЧЕ.search(json.dumps(запит, ensure_ascii=False)))
            self.assertEqual(запит["item_photos"][0]["his"], True)
            self.assertEqual(запит["how_to_wear"], ["не застібай"])

    def test_місце_лише_його_речі_має_код(self):
        for слот, код in ЙОГО_СЛОТИ.items():
            self.assertEqual(приміряння.опис_речі({"слот": слот, "назва": "річ"})["slot"], код)


class Портрет(TestCase):
    def test_жінці_промпт_той_самий(self):
        промпти = міст_вхід.промпти_кольору()
        self.assertEqual(промпти["woman"], міст_вхід.промпт_кольору())
        self.assertNotIn("beard", промпти["woman"])

    def test_чоловікові_борода_окрема_і_на_голеній_голові(self):
        промпт = міст_вхід.промпти_кольору()["man"]
        self.assertIsNone(_ЖІНОЧЕ.search(промпт))
        self.assertIn("On a shaved or bald head all hair fields are null", промпт)
        жінка, чоловік = (json.loads(т)["task"]["answer_schema"] for т in (міст_вхід.промпт_кольору(), промпт))
        self.assertEqual(чоловік.keys() - жінка.keys(), {"beard", "beard_depth", "beard_tone"})
        self.assertLessEqual(жінка.keys(), чоловік.keys())
        self.assertEqual(чоловік["hair_depth"].split(" — ")[0], чоловік["beard_depth"].split(" — ")[0])
        self.assertEqual(жінка["hair_depth"], чоловік["hair_depth"])

    def test_причина_волосся_нема_лише_в_запиті_про_чоловіка(self):
        причини = {стать: json.loads(т)["task"]["answer_schema"]["unknown"]["<field>"].split("|")
                   for стать, т in міст_вхід.промпти_кольору().items()}
        self.assertEqual(причини["man"], [*причини["woman"], "none"])
        self.assertIn("reason none", міст_вхід.промпти_кольору()["man"])
