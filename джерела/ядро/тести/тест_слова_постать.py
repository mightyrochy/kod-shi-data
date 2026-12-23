"""Слова й позначки постаті (`слова_правил/постать.py`) доходять за її метою й за речами, яких стосуються."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from читання_запису import прочитати  # noqa: E402
from ядро import запит, під_день, слова_правил  # noqa: E402
from ядро.питання_речі import РЕДАКЦІЯ  # noqa: E402
from ядро.мірки import профіль_суду  # noqa: E402
from ядро.поняття import Річ, Факт  # noqa: E402
from ядро.слова_правил import постать  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402

ЗОНА, ВИЩЕ = {"мета_зони": ("belly",)}, {"мета_важливо": ("taller",)}
СВОЇ = {с.код for с in постать.СЛОВА}


def _річ(слот, ід="р", довжина_см=None, **код):
    мірка = {"value": довжина_см, "unit": "cm", "reference": "лінія_плеча", "uncertainty_cm": 9.4}
    return Річ(ід=ід, слот=слот, код={п: Факт(в, "фото") for п, в in код.items()},
               поля={"довжина_виробу": Факт(мірка, "крамниця")} if довжина_см else {})


def _день(зріст=None, **сказала):
    с = ситуація("ж3")
    с = replace(с, сказала={**с.сказала, **{п: Факт(в, "форма") for п, в in сказала.items()}})
    return під_день.день(с, профіль=зріст and профіль_суду({"зріст": зріст}))


def _коди(день, *речі, вид="складання"):
    return СВОЇ & {п["id"] for п in слова_правил.для(вид, день, речі)}


# Крій за таблицею: об'єм половини силуету читається із запису.
_КРІЙ_ВЕРХУ = "місце верх | вид сорочка | обсяг верх об'ємно; талія просторо"
_КРІЙ_НИЗУ = "місце низ | вид штани | обсяг стегна просторо | донизу розширюється"


def _із_кроєм(річ, рядки):
    return replace(річ, запис=прочитати(рядки, РЕДАКЦІЯ))


ШИРОКИЙ_ВЕРХ = _із_кроєм(_річ("верх", "в", kind="shirt", fit="oversized", silhouette="straight"), _КРІЙ_ВЕРХУ)
ШИРОКИЙ_НИЗ = _із_кроєм(_річ("низ", "н", kind="trousers", fit="relaxed", silhouette="wide", rise="high",
                              length="floor"), _КРІЙ_НИЗУ)


class СловаПостаті(unittest.TestCase):
    def test_одна_форма_лише_коли_обидві_половини_об_ємні(self):
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ, ШИРОКИЙ_НИЗ), {"K-SIL-01"})
        прямий = _із_кроєм(_річ("низ", kind="skirt", fit="regular", silhouette="straight"),
                           "місце низ | вид спідниця | обсяг стегна прямо | донизу рівно")
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ, прямий), set())
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ, _річ("низ", kind="skirt")), set(), "крою запис не каже")

    def test_комплект_несе_обидві_половини(self):
        частини = [{"kind": "shirt", "slot": "верх", "fit": "oversized", "silhouette": "straight"},
                   {"kind": "trousers", "slot": "низ", "fit": "relaxed", "silhouette": "wide"}]
        крій = f"місце комплект | вид комплект\n+\n{_КРІЙ_ВЕРХУ}\n+\n{_КРІЙ_НИЗУ}"
        self.assertIn("K-SIL-01", _коди(_день(), _із_кроєм(_річ("комплект", parts=частини), крій)))

    def test_край_спідниці(self):
        """K-SIL-10: міні, міді й максі — кожна має своє застереження; довжина до коліна його не має."""
        for довжина, є in (("mid_thigh", True), ("above_knee", False), ("knee", False), ("mid_calf", True), ("floor", True)):
            with self.subTest(довжина=довжина):
                self.assertEqual(_коди(_день(), _річ("низ", довжина, kind="skirt", length=довжина)),
                                 {"K-SIL-10"} if є else set())
        self.assertEqual(_коди(_день(), _річ("низ", "ш", kind="trousers", length="mid_calf")), set())

    def test_сукня_й_третя_річ(self):
        """K-SIL-09: про третю річ до сукні стилістка чує, поки складає; у холод верхній шар і є третьою річчю."""
        self.assertEqual(_коди(_день(смуга_погоди="mild"), _річ("сукня", kind="dress")), {"K-SIL-09"})
        self.assertEqual(_коди(_день(смуга_погоди="frost"), _річ("сукня", kind="dress")), set())
        self.assertEqual(_коди(_день(), _річ("сукня", kind="dress"), вид="ремонт"), set())
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ), set())

    def test_пояс_має_передумову(self):
        """K-ACC-02: передумова стосується кожного пояса, а не лише мети «вища»; каже її суд складеного образу."""
        self.assertEqual(_коди(_день(), _річ("пояс"), вид="ремонт"), {"K-ACC-02"})
        self.assertEqual(_коди(_день(), _річ("верх"), вид="ремонт"), set())

    def test_складений_образ(self):
        """Як заправити верх, виконає лише ремонт; вибір образу не міняє."""
        self.assertLessEqual({"K-FIT-06", "т6 §3.1a"}, _коди(_день(), ШИРОКИЙ_ВЕРХ, ШИРОКИЙ_НИЗ, вид="ремонт"))
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ, ШИРОКИЙ_НИЗ, вид="вибір"), {"K-FIT-06", "K-SIL-01"})
        self.assertEqual(_коди(_день(), _річ("верх", fit="tight"), ШИРОКИЙ_НИЗ, вид="вибір"), set())

    def test_її_зона(self):
        облягає, смуги = _річ("верх", "о", fit="tight"), _річ("верх", "с", print=[{"motif": "stripes"}])
        self.assertEqual(_коди(_день(**ЗОНА), облягає, смуги), {"K-COL-08"})
        self.assertEqual(_коди(_день(), облягає, смуги), set())
        # Як про зону писати, чує лише та, хто пише причину.
        self.assertEqual(_коди(_день(**ЗОНА), облягає, смуги, вид="опис"), {"K-BOD-02", "R-HELM-07"})
        self.assertEqual(_коди(_день(**ЗОНА), облягає, вид="опис"), {"K-BOD-02"})

    def test_довша_лінія(self):
        речі = (_річ("низ", "а", kind="trousers", rise="high", length="mid_calf"), _річ("взуття", "б"),
                _річ("пояс", "в", worn_at="waist"))
        self.assertEqual(_коди(_день(**ВИЩЕ), *речі), {"K-SIL-04"})
        self.assertEqual(_коди(_день(), *речі), set())
        слово, = (с["rule"] for с in слова_правил.для("складання", _день(**ВИЩЕ), речі) if с["id"] == "K-SIL-04")
        for частина in ("one vertical", "waistband showing", "full-length trousers", "no break", "slit at leg's narrowest",
                        "close in tone to the hem", "pointed toe", "no ankle strap"):
            self.assertIn(частина, слово, "K-SIL-07, K-FIT-04, K-SHO-04 і т6 §3.1c зведено сюди")
        self.assertEqual(_коди(_день(**ВИЩЕ), *речі, вид="опис"), {"K-BOD-05"})

    def test_звичайний_день_не_довший_за_800_знаків(self):
        """Без її мети частина додає щонайбільше близько 800 знаків, хоч би які речі були в пулі."""
        загальні = [с for с in постать.СЛОВА if "складання" in с.запити and с.код not in
                    {"K-COL-08", "K-SIL-04"}]
        self.assertLessEqual(sum(len(с.текст) + 30 for с in загальні), 800)


class ПозначкиПостаті(unittest.TestCase):
    def _позначки(self, день, річ):
        return запит._рядок(1, річ, {"за": None}, день)["notes"]

    def test_край_на_її_зріст(self):
        def сукня(довжина, см):
            return _річ("сукня", f"{довжина}{см}", см, kind="dress", length=довжина)

        for зріст, довжина, см, слова in (
                (152, "mid_calf", 122, "on her the hem falls below the calf"),
                (180, "floor", 95, "hem higher on her than on the model"),
                (166, "hip", 75, "on her the hem falls hip to knee"),
                (180, "mid_calf", 122, None), (None, "mid_calf", 122, None), (152, "mid_calf", None, None)):
            with self.subTest(зріст=зріст, довжина=довжина, см=см):
                self.assertEqual(self._позначки(_день(зріст), сукня(довжина, см)), [слова] if слова else [])

    def test_крок_і_тримання_без_її_слова_про_рух(self):
        вузька = _річ("сукня", "в", kind="dress", length="ankle", stride_room="restricted")
        бюстьє = _річ("верх", "б", hold_security="may_slip", sleeve_length="sleeveless")
        self.assertEqual(self._позначки(_день(), вузька), ["narrow hem shortens her step"])
        self.assertEqual(self._позначки(_день(), бюстьє), ["may slip when she moves"])
        self.assertEqual(self._позначки(_день(рух="sit"), вузька), [], "вона лише сидітиме")
        self.assertEqual(self._позначки(_день(), _річ("сукня", "н", kind="dress", length="ankle")), [], "запис мовчить")


if __name__ == "__main__":
    unittest.main()
