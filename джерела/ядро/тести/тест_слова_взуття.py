"""Слова взуття, панчіх і сумок (`слова_правил/взуття.py`) доходять того дня й до тих речей, яких стосуються."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import під_день, слова_правил  # noqa: E402
from ядро.поняття import Річ, Факт  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402


def _річ(слот, **код):
    return Річ(ід=f"{слот}-{sorted(код.items())}", слот=слот, код={п: Факт(в, "крамниця") for п, в in код.items()},
               поля={"колір": Факт()})


def _день(**сказала):
    с = ситуація("ж3")
    # Намір — поле «по ходах»: перелік фактів, а не один факт.
    с = replace(с, сказала={**с.сказала, **{п: (Факт(в, "форма"),) if п == "намір" else Факт(в, "форма")
                                             for п, в in сказала.items()}})
    return під_день.день(с)


def _коди(день, *речі, вид="складання"):
    return {п["id"] for п in слова_правил.для(вид, день, речі)}


ЛОФЕРИ = _річ("взуття", kind="shoes", toe_shape="pointed", shoe_height="foot")
СУМКА = _річ("сумка", kind="bag", carry=("crossbody",), bag_size="large")
СУКНЯ = _річ("сукня", kind="dress", length="knee")
ПОВНІ_ШТАНИ = _річ("низ", kind="trousers", length="floor")
КОРОТКІ_ШТАНИ = _річ("низ", kind="trousers", length="mid_calf")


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
        for низ in (_річ("низ", kind="shorts", length="mid_thigh"), _річ("низ", kind="skirt"),
                    _річ("комплект", kind="set", parts=({"slot": "верхній_шар", "kind": "jacket"},
                                                        {"slot": "низ", "kind": "shorts"}))):
            self.assertIn("K-HOS-01", _коди(холод, низ), "голі ноги однакові під кожним коротким низом")
            self.assertNotIn("K-HOS-01", _коди(тепло, низ))
        self.assertNotIn("K-HOS-01", _коди(холод, _річ("комплект", kind="set", parts=(
            {"slot": "верхній_шар", "kind": "jacket"}, {"slot": "низ", "kind": "trousers"}))))
        self.assertIn("K-HOS-01", _коди(_день(смуга_погоди="frost"), ПОВНІ_ШТАНИ), "K-WEA-07: теплий шар під штанами в мороз")

    def test_ботильйони_під_спідницею_рятують_колготки(self):
        """K-HOS-02: спершу колготки в тон пари, а вже потім інша пара."""
        холод, ботильйони = _день(смуга_погоди="cold"), _річ("взуття", kind="ankle_boots", shoe_height="ankle")
        for низ in (СУКНЯ, _річ("низ", kind="shorts", length="mid_thigh")):
            self.assertIn("K-HOS-02-FIX", _коди(холод, низ, ботильйони, вид="ремонт"))
        for день, речі in ((холод, (СУКНЯ, ЛОФЕРИ)), (холод, (ПОВНІ_ШТАНИ, ботильйони)),
                           *((холод, (_річ("сукня", kind="dress", **д), ботильйони))    # край халяви під подолом
                             for д in ({"length": "floor"}, {"length": "ankle"}, {})),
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
            self.assertNotIn("K-SHO-12", _коди(день, _річ("взуття", kind="shoes")), "носка не записано")

    def test_гострий_носок_причиною_на_картці_лише_за_довшої_лінії(self):
        вища = _день(мета_важливо=("taller",))
        self.assertIn("K-SHO-12-CARD", _коди(вища, ЛОФЕРИ, вид="опис"))
        self.assertNotIn("K-SHO-12-CARD", _коди(_день(), ЛОФЕРИ, вид="опис"))
        self.assertNotIn("K-SHO-12-CARD", _коди(вища, _річ("взуття", kind="shoes", toe_shape="round"), вид="опис"))
        self.assertNotIn("K-SHO-12-CARD", _коди(вища, _річ("взуття", kind="shoes"), вид="опис"), "носка не записано")

    def test_сумка(self):
        self.assertIn("K-ACC-04", _коди(_день(мета_зони=("hips",)), СУМКА))
        self.assertNotIn("K-ACC-04", _коди(_день(), СУМКА))
        self.assertNotIn("K-ACC-04", _коди(_день(мета_важливо=("taller",)), СУМКА), "про стегна вона не казала")
        названа = _день(бажання=({"kind": "bag"},))
        self.assertIn("K-ACC-05", _коди(названа, СУМКА))
        self.assertNotIn("K-ACC-05", _коди(_день(), СУМКА))
        self.assertEqual(слова_правил.позначки(названа, СУМКА), ["large bag"])
        self.assertEqual(слова_правил.позначки(_день(), СУМКА), [])

    def test_звичайний_день_дістає_небагато(self):
        тексти = слова_правил.для("складання", _день(), (ЛОФЕРИ, СУМКА, СУКНЯ, ПОВНІ_ШТАНИ))
        частина = {с.код for с in слова_правил.ЧАСТИНИ["взуття"].СЛОВА}
        self.assertLessEqual(sum(len(п["rule"]) for п in тексти if п["id"] in частина), 800)


if __name__ == "__main__":
    unittest.main()
