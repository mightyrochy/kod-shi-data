"""Вибір палітри дня наново (#6213, `вибір_дня`): стилістка обирає схему, основу, сім'ю акценту, гаму й місце акценту за
людиною й днем; код дає закриті переліки й судить лише точне. Рангів, ваг, «fit», вікон людини й драбини світлоти нема."""
import json
import unittest
from pathlib import Path

import вибір_дня as ВД
from ядро import кольори_схеми as кс
from ядро import палітра_дня
from ядро.відтінки import ВІДТІНКИ

_СТЕНД = Path(__file__).resolve().parents[2] / "стенд_вх.json"


def _вхід(**зміни):
    with open(_СТЕНД, encoding="utf-8") as файл:
        вхід = json.load(файл)
    вхід.pop("каталог", None)
    вхід.update(зміни)
    return вхід


def _ключі(значення):
    """Усі ключі вкладених об'єктів: рангів і ваг у даних промпту нема."""
    if isinstance(значення, dict):
        return set(значення) | set().union(*(_ключі(в) for в in значення.values())) if значення else set()
    if isinstance(значення, list):
        return set().union(*(_ключі(в) for в in значення)) if значення else set()
    return set()


def _відповідь(**поля):
    return json.dumps(dict({"scheme": "tonal", "scheme_reasons": [], "base": "strong_blue", "base_reasons": [],
                            "saturation": "vivid"}, **поля))


def _крок2(вхід, **поля):
    """Крок 1 (промпт) і крок 2 з відповіддю моделі."""
    р1 = ВД.вибір_палітри(вхід)
    return ВД.вибір_палітри(dict(вхід, відповідь_моделі=_відповідь(**поля), промпт=р1.get("промпт")))


class ПерелікБезРангів(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.перелік = ВД.перелік(_вхід())

    def test_схеми_у_порядку_надійності_корпусу_кодами_без_рангу(self):
        self.assertEqual(self.перелік["схеми"], ["neutrals_plus_accent", "tonal", "analogous", "muted_complementary",
                                                 "triad"])
        self.assertEqual(ВД.схеми(), [ВД._НА_ДРОТІ[с] for с in кс.СХЕМИ])

    def test_основи_усі_блоки_словника_кодом_сім_єю_світлотою_гамою_нейтраллю(self):
        основи = self.перелік["основи"]
        self.assertEqual({о["id"] for о in основи}, set(ВІДТІНКИ))
        for о in основи:
            self.assertEqual(set(о), {"id", "families", "lightness", "saturation", "neutral"})
        blue = next(о for о in основи if о["id"] == "strong_blue")
        self.assertEqual((blue["families"], blue["saturation"], blue["neutral"]), (["blue"], "vivid", False))
        чорна = next(о for о in основи if о["id"] == "black")
        self.assertEqual((чорна["families"], чорна["saturation"], чорна["neutral"]), ([], "any", True))

    def test_гаму_якої_вона_обрала_звужує_смугу_і_лишає_нейтралі(self):
        основи = ВД.основи("приглушені")
        self.assertTrue(основи)
        self.assertTrue(all(о["saturation"] in ("any", "muted") for о in основи))
        self.assertIn("black", {о["id"] for о in основи})

    def test_людина_без_вікон_і_без_нових_чисел(self):
        особа = self.перелік["особа"]
        self.assertEqual(set(особа) - {"metal"}, {"eyes", "hair", "skin", "undertone", "axes"})
        self.assertEqual(_ключі(особа) & {"window", "ladder", "fit", "rank", "weight", "contrast"}, set())

    def test_промпт_без_рангів_ваг_і_нотаток_коду(self):
        р = ВД.вибір_палітри(_вхід())
        self.assertEqual(р["лишила"], ["scheme", "base", "saturation"])
        промпт = json.loads(р["промпт"])
        текст = json.dumps(промпт, ensure_ascii=False)
        self.assertEqual(_ключі(промпт) & {"rank", "weight", "fit", "advised", "ladder", "window", "notes"}, set())
        for зайве in ("why_first_advice", "why_her_contrast"):
            self.assertNotIn(зайве, текст)
        self.assertIn("accent_families", текст)


class ПрийманняВідповіді(unittest.TestCase):
    def test_обране_стилісткою_з_переліку_приймається(self):
        р = _крок2(_вхід())
        в = р["вибір"]
        self.assertEqual((в["схема"], в["вибір_кольору"]["база"], в["вибір_кольору"]["база_hex"]),
                         ("тональна", "strong_blue", ВІДТІНКИ["strong_blue"]["hex"]))
        self.assertEqual(в["обрала"], {"scheme": "stylist", "base": "stylist", "saturation": "stylist"})
        self.assertEqual(в["гама"], "насичені")
        self.assertEqual(р["відхилено"], [])

    def test_основа_поза_переліком_не_береться(self):
        р = _крок2(_вхід(), base="coral_salmon_cream")
        self.assertEqual(р["вибір"]["обрала"]["base"], "code_rank")
        self.assertTrue(any(в.startswith("base_outside_list") for в in р["відхилено"]))

    def test_нейтральна_основа_лише_з_нейтралями_з_акцентом_і_тональною(self):
        р = _крок2(_вхід(), scheme="triad", base="black")
        self.assertEqual(р["вибір"]["обрала"]["base"], "code_rank")
        self.assertTrue(any(в.startswith("neutral_base_outside_scheme") for в in р["відхилено"]))
        р = _крок2(_вхід(), scheme="tonal", base="black")
        self.assertEqual(р["вибір"]["обрала"]["base"], "stylist")

    def test_сім_я_акценту_лише_для_нейтралей_з_акцентом(self):
        р = _крок2(_вхід(), scheme="neutrals_plus_accent", base="black", accent="red")
        self.assertEqual((р["вибір"]["сім_я_акценту"], р["вибір"]["обрала"]["accent"]), ("red", "stylist"))
        р = _крок2(_вхід(), scheme="neutrals_plus_accent", base="black", accent="magenta")
        self.assertIsNone(р["вибір"]["сім_я_акценту"])
        self.assertTrue(any(в.startswith("accent_outside_list") for в in р["відхилено"]))
        р = _крок2(_вхід(), scheme="tonal", base="strong_blue", accent="red")
        self.assertIsNone(р["вибір"]["сім_я_акценту"])

    def test_гама_нейтралі_від_стилістки_кольорової_основи_від_її_смуги(self):
        р = _крок2(_вхід(), base="moderate_red", saturation="vivid")
        self.assertEqual(р["вибір"]["гама"], "середні", "кольорова основа несе свою смугу")
        р = _крок2(_вхід(), base="black", saturation="muted")
        self.assertEqual(р["вибір"]["гама"], "приглушені")

    def test_причина_без_факту_у_вході_знімається(self):
        р = _крок2(_вхід(), scheme_reasons=["why_weather", "why_first_advice"])
        self.assertEqual(р["вибір"]["причини"]["scheme"], [])
        self.assertTrue(any(в.startswith("reason_not_in_data:why_weather") for в in р["відхилено"]))
        self.assertTrue(any(в.startswith("reason_outside_list:why_first_advice") for в in р["відхилено"]))

    def test_очі_причина_схеми_за_сім_єю_акценту(self):
        """K-PAL-02: «очі» — сім'я акценту (чи основи) серед сімей очей; стенд: очі blue_green і green."""
        р = _крок2(_вхід(), scheme="neutrals_plus_accent", base="black", accent="blue_green",
                   scheme_reasons=["why_her_eyes"])
        self.assertEqual(р["вибір"]["причини"]["scheme"], ["why_her_eyes"])
        р = _крок2(_вхід(), scheme="neutrals_plus_accent", base="black", accent="red", scheme_reasons=["why_her_eyes"])
        self.assertEqual(р["вибір"]["причини"]["scheme"], [])

    def test_без_моделі_нічого_не_обрано_а_не_вгадано(self):
        р = ВД.вибір_палітри(dict(_вхід(), без_моделі="мережа"))
        в = р["вибір"]
        self.assertEqual(в["обрала"], {"scheme": "code_rank", "base": "code_rank", "saturation": "code_rank"})
        self.assertIsNone(в["вибір_кольору"] and в["вибір_кольору"].get("база"))
        self.assertIsNone(в["сім_я_акценту"])

    def test_нечитана_відповідь_дає_один_повтор(self):
        р1 = ВД.вибір_палітри(_вхід())
        р = ВД.вибір_палітри(dict(_вхід(), відповідь_моделі="не json", промпт=р1["промпт"]))
        self.assertIn("промпт_повтору", р)
        р = ВД.вибір_палітри(dict(_вхід(), відповідь_моделі="знову не json"))
        self.assertEqual(р["вибір"]["обрала"]["scheme"], "code_rank")

    def test_що_вона_сказала_сама_лишається_її(self):
        вхід = _вхід(схема="аналогова", сім_я_акценту="blue",
                     вибір_кольору={"база": "strong_red", "база_hex": ВІДТІНКИ["strong_red"]["hex"],
                                    "база_назва": "red", "насиченість": "середні"})
        р1 = ВД.вибір_палітри(вхід)
        self.assertEqual(р1, {"нічого": True, "лишила": []})
        р = ВД.вибір_палітри(dict(вхід, відповідь_моделі=_відповідь(scheme="triad", base="black")))
        в = р["вибір"]
        self.assertEqual((в["схема"], в["вибір_кольору"]["база_hex"], в["гама"]),
                         ("аналогова", ВІДТІНКИ["strong_red"]["hex"], "середні"))
        self.assertEqual(в["обрала"]["scheme"], "her")

    def test_нейтралі_з_акцентом_без_сім_ї_акценту_лишають_її_стилістці(self):
        вхід = _вхід(схема="нейтрали+акцент",
                     вибір_кольору={"база": "black", "база_hex": "#000000", "база_назва": "чорний",
                                    "насиченість": "приглушені"})
        р = ВД.вибір_палітри(вхід)
        self.assertIn("промпт", р)
        self.assertEqual(р["лишила"], [])


class ЧерезПротокол(unittest.TestCase):
    def test_вибір_стилістки_доходить_до_палітри_з_сімєю_акценту(self):
        from ядро import протокол
        from ядро.тести import ситуації

        вх = _вхід()
        профіль = {"колір": {"шкіра": [вх["шкіра"]], "волосся": вх["волосся"], "очі": вх["очі"]},
                   "мірки": {"зріст": вх["зріст"], "обхвати": вх["обхвати"]}}
        модель = {"вікно": 1_000_000, "джерело_вікна": "model_docs", "вихід": 4_000}
        виклик = lambda д: json.loads(протокол.виклик(json.dumps(д, ensure_ascii=False)))
        в = виклик({"дія": "палітра", "вхід": {"профіль": профіль, "дата": ситуації.ДАТА, "модель": модель}})
        з = в["запити"][0]
        відповідь = json.dumps({"scheme": "neutrals_plus_accent", "scheme_reasons": [], "base": "black",
                                "base_reasons": [], "saturation": "medium", "accent": "blue_green",
                                "accent_place": "jewellery"})
        в = виклик({"дія": "відповідь", "сесія": з["сесія"], "ключ": з["ключ"], "відповідь": {"текст": відповідь}})
        self.assertTrue(в["кінець"])
        вибір = в["палітра"]["вибір"]
        self.assertEqual((вибір["схема"], вибір["сім_я_акценту"], вибір["місце_акценту"], вибір["гама"]),
                         ("нейтрали+акцент", "blue_green", "jewellery", "середні"))
        self.assertEqual(вибір["обрала"], {"scheme": "stylist", "base": "stylist", "accent": "stylist",
                                           "saturation": "stylist"})
        self.assertEqual(вибір["вибір_кольору"]["база"], "black")


class ПланДняЗКодуВибору(unittest.TestCase):
    def test_від_відповіді_стилістки_до_плану_дня(self):
        """Вибір стилістки → профіль збору (`з_вибором`) → план дня: тон основи з її коду, сім'я акценту — названа."""
        from ядро.тести import ситуації

        вх = _вхід()
        профіль = {"колір": {"шкіра": [вх["шкіра"]], "волосся": вх["волосся"], "очі": вх["очі"]},
                   "мірки": {"зріст": вх["зріст"], "обхвати": вх["обхвати"]}}
        с = ситуації.ситуація("с8")
        вхід = {"профіль": профіль}
        for відповідь, очікувано in (
                ({"scheme": "tonal", "base": "strong_blue", "saturation": "vivid"}, (("blue",), None, "насичені")),
                ({"scheme": "neutrals_plus_accent", "base": "black", "saturation": "medium", "accent": "red"},
                 (("red",), ("red",), "середні"))):
            вв = палітра_дня.вхід_вибору(вхід, с)
            р = ВД.вибір_палітри(dict(вв, відповідь_моделі=json.dumps(відповідь)))
            _, план = палітра_дня.портрет_і_палітра(палітра_дня.з_вибором(вхід, р), с)
            к = план["кольори"]
            self.assertEqual((к["сім_ї"], к["акцент"], к["гама"]), очікувано)
            self.assertFalse(план["дані"]["default_branch"])

    def test_без_вибору_план_дня_не_обрано(self):
        from ядро.тести import ситуації

        вх = _вхід()
        профіль = {"колір": {"шкіра": [вх["шкіра"]], "волосся": вх["волосся"], "очі": вх["очі"]},
                   "мірки": {"зріст": вх["зріст"], "обхвати": вх["обхвати"]}}
        с = ситуації.ситуація("с8")
        вв = палітра_дня.вхід_вибору({"профіль": профіль}, с)
        р = ВД.вибір_палітри(dict(вв, без_моделі="мережа"))
        _, план = палітра_дня.портрет_і_палітра(палітра_дня.з_вибором({"профіль": профіль}, р), с)
        self.assertIsNone(план["кольори"] if план else None)

    """`кольори_схеми` бере тон основи й сім'ю акценту з вибраного коду, а не з рис обличчя; чого вибір не дав —
    «не обрано»."""

    def _кольори(self, схема, основа, сім_я=None, обрана=True, гама=None):
        вибір = {"база_hex": ВІДТІНКИ[основа]["hex"], "насиченість": гама} if основа else {}
        return палітра_дня._кольори_схеми({"схема": схема}, вибір, сім_я, обрана)

    def test_тон_з_hex_основи(self):
        к = self._кольори("тональна", "strong_blue")
        self.assertEqual((к["схема"], к["сім_ї"], к["нейтралі_в_схемі"]), ("тональна", ("blue",), False))

    def test_сім_я_акценту_називає_стилістка(self):
        к = self._кольори("нейтрали+акцент", "black", "red")
        self.assertEqual((к["акцент"], к["нейтралі_в_схемі"]), (("red",), True))

    def test_нейтральна_основа_без_сім_ї_акценту_не_обрано(self):
        self.assertIsNone(self._кольори("нейтрали+акцент", "black"))

    def test_схема_за_замовчуванням_не_обрано(self):
        self.assertIsNone(self._кольори("тональна", "strong_blue", обрана=False))

    def test_основи_нема_не_обрано(self):
        self.assertIsNone(self._кольори("тональна", None))

    def test_гама_з_вибору(self):
        self.assertEqual(self._кольори("тональна", "strong_blue", гама="насичені")["гама"], "насичені")


if __name__ == "__main__":
    unittest.main()
