"""Слова нагоди й стилю (`слова_правил/нагода.py`) приходять того дня й до тих речей, яких стосуються."""
import json
import unittest
from dataclasses import replace
from pathlib import Path

from ядро import під_день, слова_правил
from ядро.поняття import Етап, Факт, Ситуація
from ядро.річ import читати
from ядро.слова_правил import нагода
from ядро.тести.тест_н2 import _запис

ФІКСТУРА = json.loads(Path(__file__).with_name("фікстури").joinpath("корпус_ґ_6921.json").read_text(encoding="utf-8"))
СПІЛЬНІ = {"K-COMP-02", "K-CRA-03", "K-VAR-01", "K-INT-04"}


def _річ(слот, вид, *реєстри, **код):
    стилі = {"register": [{"style": с, "confidence": "high"} for с in реєстри]} if реєстри else {}
    return читати(_запис(f"{слот}-{вид}", слот, мітки_речі={"місце": слот, "повний_запис": True,
                                                          "код": {"kind": вид, **стилі, **код}}))


ПУЛ = (_річ("верх", "shirt", "classic"), _річ("низ", "skirt", "boho"), _річ("взуття", "sneakers", "streetwear"))


def _день(стиль=None, етапи=(), виведено=None, **сказала):
    поля = {п: в if isinstance(в, tuple) else Факт(в, "форма") for п, в in сказала.items()}
    день = під_день.день(Ситуація(1, {**поля, **({"етапи": етапи} if етапи else {})}, виведено or {}))
    return replace(день, бажання=({"source": "wishes", "her_wish": {"register": (стиль,)}},)) if стиль else день


def _коди(день, *речі, вид="складання"):
    свої = {с.код for с in нагода.СЛОВА}
    return {п["id"] for п in слова_правил.для(вид, день, речі or ПУЛ) if п["id"] in свої}


ВЕЧІР = Етап(уривок="ввечері", частина_дня="evening")


class СловаНагоди(unittest.TestCase):
    def test_звичайний_день_лише_спільні_речення_й_вони_короткі(self):
        день = _день(подія="everyday")
        self.assertEqual(_коди(день), СПІЛЬНІ)
        знаків = sum(len(json.dumps({"id": с.код, "rule": с.текст})) for с in нагода.СЛОВА if с.код in СПІЛЬНІ)
        self.assertLessEqual(знаків, 800)

    def test_нейтральному_й_гладкому_просить_джерело_інтересу_але_не_тихому_дню(self):
        def слово(день):
            return [п["rule"] for вид in ("складання", "ремонт") for п in слова_правил.для(вид, день, ПУЛ)
                    if п["id"] == "K-INT-04"]

        складання, ремонт = слово(_день())
        self.assertEqual(складання, ремонт)
        self.assertIn("fashion-forward two, one being shape or register", складання)
        self.assertEqual(слово(_день(мета="conceal")), [])

    def test_образ_із_джерелом_інтересу_про_нього_не_чує(self):
        """K-INT-04 — мінімум: рисунок, рельєф, барва чи оздоба в одязі вже є ним; сміливому наміру треба двох."""
        верх, низ = (_річ(с, в, print="none", surface_prominence="none") for с, в in (("верх", "shirt"), ("низ", "trousers")))
        рубчик = _річ("низ", "skirt", surface_prominence="distinct")
        мереживо = _річ("верх", "blouse", details=[{"what": "lace"}])
        for речі, є in (((верх, низ), True), ((верх, рубчик), False), ((мереживо, низ), False),
                        ((верх, низ, мереживо), True), ((_річ("взуття", "boots"),), False)):
            with self.subTest([р.ід for р in речі]):
                self.assertEqual("K-INT-04" in _коди(_день(), *речі, вид="ремонт"), є)
        сміливий = _день(намір=(Факт("fashion_forward", "форма"),))
        self.assertIn("K-INT-04", _коди(сміливий, верх, рубчик, вид="ремонт"))

    def test_спільні_мовчать_коли_нема_про_що(self):
        одна = (_річ("сукня", "dress", "classic"),)
        self.assertEqual(_коди(_день(намір=(Факт("comfort_first", "форма"),), мета="conceal"), *одна), {"K-COMP-07"})

    def test_перевірена_формула_лише_коли_вона_хоче_тихого(self):
        """K-COMP-07: де K-VAR-01 мовчить, стилістка чує, що формула — лише початок."""
        for день, код in ((_день(), "K-VAR-01"), (_день(мета="conceal"), "K-COMP-07")):
            with self.subTest(код=код):
                self.assertEqual(_коди(день) & {"K-VAR-01", "K-COMP-07"}, {код})

    def test_подія(self):
        for код, день in (("K-KOH-08", _день(подія="wedding_guest")),
                          ("K-KOH-08", _день(подія="celebration", роль="guest")),
                          ("K-OCC-01", _день(подія="mourning")), ("T5-1", _день(подія="church")),
                          ("T5-5", _день(письмовий_код="festive")), ("K-KOH-05", _день(письмовий_код="cocktail")),
                          ("K-KOH-06", _день(подія="theatre", етапи=(ВЕЧІР,))), ("R-PC-05", _день(подія="job_interview"))):
            with self.subTest(код=код):
                self.assertIn(код, _коди(день))
                self.assertNotIn(код, _коди(_день(подія="work")))
        self.assertNotIn("K-KOH-08", _коди(_день(подія="celebration", роль="host")))

    def test_танці_лише_там_де_запис_мовчить(self):
        день = _день(рух="dance")
        self.assertIn("K-PUR-03", _коди(день, _річ("сукня", "dress")))
        self.assertNotIn("K-PUR-03", _коди(день, _річ("сукня", "dress", length="above_knee")))
        self.assertNotIn("K-PUR-03", _коди(_день(), _річ("сукня", "dress")))

    def test_стиль_який_вона_назвала(self):
        слова = {"classic": {"K-REG-10", "R-SYN-02"}, "minimalism": {"K-REG-11"}, "preppy": {"K-REG-12"},
                 "streetwear": {"K-REG-13"}, "workwear": {"K-REG-14"}, "athleisure": {"K-REG-15"},
                 "romantic": {"K-REG-16"}, "boho": {"K-REG-17"}, "rock_grunge": {"K-REG-18"},
                 "quiet_luxury": {"K-REG-19"}}
        for стиль, коди in слова.items():
            with self.subTest(стиль=стиль):
                self.assertEqual(_коди(_день(стиль)) - СПІЛЬНІ, коди)

    def test_вишита_річ(self):
        self.assertIn("K-REG-22", _коди(_день(), _річ("верх", "blouse", "ukrainian_ethno")))
        self.assertNotIn("K-REG-22", _коди(_день()))

    def test_сміливий_намір_і_дрес_код(self):
        намір = (Факт("fashion_forward", "форма"),)
        self.assertTrue({"K-KOH-03", "K-CRA-08"} <= _коди(_день(намір=намір)))
        self.assertNotIn("K-KOH-03", _коди(_день(намір=намір, письмовий_код="black_tie")))
        self.assertFalse({"K-KOH-03", "K-CRA-08"} & _коди(_день(намір=(Факт("comfort_first", "форма"),))))

    def test_довжина_рукавички_до_рукава_лише_у_вечірньому_коді(self):
        рукавички = _річ("рукавички", "gloves")
        self.assertIn("K-GLV-02", _коди(_день(письмовий_код="black_tie"), рукавички))
        self.assertNotIn("K-GLV-02", _коди(_день(письмовий_код="cocktail"), рукавички))
        self.assertNotIn("K-GLV-02", _коди(_день(письмовий_код="black_tie")))

    def test_кілька_цілей(self):
        self.assertIn("T8-E.3", _коди(_день(мета="express", мета_зони=Факт(("hips",), "форма"))))
        self.assertNotIn("T8-E.3", _коди(_день(мета="express")))

    def test_багато_ходить_і_кросівки(self):
        self.assertIn("T6-3.3", _коди(_день(рух="walk_a_lot")))
        self.assertNotIn("T6-3.3", _коди(_день("athleisure", рух="walk_a_lot")))
        self.assertNotIn("T6-3.3", _коди(_день(рух="walk_a_lot"), _річ("взуття", "loafers")))

    def test_сукня_на_верхній_межі_дня_лише_у_складеному(self):
        д = _день(виведено={"смуги_етапів": Факт(((0, *_смуга("smart")),), "код", з_чого=("етапи.ошатність",))},
                  етапи=(ВЕЧІР,))
        ошатна, проста = _річ("сукня", "dress", dressiness="smart"), _річ("сукня", "dress", dressiness="everyday")
        self.assertIn("T6-3.4C", _коди(д, ошатна, вид="ремонт"))
        self.assertNotIn("T6-3.4C", _коди(д, проста, вид="ремонт"))
        self.assertNotIn("T6-3.4C", _коди(д, ошатна))

    def test_світле_вбрання_ввечері_чи_де_їдять_і_сумка_в_образі(self):
        """T6-3.7C на записах каталогу: біла чи світла сукня; ручку покласти нема куди — слова нема."""
        біла, світла, темна, сумка = (читати(ФІКСТУРА[н]) for н in ("біла_сукня", "світла_сукня", "темна_сукня", "сумка"))
        гостя = _день(подія="wedding_guest")
        вечеря = _день(етапи=(replace(ВЕЧІР, місце="restaurant_upscale"),))
        for назва, день, речі, має in (("біла", гостя, (біла, сумка), True), ("світла", вечеря, (світла, сумка), True),
                                       ("без сумки", гостя, (біла,), False), ("темна", гостя, (темна, сумка), False),
                                       ("колір невідомий", гостя, (_річ("сукня", "dress"), сумка), False),
                                       ("театр увечері", _день(подія="theatre", етапи=(ВЕЧІР,)), (біла, сумка), True),
                                       ("робота", _день(подія="work"), (біла, сумка), False)):
            with self.subTest(назва):
                self.assertEqual("T6-3.7C" in _коди(день, *речі, вид="опис"), має)

    def test_спокійна_зовнішність(self):
        """T6-3.5: шкіра й волосся однієї глибини — цікаве може нести одяг; яскравий макіяж, тихий чи сміливий намір — ні."""
        from ядро.тести.тест_її_барви import _день as з_портретом, _профіль

        def день(волосся, **сказала):
            д = _день(**сказала)
            риси, _ = з_портретом(_профіль(skin_depth="light", hair_depth=волосся))
            object.__setattr__(д.ситуація, "риси_портрета", риси)
            return д

        self.assertIn("T6-3.5", _коди(день("light")))
        self.assertNotIn("T6-3.5", _коди(_день()), "портрета нема")
        for назва, д in (("контраст", день("very_deep")), ("тихо", день("light", мета="conceal")),
                         ("сміливо", день("light", намір=(Факт("statement", "форма"),))),
                         ("губи", день("light", макіяж={"рівень": "bold"})),
                         ("траур", день("light", подія="mourning"))):
            with self.subTest(назва):
                self.assertNotIn("T6-3.5", _коди(д))

    def test_позначка_блиску_лише_вдень(self):
        блиск = _річ("сукня", "dress", shine="sparkly")
        день, вечір = (_день(виведено={"світло": Факт(с, "код", з_чого=("етапи",))}) for с in ("daylight", "evening"))
        for д, річ, є in ((день, блиск, True), (вечір, блиск, False), (_день(), блиск, False),
                          (день, _річ("сукня", "dress", shine="matte"), False), (день, _річ("сукня", "dress"), False),
                          (день, _річ("взуття", "shoes", shine="mirror"), False)):
            with self.subTest(річ=річ.ід, є=є):
                self.assertEqual("evening shine by day" in слова_правил.позначки(д, річ), є)


def _смуга(щабель):
    from ядро.драбина import смуга_щабля

    return смуга_щабля(щабель)


if __name__ == "__main__":
    unittest.main()
