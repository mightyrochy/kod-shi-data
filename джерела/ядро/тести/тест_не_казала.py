"""Чого вона не казала, у запиті стилістці — «not_said», а не «unknown» (#6211, крок #5652, «Повнота образу»)."""
import json
from unittest import TestCase

from ядро import запит, пул, розбір, суд
from ядро.поняття import НЕ_КАЗАЛА, Ситуація, Факт
from ядро.тести.тест_н2 import _запис, _збір

ПОЛЯ = ("goal", "goal_priorities", "goal_zones", "wishes", "refusals", "jewelry", "makeup", "palette_scheme")


def _тіло(звернення):
    return json.loads(звернення.модель["messages"][0]["content"])


class НеКазала(TestCase):
    def setUp(self):
        рядки = [_запис(ід, слот) for ід, слот in (("а", "верх"), ("б", "низ"), ("в", "сумка"))]
        self.вибір = пул.зібрати(Ситуація(1), 1, 37, рядки)

    def test_порожня_ситуація_не_каже_unknown_про_неї(self):
        випадок = запит._випадок(Ситуація(1))
        self.assertEqual({п: випадок[п] for п in ПОЛЯ}, {п: НЕ_КАЗАЛА for п in ПОЛЯ})
        self.assertNotIn("unknown", випадок.values())
        self.assertEqual((випадок["intent"], випадок["named_items"]), ([], []))

    def test_сказане_лишається_з_джерелом_а_решта_не_казала(self):
        день = Ситуація(1, {"відмови": Факт({"без_підборів": True}, "форма"),
                            "макіяж": Факт({"рівень": "noticeable", "губи": "#b0203a"}, "форма")})
        випадок = запит._випадок(день)
        self.assertEqual(випадок["refusals"], {"value": {"без_підборів": True}, "source": "форма"})
        self.assertEqual(випадок["makeup"]["value"], {"level": "noticeable", "lips": "#b0203a"})
        self.assertEqual({п: випадок[п] for п in ПОЛЯ if п not in ("refusals", "makeup")},
                         {п: НЕ_КАЗАЛА for п in ПОЛЯ if п not in ("refusals", "makeup")})

    def test_умова_дня_лишається_unknown(self):
        день = запит._день(Ситуація(1))
        self.assertEqual(день["weather_band"], "unknown")
        self.assertIn("weather_band", день["unknown"])
        self.assertNotIn(НЕ_КАЗАЛА, json.dumps(день))

    def test_складання_ремонт_і_опис_несуть_not_said_з_рядком_легенди(self):
        день = Ситуація(1)
        образ, = розбір.прочитати(_збір(self.вибір, "а", "б", "в"), "складання", self.вибір)
        вирок = суд.судити(образ, день, self.вибір, {})
        запити = {
            "складання": запит.запит("складання", self.вибір, день, {}, без_фото=True),
            "ремонт": запит.запит("ремонт", self.вибір, день, {}, образи=(образ,), вироки={образ.ід: вирок},
                                  без_фото=True),
            "опис": запит.запит("опис", self.вибір, день, {}, образи=(образ,), вироки={образ.ід: вирок},
                                без_фото=True),
        }
        for вид, звернення in запити.items():
            with self.subTest(вид=вид):
                тіло = _тіло(звернення)
                self.assertEqual({п: тіло["case"][п] for п in ПОЛЯ}, {п: НЕ_КАЗАЛА for п in ПОЛЯ})
                легенда = тіло["knowledge_legend"]
                self.assertEqual(легенда["not_said"], запит._ЛЕГЕНДА_НЕ_КАЗАЛА)
                self.assertIn("Nothing is missing", легенда["not_said"])
                # «unknown» лишається для факту, якого нема: його рядок легенди не змінено
                self.assertEqual(легенда["unknown"], "The value is missing. Make no claim about it.")
                self.assertEqual(тіло["day"]["weather_band"], "unknown")

    def test_запит_палітри_несе_той_самий_випадок(self):
        контекст = запит.контекст_палітри(Ситуація(1))
        self.assertEqual(контекст["case"], запит._випадок(Ситуація(1)))

    def test_суд_причин_палітри_не_бере_not_said_за_назване(self):
        import вибір_палітри

        випадок = {**запит._випадок(Ситуація(1)), "refusals": {"value": {"без_підборів": True}, "source": "форма"}}
        прочитано = вибір_палітри._значення_ядра(випадок)
        self.assertEqual(прочитано["refusals"], {"без_підборів": True})
        self.assertFalse({*ПОЛЯ} - {"refusals"} & прочитано.keys())
