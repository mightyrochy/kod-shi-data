"""Слова взуття, панчіх і сумок (`слова_правил/взуття.py`) доходять того дня й до тих речей, яких стосуються."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import під_день, слова_правил  # noqa: E402
from ядро.поняття import Факт  # noqa: E402
from ядро.річ_таблиці import Крамниця  # noqa: E402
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
        self.assertIn("K-HOS-01", _коди(_день(смуга_погоди="frost"), ПОВНІ_ШТАНИ), "K-WEA-07: теплий шар під штанами в мороз")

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
        self.assertNotIn("K-ACC-04", _коди(_день(мета_важливо=("taller",)), СУМКА), "про стегна вона не казала")
        названа = _день(бажання=({"місце": ["сумка"]},))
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
        self.assertEqual(слова_правил.позначки(день_прохання(день, **{"взуття.підбор": ("шпилька",)}), шпилька), [],
                         "підбор вона попросила сама")

    def test_звичайний_день_дістає_небагато(self):
        тексти = слова_правил.для("складання", _день(), (ЛОФЕРИ, СУМКА, СУКНЯ, ПОВНІ_ШТАНИ))
        частина = {с.код for с in слова_правил.ЧАСТИНИ["взуття"].СЛОВА}
        self.assertLessEqual(sum(len(п["rule"]) for п in тексти if п["id"] in частина), 800)


if __name__ == "__main__":
    unittest.main()
