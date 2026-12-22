"""Вимір кольору між речами (R-COL-02/03/04/07/08/11/12/13, R-CHEV-01/03): одне місце, правила з корпусу."""
import math
from unittest import TestCase

from ядро import вимір_кольору as вк

# Sharma, Wu, Dalal 2005, Color Res Appl 30(1):21–30, таблиця 1 (пари 1–29): Lab₁, Lab₂, ΔE00.
SHARMA = (
    ((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, 3.1571, -77.2803), (50, 0, -82.7485), 2.8615),
    ((50, 2.8361, -74.0200), (50, 0, -82.7485), 3.4412), ((50, -1.3802, -84.2814), (50, 0, -82.7485), 1.0),
    ((50, -1.1848, -84.8006), (50, 0, -82.7485), 1.0), ((50, -0.9009, -85.5211), (50, 0, -82.7485), 1.0),
    ((50, 0, 0), (50, -1, 2), 2.3669), ((50, -1, 2), (50, 0, 0), 2.3669),
    ((50, 2.49, -0.001), (50, -2.49, 0.0009), 7.1792), ((50, 2.49, -0.001), (50, -2.49, 0.0011), 7.2195),
    ((50, 2.5, 0), (50, 0, -2.5), 4.3065), ((50, 2.5, 0), (73, 25, -18), 27.1492),
    ((50, 2.5, 0), (61, -5, 29), 22.8977), ((50, 2.5, 0), (56, -27, -3), 31.9030),
    ((50, 2.5, 0), (58, 24, 15), 19.4535), ((50, 2.5, 0), (50, 3.1736, 0.5854), 1.0),
    ((50, 2.5, 0), (50, 3.2972, 0), 1.0), ((50, 2.5, 0), (50, 1.8634, 0.5757), 1.0),
    ((50, 2.5, 0), (50, 3.2592, 0.3350), 1.0), ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
    ((63.0109, -31.0961, -5.8663), (62.8187, -29.7946, -4.0864), 1.2630),
    ((61.2901, 3.7196, -5.3901), (61.4292, 2.2480, -4.9620), 1.8731),
    ((35.0831, -44.1164, 3.7933), (35.0232, -40.0716, 1.5901), 1.8645),
    ((22.7233, 20.0904, -46.6940), (23.0331, 14.9730, -42.5619), 2.0373),
    ((36.4612, 47.8580, 18.3852), (36.2715, 50.5065, 21.2231), 1.4146),
    ((90.8027, -2.0831, 1.4410), (91.1528, -1.6435, 0.0447), 1.4441),
    ((90.9257, -0.5406, -0.9208), (88.6381, -0.8985, -0.7239), 1.5381),
    ((6.7747, -0.2908, -2.4247), (5.8714, -0.0985, -2.2286), 0.6377),
    ((2.0776, 0.0795, -1.1350), (0.9033, -0.0636, -0.5514), 0.9082),
)


class Простір(TestCase):
    """R-COL-01/03: sRGB → Lab (D65) → L*C*h."""

    def test_біле_чорне_й_сіре(self):
        self.assertAlmostEqual(вк.hx("#ffffff")[0], 100, places=2)
        self.assertAlmostEqual(вк.hx("#000000")[0], 0, places=6)
        L, a, b = вк.hx("#777777")
        self.assertAlmostEqual(L, 50.0, delta=0.1)
        self.assertLess(math.hypot(a, b), 0.01)

    def test_hex_туди_й_назад(self):
        for hex_ in ("#c0392b", "#27ae60", "#2c3e50", "#f1c40f", "#8e44ad", "#7f8c8d"):
            with self.subTest(hex_):
                self.assertEqual(вк.hex_з_lab(вк.hx(hex_)), hex_)

    def test_lch_й_назад(self):
        lab = вк.hx("#b5651d")
        L, C, h = вк.lch(lab)
        for x, y in zip(вк.lab_з_lch(L, C, h), lab):
            self.assertAlmostEqual(x, y, places=9)
        self.assertTrue(0 <= h < 360)

    def test_xyz_туди_й_назад(self):
        lab = (47.5, 31.2, -18.8)
        for x, y in zip(вк.from_xyz(*вк.to_xyz(lab)), lab):
            self.assertAlmostEqual(x, y, places=9)


class Різниця(TestCase):
    """R-COL-02: CIEDE2000 звірено з таблицею Sharma 2005."""

    def test_таблиця_sharma(self):
        for lab1, lab2, очікується in SHARMA:
            with self.subTest(lab1=lab1, lab2=lab2):
                self.assertAlmostEqual(вк.de00(lab1, lab2), очікується, places=4)

    def test_симетрія_і_нуль(self):
        a, b = вк.hx("#3b6ea5"), вк.hx("#a55b3b")
        self.assertAlmostEqual(вк.de00(a, b), вк.de00(b, a), places=9)
        self.assertEqual(вк.de00(a, a), 0)

    def test_kL_ділить_лише_світлоту(self):
        """kL=2 знецінює різницю світлоти, не чіпаючи хроми й тону."""
        світліше = ((50, 20, 20), (60, 20, 20))
        self.assertAlmostEqual(вк.de00(*світліше, kL=2), вк.de00(*світліше) / 2, delta=0.02)
        той_самий_тон = ((50, 20, 20), (50, 30, 30))
        self.assertAlmostEqual(вк.de00(*той_самий_тон, kL=2), вк.de00(*той_самий_тон), places=9)


class ПоверхняТканини(TestCase):
    """R-COL-11: kL=2 лише для пари тканин; поверхню називає код `material`, слів ядро не тлумачить."""

    def test_приклад_корпусу(self):
        """Тема 2, R-COL-11: Lab (30, 0, 0) і (12, 0, 0) — 12.5881 за kL=1 і 6.2941 за kL=2."""
        self.assertAlmostEqual(вк.de00((30, 0, 0), (12, 0, 0), kL=1), 12.5881, places=4)
        self.assertAlmostEqual(вк.de00((30, 0, 0), (12, 0, 0), kL=2), 6.2941, places=4)

    def test_тканина_з_тканиною(self):
        kL, чому = вк.kL_пари("textile", "textile")
        self.assertEqual(kL, 2)
        self.assertIn("R-COL-11", чому)

    def test_інший_матеріал_знімає_kL(self):
        for код in ("leather", "faux_leather", "patent_leather", "metal", "fur", "suede"):
            with self.subTest(код):
                self.assertEqual(вк.kL_пари("textile", код)[0], 1)
                self.assertEqual(вк.kL_пари(код, "textile")[0], 1)
                self.assertEqual(вк.kL_пари(код, код)[0], 1)

    def test_невідомий_матеріал_не_підвищує_допуск(self):
        for невідомий in (None, "невідомо", "не_певний"):
            with self.subTest(невідомий):
                kL, чому = вк.kL_пари("textile", невідомий)
                self.assertEqual(kL, 1)
                self.assertIn("kL=1", чому)


class Режим(TestCase):
    """R-COL-07: ΔE00 найкраща нижче ≈5; для більшої різниці — осі L*C*h і OKLab."""

    def test_мала_різниця_міряє_de00(self):
        r = вк.різниця((50, 0, 0), вк.lab_з_lch(52, 3, 30))
        self.assertEqual(r["метрика"], "de00")
        self.assertLess(r["de00"], вк.МЕЖА_МАЛОЇ_РІЗНИЦІ)

    def test_велика_різниця_йде_осями(self):
        r = вк.різниця(вк.hx("#c0392b"), вк.hx("#2c3e50"))
        self.assertEqual(r["метрика"], "lch")
        self.assertGreater(r["de00"], вк.МЕЖА_МАЛОЇ_РІЗНИЦІ)
        self.assertLess(r["dL"], 0)                      # другий темніший
        self.assertGreater(r["ok"], 0)

    def test_різниця_тону_нуль_для_безбарвного(self):
        self.assertEqual(вк.різниця_тону((50, 0, 0), вк.hx("#c0392b")), 0)

    def test_різниця_тону_знакова_за_колом(self):
        а, б = вк.lab_з_lch(50, 40, 10), вк.lab_з_lch(50, 40, 50)
        self.assertGreater(вк.різниця_тону(а, б), 0)
        self.assertLess(вк.різниця_тону(б, а), 0)

    def test_різниця_тону_через_нуль_іде_коротшою_дугою(self):
        а, б = вк.lab_з_lch(50, 40, 350), вк.lab_з_lch(50, 40, 10)
        очікувано = 2 * 40 * math.sin(math.radians(10))
        self.assertAlmostEqual(вк.різниця_тону(а, б), очікувано, places=6)
        self.assertAlmostEqual(вк.різниця_тону(б, а), -очікувано, places=6)
        self.assertGreater(вк.різниця(а, б)["dH"], 0)


class Oklab(TestCase):
    """R-COL-08: OKLab для кластерів і переходів."""

    def test_біле_й_чорне(self):
        L, a, b = вк.to_oklab(вк.hx("#ffffff"))
        self.assertAlmostEqual(L, 1.0, places=2)
        self.assertLess(math.hypot(a, b), 0.01)
        self.assertAlmostEqual(вк.to_oklab(вк.hx("#000000"))[0], 0.0, places=3)

    def test_відстань_метрика(self):
        a, b, c = (вк.hx(h) for h in ("#c0392b", "#2c3e50", "#f1c40f"))
        self.assertEqual(вк.d_ok(a, a), 0)
        self.assertAlmostEqual(вк.d_ok(a, b), вк.d_ok(b, a), places=12)
        self.assertLessEqual(вк.d_ok(a, c), вк.d_ok(a, b) + вк.d_ok(b, c) + 1e-12)

    def test_відома_контрольна_точка(self):
        """Ottosson: sRGB червоний у OKLab — L 0.628, a 0.225, b 0.126."""
        L, a, b = вк.to_oklab(вк.hx("#ff0000"))
        self.assertAlmostEqual(L, 0.628, delta=0.002)
        self.assertAlmostEqual(a, 0.225, delta=0.002)
        self.assertAlmostEqual(b, 0.126, delta=0.002)


class СтеляХроми(TestCase):
    """R-COL-12: хрому нормують за справжніми поверхнями, а не за гамутом екрана."""

    def test_стеля_екрана_в_гамуті(self):
        for L, h in ((30, 40), (60, 120), (85, 300)):
            with self.subTest(L=L, h=h):
                C = вк.c_max(L, h)
                self.assertTrue(all(-1e-6 <= c <= 1 + 1e-6 for c in вк.to_rgb(*вк.lab_з_lch(L, C * 0.999, h))))
                self.assertTrue(any(c < 0 or c > 1 for c in вк.to_rgb(*вк.lab_з_lch(L, C * 1.02 + 0.5, h))))

    def test_pointer_нижче_за_екран_і_названий(self):
        стеля, джерело = вк.c_max_поверхня(20, 50)
        self.assertEqual(стеля, 21.42)
        self.assertEqual(джерело, "Pointer 1980, адаптовано C→D65 (Bradford)")
        self.assertGreater(вк.c_max(20, 50), стеля * 1.5)

    def test_нижче_сітки_не_вище_вузла_15(self):
        стеля, джерело = вк.c_max_поверхня(10, 50)
        self.assertEqual(стеля, 10.23)
        self.assertIn("вузол L* 15", джерело)

    def test_поза_сіткою_стеля_екрана_названа(self):
        стеля, джерело = вк.c_max_поверхня(97, 200)
        self.assertEqual(стеля, вк.c_max(97, 200))
        self.assertTrue(джерело.startswith("sRGB"))

    def test_здійсненність_фантомного_вікна(self):
        """Темна хакі-олива: екран дає хрому, фарбована тканина — ні."""
        висновок = вк.здійсненність((16, 24), (60, 100), (35, 45), 8)
        self.assertFalse(висновок["ok"])
        self.assertEqual(висновок["стеля_джерело"], вк.ДЖЕРЕЛО_POINTER)
        self.assertTrue(вк.здійсненність((60, 70), (100, 140), (20, 30), 8)["ok"])
        self.assertEqual(вк.здійсненність((60, 70), None, (20, 30), 8), {"ok": True})


class Індукція(TestCase):
    """R-COL-04, R-CHEV-01, R-CHEV-03: відстань міряє метрика, напрям — закон індукції."""

    def test_огинаюча_нуль_на_0_і_180(self):
        self.assertEqual(вк.огинаюча_індукції(0), 0.0)
        self.assertEqual(вк.огинаюча_індукції(180), 0.0)
        self.assertEqual(вк.огинаюча_індукції(вк.ПІК_ІНДУКЦІЇ), 1.0)

    def test_огинаюча_неперервна_й_симетрична(self):
        for d in (10, 40, 75, 120, 170):
            self.assertEqual(вк.огинаюча_індукції(d), вк.огинаюча_індукції(-d))
            self.assertEqual(вк.огинаюча_індукції(d), вк.огинаюча_індукції(360 - d))

    def test_комплементарний_тон_слабший_за_піковий(self):
        комплемент = вк.тиск_тону(237, 57)[0]
        пік = вк.тиск_тону(57 + 75, 57)[0]
        self.assertLess(комплемент, пік)

    def test_кіршман_гасить_різницею_світлоти(self):
        без = вк.тиск_тону(132, 57)[0]
        близько = вк.тиск_тону(132, 57, L_речі=60, L_шкіри=62)[0]
        далеко = вк.тиск_тону(132, 57, L_речі=20, L_шкіри=70)[0]
        self.assertGreater(без, близько)
        self.assertGreater(близько, далеко)
        self.assertIn("Кіршман", вк.тиск_тону(132, 57, L_речі=20, L_шкіри=70)[1])

    def test_ознака_а_не_вирок(self):
        сила, чому = вк.тиск_тону(100, 30)
        self.assertTrue(0 <= сила <= 1)
        self.assertIsInstance(чому, str)

    def test_напрям_світлоти(self):
        self.assertEqual(вк.напрям_світлоти(70, 30), 1)
        self.assertEqual(вк.напрям_світлоти(30, 70), -1)
        self.assertEqual(вк.напрям_світлоти(40, 40), 0)

    def test_тон_нормований_за_поверхнею(self):
        значення, ярлик = вк.тон(вк.lab_з_lch(70, 5, 60))
        self.assertIn(ярлик, ("світлий м'який", "яскравий"))
        self.assertTrue(0 <= значення <= 1)
        self.assertEqual(вк.тон(вк.lab_з_lch(20, 21, 50))[1], "глибокий насичений")

    def test_soft(self):
        self.assertAlmostEqual(вк.soft(50, 20, 80, 2), 1.0, places=3)
        self.assertLess(вк.soft(0, 20, 80, 2), 0.01)
        self.assertLess(вк.soft(100, 20, 80, 2), 0.01)


class МірилаПоМісцях(TestCase):
    """Одне місце: ΔE*ab, яким міряють поріг помітності й найближчу ділянку відтінків, — це `de_ab` модуля."""

    def test_de_ab_евклід_у_lab(self):
        self.assertAlmostEqual(вк.de_ab((50, 0, 0), (53, 4, 0)), 5.0, places=12)

    def test_поріг_помітності_читає_de_ab(self):
        from колір_тон import око_розрізняє, РЕЄСТР
        поріг = РЕЄСТР["поріг_помітності"]["val"]
        self.assertTrue(око_розрізняє((50, 0, 0), (50 + поріг + 0.01, 0, 0)))
        self.assertFalse(око_розрізняє((50, 0, 0), (50 + поріг - 0.01, 0, 0)))
        self.assertFalse(око_розрізняє((50, 0, 0), (50 + поріг + 0.01, 0, 0), похибка=поріг))

    def test_ділянки_точки_за_de_ab(self):
        from ядро.відтінки import ВІДТІНКИ, ділянки_точки
        код, ділянка = next(iter(ВІДТІНКИ.items()))
        self.assertIn(код, ділянки_точки(tuple(ділянка["lab"])))
