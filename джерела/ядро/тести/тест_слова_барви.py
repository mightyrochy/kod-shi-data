"""Слова барв (`слова_правил/барви.py`) доходять того дня й до тієї речі, якої стосуються."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import портрет_вхід  # noqa: E402
from ядро import під_день, ситуація as ситуація_м, слова_правил  # noqa: E402
from ядро.відтінки import ВІДТІНКИ  # noqa: E402
from ядро.її_барви import вирок_вікон, вікна_ситуації  # noqa: E402
from ядро.поняття import Річ, Факт  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402

М_ЯКЕ = портрет_вхід.features({"колір_очей": "brown", "колорит": {
    "поля": {"skin_depth": "deep", "skin_undertone": "warm", "hair_depth": "mid_deep", "hair_tone": "copper",
             "hair_grey": "none", "eye_family": "brown", "eye_depth": "deep", "clarity": "soft"},
    "невідомо": {}, "слово": []}})[0]


def _річ(слот, колір, чия=None, **код):
    return Річ(ід=f"{слот}-{колір}", слот=слот, код={п: Факт(в, "крамниця") for п, в in код.items()}, чия=чия,
               поля={"колір": Факт({"color": колір, "відтінки": [(колір, 1.0)]}, "крамниця")})


def _день(ключ="ж3", риси=None, **сказала):
    с = ситуація(ключ)
    с = replace(с, сказала={**с.сказала, **{п: в if isinstance(в, tuple) else Факт(в, "форма")
                                             for п, в in сказала.items()}})
    return під_день.день(ситуація_м.з_профілем(с, None, риси) if риси else с)


def _коди(день, *речі, вид="складання"):
    return {п["id"] for п in слова_правил.для(вид, день, речі)}


class СловаБарв(unittest.TestCase):
    def test_сцена_здалеку(self):
        self.assertIn("K-COND-04", _коди(_день(роль="speaker")))
        self.assertNotIn("K-COND-04", _коди(_день()))

    def test_колір_дня_не_її(self):
        self.assertIn("K-PAL-08", _коди(_день(подія="mourning")))
        self.assertNotIn("K-PAL-08", _коди(_день(подія="date")))

    def test_губи_вже_акцент(self):
        self.assertIn("R-MUA-04", _коди(_день(макіяж={"рівень": "яскравий"})))
        self.assertNotIn("R-MUA-04", _коди(_день(макіяж={"рівень": "нюд"})))

    def test_блиск_під_обличчям_лише_в_складеному(self):
        атлас, матова = (_річ("верх", "vivid_red", shine=б) for б in ("glossy", "matte"))
        self.assertIn("R-CHEV-16", _коди(_день(), атлас, вид="ремонт"))
        self.assertNotIn("R-CHEV-16", _коди(_день(), матова, вид="ремонт"))
        self.assertNotIn("R-CHEV-16", _коди(_день(), атлас))

    def test_м_яка_ясність_і_намір(self):
        self.assertIn("K-PAL-12", _коди(_день(риси=М_ЯКЕ, намір=(Факт("statement", "форма"),))))
        self.assertNotIn("K-PAL-12", _коди(_день(риси=М_ЯКЕ, намір=(Факт("comfort_first", "форма"),))))
        self.assertNotIn("K-PAL-12", _коди(_день(намір=(Факт("statement", "форма"),))), "портрета нема")

    def test_хустка_рятує_її_річ_поза_палітрою(self):
        день = _день(риси=М_ЯКЕ)
        класи = {}
        for колір in ВІДТІНКИ:
            класи.setdefault(вирок_вікон(_річ("верх", колір), вікна_ситуації(день.ситуація)), колір)
        чужа, її = класи["ні"], класи["невідомо"]  # Блок слова ISCC ширший за вікно, тож твердого «так» нема.
        хустка = _річ("шарф", її)
        self.assertIn("K-ACC-07", _коди(день, _річ("верх", чужа, чия="моя"), хустка))
        self.assertNotIn("K-ACC-07", _коди(день, _річ("верх", чужа), хустка), "річ каталогу можна не брати")
        self.assertNotIn("K-ACC-07", _коди(день, _річ("верх", чужа, чия="моя")), "хустки нема")
        self.assertNotIn("K-ACC-07", _коди(день, _річ("верх", її, чия="моя"), хустка))
        self.assertNotIn("K-ACC-07", _коди(день, _річ("верх", чужа, чия="моя"), _річ("шарф", чужа)))
        self.assertIn("K-PAL-16", _коди(день, _річ("верх", її)))
        self.assertNotIn("K-PAL-16", _коди(день, _річ("верх", чужа)))

    def test_її_річ(self):
        self.assertIn("R-CHEV-11", _коди(_день(), _річ("верх", "grayish_blue", чия="моя")))
        self.assertNotIn("R-CHEV-11", _коди(_день(), _річ("верх", "grayish_blue")))


if __name__ == "__main__":
    unittest.main()
