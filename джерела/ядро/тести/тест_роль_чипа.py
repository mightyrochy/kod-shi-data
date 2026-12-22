"""Роль її чипа за рішенням 28.11, від приймання вибору до запиту складання."""
import json
import unittest

import вибір_дня
from ядро import кольори_схеми as кс
from ядро import палітра_дня, протокол
from ядро.відтінки import ВІДТІНКИ
from ядро.поняття import Ситуація
from ядро.тести import обвязка, ситуації

_СХЕМА = "нейтрали+акцент"
_СТИК = "deep_olive_green"
_СІМ_Ї_СТИКУ = ("green", "yellow", "yellow_green")
_МОДЕЛЬ = {"вікно": 100_000, "джерело_вікна": "model_docs", "вихід": 4_000}


def _чип(код, автор="her", **поля):
    блок = ВІДТІНКИ[код]
    чип = {"база": код, "база_hex": блок["hex"], "база_назва": блок["uk"], **поля}
    if автор is not None:
        чип["обрала"] = {"base": автор}
    return чип


def _вхід(чип, схема=_СХЕМА, **поля):
    return {"профіль": {"палітра": {"схема": схема, "вибір_кольору": чип, **поля}}}


class РольЧипа(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.день = ситуації.ситуація("с5")

    def test_усі_блоки_за_розрізненням_нейтралі_k_col_06(self):
        for код in ВІДТІНКИ:
            with self.subTest(код=код):
                _, план = палітра_дня.портрет_і_палітра(_вхід(_чип(код), сім_я_акценту="blue"), self.день)
                кольори, дріт = план["кольори"], план["поля_дроту"]
                if кс.нейтраль_коду(код).роль == "так":
                    self.assertEqual(план["основа"]["блок"], код)
                    self.assertIn("base", дріт)
                    self.assertNotIn("accent_colour", дріт)
                    self.assertFalse(кольори.get("обраний_акцент"))
                    self.assertEqual(кольори["акцент"], ("blue",))
                else:
                    self.assertEqual(план["акцент"]["блок"], код)
                    self.assertNotIn("основа", план)
                    self.assertNotIn("base", дріт)
                    self.assertTrue(кольори["обраний_акцент"])
                    self.assertEqual(дріт["accent_colour"]["chosen_by"], "her")
                    self.assertCountEqual(кольори["акцент"], кс.тони_блоку(код))

    def test_довільний_hex_міряється_за_його_кольором(self):
        # Код блокової нейтралі не може описувати чужий hex.
        чип = _чип("black", "conversation", база_hex="#eecaba", база_назва="peach")
        _, план = палітра_дня.портрет_і_палітра(_вхід(чип), self.день)
        self.assertEqual(план["акцент"]["hex"], "#eecaba")
        self.assertIsNone(план["акцент"]["блок"])
        self.assertEqual(план["кольори"]["акцент"], ("orange", "red"))
        self.assertEqual(план["поля_дроту"]["accent_colour"]["chosen_by"], "conversation")

    def test_власний_hex_і_названий_блок_мають_однакову_роль(self):
        """Іменні нейтралі й барви з тоном однієї сім’ї розрізняємо також без назви чипа."""
        for код, акцент in (("deep_olive_green", True), ("moderate_olive_green", False),
                            ("moderate_reddish_brown", True), ("moderate_brown", False)):
            for база in ("custom", код):
                with self.subTest(код=код, база=база):
                    вхід = _вхід(_чип(код, база=база))
                    _, план = палітра_дня.портрет_і_палітра(вхід, self.день)
                    self.assertIs(bool(план["кольори"].get("обраний_акцент")), акцент)

    def test_нейтральний_і_спірний_hex_без_блоку_не_стає_акцентом(self):
        for код, hex in (("dark_blue", "#223450"), ("dark_reddish_brown", "#3d1619")):
            with self.subTest(hex=hex):
                чип = _чип(код, база="custom", база_hex=hex)
                _, план = палітра_дня.портрет_і_палітра(_вхід(чип), self.день)
                self.assertEqual(план["основа"]["hex"], hex)
                self.assertIsNone(план["основа"]["блок"])
                self.assertFalse(план["кольори"].get("обраний_акцент"))

    def test_роль_визначають_схема_та_походження_чипа(self):
        випадки = [(схема, "her") for схема in кс.СХЕМИ if схема != _СХЕМА]
        випадки += [(_СХЕМА, автор) for автор in ("stylist", "code_rank", None)]
        for схема, автор in випадки:
            with self.subTest(схема=схема, автор=автор):
                _, план = палітра_дня.портрет_і_палітра(_вхід(_чип(_СТИК, автор), схема), self.день)
                self.assertEqual(план["основа"]["блок"], _СТИК)
                self.assertNotIn("accent_colour", план["поля_дроту"])
                self.assertFalse(план["кольори"].get("обраний_акцент"))

    def test_давня_основа_з_речі_ігнорується_при_виборі_і_плануванні(self):
        from автор_палітри import чинний_вибір, автор_палітри
        from руки_без_коду import головний_колір

        чип = _чип(_СТИК, база_з_речі=True)
        давня = dict(чип, насиченість="середні", обрала={"base": "her", "saturation": "conversation"})
        self.assertIsNone(головний_колір(давня))
        self.assertIsNone(автор_палітри(давня, "base"))
        self.assertEqual(чинний_вибір(давня), {"насиченість": "середні", "обрала": {"saturation": "conversation"}})
        self.assertIn("база", давня)
        вхід = _вхід(чип)
        _, план = палітра_дня.портрет_і_палітра(вхід, self.день)
        self.assertNotIn("основа", план)
        self.assertEqual(план["поля_дроту"], {})
        self.assertEqual(план["кольори"]["акцент"], ())

        для_вибору = палітра_дня.вхід_вибору(вхід, self.день)
        крок = вибір_дня.вибір_палітри(для_вибору)
        фіксоване = json.loads(крок["промпт"])["fixed"]
        self.assertIn("base", крок["лишила"])
        self.assertNotIn("base", фіксоване)
        self.assertNotIn("accent_colour", фіксоване)
        прийнято = вибір_дня.прийняти(для_вибору, json.dumps({"base": "white", "accent": "blue"}))
        новий_вхід = палітра_дня.з_вибором(вхід, прийнято)
        _, план = палітра_дня.портрет_і_палітра(новий_вхід, self.день)
        self.assertEqual(план["основа"]["блок"], "white")
        self.assertEqual(план["поля_дроту"]["base"]["chosen_by"], "stylist")

    def test_нейві_лишається_основою_а_сімю_акценту_обирає_стилістка(self):
        вхід = _вхід(_чип("dark_blue", насиченість="насичені"))
        для_вибору = палітра_дня.вхід_вибору(вхід, self.день)
        крок = вибір_дня.вибір_палітри(для_вибору)
        self.assertIn("base", json.loads(крок["промпт"])["fixed"])
        прийнято = вибір_дня.прийняти(для_вибору, json.dumps({"base": "white", "accent": "yellow"}))
        self.assertEqual(прийнято["вибір"]["обрала"]["accent"], "stylist")

        _, план = палітра_дня.портрет_і_палітра(палітра_дня.з_вибором(вхід, прийнято), self.день)
        self.assertEqual(план["основа"]["блок"], "dark_blue")
        self.assertEqual(план["поля_дроту"]["base"]["chosen_by"], "her")
        self.assertEqual(план["кольори"]["акцент"], ("yellow",))
        self.assertFalse(план["кольори"].get("обраний_акцент"))

    def test_відомий_акцент_і_гама_завершують_вибір_без_моделі(self):
        чип = _чип(_СТИК, насиченість="насичені")
        дані = {"схема": _СХЕМА, "вибір_кольору": чип}
        self.assertFalse(вибір_дня.треба_обрати(дані))
        рішення = вибір_дня.прийняти(дані)["вибір"]
        self.assertEqual(рішення["вибір_кольору"]["база"], _СТИК)

    def test_фіксація_чипа_від_приймання_до_запиту_складання(self):
        for надана_схема, автор in ((_СХЕМА, "her"), (None, "conversation")):
            with self.subTest(схема=надана_схема, автор=автор):
                чип = _чип(_СТИК, автор)
                сукня = {"id": "dress", "слот": "сукня", "тип": "сукня", "назва": "Сукня",
                         "ціна": 1000, "мітки_речі": {"місце": "сукня", "код": {
                             "kind": "dress", "colour": [{"shade": "white", "share": 1}]}}}
                вхід = обвязка.вхід_с5(**_вхід(чип, надана_схема), модель=_МОДЕЛЬ, каталог=[сукня])
                день = Ситуація.з_json(вхід["ситуація"])
                для_вибору = палітра_дня.вхід_вибору(вхід, день)
                запит = вибір_дня.вибір_палітри(для_вибору)
                фіксоване = json.loads(запит["промпт"])["fixed"]
                self.assertNotIn("base", фіксоване)
                поле = "accent_colour" if надана_схема else "colour"
                self.assertEqual(фіксоване[поле]["families"], list(_СІМ_Ї_СТИКУ))
                if надана_схема is None:
                    self.assertEqual(фіксоване[поле]["role_in_neutrals_plus_accent"], "accent")
                відповідь = json.dumps({"scheme": "neutrals_plus_accent", "base": "black",
                                        "accent": "blue", "saturation": "vivid"})
                прийнято = вибір_дня.прийняти(для_вибору, відповідь, промпт_кроку_1=запит["промпт"])
                рішення = прийнято["вибір"]
                self.assertEqual(рішення["схема"], _СХЕМА)
                self.assertEqual(рішення["вибір_кольору"]["обрала"]["base"], автор)
                self.assertIsNone(рішення["сім_я_акценту"])
                self.assertEqual(рішення["вибір_кольору"]["база"], _СТИК)
                self.assertEqual(рішення["вибір_кольору"]["база_hex"], чип["база_hex"])

                суджений_вхід = палітра_дня.з_вибором(вхід, прийнято)
                _, план = палітра_дня.портрет_і_палітра(суджений_вхід, день)
                self.assertTrue(план["кольори"]["обраний_акцент"])
                self.assertEqual(план["кольори"]["акцент"], _СІМ_Ї_СТИКУ)
                сам_чип = план["поля_дроту"]["accent_colour"]
                self.assertNotIn("base", план["поля_дроту"])
                self.assertEqual(сам_чип["chosen_by"], автор)
                self.assertIn(чип["база_hex"], сам_чип["colour"])

                вихід = обвязка.почати(протокол, dict(вхід, вибір_стилістки=прийнято))
                складання = next(з for з in вихід["запити"] if з["вид"] == "складання" and з["рука"] == 1)
                дріт = json.loads(складання["модель"]["messages"][0]["content"])["person"]["palette"]["value"]
                self.assertNotIn("base", дріт)
                self.assertEqual(дріт["accent_colour"], сам_чип)
                акцент = дріт["scheme_colours"]["accent"]
                self.assertEqual(акцент["families"], list(_СІМ_Ї_СТИКУ))
                self.assertNotIn("share", акцент)


if __name__ == "__main__":
    unittest.main()
