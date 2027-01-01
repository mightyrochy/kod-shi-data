"""#7849, #7883. Названі барви від команди сторінки до добору."""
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

    def test_три_барви_з_кожної_смужки_та_несумісна_четверта(self):
        for стать in ("woman", "man"):
            п = dict(профіль(ТЕМНА), sex=стать)
            дані = {**п["колір"], "sex": стать}
            готові = json.loads(екран_палітри.палітри(дані))["готові"]
            self.assertTrue(готові)
            for г in готові:
                for база, світле, акцент in (("black", "white", "strong_purple"),
                                             ("dark_blue", "light_grayish_yellowish_brown", "moderate_red")):
                    with self.subTest(стать=стать, набір=г["ід"], база=база):
                        ролі = {"основа": база, "світле": світле, "акцент": акцент}
                        def вибрати(**названі):
                            return json.loads(екран_палітри.барва_набору(
                                {**дані, "вибір": г["вибір"], "ролі": названі})).get("набір")

                        набір = вибрати(**ролі)
                        self.assertIsNotNone(набір)
                        в = набір["вибір"]
                        self.assertEqual((в["база"], в["світле"], в["акцент"]), (база, світле, акцент))
                        self.assertEqual(набір, вибрати(**dict(reversed(ролі.items()))))
                        if база == "black":
                            self.assertEqual(набір, вибрати(**ролі, темне="vivid_yellow"))
                            усі = вибрати(**ролі, темне="dark_gray")
                            self.assertEqual(усі["вибір"]["темне"], "dark_gray")
                            self.перевірити_чотири_руки(п, усі, dict(ролі, темне="dark_gray"))
                        self.перевірити_чотири_руки(п, набір, ролі)

    def test_названа_нейтраль_сильніша_за_схему_але_не_за_відмову(self):
        for стать in ("woman", "man"):
            п = dict(профіль(ТЕМНА), sex=стать)
            for ролі in ({"основа": "black", "світле": "medium_gray", "темне": "dark_blue"},
                         {"основа": "dark_red", "світле": "light_grayish_yellowish_brown", "темне": "dark_brown"},
                         {"основа": "black", "акцент": "strong_purple", "світле": "dark_purple", "темне": "dark_blue"}):
                with self.subTest(стать=стать, ролі=ролі):
                    в = гп.з_барвами(п, _день(), {"акцент": "vivid_yellow"}, ролі)["вибір"]
                    self.assertNotEqual(в["схема"], кс.КОЛОР_БЛОК)
                    for р, к in ролі.items():
                        if к != "dark_purple":
                            self.assertEqual(в.get(гп.КЛЮЧ_РОЛІ[р]), к)
                    self.assertNotEqual(в.get("акцент"), "vivid_yellow")
                    with patch.object(гп, "відмовлені", return_value=frozenset({ролі["темне"]})):
                        self.assertIsNone(гп.з_барвами(п, _день(), {}, ролі))

    def test_дві_названі_нейтралі_біля_акценту_без_основи(self):
        for стать in ("woman", "man"):
            п = dict(профіль(ТЕМНА), sex=стать)
            ролі = {"акцент": "dark_red", "світле": "light_grayish_yellowish_brown", "темне": "dark_brown"}
            в = гп.з_барвами(п, _день(), {"база": "dark_brown"}, ролі)["вибір"]
            self.assertNotIn(в["база"], ролі.values())
            self.assertEqual(кс.нейтраль_коду(в["база"]).роль, "так")
            self.assertEqual({р: в[р] for р in ролі}, ролі)

    def перевірити_чотири_руки(self, п, набір, ролі):
        from ядро import запит

        в = набір["вибір"]
        база, акцент = ролі["основа"], ролі["акцент"]
        названі = {дріт: ролі[р] for р, дріт in (("світле", "light"), ("акцент", "accent"), ("темне", "dark")) if р in ролі}
        тло = {р: в[р] for р in ("акцент", "світле", "темне") if р in в}
        рішення = {"схема": в["схема"], "ід_палітри": набір["ід"], "палітра": тло}
        self.assertEqual(гп.показаний_набір(п, _день(), рішення)["вибір"], в)
        особа = КольориДня.людина(п["sex"], база, акцент, схема=в["схема"])
        особа["палітра"].update(тло, сім_я_акценту=в.get("сім_я_акценту"))
        особа["палітра"]["автори"].update({р: "conversation" for р in ролі if р != "основа"})
        особа["палітра"]["вибір_кольору"]["насиченість"] = в.get("гама")
        день = добір.день(особа)
        клони = добір.ВзятаПалітраВДоборі.клони
        каталог = [річ for код in ролі.values() for річ in клони(добір.ВЕРХ, код, 3)]
        for рука in (1, 2):
            пул = добір.пул.зібрати(день, рука, 37, каталог, профіль=особа)
            з = запит.запит("складання", пул, день, особа)
            тіло = json.loads(з.модель["messages"][0]["content"])
            кольори = тіло["person"]["palette"]["value"]
            self.assertIn(гп.ВІДТІНКИ[база]["hex"], кольори["base"]["colour"])
            for роль, код in названі.items():
                барва = кольори["palette_colours"][роль]
                self.assertEqual((барва["colour"].split()[0], барва["chosen_by"]), (код, "conversation"))
            н = тіло["pool"]["cols"].index("n")
            self.assertEqual({пул.записи[р[н]].ід.split("/")[0] for р in тіло["pool"]["rows"]}, set(ролі.values()))
        for рука in (3, 4):
            з = запит.запит_без_коду("образ", рука, 7, день, особа, модель={"вікно": 200000})
            запитані = json.loads(з.модель["messages"][0]["content"])["main_color"]
            self.assertEqual({к["role"]: к["colour"].split()[-1] for к in запитані},
                             {р: гп.ВІДТІНКИ[к]["hex"] for р, к in dict(названі, base=база).items()})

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


class КольориДня(unittest.TestCase):
    @staticmethod
    def людина(стать, основа, акцент, автор="conversation", схема=кс.КОЛОР_БЛОК):
        п = dict(профіль(ТЕМНА), sex=стать)
        п["палітра"] = {"схема": схема, "схема_стилістки": True, "акцент": акцент, "автори": {"акцент": автор},
                        "вибір_кольору": {"база": основа, "база_hex": гп.ВІДТІНКИ[основа]["hex"],
                                          "насиченість": "насичені", "обрала": {"base": автор}}}
        return п

    def test_руки_бачать_лише_її_ролі(self):
        from ядро import запит
        for стать in ("woman", "man"):
            for основа, акцент in (("deep_blue", "moderate_red"), ("strong_blue", "vivid_yellow")):
                for автор in ("her", "conversation"):
                    for база, яскравий in ((True, True), (False, True), (True, False), (False, False)):
                        п = self.людина(стать, основа, акцент, автор)
                        в = п["палітра"]
                        if not база:
                            в["вибір_кольору"]["обрала"]["base"] = "stylist"
                        if not яскравий:
                            в["автори"]["акцент"] = "stylist"
                        с = добір.день(п)
                        for рука in (3, 4):
                            з = запит.запит_без_коду("образ", рука, 7, с, п, модель={"вікно": 200000})
                            дані = json.loads(з.модель["messages"][0]["content"])
                            поле = дані.get("main_color")
                            if not яскравий:
                                self.assertEqual(поле, с.план_палітри["поля_дроту"]["base"] if база else None)
                                continue
                            ролі = {к["role"]: к["colour"].split()[-1] for к in поле}
                            очікувані = {"accent": гп.ВІДТІНКИ[акцент]["hex"]}
                            if база:
                                очікувані["base"] = гп.ВІДТІНКИ[основа]["hex"]
                            self.assertEqual(ролі, очікувані)
                            self.assertIn("single accent", str(дані["task"]["input"]))

    def test_тло_назвала_сама(self):
        from ядро import запит
        п = self.людина("man", "deep_blue", "moderate_red", "stylist")
        п["палітра"].update(темне="black", світле="white", автори={"темне": "her", "світле": "conversation"})
        for рука in (3, 4):
            з = запит.запит_без_коду("образ", рука, 7, добір.день(п), п, модель={"вікно": 200000})
            дані = json.loads(з.модель["messages"][0]["content"])
            self.assertEqual({к["role"] for к in дані["main_color"]}, {"dark", "light"})
            self.assertNotIn("single accent", str(дані["task"]["input"]))

    def test_названа_пара_і_сусідні_кольори(self):
        from ядро import під_день, річ
        from ядро.величини import річ_у_схемі
        взуття = ("взуття", "kind boots | warms moderately")
        for стать in ("woman", "man"):
            п = self.людина(стать, "strong_blue", "vivid_yellow")
            с = добір.день(п)
            кольори = с.план_палітри["кольори"]
            self.assertEqual(кс.клас_коду(кольори, "dark_brown"), кс.НЕЙТРАЛЬ)
            self.assertIsNone(кольори["акцент"])
            self.assertIsNone(кольори["гама"])
            каталог = [добір.точної_барви(f"{код}/{слот[0]}-{і}", слот, код)
                       for слот in (добір.ВЕРХ, добір.НИЗ, взуття)
                       for код in ("strong_blue", "vivid_yellow", "black", "white", "dark_brown", "vivid_red", "vivid_green")
                       for і in range(3 if код in ("strong_blue", "vivid_yellow") else 14)]
            готовий, рядки, вибір = добір.ВзятаПалітраВДоборі.зріз(self, п, каталог)
            self.assertFalse({"vivid_green", "vivid_red"} & {к for к, _ in рядки})
            self.assertTrue(any(готовий.записи[р["n"]].ід.startswith("black/взуття") for к, р in рядки))
            self.assertEqual(вибір["scheme_colours"]["neutrals"], "part_of_scheme")
            for верх, вердикт in (("strong_blue", "так"), ("vivid_red", "ні")):
                речі = [річ.читати(добір.точної_барви(код, слот, код))
                        for слот, код in ((добір.ВЕРХ, верх), (добір.НИЗ, "vivid_yellow"), (взуття, "black"))]
                ролі = річ_у_схемі.виміряти(речі, під_день.день(с))
                self.assertEqual({к: р.вердикт for к, р in ролі.речі.items()},
                                 {верх: вердикт, "vivid_yellow": "так", "black": "так"})

    def test_тихого_дня_її_пари_не_ганимо_а_чужу_ганимо(self):
        from ядро import під_день, річ
        from ядро.величини import барви_образу
        for автор, вада in (("conversation", False), ("stylist", True)):
            д = під_день.день(добір.день(self.людина("woman", "strong_blue", "vivid_yellow", автор), мета="conceal"))
            речі = [річ.читати(добір.точної_барви(код, слот, код))
                    for слот, код in ((добір.ВЕРХ, "strong_blue"), (добір.НИЗ, "vivid_yellow"))]
            коди = {з[0] for з in барви_образу.виміряти(речі, д).заяви}
            self.assertEqual(барви_образу.ПРОТИЛЕЖНІ in коди, вада)

    def test_власна_схема_й_гама(self):
        п = self.людина("woman", "dark_green", "strong_pink")
        план = lambda: добір.день(п).план_палітри["кольори"]
        self.assertEqual(кс.клас_коду(план(), "light_green"), кс.СХЕМА)
        п["палітра"]["вибір_кольору"]["обрала"]["saturation"] = "her"
        self.assertEqual(план()["гама"], "насичені")
        п["палітра"]["схема_стилістки"] = False
        self.assertEqual(план()["сім_ї"], кс.СІМ_Ї)
        пара = {"основа": "deep_blue", "акцент": "moderate_red"}
        for явна in (False, True):
            набір = гп.з_барвами(профіль(ТЕМНА), _день(), {"схема": "тріада", "явна_схема": явна}, пара)
            self.assertEqual(набір["вибір"]["схема"] == "тріада", явна)

    def test_лише_дві_родини_поки_вона_сама_не_обрала_схему(self):
        п = self.людина("woman", "very_light_purple", "light_purplish_pink", схема="аналогова")
        for явна in (False, True):
            п["палітра"]["схема_стилістки"] = not явна
            план = добір.день(п).план_палітри["кольори"]
            self.assertEqual("blue" in план["сім_ї"], явна)
        п = self.людина("man", "strong_blue", "vivid_yellow")
        п["палітра"]["автори"]["акцент"] = "stylist"
        self.assertEqual(добір.день(п).план_палітри["кольори"]["сім_ї"], кс.СІМ_Ї)
