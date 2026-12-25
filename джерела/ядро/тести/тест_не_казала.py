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
        день = Ситуація(1, {"відмови": Факт({"речі": ({"shoe.heel": ["stiletto"]},)}, "форма"),
                            "макіяж": Факт({"рівень": "noticeable", "губи": "#b0203a"}, "форма")})
        випадок = запит._випадок(день)
        self.assertEqual(випадок["refusals"], {"value": {"речі": ({"shoe.heel": ["stiletto"]},)}, "source": "hand"})
        self.assertEqual(випадок["makeup"]["value"], {"level": "noticeable", "lips": "#b0203a"})
        self.assertEqual({п: випадок[п] for п in ПОЛЯ if п not in ("refusals", "makeup")},
                         {п: НЕ_КАЗАЛА for п in ПОЛЯ if п not in ("refusals", "makeup")})

    def test_метал_її_словами_не_зветься_не_казала(self):
        """Прогін 17.12-1, ж2_похорон: «She wants silver jewellery» — бажання несли метал, а `jewelry` —
        «not_said». `jewelry` бере те саме визначення металу її прикрас, що й суд (`знання.метал_її_прикрас`)."""
        день = Ситуація(1, {"бажання": Факт(({"kind": ["studs", "chain"], "metal": ["silver"]},), "її_слова", "хочу срібні прикраси")})
        випадок = запит._випадок(день)
        self.assertEqual(випадок["jewelry"], {"value": "silver", "source": "her_words"})
        плитка = Ситуація(1, {"бажання": Факт(({"metal": ["silver"]},), "її_слова", "срібні"),
                              "прикраси": Факт("gold", "форма")})
        self.assertEqual(запит._випадок(плитка)["jewelry"], {"value": "gold", "source": "hand"})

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
        from вибір_дня import прийняти

        відповідь = '{"scheme":"tonal","base":"black","scheme_reasons":["why_her_words"]}'
        for сказала, очікувані in (({}, []), ({"відмови": Факт({"речі": ({"shoe.heel": ["stiletto"]},)}, "форма")}, ["why_her_words"])):
            with self.subTest(сказала=сказала):
                контекст = запит.контекст_палітри(Ситуація(1, сказала))
                вихід = прийняти({"контекст_ядра": контекст}, відповідь)
                self.assertEqual(вихід["вибір"]["причини"]["scheme"], очікувані)


class НестачаНеМіст(TestCase):
    """`kinds_missing` і нестача картки називають лише вид, речей якого в пулі справді нема (#6212). «Намисто» —
    відповідник «кольє», «прикраси» — рід: їхня порожнеча за будовою нічого не каже про каталог."""

    @staticmethod
    def _нестача(*слоти):
        рядки = [_запис(ід, слот) for ід, слот in zip("абвгд", ("верх", "низ", *слоти))]
        вибір = пул.зібрати(Ситуація(1), 1, 37, рядки)
        return вибір, {н["слот"] for н in вибір.нестача if н["є"] == 0}

    def test_рід_і_відповідник_не_нестача(self):
        _, порожні = self._нестача("сережки", "кольє")
        self.assertNotIn("прикраси", порожні)
        self.assertNotIn("намисто", порожні)

    def test_вид_без_речей_лишається_нестачею(self):
        _, порожні = self._нестача("кольє")
        self.assertIn("сережки", порожні)

    def test_запит_не_каже_що_прикрас_нема(self):
        вибір, _ = self._нестача("сережки", "кольє")
        ситуація = Ситуація(1)
        тіло = _тіло(запит.запит("складання", вибір, ситуація, {}))
        self.assertEqual(set(тіло["kinds_missing"]) & {"jewelry", "beads"}, set())
        self.assertIn("bracelet", тіло["kinds_missing"])

    def test_без_власних_речей_береться_з_даних_добору(self):
        from ядро.місце_речі import без_власних_речей
        self.assertEqual([с for с in ("прикраси", "намисто", "кольє", "сережки", "сумка", "волосся")
                          if без_власних_речей(с)], ["прикраси", "намисто"])
