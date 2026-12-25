"""Тема 11, K-OUT-01. Факт носіння з образу й речення про пріоритет тепла."""
from unittest import TestCase

from ядро import величини, картка
from ядро.поняття import Ситуація, Факт
from ядро.тести.величини_спільне import _одяг
from ядро.тести.тест_правила_верхній_одяг import РЕЧІ


def _висновки(смуга, носіння):
    ситуація = Ситуація(1, {"смуга_погоди": Факт(смуга, "форма")})
    шар = РЕЧІ["дублянка з ворсом"]
    return [(номери, дані["факти"], картка.слова_знахідки(код, дані["факти"]), дані["ремонт"])
            for правило, код, номери, дані in величини.заяви({шар.ід: 2}, ситуація, [шар], носіння=носіння)
            if правило == "K-OUT-01"]


class НосінняВМороз(TestCase):
    def test_відкритий_шар_не_видає_за_спосіб_зігрітися(self):
        носіння = ({"item": 2, "unbuttoned": "yes"},)
        (номери, факти, слова, ремонт), = _висновки("frost", носіння)
        self.assertEqual(номери, (2,))
        self.assertEqual(факти, {"weather_band": "frost", "outer_state": "unbuttoned"})
        self.assertIn("розстібнутий", слова)
        self.assertIsNone(ремонт)
        self.assertEqual(_висновки("cold", носіння), [])

    def test_не_вигадує_як_вдягли_шар(self):
        for носіння in ((), ({"item": 1, "unbuttoned": "yes"},), ({"item": 2, "unbuttoned": "no"},)):
            with self.subTest(носіння=носіння):
                self.assertEqual(_висновки("deep_frost", носіння), [])  # теплу тут нічого не поступилося (#7326)

    def test_пояснення_суду_доходить_до_запиту_картки(self):
        from dataclasses import replace

        from ядро import запит, пул, розбір, суд
        from ядро.тести.тест_н2 import _запис, _збір, _опис
        from ядро.тести.тест_правила_верхній_одяг import ФІКСТУРА

        ід = ФІКСТУРА["назви"]["дублянка з ворсом"]
        шар = _запис(ід, "верхній_шар", тип=ФІКСТУРА["типи"][ід], запис=ФІКСТУРА["записи"][ід])
        день = Ситуація(1, {"смуга_погоди": Факт("frost", "форма")})
        добір = пул.зібрати(Ситуація(1), 1, 37, [_запис("dress", "сукня"), _запис("shoe", "взуття"), шар])
        образ, = розбір.прочитати(_збір(добір, "dress", "shoe", ід), "складання", добір)
        номер = next(р["н"] for р in образ.речі if р["ід"] == ід)
        образ = replace(образ, носіння=({"item": номер, "unbuttoned": "yes"},))
        вирок = суд.судити(образ, день, добір, {})
        опис = розбір.прочитати(_опис(образ), "опис", добір, образ=образ)
        вихід = картка.зібрати(образ, вирок, опис, добір, ())
        заява, = (з for з in вихід.заяви_картки if з["правило"] == "K-OUT-01")
        межа = запит.межа_картки(вихід, день, записи=добір.записи)
        факт, = (ф for ф in межа.факти.values() if ф["state"] == заява["код"])
        self.assertEqual(факт["items"], [межа.реєстр[ід]])
        self.assertEqual(факт["label"], заява["для_неї"])
        self.assertIn("розстібнутий", факт["label"])


ВИДНО = {1: {"hem_visible": "yes"}}


class КрайНаЗоніУХолод(TestCase):
    """K-OUT-01 над K-FIT-03 (#7075, #7326): край теплого довгого пальта на литках — не вада, а довжина заради тепла, і картка
    це каже. Куртка до стегон довжиною не гріє: про її край на стегнах каже K-FIT-03, як завжди."""

    @staticmethod
    def _заяви(смуга, зони=("legs",), вдягнено=None, носіння=(), гріє="well", край="widest calf"):
        пальто = _одяг("п", "верхній_шар", рядки=(
            f"kind coat | warms {гріє} | sleeve wrist | hem {край} | closure front single-breasted"))
        штани = _одяг("ш", "низ", рядки="kind trousers | warms well | hem ankle")
        день = Ситуація(1, {"смуга_погоди": Факт(смуга, "форма"), "мета_зони": Факт(зони, "форма")})
        носіння = (*носіння, *({"item": н, **в} for н, в in (вдягнено or {}).items()))
        return {код: (дані["факти"], картка.слова_знахідки(код, дані["факти"]))
                for _, код, _, дані in величини.заяви({"п": 1, "ш": 2}, день, [пальто, штани], носіння=носіння)}

    def test_картка_каже_що_довжину_обрано_по_теплу(self):
        for смуга in ("cold", "frost", "deep_frost"):
            with self.subTest(смуга):
                заяви = self._заяви(смуга, вдягнено=ВИДНО)
                факти, слова = заяви["outer_length_state_chosen_for_warmth"]
                self.assertEqual(факти, {"weather_band": смуга, "hem_on_goal_zones": ["legs"]})
                self.assertIn("коротший у такий холод прикриває менше", слова)
                self.assertIn("литки", слова)
                self.assertNotIn("outfit_visible_hem_at_widest_point", заяви)

    def test_довжина_до_стегон_тепла_не_виправдовує(self):
        for смуга in ("cold", "frost", "deep_frost"):
            with self.subTest(смуга):
                заяви = self._заяви(смуга, ("hips",), вдягнено=ВИДНО, край="widest hips")
                self.assertNotIn("outer_length_state_chosen_for_warmth", заяви)
                self.assertEqual(заяви["outfit_visible_hem_at_widest_point"][0], {"zones": ["hips"]})

    def test_розстібнутий_шар_каже_обидва(self):
        _, слова = self._заяви("frost", носіння=({"item": 1, "unbuttoned": "yes"},))["outer_length_state_chosen_for_warmth"]
        self.assertIn("розстібнутий", слова)
        self.assertIn("литки", слова)

    def test_без_холоду_тепла_чи_зони_як_було(self):
        for смуга, гріє in (("mild", "well"), ("cold", "slightly")):
            with self.subTest(смуга=смуга, гріє=гріє):
                заяви = self._заяви(смуга, гріє=гріє, вдягнено=ВИДНО)
                self.assertIn("outfit_visible_hem_at_widest_point", заяви)
                self.assertNotIn("outer_length_state_chosen_for_warmth", заяви)
        self.assertNotIn("outer_length_state_chosen_for_warmth", self._заяви("cold", зони=("belly",)))
        заховано = self._заяви("cold", вдягнено={1: {"hem_visible": "no"}})
        self.assertNotIn("outer_length_state_chosen_for_warmth", заховано)
