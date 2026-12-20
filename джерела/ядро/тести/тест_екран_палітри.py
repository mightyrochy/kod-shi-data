"""#6213. Екран бере варіанти зі словника, а кольори та пояснення з вибору дня."""
import json
import sys
import unittest
from unittest.mock import patch

import bridge
import внутрішня_мова as ВМ
from екран_палітри import опис_стану
from ядро.відтінки import ВІДТІНКИ
from ядро.кольори_схеми import СХЕМИ
from ядро.палітра_дня import з_вибором, кольори_вибору, портрет_і_палітра
from ядро.ситуація import порожня
from вибір_дня import блок_дротом, дані_промпта, перелік, прийняти


class ЕкранПалітри(unittest.TestCase):
    def test_палітра_і_стан_без_старого_рахунку(self):
        with patch.dict(sys.modules, {"міст_основи": None, "вибір_палітри": None, "палітра_специфікація": None}):
            меню = json.loads(bridge.виклик("палітри", "{}"))
            стан = json.loads(bridge.виклик("стан_палітри", {}))
        self.assertEqual(меню["гілки"], [{"схема": схема} for схема in СХЕМИ])
        чипи = меню["основи"]["нейтралі"] + меню["основи"]["кольори"]
        self.assertEqual(len(чипи), len(ВІДТІНКИ))
        self.assertEqual({ч["ключ"]: ч["hex"] for ч in чипи}, {к: з["hex"] for к, з in ВІДТІНКИ.items()})
        self.assertIsNone(стан["кольори"])
        заяви = стан["повідомлення"]["пал-стан"]["statements"]
        self.assertEqual({(з["code"], з["choice"], з["rank"], з["values"]["value"]) for з in заяви},
                         {("palette_choice_part", "pending", None, None)})
        self.assertNotIn("пал-нота", стан["повідомлення"])

    def test_порада_за_відомою_родиною_очей_не_міняє_переліку(self):
        зелений = json.loads(bridge.виклик("палітри", {"колір_очей": "green"}))
        синій = json.loads(bridge.виклик("палітри", {"колір_очей": "blue"}))
        self.assertEqual(зелений["основи"], синій["основи"])
        self.assertEqual(зелений["акцент_очей"]["families"], ["green"])
        self.assertEqual(синій["акцент_очей"]["families"], ["blue"])
        self.assertNotEqual(зелений["акцент_очей"]["зразки"], синій["акцент_очей"]["зразки"])

    def test_порада_утримує_ненадійний_або_відсутній_колір(self):
        for колір in ({}, {"очі": "#759087"}, {"очі": "#759087", "source": "uncontrolled"},
                      {"очі": "#77aee5", "колір_очей": "blue", "колорит": {
                          "поля": {"skin_depth": "mid_deep", "hair_depth": "deep", "eye_family": None},
                          "невідомо": {"eye_family": "hidden"}}}):
            with self.subTest(колір=колір):
                меню = json.loads(bridge.виклик("палітри", колір))
                self.assertIsNone(меню["акцент_очей"])
                self.assertEqual(sum(map(len, меню["основи"].values())), len(ВІДТІНКИ))

    def test_порада_спільна_зі_стилісткою_і_шанує_стик_та_нейтралі(self):
        колір = {"очі": "#5b98b8", "source": "spectro"}
        меню = json.loads(bridge.виклик("палітри", колір))
        порада = меню["акцент_очей"]
        self.assertEqual((порада["families"], порада["source"], порада["status"]),
                         (["blue", "blue_green"], "spectro", "measured"))
        спільна = дані_промпта(перелік(колір))["eye_accent"]
        self.assertEqual(спільна, {к: порада[к] for к in спільна})
        очікувані = {код for код in ВІДТІНКИ if not (блок := блок_дротом(код))["neutral"]
                     and set(блок["families"]).intersection(спільна["families"])}
        self.assertEqual(set(порада["зразки"]), очікувані)
        self.assertTrue(any(len(назви) == 2 for назви in порада["зразки"].values()))
        self.assertIsNone(дані_промпта(перелік({"очі": "#759087"}))["eye_accent"])

    def test_її_відповідь_переважає_старий_зразок_і_мякість_окрема_від_родини(self):
        поля = {"skin_depth": "mid_deep", "hair_depth": "deep", "eye_family": "green"}
        колір = {"очі": "#77aee5", "колір_очей": "blue", "колорит": {"поля": поля, "слово": ["eye_family"]}}
        поради = []
        for ясність in (None, "clear", "soft"):
            поля["clarity"] = ясність
            порада = json.loads(bridge.виклик("палітри", колір))["акцент_очей"]
            self.assertEqual((порада["families"], порада["source"], порада["status"]),
                             (["green"], "self_report", "self_report"))
            поради.append(порада)
        self.assertEqual([п["soft_portrait"] for п in поради], [None, False, True])
        self.assertTrue(all(п["зразки"] == поради[0]["зразки"] for п in поради))

    def test_напрям_світлоти_не_змінює_гаму_чи_перелік_споріднених_зразків(self):
        for родина, глибина, ясність, очікувані in (
            ("brown", "deep", "soft", {"dark_reddish_brown", "dark_yellowish_pink", "dark_grayish_reddish_brown"}),
            ("blue", "light", "clear", {"pale_blue", "very_pale_purple"}),
        ):
            with self.subTest(родина=родина, глибина=глибина):
                поля = {"skin_depth": "mid_deep", "hair_depth": "deep", "eye_family": родина,
                        "eye_depth": глибина, "clarity": ясність}
                колір = {"колорит": {"поля": поля}}
                меню = json.loads(bridge.виклик("палітри", колір))
                порада = меню["акцент_очей"]
                self.assertEqual(порада["eye_depth"]["value"], глибина)
                self.assertLessEqual(очікувані, set(порада["за_світлотою"]))
                self.assertLess(set(порада["за_світлотою"]), set(порада["зразки"]))
                поля.pop("eye_depth")
                без_глибини = json.loads(bridge.виклик("палітри", колір))
                self.assertEqual(меню["основи"], без_глибини["основи"])
                self.assertEqual(порада["зразки"], без_глибини["акцент_очей"]["зразки"])
                self.assertEqual(без_глибини["акцент_очей"]["за_світлотою"], [])

    def test_рішення_та_кольори_плану_на_екрані(self):
        прийнято = прийняти({"шкіра": ["#deb295"], "волосся": ["#e5cd99"], "очі": "#759087"},
                            '{"scheme":"neutrals_plus_accent","base":"white","accent":"blue","saturation":"muted"}')
        стан = опис_стану({"стилістка": прийнято})
        рішення = прийнято["вибір"]
        кольори = кольори_вибору(рішення["схема"], рішення["вибір_кольору"], рішення["сім_я_акценту"])
        self.assertEqual(стан["кольори"], кольори)
        self.assertEqual(стан["вибір"]["обрала"], dict(scheme="stylist", base="stylist", saturation="stylist"))
        self.assertEqual(стан["вибір"]["вибір_кольору"]["база_hex"], ВІДТІНКИ["white"]["hex"])
        self.assertIn("пал-нота", стан["повідомлення"])

    def test_її_чип_у_нейтралях_з_акцентом(self):
        for код, автор, сім_я, обраний_акцент in (
            ("vivid_red", "her", "red", True),
            ("vivid_red", "conversation", "red", True),
            ("deep_blue", "her", "violet", False),
        ):
            with self.subTest(код=код, автор=автор):
                чип = ВІДТІНКИ[код]
                її = {"схема": "neutrals_plus_accent", "вибір_кольору": {
                    "база": код, "база_hex": чип["hex"], "база_назва": чип["uk"],
                    "насиченість": "насичені", "обрала": {"base": автор, "saturation": "her"}}}
                інший_акцент = {"вибір": {"сім_я_акценту": "violet"}}
                стан = json.loads(bridge.виклик("стан_палітри", {"її": її, "стилістка": інший_акцент}))
                self.assertEqual(стан["кольори"]["акцент"], [сім_я])
                self.assertEqual(стан["кольори"].get("обраний_акцент", False), обраний_акцент)
                self.assertEqual(стан["треба_обрати"], not обраний_акцент)
                self.assertEqual(стан["вибір"]["обрала"]["base"], автор)
                self.assertEqual(стан["вибір"]["вибір_кольору"]["база"], код)
                заяви = стан["повідомлення"]["пал-стан"]["statements"]
                self.assertEqual(any(з["part"] == "base" for з in заяви), not обраний_акцент)

    def test_слово_жінки_і_давній_ключ_основи(self):
        її = {"схема": "tonal", "автор_схеми": "conversation", "вибір_кольору": {
            "база": "синій·холодна·L45·середні", "база_hex": "#356996", "база_назва": "синій",
            "насиченість": "середні", "обрала": {"base": "her", "saturation": "conversation"}}}
        рішення = {"схема": "тріада", "гама": "насичені", "вибір_кольору": {"база_hex": "#000000"},
                   "обрала": dict(scheme="stylist", base="stylist", saturation="stylist")}
        стан = опис_стану({"її": її, "стилістка": {"вибір": рішення}})
        self.assertEqual(стан["вибір"]["схема"], "тональна")
        self.assertEqual(стан["вибір"]["вибір_кольору"]["база_hex"], "#356996")
        self.assertEqual(стан["вибір"]["гама"], "середні")
        self.assertEqual(стан["вибір"]["обрала"], dict(scheme="conversation", base="her", saturation="conversation"))

    def test_давня_типова_основа_і_порада_не_стають_вибором(self):
        нота = ВМ.повідомлення("palette_default_scheme", ВМ.заява("first_scheme_of_advice", scheme="tonal"))
        for позначка in ("типова_основа", "база_за_замовчуванням", "база_з_речі"):
            with self.subTest(позначка=позначка):
                її = {"вибір_кольору": {"база": "white", "база_hex": "#ffffff", позначка: True}}
                стан = опис_стану({"її": її, "стилістка": {"повідомлення": нота}})
                self.assertEqual(стан["вибір"]["вибір_кольору"], {})
                self.assertNotIn("пал-нота", стан["повідомлення"])

    def test_ручна_гама_і_сім_я_акценту_на_екрані_та_у_збиранні(self):
        її = {"схема": "нейтрали+акцент", "вибір_кольору": {"насиченість": "приглушені",
                                                               "обрала": {"saturation": "her"}}}
        колір = {"шкіра": ["#deb295"], "волосся": ["#e5cd99"], "очі": "#759087"}
        вибір = прийняти({**колір, **її}, '{"base":"white","accent":"violet","saturation":"vivid"}')
        екран = опис_стану({"її": її, "стилістка": вибір})
        вхід = з_вибором({"профіль": {"палітра": її, "колір": колір}}, вибір)
        палітра = вхід["профіль"]["палітра"]
        self.assertEqual(палітра["сім_я_акценту"], "violet")
        self.assertEqual(палітра["вибір_кольору"]["насиченість"], "приглушені")
        _, план = портрет_і_палітра(вхід, порожня("2026-12-14"))
        self.assertEqual(екран["кольори"], план["кольори"])
        self.assertEqual(екран["кольори"]["акцент"], ("violet",))
        self.assertEqual(екран["вибір"]["гама"], "приглушені")


if __name__ == "__main__":
    unittest.main()
