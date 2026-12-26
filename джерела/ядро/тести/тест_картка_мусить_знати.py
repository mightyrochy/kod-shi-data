"""Що картка каже кодом, коли модель промовчала: догляд після солоної дороги, ціна ходи, річ на її зоні (звірка #6704)."""
import json
from unittest import TestCase

import внутрішня_мова
from ядро import запит, оцінка_фото, розбір
from ядро.картка import СкладКартки, слова_знахідки
from ядро.поняття import Ситуація, Факт

_РЕЧІ = {"сукня": "сукня", "чоботи": "взуття", "пальто": "верхній_шар"}
_ПІДБОР = {"heel_source": "shop", "heel_cm": 7, "heel_shape": "wide", "movement": "walk"}


def _заява(код, речі, правило=None, **факти):
    return {"ід": f"{код}-{'-'.join(речі)}", "код": код, "значення": факти, "правило": правило, "речі": tuple(речі),
            "для_неї": слова_знахідки(код, факти)}


class КарткаМуситьЗнати(TestCase):
    def _межа(self, *заяви):
        склад = СкладКартки(рука=1, версія_ситуації=1, образ="o1", вирок="o1", заяви_картки=заяви,
                            речі=tuple({"н": і, "ід": і, "слот": с} for і, с in _РЕЧІ.items()))
        return запит.межа_картки(склад, Ситуація(1, {"подія": Факт("work", "вивела", "йду на роботу")}, {}))

    def _показ(self, межа, порад=1, порада_про=(), ще=()):
        день, = межа.день
        сукня = межа.реєстр["сукня"]
        відповідь = {"text": [{"about": [день, сукня], "says": "На роботу я взяла цю сукню."}, *ще], "unknown": [],
                     "advice": [{"about": [сукня, *порада_про], "says": f"Порада {'друга' if і else 'перша'}."}
                                for і in range(порад)]}
        return розбір._тексти_картки(відповідь, межа)[0]

    def _ід(self, межа, стан):
        н, = [н for н, ф in межа.факти.items() if ф["state"] == стан]
        return н

    def test_замша_в_сніг_надворі_порада_вдома_догляд(self):
        сніг = _заява("suede_in_dry_snow", ["пальто"], precipitation="snow")
        поради = [р["says"] for р in self._показ(self._межа(сніг))["advice"]]
        self.assertRegex(" ".join(поради), "(?i)струшуй сніг одразу")
        понад_дві = " ".join(р["says"] for р in self._показ(self._межа(сніг), порад=2)["advice"])
        self.assertRegex(понад_дві, "(?i)струшуй сніг одразу")
        self.assertRegex(поради[-1], "щіткою")
        під_сіллю = self._показ(self._межа(сніг, _заява("suede_under_salt_no_home_cleaning", ["пальто"])))["advice"]
        self.assertNotIn("щіткою", " ".join(р["says"] for р in під_сіллю))

    def test_сіль_каже_код_поза_двома_порадами_а_моделі_її_не_дають(self):
        сіль = (_заява("suede_under_salt_no_home_cleaning", ["чоботи"]),
                _заява("salt_slush_warmer_wears_faster", ["пальто"]))
        межа = self._межа(*сіль)
        self.assertNotIn("сіль", json.dumps(межа.вхід(), ensure_ascii=False))
        self.assertNotIn("Готова дія", " ".join(запит.договір_картки(межа, "uk")["rules"]))
        порада = [р["says"] for р in self._показ(межа, порад=2)["advice"]]
        self.assertEqual(порада[:2], ["Порада перша.", "Порада друга."])
        self.assertEqual(len(порада), 4)
        self.assertRegex(порада[2], "сіль з дороги.*Водою чи оцтом сама не чисти.*фахівцям")
        self.assertRegex(порада[3], "вовну, шовк і шкіру.*Почисти цю річ одразу після виходу")
        запас = розбір.запас_картки(межа)
        self.assertEqual([р["says"] for р in запас["advice"]], порада[2:])
        self.assertFalse([р for р in запас["fallback"] if "сіль" in р["says"]], "раз, а не двічі")

    def test_сіль_про_дві_речі_одним_рядком(self):
        заяви = [_заява("suede_under_salt_no_home_cleaning", [і]) for і in ("чоботи", "пальто")]
        межа = self._межа(*заяви)
        рядок, = межа.рядки_догляду()
        for і in ("чоботи", "пальто"):
            self.assertIn(межа.факти[межа.реєстр[і]]["label"], рядок["says"].lower())

    def test_ціну_ходи_і_річ_на_її_зоні_каже_код_з_назвою_речі_без_повтору(self):
        for заява, слово in ((_заява("heel_cost_on_walk", ["чоботи"], "K-SHO-16", **_ПІДБОР), "підбора 7 см"),
                             (_заява("short_step_on_walk", ["сукня"], cost="short_step_on_walk"), "вкорочує крок"),
                             (_заява("may_slip_on_active_day", ["сукня"], movement=["dance"]), "зсуватися"),
                             (_заява("narrow_step_on_stairs_or_knees", ["сукня"]), "сходи"),
                             (_заява("lightest_item_on_goal_zone", ["сукня"], zone="hips"), "найсвітліша")):
            with self.subTest(заява["код"]):
                межа = self._межа(заява)
                н = межа.реєстр[заява["ід"]]
                річ = межа.факти[межа.реєстр[заява["речі"][0]]]["label"]
                речення = self._показ(межа)["text"]
                self.assertEqual(len(речення), 2)
                self.assertRegex(речення[1]["says"].lower(), f"^{річ}: .*{слово}")
                self.assertTrue(межа.скаже_код(н), "другого виклику моделі не варте")
                сказала = {"about": [межа.реєстр[заява["речі"][0]], н], "says": "Про це я тобі кажу."}
                self.assertEqual(len(self._показ(межа, ще=[сказала])["text"]), 2, "сказане моделлю код не повторює")

    def test_підбор_код_каже_лише_коли_є_що_зважити_на_ногах(self):
        низький = {**_ПІДБОР, "heel_cm": 2}
        for код, факти, мусить in (("heel_cost_on_walk", _ПІДБОР, True), ("heel_cost_on_walk", низький, False),
                                   ("heel_cost_on_surface", {**_ПІДБОР, "surface": "cobblestones"}, True),
                                   ("heel_cost_long_day", {**_ПІДБОР, "movement": "dance"}, True),
                                   ("heel_cost_long_day", {**_ПІДБОР, "movement": "stand"}, True),
                                   ("heel_cost_long_day", {**_ПІДБОР, "movement": "sport"}, False)):
            with self.subTest(код, см=факти["heel_cm"], рух=факти["movement"]):
                межа = self._межа(_заява(код, ["чоботи"], "K-SHO-16", **факти))
                self.assertEqual(self._ід(межа, код) in межа.обовʼязкові(), мусить)

    def test_колготки_раз(self):
        """Дія одна на сукню й чоботи: названо її номер — сказано, хоч речі в пораді названо не всі."""
        ноги = _заява("legs_without_own_layer", ["сукня", "чоботи"], weather_band="cold")
        межа = self._межа(ноги)
        дія = self._ід(межа, "finding_action")
        self.assertEqual([р["says"] for р in self._показ(межа, порада_про=[дія])["advice"]], ["Порада перша."])
        self.assertIn("колготки", self._показ(межа)["advice"][0]["says"], "модель промовчала — каже код")
        # відкрита пара в холод: колготки вже радить знахідка про ноги
        відкрита = _заява("open_shoe_in_cold", ["чоботи"])
        дії = " ".join(р["says"] for р in self._межа(ноги, відкрита).поради_дій({"text": [], "advice": []}))
        self.assertEqual(дії.count("колготки"), 1)
        self.assertIn("на довгу дорогу візьми закриту", дії)
        дії = self._межа(відкрита).поради_дій({"text": [], "advice": []})
        self.assertIn("щільні колготки чи шкарпетки", дії[0]["says"])

    def test_холод_слизьке_й_псування_код_каже_понад_дві_поради_стилістки(self):
        """Рішення менеджера 26.12 (#5653): дві поради — від моделі, а без цього їй буде холодно чи зіпсується річ."""
        межа = self._межа(_заява("pile_on_wet_road", ["чоботи"]), _заява("legs_without_own_layer", ["сукня", "чоботи"], weather_band="cold"),
                          _заява("outer_layer_soaks_in_rain", ["пальто"]))
        порада = [р["says"] for р in self._показ(межа, порад=2)["advice"]]
        self.assertEqual(len(порада), 5)
        for рядок, слово in zip(порада, ("парасолю", "колготки", "просоч", "Порада перша", "Порада друга")):
            self.assertIn(слово, рядок)
        # сказане стилісткою код не повторює
        колготки, = [н for н, ф in межа.факти.items() if ф["state"] == "finding_action" and "колготки" in ф["label"]]
        сказано = [р["says"] for р in self._показ(межа, порад=2, порада_про=[колготки])["advice"]]
        self.assertEqual((len(сказано), "колготки" in " ".join(сказано)), (4, False))

    def test_решта_дій_лише_доповнює_до_двох(self):
        тісно = _заява("outer_will_not_fit_over_bulky", ["пальто"])
        межа = self._межа(тісно)
        self.assertEqual([len(self._показ(межа, порад=n)["advice"]) for n in (1, 2)], [2, 2])
        разом = self._показ(self._межа(тісно, _заява("silk_scarf_in_snow", ["пальто"])), порад=1)["advice"]
        self.assertEqual(len(разом), 2, "місце вже зайняла обов'язкова")

    def test_кожна_обовʼязкова_дія_є_серед_знахідок(self):
        for код in розбір._ДІЇ_ЗАВЖДИ:
            self.assertIn(код, внутрішня_мова.ЗАЯВИ)

    def test_слова_про_крок_спільні_з_оцінкою_її_фото(self):
        for код in ("narrow_step_on_active_day", "narrow_step_on_stairs_or_knees", "may_slip_on_active_day",
                    "may_slip_while_dancing"):
            self.assertEqual(оцінка_фото.слова_знахідки(код, {}), слова_знахідки(код, {}))
            self.assertIn(код, запит.МУСИТЬ_ЗНАТИ)
