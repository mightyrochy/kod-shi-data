"""#7802. Волосся буває кількох кольорів: головний лишається там, де був, решта — окремим списком."""
import json
from unittest import TestCase

import колорит_коду as кк
import міст_вхід
from портрет_вхід import прийняти_колір
from ядро import готові_палітри as гп, палітра_дня, ситуація, її_барви
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести.тест_без_волосся import _портрет
from ядро.тести.тест_борода import _меню, _прочитати, _профіль

КІНЦІ = {"depth": "light", "tone": "golden", "place": "ends"}
ПАСМА = {"depth": "mid_light", "tone": "ash", "place": "strands"}
МІДЬ = {"depth": "mid_deep", "tone": "copper", "place": "strands"}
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

    def test_вигорілі_кінці_відкидаємо_з_фото_а_не_її_слово(self):
        близькі = {"depth": "mid_deep", "tone": "golden", "place": "ends"}
        self.assertEqual(_інші(близькі), [])
        self.assertEqual(_інші(близькі, **{кк.ЗА_СЛОВОМ: True}), [близькі])

    def test_яскраве_читається_і_не_стає_основою(self):
        for тон in кк.ЯСКРАВИЙ_ТОН:
            with self.subTest(тон=тон):
                портрет = _портрет(hair_tone=тон)
                self.assertEqual(портрет["стан"], "готово")
                self.assertEqual(її_барви.переміряти_волосся(портрет["колорит"]), "dyed")
                self.assertTrue(_меню(_профіль(hair_tone=тон, стать=ЖІНКА)))

    def test_контраст_за_кожним_кольором_а_палітра_від_головного(self):
        """т2 §6.3, K-CON-01: темне волосся зі світлими кінцями не має одного середнього контрасту, тож порад за ним нема."""
        for стать in (ЖІНКА, ЧОЛОВІК):
            рівне, два = _профіль(стать=стать), _профіль(стать=стать, hair_more=[КІНЦІ])
            до, після = _меню(рівне), _меню(два)
            self.assertEqual(len(до), len(після))
            self.assertEqual(до[0]["вибір"]["база"], після[0]["вибір"]["база"])
            self.assertEqual(до[0]["чому"][0], після[0]["чому"][0])
            for меню in (до, після):
                self.assertTrue(any(ч["риса"] == "очі" for п in меню for ч in п["чому"]))
            код = "light_yellowish_brown" if стать == ЖІНКА else "light_grayish_yellowish_brown"
            self.assertTrue(any(к["ключ"] == код for п in після for к in п["кольори"]))
            (особа, контраст, _), (особа_2, контраст_2, слова) = _прочитати(рівне), _прочитати(два)
            self.assertEqual(особа, особа_2)
            self.assertEqual((контраст, контраст_2), (["medium", "high"], ["low", "medium", "high"]))
            self.assertNotIn("K-CON-01", слова)
        світле = dict(hair_depth="light", hair_tone="golden")
        коріння = {"depth": "very_deep", "tone": "neutral", "place": "roots"}
        self.assertEqual(_прочитати(_профіль(**світле))[1], ["low"])
        self.assertEqual(_прочитати(_профіль(**світле, hair_more=[коріння]))[1], ["low", "high"])
        близьке = {"depth": "mid_light", "tone": "golden", "place": "strands"}
        self.assertEqual(_прочитати(_профіль(**світле, hair_more=[близьке]))[1], ["low"], "контраст той самий")

    def test_гучне_лише_яскраве_й_насичене(self):
        """K-COL-02, «counting hair»: блідо-рожеве — пастель, дуже темне синє майже чорне, мідне природне."""
        кінці = {"depth": "mid_light", "tone": "pink", "place": "ends"}
        for поля, гучне in ((dict(hair_depth="mid_light", hair_tone="pink"), True),
                            (dict(hair_depth="mid_deep", hair_tone="blue"), True), (dict(hair_more=[кінці]), True),
                            (dict(hair_more=[{**кінці, "place": "strands"}, КІНЦІ]), True),
                            (dict(hair_depth="very_light", hair_tone="pink"), False),
                            (dict(hair_more=[{**кінці, "depth": "very_light"}]), False),
                            (dict(hair_depth="very_deep", hair_tone="blue"), False),
                            (dict(hair_depth="mid_light", hair_tone="copper"), False),
                            (dict(hair_grey="full", hair_tone=None, hair_more=[кінці]), True),
                            (dict(hair_more=[СКРОНІ]), False), ({}, False)):
            for стать in (ЖІНКА, ЧОЛОВІК):
                with self.subTest(поля=поля, стать=стать):
                    с = ситуація.порожня(None)
                    риси, план = палітра_дня.портрет_і_палітра({"профіль": _профіль(стать=стать, **поля)}, с)
                    self.assertIs(її_барви.гучне_волосся(ситуація.з_профілем(с, план, риси)), гучне)
        self.assertFalse(її_барви.гучне_волосся(ситуація.порожня(None)))

    def test_світлі_й_темні_пасма(self):
        for стать in (ЖІНКА, ЧОЛОВІК):
            for пасма, поля, код in ((ПАСМА, {}, "light_brownish_gray"),
                                     (МІДЬ, dict(hair_tone="ash", hair_depth="mid_light"), "moderate_brown")):
                with self.subTest(стать=стать, пасма=пасма):
                    людина = _профіль(стать=стать, hair_more=[пасма], **поля)
                    до, після = _меню(_профіль(стать=стать, **поля)), _меню(людина)
                    self.assertEqual(5 if стать == ЖІНКА else 3, len(після))  # той самий вхід на main
                    self.assertEqual(до[0]["вибір"]["база"], після[0]["вибір"]["база"])
                    self.assertTrue(any(ч["риса"] == "очі" for п in після for ч in п["чому"]))
                    if стать == ЧОЛОВІК and пасма == ПАСМА:
                        ряд = self._складання(людина)
                        self.assertTrue(ряд.його_основи)
                        self.assertFalse(any(к == код or гп._рівні(код, к) for к in ряд.його_основи))
                        self.assertIsNone(ряд.нейтраль_пасом)
                        continue
                    п = next(п for п in після if код in п["вибір"].values())
                    роль = next(к["роль"] for к in п["кольори"] if к["ключ"] == код)
                    self.assertIn((роль, "волосся"), [(ч["роль"], ч["риса"]) for ч in п["чому"]])
                    if роль != "основа":
                        self.assertIn(роль, ("темне", "світле"))
                        self.assertGreaterEqual(abs(гп._L(код) - гп._L(п["вибір"]["база"])), гп._крок())

    def test_нейтраль_пасом_не_звужує_гами_і_не_затемнює_світлого(self):
        """Контраст в обох людей той самий, різниться лише те, чи бачить палітра друге волосся."""
        from unittest.mock import patch

        for стать in (ЖІНКА, ЧОЛОВІК):
            for пасма in (ПАСМА, МІДЬ, КІНЦІ):
                with self.subTest(стать=стать, пасма=пасма):
                    людина = _профіль(стать=стать, hair_more=[пасма])
                    після = _меню(людина)
                    with patch.object(гп._Складання, "нейтраль_пасом", None):
                        до = _меню(людина)
                    for було, стало in zip(до, після):
                        б, с = було["вибір"], стало["вибір"]
                        if (б["схема"], б["база"], б.get("акцент")) != (с["схема"], с["база"], с.get("акцент")):
                            continue   # останній набір на новій основі
                        self.assertEqual(б.get("гама"), с.get("гама"))
                        for роль in ("темне", "світле"):
                            if б.get(роль):
                                self.assertLess(abs(гп._L(б[роль]) - гп._L(с[роль])), гп._крок())
                            elif с.get(роль):
                                self.assertIn((роль, "palette_neutral_echoes_hair"), [(ч["роль"], ч["код"]) for ч in стало["чому"]])

    def test_чоловік_поза_k_men_16(self):
        """Стиль чи слово вимикає його звичні основи — друге волосся тоді повторює спільний добір."""
        він = _профіль(стать=ЧОЛОВІК, hair_more=[ПАСМА])
        self.assertIsNone(self._складання(він, основа_чоловіка="буденне").нейтраль_пасом)
        self.assertEqual(self._складання(він, основа_чоловіка=None).нейтраль_пасом, "light_brownish_gray")

    def test_темне_коріння_повторює_чорне(self):
        """Найближча до волосся, а не найчастіша в каталозі: синювато-чорного нейтрального волосся не буває."""
        корені = dict(КІНЦІ, depth="very_deep", tone="neutral", place="roots")
        for стать in (ЖІНКА, ЧОЛОВІК):
            п = _профіль(стать=стать, hair_depth="mid_deep", hair_tone="ash", hair_more=[корені])
            self.assertEqual(self._складання(п, основа_чоловіка=None).нейтраль_пасом, "black")

    def test_рожеві_срібні_та_рівні_як_раніше(self):
        for стать in (ЖІНКА, ЧОЛОВІК):
            for частини, сивина in (([], "none"), ([dict(КІНЦІ, tone="pink")], "none"), ([СКРОНІ], "partial")):
                with self.subTest(стать=стать, частини=частини):
                    self.assertEqual(_меню(_профіль(стать=стать, hair_more=частини)),
                                     _меню(_профіль(стать=стать, hair_grey=сивина)))

    @staticmethod
    def _складання(людина, **день):
        о = її_барви.прочитати(людина, ситуація.порожня(None))
        return гп._Складання(гп._Вона(о.риси, о.самозвіт), гп.День(**день), людина["sex"])

    def test_перший_дозволений_колір_за_порядком(self):
        from ядро.тести.тест_готові_палітри import з_каталогом, скрізь

        вона = _профіль(стать=ЖІНКА, hair_more=[ПАСМА, КІНЦІ])
        він = _профіль(стать=ЧОЛОВІК, hair_more=[ПАСМА, КІНЦІ])
        self.assertEqual(self._складання(вона).нейтраль_пасом, "light_brownish_gray")
        self.assertEqual(self._складання(він).нейтраль_пасом, "light_grayish_yellowish_brown")
        без = frozenset(к for к in гп.ВІДТІНКИ if к == "light_brownish_gray" or гп._рівні("light_brownish_gray", к))
        self.assertEqual(self._складання(вона, без=без).нейтраль_пасом, "light_yellowish_brown")
        with з_каталогом(скрізь(верхів=9, сумок=10)):
            self.assertIsNone(self._складання(вона).нейтраль_пасом)

    def test_межі_другої_нейтралі(self):
        вона = _профіль(стать=ЖІНКА, hair_more=[КІНЦІ])
        self.assertIsNone(self._складання(вона, основа="black").нейтраль_пасом)
        self.assertIsNone(self._складання(вона, схема=гп.кс.СХЕМА_АКЦЕНТ).нейтраль_пасом)
        холодна = _профіль(стать=ЖІНКА, hair_more=[КІНЦІ], skin_undertone="cool", слово=["skin_undertone"])
        self.assertIsNone(self._складання(холодна).нейтраль_пасом)
        for тон in (*кк.ЯСКРАВИЙ_ТОН, "copper"):
            # За тієї самої глибини мідний і природний темний тут мають одну назву.
            пасма = dict(ПАСМА, depth="deep", tone=тон)
            ряд = self._складання(_профіль(стать=ЖІНКА, hair_more=[пасма]))
            self.assertTrue(ряд.вона._інші_кольори_волосся)
            self.assertIsNone(ряд.нейтраль_пасом)

    def test_фарбованого_не_повторюємо(self):
        """K-ECHO-01 — про природний колір: рожеве волосся не рудо-буре й не привід для рожевої речі."""
        def риси(**поля):
            прочитане = її_барви.прочитати(_профіль(**поля), ситуація.порожня(None))
            return її_барви.її_риси(її_барви.колорит(прочитане.риси), прочитане.риси)

        self.assertNotIn("hair", риси(hair_depth="mid_light", hair_tone="pink"))
        кінці = {"depth": "mid_light", "tone": "pink", "place": "ends"}
        природне = dict(hair_depth="mid_light", hair_tone="golden")
        self.assertEqual(риси(**природне, hair_more=[кінці])["hair"], риси(**природне)["hair"])

    def test_запит_питає_про_кольори_обох(self):
        for стать, запит in міст_вхід.промпти_кольору().items():
            with self.subTest(стать=стать):
                місця = json.loads(запит)["task"]["answer_schema"][кк.ІНШІ_КОЛЬОРИ][0]["place"].split(" — ")[0]
                self.assertEqual(місця.split("|"), [*кк.МІСЦЕ_КОЛЬОРУ, міст_вхід.ПРИРОДНА_РІЗНИЦЯ])
                self.assertNotIn("dyed (visible", запит)
        self.assertNotIn(міст_вхід.ПРИРОДНА_РІЗНИЦЯ, кк.МІСЦЕ_КОЛЬОРУ)
