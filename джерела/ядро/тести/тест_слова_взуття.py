"""Слова взуття, панчіх і сумок (`слова_правил/взуття.py`) доходять того дня й до тих речей, яких стосуються."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import під_день, слова_правил  # noqa: E402
from ядро.поняття import Факт  # noqa: E402
from ядро.річ_таблиці import Крамниця  # noqa: E402
from ядро.питання_речі import ЧОЛОВІЧА  # noqa: E402
from ядро.стать import ЧОЛОВІК  # noqa: E402
from ядро.тести.записи_проб import день_прохання, річ_запису  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402


def _річ(рядки):
    return річ_запису(рядки, рядки, поля={"колір": Факт()})


def _день(**сказала):
    с = ситуація("ж3")
    # Намір — поле «по ходах»: перелік фактів, а не один факт.
    с = replace(с, сказала={**с.сказала, **{п: (Факт(в, "форма"),) if п == "намір" else Факт(в, "форма")
                                             for п, в in сказала.items()}})
    return під_день.день(с)


def _коди(день, *речі, вид="складання"):
    return {п["id"] for п in слова_правил.для(вид, день, речі)}


ЛОФЕРИ = _річ("place shoes | kind loafers | shoe toe shape pointed; top ends at foot")
СУМКА = _річ("place bag | kind bag | bag carried crossbody; size large")
СУКНЯ = _річ("place dress | kind dress | hem knee")
ПОВНІ_ШТАНИ = _річ("place bottom | kind trousers | hem floor")
КОРОТКІ_ШТАНИ = _річ("place bottom | kind trousers | hem widest calf")


class СловаЙогоВзуття(unittest.TestCase):
    """Чоловікові — шкарпетки, штанина й строгість пари; колготки — лише коли їх назвав він сам (K-MEN-72)."""
    ДО_КОСТЮМА = _річ("place bottom | kind trousers | material wool suiting; where outside")
    ДЖИНСИ = _річ("place bottom | kind jeans")
    МАСИВНІ = _річ("place shoes | kind sneakers | shoe sole thickness thick")
    ТОНКІ = _річ("place shoes | kind sneakers | shoe sole thickness thin")
    ШОРТИ = _річ("place bottom | kind shorts | hem mid-thigh")

    def _він(self, **сказала):
        return replace(_день(**сказала), стать=ЧОЛОВІК)

    def test_колготки_лише_з_його_слова(self):
        холод = self._він(смуга_погоди="cool")
        self.assertFalse({"K-HOS-01", "K-HOS-02"} & _коди(холод, self.ШОРТИ, КОРОТКІ_ШТАНИ))
        self.assertIn("K-HOS-01", _коди(день_прохання(холод, kind=("tights",)), self.ШОРТИ))

    def test_шкарпетки_під_штани_до_костюма(self):
        прохолода, спека = (self._він(смуга_погоди=п, подія="work") for п in ("cool", "hot"))
        for день, низ, є in ((прохолода, self.ДО_КОСТЮМА, True),
                             (_день(смуга_погоди="cool", подія="work"), self.ДО_КОСТЮМА, False),
                             (прохолода, self.ДЖИНСИ, False), (спека, self.ДО_КОСТЮМА, False)):
            with self.subTest(низ=низ.ід, погода=день.погода):
                self.assertEqual("K-MEN-61" in _коди(день, низ, вид="опис"), є)

    def test_масивні_кросівки_й_класичні_штани(self):
        день = self._він(смуга_погоди="mild")
        self.assertIn("K-MEN-48", _коди(день, self.МАСИВНІ, self.ДО_КОСТЮМА, вид="ремонт"))
        for речі in ((self.МАСИВНІ, self.ДЖИНСИ), (self.ТОНКІ, self.ДО_КОСТЮМА)):
            self.assertNotIn("K-MEN-48", _коди(день, *речі, вид="ремонт"))

    def test_строгість_пари_в_діловий_день(self):
        робота = {"подія": "work", "смуга_погоди": "mild"}
        дербі, оксфорди, чака = (річ_запису(f"place shoes | kind {в}", в, редакція=ЧОЛОВІЧА.РЕДАКЦІЯ)
                                 for в in ("derbies", "oxfords", "chukka boots"))
        офіс, мороз = self._він(**робота), self._він(**{**робота, "смуга_погоди": "frost"})
        вечір = self._він(**робота, письмовий_код="black_tie")
        for речі in ((дербі, оксфорди), (чака,), (ЛОФЕРИ, оксфорди), (self.ТОНКІ,)):
            self.assertIn("K-MEN-12", _коди(офіс, *речі))
        for день, *речі in ((офіс, дербі), (офіс, ЛОФЕРИ), (_день(**робота), дербі, оксфорди), (мороз, дербі, оксфорди),
                            (вечір, дербі, оксфорди), (self._він(подія="walk", смуга_погоди="mild"), дербі, оксфорди)):
            with self.subTest(погода=день.погода, речі=[р.ід for р in речі]):
                self.assertNotIn("K-MEN-12", _коди(день, *речі))

    def test_штанина_на_взутті_своя_для_кожного(self):
        слова = [next(п["rule"] for п in слова_правил.для("складання", день, (ЛОФЕРИ, ПОВНІ_ШТАНИ)) if п["id"] == "т10 §II.2")
                 for день in (_день(), self._він())]
        self.assertTrue(слова[1].startswith("His trousers"))
        self.assertFalse(слова[0].startswith("His"))

    def test_взуття_до_шортів_лише_коли_шорти_доречні(self):
        for сказала, є in (({"смуга_погоди": "hot", "подія": "walk"}, True), ({"смуга_погоди": "cool", "подія": "walk"}, False),
                           ({"смуга_погоди": "hot", "подія": "work"}, False)):
            слово, = (п["rule"] for п in слова_правил.для("складання", self._він(**сказала), (ЛОФЕРИ, self.ШОРТИ))
                      if п["id"] == "т10 §II.2")
            with self.subTest(сказала):
                self.assertEqual("shorts" in слово, є)


class СловаВзуття(unittest.TestCase):
    def test_довша_лінія_і_взуття_в_тон(self):
        """K-SHO-04 — у K-SIL-04 (`постать`), разом із рештою її довшої лінії."""
        вища = {п["id"]: п["rule"] for п in слова_правил.для("складання", _день(мета_важливо=("taller",)), (ЛОФЕРИ,))}
        self.assertIn("shoes close in tone to the hem", вища["K-SIL-04"])
        self.assertNotIn("K-SIL-04", _коди(_день(), ЛОФЕРИ))

    def test_колготки_в_холод_під_спідницею_й_носки_під_закороткими_штанами(self):
        холод, тепло = _день(смуга_погоди="cool"), _день(смуга_погоди="warm")
        self.assertIn("K-HOS-01", _коди(холод, СУКНЯ))
        self.assertNotIn("K-HOS-02", _коди(холод, СУКНЯ), "тон колготок каже K-HOS-01")
        self.assertFalse({"K-HOS-01", "K-HOS-02"} & _коди(тепло, СУКНЯ))
        self.assertIn("K-HOS-02", _коди(тепло, КОРОТКІ_ШТАНИ))
        self.assertNotIn("K-HOS-01", _коди(холод, ПОВНІ_ШТАНИ))
        for низ in (_річ("place bottom | kind shorts | hem mid-thigh"), _річ("place bottom | kind skirt"),
                    _річ("place set | kind shorts suit\n+\nplace outer layer | kind blazer\n+\nplace bottom | kind shorts")):
            self.assertIn("K-HOS-01", _коди(холод, низ), "голі ноги однакові під кожним коротким низом")
            self.assertNotIn("K-HOS-01", _коди(тепло, низ))
        self.assertNotIn("K-HOS-01", _коди(холод, _річ(
            "place set | kind trouser suit\n+\nplace outer layer | kind blazer\n+\nplace bottom | kind trousers")))
        # K-WEA-07: у приміщенні колготок не знімеш, тож теплі, і під штани, — лише коли надворі довго
        for факти, штани, теплі in (({"рух": "walk"}, True, True), ({"пішки_хв": 40}, True, True), ({}, False, False),
                                    ({"рух": "sit"}, False, False)):
            with self.subTest(факти=факти):
                мороз = _день(смуга_погоди="frost", **факти)
                self.assertEqual("K-HOS-01" in _коди(мороз, ПОВНІ_ШТАНИ), штани)
                слово = next(п["rule"] for п in слова_правил.для("складання", мороз, (СУКНЯ,)) if п["id"] == "K-HOS-01")
                self.assertEqual("warm, also under trousers" in слово, теплі)

    def test_ботильйони_під_спідницею_рятують_колготки(self):
        """K-HOS-02: спершу колготки в тон пари, а вже потім інша пара."""
        холод, ботильйони = _день(смуга_погоди="cold"), _річ("place shoes | kind heeled ankle boots | shoe top ends at ankle")
        for низ in (СУКНЯ, _річ("place bottom | kind shorts | hem mid-thigh")):
            self.assertIn("K-HOS-02-FIX", _коди(холод, низ, ботильйони, вид="ремонт"))
        вищі = [_річ("place shoes | kind heeled ankle boots | shoe top ends at " + де)
                for де in ("ankle / below calf", "below calf")]
        for пара in вищі:
            self.assertIn("K-HOS-02-FIX", _коди(холод, СУКНЯ, пара, вид="ремонт"), "халява трохи вище щиколотки")
            self.assertNotIn("K-HOS-02-FIX", _коди(холод, _річ("place dress | kind dress | hem below calf"), пара,
                                                   вид="ремонт"), "поділ сягає халяви: голої смуги нема")
        до_литки = _річ("place shoes | kind tall boots | shoe top ends at below calf / widest calf")
        for день, речі in ((холод, (СУКНЯ, ЛОФЕРИ)), (холод, (ПОВНІ_ШТАНИ, ботильйони)), (холод, (СУКНЯ, до_литки)),
                           *((холод, (_річ("place dress | kind dress" + край), ботильйони))    # край халяви під подолом
                             for край in (" | hem floor", " | hem ankle", "")),
                           (_день(смуга_погоди="warm"), (СУКНЯ, ботильйони))):
            self.assertNotIn("K-HOS-02-FIX", _коди(день, *речі, вид="ремонт"))

    def test_край_взуття_за_невідомих_колготок_умовою(self):
        """K-SHO-07, K-SHO-08: просить довшої лінії, а колготок ніхто не назвав — край ділить ногу, хіба вони в тон."""
        лофери = _річ("place shoes | kind loafers | shoe top ends at foot; instep closed; straps none")
        ботильйони = _річ("place shoes | kind heeled ankle boots | shoe top ends at ankle")
        вища, звичайна = (_день(смуга_погоди="cold", **м) for м in ({"мета_важливо": ("taller",)}, {}))
        for вид in ("ремонт", "опис"):
            for пара in (лофери, ботильйони):
                self.assertIn("K-SHO-08", _коди(вища, СУКНЯ, пара, вид=вид))
                self.assertNotIn("K-SHO-08", _коди(звичайна, СУКНЯ, пара, вид=вид))
                self.assertNotIn("K-SHO-08", _коди(вища, ПОВНІ_ШТАНИ, пара, вид=вид))
        self.assertNotIn("K-SHO-08", _коди(вища, СУКНЯ, лофери))
        # Про ті самі колготки двічі не кажемо.
        self.assertNotIn("K-HOS-02-FIX", _коди(вища, СУКНЯ, ботильйони, вид="ремонт"))
        self.assertIn("K-HOS-02-FIX", _коди(звичайна, СУКНЯ, ботильйони, вид="ремонт"))

    def test_взуття_в_тон_нозі_опора_картки(self):
        чорний = "c base, main, black, black, very dark, , neutral: чорний\n"
        чоботи = _річ(чорний + "place shoes | kind heeled ankle boots | shoe top ends at ankle")
        колготки = _річ(чорний + "place hosiery | kind tights | see-through no")
        вища = _день(смуга_погоди="cold", мета_важливо=("taller",))
        self.assertIn("K-SHO-08-TONE", _коди(вища, СУКНЯ, чоботи, колготки, вид="опис"))
        self.assertNotIn("K-SHO-08-TONE", _коди(вища, СУКНЯ, чоботи, вид="опис"), "колготок не названо")
        self.assertNotIn("K-SHO-08", _коди(вища, СУКНЯ, чоботи, колготки, вид="опис"))

    def test_халява_біля_найширшого_місця_литки(self):
        """K-SHO-05: «widest calf» — одне з двох сусідніх слів: позначка, а не мовчання."""
        for край, є in (("widest calf", True), ("below calf / widest calf", True), ("below knee", False), ("?", False)):
            чоботи = _річ(f"place shoes | kind tall boots | shoe top ends at {край}")
            self.assertEqual(слова_правил.позначки(_день(), чоботи), ["shaft ends by widest calf"] if є else [], край)
        просила = день_прохання(_день(), **{"shoe.top ends at": ("widest calf",)})
        self.assertEqual(слова_правил.позначки(просила, _річ("place shoes | kind tall boots | shoe top ends at widest calf")), [])

    def test_край_повних_штанів_і_носок(self):
        """Тема 10, II.2 (K-SHO-01, K-SHO-02, K-SHO-10): край і взуття — один вибір, тож без котрогось із них слова нема."""
        for низ in (ПОВНІ_ШТАНИ, КОРОТКІ_ШТАНИ, СУКНЯ):
            self.assertIn("т10 §II.2", _коди(_день(), низ, ЛОФЕРИ))
            self.assertNotIn("т10 §II.2", _коди(_день(), низ))
        self.assertNotIn("т10 §II.2", _коди(_день(), ЛОФЕРИ, СУМКА))

    def test_форма_носка_лише_коли_важить_враження_чи_дрес_код(self):
        self.assertNotIn("K-SHO-12", _коди(_день(), ЛОФЕРИ), "звичайний день")
        for день in (_день(намір="statement"), _день(письмовий_код="cocktail")):
            self.assertIn("K-SHO-12", _коди(день, ЛОФЕРИ))
            self.assertNotIn("K-SHO-12", _коди(день, _річ("place shoes | kind pumps")), "носка не записано")

    def test_гострий_носок_причиною_на_картці_лише_за_довшої_лінії(self):
        вища = _день(мета_важливо=("taller",))
        self.assertIn("K-SHO-12-CARD", _коди(вища, ЛОФЕРИ, вид="опис"))
        self.assertNotIn("K-SHO-12-CARD", _коди(_день(), ЛОФЕРИ, вид="опис"))
        self.assertNotIn("K-SHO-12-CARD", _коди(вища, _річ("place shoes | kind pumps | shoe toe shape round"), вид="опис"))
        self.assertNotIn("K-SHO-12-CARD", _коди(вища, _річ("place shoes | kind pumps"), вид="опис"), "носка не записано")

    def test_сумка(self):
        self.assertIn("K-ACC-04", _коди(_день(мета_зони=("hips",)), СУМКА))
        self.assertNotIn("K-ACC-04", _коди(_день(), СУМКА))
        # Край сумки — видима лінія: він важить і для стегон, і для довшої лінії (K-ACC-04), а слово каже, для чого саме.
        for мета, чого in (({"мета_зони": ("hips",)}, "she wants the eye away from her hips, so"),
                           ({"мета_важливо": ("taller",)}, "she wants a longer line, so"),
                           ({"мета_зони": ("hips",), "мета_важливо": ("taller",)}, "hips and a longer line, so")):
            слово, = (п["rule"] for п in слова_правил.для("складання", _день(**мета), (СУМКА,)) if п["id"] == "K-ACC-04")
            self.assertIn(чого, слово)
            self.assertLessEqual(len(слово), слова_правил.НАЙДОВШЕ)
        названа = _день(бажання=({"place": ["bag"]},))
        self.assertIn("K-ACC-05", _коди(названа, СУМКА))
        self.assertNotIn("K-ACC-05", _коди(_день(), СУМКА))
        self.assertEqual(слова_правил.позначки(названа, СУМКА), ["large bag"])
        self.assertEqual(слова_правил.позначки(_день(), СУМКА), [])

    def test_підбор_у_день_на_ногах(self):
        """K-SHO-16: ціну підбора названо наперед; пара лишається, а незнане мовчить."""
        def пара(підбор, крамниця=Крамниця()):
            return річ_запису(f"place shoes | kind pumps | shoe heel {підбор}", дані_крамниці=крамниця)
        шпилька, підбор = пара("stiletto; heel height 5–8"), ["heel on a day long on her feet"]
        for рух in ("walk_a_lot", "stand"):
            self.assertEqual(слова_правил.позначки(_день(рух=рух), шпилька), підбор)
        for рух in ("sit", "walk", "dance"):
            self.assertEqual(слова_правил.позначки(_день(рух=рух), шпилька), [], рух)
        день = _день(рух="walk_a_lot")
        self.assertEqual(слова_правил.позначки(день, пара("block; heel height 3–5 / 5–8")), підбор)
        for пласка in ("none", "even platform; heel height 3–5", "block; heel height up to 3 cm",
                       "block; heel height up to 3 cm / 3–5", "even platform / block; heel height 5–8",
                       "block; heel height ?"):
            self.assertEqual(слова_правил.позначки(день, пара(пласка)), [], пласка)
        for см, очікуємо in ((4.0, підбор), (0, [])):
            річ = пара("block; heel height up to 3 cm / 3–5", Крамниця(підбор_см=см))
            self.assertEqual(слова_правил.позначки(день, річ), очікуємо, "см крамниці старші")
        self.assertEqual(слова_правил.позначки(день_прохання(день, **{"shoe.heel": ("stiletto",)}), шпилька), [],
                         "підбор вона попросила сама")

    def test_звичайний_день_дістає_небагато(self):
        тексти = слова_правил.для("складання", _день(), (ЛОФЕРИ, СУМКА, СУКНЯ, ПОВНІ_ШТАНИ))
        частина = {с.код for с in слова_правил.ЧАСТИНИ["взуття"].СЛОВА}
        self.assertLessEqual(sum(len(п["rule"]) for п in тексти if п["id"] in частина), 800)


if __name__ == "__main__":
    unittest.main()
