"""#7849. Дві названі барви від команди сторінки до добору."""
import json
import unittest
from unittest.mock import patch

import екран_палітри
from ядро import готові_палітри as гп, кольори_схеми as кс, палітра_дня
from ядро.тести import тест_взята_палітра as добір
from ядро.тести.тест_готові_палітри import ТЕМНА, профіль
from ядро.тести.тест_палітра_образу import _день


ПАРИ = (("dark_brown", "deep_purplish_red"), ("strong_blue", "vivid_yellow"), ("dark_green", "strong_pink"),
        ("black", "vivid_red"), ("dark_blue", "strong_yellow"),
        ("light_grayish_yellowish_brown", "moderate_green"), ("deep_blue", "moderate_red"))


class НазваніРолі(unittest.TestCase):
    def test_пара_з_кожного_набору_в_обох_порядках_і_сама_основа(self):
        for стать in ("woman", "man"):
            п = dict(профіль(ТЕМНА), sex=стать)
            дані = {**п["колір"], "sex": стать}
            готові = json.loads(екран_палітри.палітри(дані))["готові"]
            self.assertTrue(готові)
            for г in готові:
                self.assertNotEqual(г["вибір"]["схема"], кс.КОЛОР_БЛОК)
                def вибрати(**ролі):
                    return json.loads(екран_палітри.барва_набору({**дані, "вибір": г["вибір"], "ролі": ролі}))["набір"]

                for база, акцент in ПАРИ:
                    with self.subTest(стать=стать, набір=г["ід"], база=база, акцент=акцент):
                        набір = вибрати(основа=база, акцент=акцент)
                        self.assertEqual(набір, вибрати(акцент=акцент, основа=база))
                        в = набір["вибір"]
                        self.assertEqual((в["база"], в["акцент"]), (база, акцент))
                        if база == "strong_blue":
                            self.assertEqual(в["схема"], кс.КОЛОР_БЛОК)
                        сама = вибрати(основа=база)["вибір"]
                        self.assertEqual(сама["база"], база)
                        self.assertIn(сама["схема"], кс.СХЕМИ)
                        self.перевірити_добір(п, набір)

    def перевірити_добір(self, п, набір):
        в = набір["вибір"]
        база, акцент = в["база"], в["акцент"]
        ролі = {р: в[р] for р in ("темне", "світле", "акцент") if р in в}
        рішення = {"схема": в["схема"], "палітра": ролі, "ід_палітри": набір["ід"], "гама": в.get("гама"),
                   "обрала": {"scheme": "conversation", "base": "conversation"}}
        self.assertEqual(гп.показаний_набір(п, _день(), рішення)["вибір"], в)
        вибір = палітра_дня.зі_смужки({"профіль": п}, {"вибір": рішення}, _день())["вибір"]
        п = dict(п, палітра={"схема": вибір["схема"], **вибір["палітра"], "автори": {"акцент": "conversation"},
                             "сім_я_акценту": в.get("сім_я_акценту"),
                             "вибір_кольору": {"база": база, "база_hex": гп.ВІДТІНКИ[база]["hex"],
                                               "насиченість": в.get("гама"), "обрала": {"base": "conversation"}}})
        self.assertIsNone(палітра_дня.вхід_вибору({"профіль": п}, _день()))
        клони = добір.ВзятаПалітраВДоборі.клони
        каталог = клони(добір.ВЕРХ, база, 3) + клони(добір.НИЗ, акцент, 3)
        _, рядки, палітра = добір.ВзятаПалітраВДоборі.зріз(self, п, каталог)
        self.assertEqual({к for к, р in рядки}, {база, акцент})
        self.assertIn(гп.ВІДТІНКИ[база]["hex"], палітра["base"]["colour"])
        self.assertEqual(палітра["base"]["chosen_by"], "conversation")
        self.assertEqual(палітра["palette_colours"]["accent"]["chosen_by"], "conversation")
        self.assertEqual(палітра["palette_colours"]["accent"]["colour"].split()[0], акцент)

    def test_колор_блок_лише_для_двох_різних_барв(self):
        for основа, акцент, схема in (
                ("strong_blue", "vivid_yellow", кс.КОЛОР_БЛОК), ("dark_green", "strong_pink", кс.КОЛОР_БЛОК),
                ("black", "white", "тональна"), ("dark_blue", "black", "тональна"), ("strong_blue", "white", "тональна"),
                ("dark_brown", "light_yellowish_brown", "тональна"), ("brilliant_purple", "deep_purple", "тональна"),
                ("white", "pale_yellowish_pink", кс.СХЕМА_АКЦЕНТ), ("very_light_purple", "light_purplish_pink", "аналогова")):
            with self.subTest(основа=основа, акцент=акцент):
                в = гп.з_барвами(профіль(ТЕМНА), _день(), {}, {"основа": основа, "акцент": акцент})["вибір"]
                self.assertEqual((в["база"], в["акцент"], в["схема"]), (основа, акцент, схема))

    def test_відмовлений_колір_не_беремо_і_в_парі(self):
        with patch.object(гп, "відмовлені", return_value=frozenset({"vivid_yellow"})):
            self.assertIsNone(гп.з_барвами(профіль(ТЕМНА), _день(), {}, {"основа": "strong_blue", "акцент": "vivid_yellow"}))
