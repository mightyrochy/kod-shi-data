"""#7802. Волосся буває кількох кольорів: головний лишається там, де був, решта — окремим списком."""
import json
from unittest import TestCase

import колорит_коду as кк
import міст_вхід
from портрет_вхід import прийняти_колір
from ядро import її_барви
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести.тест_без_волосся import _портрет
from ядро.тести.тест_борода import _меню, _прочитати, _профіль

КІНЦІ = {"depth": "light", "tone": "golden", "place": "ends"}
СКРОНІ = {"depth": "mid_light", "tone": "silver", "place": "near_face"}


def _інші(*записи, **поля):
    return _портрет(hair_more=list(записи), **поля)["колорит"]["поля"][кк.ІНШІ_КОЛЬОРИ]


class КольориВолосся(TestCase):
    def test_давній_профіль_без_поля(self):
        портрет = _портрет()
        self.assertNotIn(кк.ІНШІ_КОЛЬОРИ, портрет["колорит"]["поля"])
        self.assertNotIn("волосся_частини", портрет["зразки"])

    def test_рівне_не_роздвоюється(self):
        for сире in ([], None, "ends", [None, "ends"], [{**КІНЦІ, "place": міст_вхід.ПРИРОДНА_РІЗНИЦЯ}],
                     [{"depth": "deep", "tone": "neutral", "place": "ends"}], [{**КІНЦІ, "depth": "blonde"}],
                     [{"depth": "mid_deep", "tone": "copper", "place": "ends"}]):
            with self.subTest(сире=сире):
                портрет = _портрет(hair_more=сире)
                self.assertEqual(портрет["стан"], "готово")
                self.assertEqual(портрет["колорит"]["поля"][кк.ІНШІ_КОЛЬОРИ], [])
                self.assertEqual(портрет["зразки"], _портрет()["зразки"])

    def test_інші_кольори_з_місцем_і_зразком(self):
        self.assertEqual(_інші(СКРОНІ, КІНЦІ), [СКРОНІ, КІНЦІ])
        зразки = _портрет(hair_more=[СКРОНІ, КІНЦІ])["зразки"]
        self.assertEqual(зразки["волосся_частини"][0], зразки["волосся"])
        self.assertEqual(len(set(зразки["волосся_частини"])), 3)

    def test_одного_кольору_двічі_нема_і_не_більш_як_три(self):
        self.assertEqual(_інші(КІНЦІ, {**КІНЦІ, "place": "strands"}), [КІНЦІ])
        self.assertEqual(len(_інші(КІНЦІ, СКРОНІ, {"depth": "deep", "tone": "blue", "place": "strands"})), 2)
        сиве = {"depth": "deep", "tone": "silver", "place": "strands"}
        self.assertEqual(_інші(сиве, hair_grey="full", hair_tone=None), [])

    def test_один_щабель_рахується_для_пасом_і_яскравих_кінців(self):
        for запис in ({"depth": "mid_deep", "tone": "golden", "place": "strands"},
                      {"depth": "mid_deep", "tone": "blue", "place": "ends"}):
            self.assertEqual(_інші(запис), [запис])

    def test_сріблясті_пасма_це_часткова_сивина(self):
        for сивина in ("none", None, "partial"):
            колорит = _портрет(hair_more=[СКРОНІ], hair_grey=сивина)["колорит"]
            self.assertEqual(колорит["поля"]["hair_grey"], "partial")
            self.assertNotIn("hair_grey", колорит["невідомо"])
        self.assertEqual(_портрет(hair_more=[КІНЦІ])["колорит"]["поля"]["hair_grey"], "none")

    def test_волосся_не_видно_чи_нема(self):
        for чому in ("hidden", "none"):
            self.assertEqual(_портрет(чому, hair_more=[КІНЦІ])["колорит"]["поля"][кк.ІНШІ_КОЛЬОРИ], [])

    def test_перерахунок_за_її_словом_зберігає_список(self):
        поля = _портрет(hair_more=[КІНЦІ])["колорит"]["поля"]
        наново = прийняти_колір(json.dumps({"photo": "usable", **поля, "hair_depth": "very_deep", "unknown": {}}))
        self.assertEqual(наново["колорит"]["поля"], {**поля, "hair_depth": "very_deep"})

    def test_яскраве_читається_і_не_стає_основою(self):
        for тон in кк.ЯСКРАВИЙ_ТОН:
            with self.subTest(тон=тон):
                портрет = _портрет(hair_tone=тон)
                self.assertEqual(портрет["стан"], "готово")
                self.assertEqual(її_барви.переміряти_волосся(портрет["колорит"]), "dyed")
                self.assertTrue(_меню(_профіль(hair_tone=тон, стать=ЖІНКА)))

    def test_поради_поки_за_головним_кольором(self):
        for стать in (ЖІНКА, ЧОЛОВІК):
            рівне, два = _профіль(стать=стать), _профіль(стать=стать, hair_more=[КІНЦІ])
            self.assertEqual(_меню(рівне), _меню(два))
            self.assertEqual(_прочитати(рівне), _прочитати(два))

    def test_запит_питає_про_кольори_обох(self):
        for стать, запит in міст_вхід.промпти_кольору().items():
            with self.subTest(стать=стать):
                місця = json.loads(запит)["task"]["answer_schema"][кк.ІНШІ_КОЛЬОРИ][0]["place"].split(" — ")[0]
                self.assertEqual(місця.split("|"), [*кк.МІСЦЕ_КОЛЬОРУ, міст_вхід.ПРИРОДНА_РІЗНИЦЯ])
                self.assertNotIn("dyed (visible", запит)
        self.assertNotIn(міст_вхід.ПРИРОДНА_РІЗНИЦЯ, кк.МІСЦЕ_КОЛЬОРУ)
