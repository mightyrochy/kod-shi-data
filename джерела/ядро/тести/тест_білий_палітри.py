"""Пряма відповідь про білий у меню й штатному запиті палітри (#6675)."""
from copy import deepcopy
import json
from unittest import TestCase

from вибір_дня import прийняти, промпт
from екран_палітри import опис_стану, палітри
from портрет_вхід import підстава_білого
from ядро.відтінки import ВІДТІНКИ
from ядро.кольори_схеми import СХЕМИ
from ядро.палітра_дня import вхід_вибору
from ядро.ситуація import порожня
from ядро.тести.тест_одне_вікно import ПРОФІЛЬ_ГЛИБОКИЙ


def _вхід(білий):
    профіль = deepcopy(ПРОФІЛЬ_ГЛИБОКИЙ)
    профіль["драп"] = {"метал": "золото", "нейтралі": "холодні"}
    if білий is not None:
        профіль["драп"]["білий"] = білий
    return вхід_вибору({"профіль": профіль}, порожня("2026-12-19"))


def _колір(ключ):
    return {"база": ключ, "база_hex": ВІДТІНКИ[ключ]["hex"], "обрала": {"base": "her"}}


class БілийПалітри(TestCase):
    def test_чотири_відповіді_узгоджують_екран_і_запит(self):
        меню_без_поради = None
        for білий, стан, перший in (("оптичний", "preferred", "white"),
                                    ("вершковий", "preferred", "yellowish_white"),
                                    ("не бачу різниці", "no_difference", None), (None, "unknown", None)):
            with self.subTest(білий=білий):
                вхід = _вхід(білий)
                до = deepcopy(вхід)
                меню = json.loads(палітри(вхід))
                на_екран = меню.pop("білий")
                запит = json.loads(промпт(вхід)["промпт"])
                на_дріт = запит["white_preference"]
                self.assertEqual((на_дріт["status"], на_дріт["preferred"]), (стан, перший))
                self.assertEqual(на_дріт["examples"][0], перший or "white")
                self.assertEqual(на_екран, {**на_дріт, "examples": [{"ключ": к, "hex": ВІДТІНКИ[к]["hex"]}
                                                                  for к in на_дріт["examples"]]})
                self.assertNotEqual(ВІДТІНКИ["white"]["hex"].lower(), "#ffffff")
                self.assertNotEqual(ВІДТІНКИ["yellowish_white"]["hex"].lower(), "#f4e9d2")
                self.assertEqual((запит["person"]["undertone"]["class"], запит["person"]["metal"]),
                                 ("not_asserted", ["gold"]))
                self.assertEqual(вхід, до)
                if меню_без_поради is None:
                    меню_без_поради = меню
                self.assertEqual(меню, меню_без_поради)

    def test_старі_відповіді_і_пропуск_на_межі_нормалізації(self):
        for слово, код in (("cream", "yellowish_white"), ("оптичний", "white"), ("чисто-білий", "white"),
                           ("теплий", "yellowish_white"), ("холодний", "white"), ("срібло", "white")):
            with self.subTest(слово=слово):
                self.assertEqual(підстава_білого({"драп": {"білий": слово}})["preferred"], код)
        self.assertEqual(підстава_білого({"драп_сирий": {"білий": "optical"},
                                         "самозвіт": {"білий": "cream"}})["preferred"], "yellowish_white")
        self.assertEqual(підстава_білого({"драп": {"білий": "не знаю"}})["status"], "unsure")
        self.assertEqual(json.loads(палітри({"шкіра": ["#a8754f"]}))["білий"]["status"], "unknown")

    def test_пять_схем_і_власний_чи_делегований_вибір(self):
        for схема in СХЕМИ:
            with self.subTest(схема=схема):
                сумісна = схема in ("тональна", "нейтрали+акцент")
                самостійно = опис_стану({"її": {"схема": схема}})
                делеговано = опис_стану({"стилістка": {"вибір": {"схема": схема, "обрала": {"scheme": "stylist"}}}})
                self.assertEqual(самостійно["білий_як_основа"], сумісна)
                self.assertEqual(делеговано["білий_як_основа"], сумісна)
                self.assertEqual(делеговано["вибір"]["обрала"]["scheme"], "stylist")

        яскравий = _колір("vivid_red")
        відома_основа = опис_стану({"її": {"вибір_кольору": яскравий}})
        self.assertFalse(відома_основа["білий_як_основа"])
        self.assertEqual(відома_основа["вибір"]["вибір_кольору"]["база"], "vivid_red")
        self.assertTrue(опис_стану({})["білий_як_основа"])
        self.assertTrue(опис_стану({"її": {"вибір_кольору": _колір("white")}})["білий_як_основа"])

        акцент_кольором = опис_стану({"її": {"схема": "нейтрали+акцент", "вибір_кольору": яскравий}})
        self.assertTrue(акцент_кольором["кольори"]["обраний_акцент"])
        self.assertFalse(акцент_кольором["білий_як_основа"])
        акцент_окремо = опис_стану({"її": {"схема": "нейтрали+акцент", "сім_я_акценту": "red",
                                         "вибір_кольору": _колір("yellowish_white")}})
        self.assertEqual(акцент_окремо["кольори"]["акцент"], ("red",))
        self.assertTrue(акцент_окремо["білий_як_основа"])
        автор_стилістка = {"вибір": {"схема": "тональна", "обрала": {"scheme": "stylist"}}}
        self.assertFalse(опис_стану({"її": {"вибір_кольору": яскравий},
                                     "стилістка": автор_стилістка})["білий_як_основа"])

    def test_порада_не_пише_вибір_ані_не_перебиває_вже_обране(self):
        вхід = _вхід("вершковий")
        self.assertEqual(прийняти(вхід)["вибір"]["обрала"]["base"], "code_rank")
        вхід.update(схема="нейтрали+акцент", вибір_кольору=_колір("vivid_red"))
        запит = json.loads(промпт(вхід)["промпт"])
        self.assertEqual(запит["fixed"]["accent_colour"]["colour"], ВІДТІНКИ["vivid_red"]["hex"])
        прийнято = прийняти(вхід, '{"scheme":"triad","base":"yellowish_white","accent":"yellow","saturation":"muted"}')
        вибір = прийнято["вибір"]
        self.assertEqual((вибір["схема"], вибір["вибір_кольору"]["база"], вибір["обрала"]["base"]),
                         ("нейтрали+акцент", "vivid_red", "her"))
