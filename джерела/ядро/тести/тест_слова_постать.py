"""Слова й позначки постаті (`слова_правил/постать.py`) доходять за її метою й за речами, яких стосуються."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import запит, під_день, силует, слова_правил  # noqa: E402
from ядро.величини.кольори import у_тон  # noqa: E402
from ядро.величини.силует import у_тон_низові  # noqa: E402
from ядро.мірки import профіль_суду  # noqa: E402
from ядро.поняття import Факт  # noqa: E402
from ядро.слова_правил import постать  # noqa: E402
from ядро.стать import СТАТІ, ЧОЛОВІК  # noqa: E402
from ядро.тести.записи_проб import день_прохання, річ_запису  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402

ЗОНА, ВИЩЕ = {"мета_зони": ("belly",)}, {"мета_важливо": ("taller",)}
СВОЇ = {с.код for с in постать.СЛОВА}


def _річ(рядки, ід="р", довжина_см=None):
    """Річ за записом; `довжина_см` — мірка крамниці."""
    мірка = {"value": довжина_см, "unit": "cm", "reference": "лінія_плеча", "uncertainty_cm": 9.4}
    return річ_запису(рядки, ід, поля={"довжина_виробу": Факт(мірка, "крамниця")} if довжина_см else {})


def _день(зріст=None, стать=None, **сказала):
    с = ситуація("ж3")
    с = replace(с, сказала={**с.сказала, **{п: Факт(в, "форма") for п, в in сказала.items()}})
    return під_день.день(с, профіль=зріст and профіль_суду({"зріст": зріст}), стать=стать)


def _коди(день, *речі, вид="складання"):
    return СВОЇ & {п["id"] for п in слова_правил.для(вид, день, речі)}


ШИРОКИЙ_ВЕРХ = _річ("place top | kind shirt | fit top voluminous; waist loose; hips straight", "в")
ШИРОКИЙ_НИЗ = _річ("place bottom | kind trousers | rise high / mid | hem floor | fit waist straight; hips loose", "н")


class СловаПостаті(unittest.TestCase):
    def test_одна_форма_лише_коли_обидві_половини_об_ємні(self):
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ, ШИРОКИЙ_НИЗ), {"K-SIL-01"})
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ, _річ("place bottom | kind skirt | fit waist fitted; hips straight | toward hem even")), set())
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ, _річ("place bottom | kind skirt")), set(), "крою запис не каже")

    def test_комплект_несе_обидві_половини(self):
        крій = ("place set | kind matching set\n+\nplace top | kind shirt | fit top voluminous; waist loose\n+\n"
                "place bottom | kind trousers | fit hips loose | toward hem flares")
        self.assertIn("K-SIL-01", _коди(_день(), _річ(крій)))

    def test_комплект_відповідає_своїми_речами(self):
        костюм = _річ("place set | kind trouser suit\n+\nplace outer layer | kind blazer | fit top voluminous\n+\n"
                      "place bottom | kind skirt | hem ankle | pattern what stripe; where all over")
        self.assertIn("K-SIL-10", _коди(_день(), костюм))
        self.assertIn("K-FIT-06", _коди(_день(), костюм, вид="ремонт"))
        self.assertIn("R-HELM-07", _коди(_день(**ЗОНА), костюм, вид="опис"))

    def test_край_спідниці(self):
        """K-SIL-10: міні, міді й максі — кожна має своє застереження; довжина до коліна його не має."""
        for довжина, є in (("mid-thigh", True), ("above knee", False), ("knee", False), ("knee / below knee", False),
                             ("below knee / widest calf", True), ("widest calf", True), ("floor", True), ("?", False)):
            with self.subTest(довжина=довжина):
                self.assertEqual(_коди(_день(), _річ(f"place bottom | kind skirt | hem {довжина}", довжина)),
                                 {"K-SIL-10"} if є else set())
        self.assertEqual(_коди(_день(), _річ("place bottom | kind trousers | hem widest calf", "ш")), set())

    def test_характер_крою_лише_тих_спідниць_що_є(self):
        """K-SIL-10: олівець, А, плісе й скіс — кожна зі своїм характером, і слово каже лише про ті, що в пулі."""
        def слово(*речі):
            return " ".join(п["rule"] for п in слова_правил.для("складання", _день(), речі) if п["id"] == "K-SIL-10").lower()

        олівець = _річ("place bottom | kind skirt | hem knee | fit hips fitted | toward hem tapers", "о")
        плісе = _річ("place bottom | kind skirt | hem below knee | toward hem flares\nd pleats at whole item, main: складки", "п")
        а_силует = _річ("place bottom | kind skirt | hem knee | toward hem flares", "а")
        скіс = _річ("place bottom | kind skirt | hem ankle | toward hem flares | holds shape drapes", "с")
        for речі, є, нема in (((олівець,), ("pencil",), ("a-line", "pleats", "flows", "midi")),
                              ((плісе,), ("pleats add volume", "midi"), ("a-line", "pencil")),
                              ((а_силует,), ("a-line",), ("pencil", "pleats")), ((скіс,), ("flows", "maxi"), ("a-line",)),
                              ((олівець, плісе), ("pencil", "pleats"), ("flows",))):
            with self.subTest([р.ід for р in речі]):
                текст = слово(*речі)
                self.assertTrue(all(ч in текст for ч in є) and not any(ч in текст for ч in нема), текст)
        усі = слово(олівець, плісе, а_силует, скіс, _річ("place dress | kind dress | hem mid-thigh", "м"))
        self.assertLessEqual(len(усі), 260)
        self.assertEqual(слово(_річ("place bottom | kind trousers | toward hem flares", "ш")), "")

    def test_зріст_поза_зростом_моделей(self):
        """K-LEN-01: мірки нема в більшості речей, тож напрям краю кажемо словом; жінці зросту моделі — нічого."""
        спідниця = _річ("place bottom | kind trousers | hem ankle", "ш")
        for зріст, слово in ((154, "lower"), (168, None), (175, None), (185, "higher"), (None, None)):
            with self.subTest(зріст=зріст):
                є = [п["rule"] for п in слова_правил.для("складання", _день(зріст), (спідниця,)) if п["id"] == "K-LEN-01"]
                self.assertEqual([слово in т for т in є], [True] if слово else [])

    def test_сукня_й_третя_річ(self):
        """K-SIL-09: про третю річ до сукні стилістка чує, поки складає; у холод верхній шар і є третьою річчю."""
        self.assertEqual(_коди(_день(смуга_погоди="mild"), _річ("place dress | kind dress")), {"K-SIL-09"})
        self.assertEqual(_коди(_день(смуга_погоди="frost"), _річ("place dress | kind dress")), set())
        self.assertEqual(_коди(_день(), _річ("place dress | kind dress"), вид="ремонт"), set())
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ), set())

    def test_пояс_має_передумову(self):
        """K-ACC-02: передумова стосується кожного пояса, а не лише мети «вища»; каже її суд складеного образу."""
        self.assertEqual(_коди(_день(), _річ("place belt"), вид="ремонт"), {"K-ACC-02"})
        self.assertEqual(_коди(_день(), _річ("place top"), вид="ремонт"), set())

    def test_складений_образ(self):
        """Як заправити верх, виконає лише ремонт; вибір образу не міняє."""
        self.assertLessEqual({"K-FIT-06", "т6 §3.1a"}, _коди(_день(), ШИРОКИЙ_ВЕРХ, ШИРОКИЙ_НИЗ, вид="ремонт"))
        self.assertEqual(_коди(_день(), ШИРОКИЙ_ВЕРХ, ШИРОКИЙ_НИЗ, вид="вибір"), {"K-FIT-06", "K-SIL-01"})
        self.assertEqual(_коди(_день(), _річ("place top | fit top fitted; waist fitted; hips straight"), ШИРОКИЙ_НИЗ, вид="вибір"), set())

    def test_її_зона(self):
        облягає, смуги = _річ("place top | pattern none", "о"), _річ("place top | pattern what stripe; where all over", "с")
        self.assertEqual(_коди(_день(**ЗОНА), облягає, смуги), {"K-COL-08"})
        self.assertEqual(_коди(_день(), облягає, смуги), set())
        # Як про зону писати, чує лише та, хто пише причину.
        self.assertEqual(_коди(_день(**ЗОНА), облягає, смуги, вид="опис"), {"K-BOD-02", "R-HELM-07"})
        self.assertEqual(_коди(_день(**ЗОНА), облягає, вид="опис"), {"K-BOD-02"})

    def test_зона_яку_вона_показує(self):
        """K-COL-08: за `express` її словами світле й блискуче йдуть туди, а слова, як сховати, мовчать."""
        с = ситуація("ж3")
        слова = {"мета": Факт("express", "її_слова", "хочу"), "мета_зони": Факт(("legs",), "її_слова", "підкреслити ноги")}
        день = під_день.день(replace(с, сказала={**с.сказала, **слова}))
        смуги = _річ("place bottom | pattern what stripe; where all over", "с")
        слово, = (с["rule"] for с in слова_правил.для("складання", день, (смуги,)) if с["id"] == "K-COL-08")
        self.assertIn("wants to show", слово)
        self.assertNotIn("darker", слово)
        self.assertNotIn("K-BOD-02", _коди(день, смуги, вид="опис"))

    def test_довша_лінія(self):
        речі = (_річ("place bottom | kind trousers | hem widest calf", "а"), _річ("place shoes", "б"),
                _річ("place belt", "в"))
        self.assertEqual(_коди(_день(**ВИЩЕ), *речі), {"K-SIL-04"})
        self.assertEqual(_коди(_день(), *речі), set())
        слово, = (с["rule"] for с in слова_правил.для("складання", _день(**ВИЩЕ), речі) if с["id"] == "K-SIL-04")
        for частина in ("one vertical", "waistband showing", "full-length trousers", "no break", "slit at leg's narrowest",
                        "close in tone to the hem", "pointed toe", "no ankle strap"):
            self.assertIn(частина, слово, "K-SIL-07, K-FIT-04, K-SHO-04 і т6 §3.1c зведено сюди")
        self.assertEqual(_коди(_день(**ВИЩЕ), *речі, вид="опис"), {"K-BOD-05"})

    def test_звичайний_день_не_довший_за_800_знаків(self):
        """Без мети людини частина додає щонайбільше близько 800 знаків, хоч би які речі були в пулі."""
        речі = (*(_річ(f"place bottom | kind skirt | hem {край}", край) for край in ("mid-thigh", "below knee", "ankle")),
                _річ("place bottom | kind skirt | fit hips fitted | toward hem even", "о"),
                _річ("place bottom | kind skirt | toward hem flares", "а"),
                _річ("place bottom | kind skirt | holds shape drapes", "с"),
                _річ("place bottom | kind skirt\nd pleats at whole item, main: складки", "п"))
        for хто in СТАТІ:
            загальні = [с for с in постать.СЛОВА if "складання" in с.запити and с.кому in (None, хто)
                        and с.код not in {"K-COL-08", "K-SIL-04", "K-MEN-30"}]
            with self.subTest(хто):
                self.assertLessEqual(sum(len(с.мовити(_день(154, хто), речі)) + 30 for с in загальні), 800)


class Чоловікові(unittest.TestCase):
    """Слова чоловічої постаті — лише за його мети; жінчиних він не чує, а вона — його."""
    ВІЛЬНІ = (_річ("place top | kind shirt | collar type shirt | fit top voluminous; waist loose; hips straight", "верх"),
              _річ("place bottom | kind trousers | hem ankle | fit waist straight; hips loose", "низ"))

    def _слова(self, день, *речі, вид="складання"):
        return {с["id"]: с["rule"] for с in слова_правил.для(вид, день, речі)}

    def test_мети_не_названо_постаті_не_виправляє(self):
        for вид in ("складання", "ремонт", "розмова"):
            слова = self._слова(_день(178, ЧОЛОВІК), *self.ВІЛЬНІ, вид=вид)
            self.assertFalse({"K-MEN-30", "K-SIL-04", "K-LEN-01"} & set(слова), вид)
        слова = self._слова(_день(178, ЧОЛОВІК), *self.ВІЛЬНІ)
        self.assertIn("complete on him", слова["K-SIL-01"], "вільне з вільним — цілий силует")

    def test_його_мета(self):
        живіт = _день(178, ЧОЛОВІК, мета="conceal", мета_зони=("belly",))
        for вид, код in (("складання", "K-MEN-30"), ("ремонт", "K-MEN-30")):
            self.assertIn(код, self._слова(живіт, *self.ВІЛЬНІ, вид=вид))
            self.assertNotIn(код, self._слова(_день(178, мета="conceal", мета_зони=("belly",)), *self.ВІЛЬНІ, вид=вид))
        вище = self._слова(_день(170, ЧОЛОВІК, **ВИЩЕ), *self.ВІЛЬНІ)
        self.assertIn("shoes in the tone of the trousers", вище["K-SIL-04"])
        self.assertNotIn("slit", вище["K-SIL-04"])

    def test_ростовка_за_його_зростом(self):
        for зріст, слово in ((168, "short (S)"), (178, None), (190, "long (L)"), (None, None)):
            with self.subTest(зріст):
                є = self._слова(_день(зріст, ЧОЛОВІК)).get("K-LEN-01")
                self.assertIs(є is not None and слово in є if слово else є is None, True)
        self.assertNotIn("coat", self._слова(_день(168, ЧОЛОВІК, смуга_погоди="frost"))["K-LEN-01"],
                         "у мороз довжину верхнього шару вирішує тепло")

    def test_поли_сорочки_й_довгі_штани(self):
        сорочка, низ = self.ВІЛЬНІ
        жакет = _річ("place outer layer | kind blazer | collar type lapels", "жакет")
        день = _день(178, ЧОЛОВІК)
        self.assertIn("mid-seat", self._слова(день, сорочка, низ, вид="ремонт")["K-MEN-29"])
        self.assertIn("always tucked in", self._слова(день, сорочка, низ, жакет, вид="ремонт")["K-MEN-29"])
        self.assertNotIn("K-MEN-29", self._слова(день, _річ("place top | kind t-shirt", "ф"), низ, вид="ремонт"))
        стійка = "place top | kind shirt | collar type stand"
        self.assertIn("K-MEN-29", self._слова(день, _річ(стійка, "ст"), низ, вид="ремонт"))
        вишиванка = _річ(стійка + " | pattern what folk ornament; size medium; where one spot", "ви")
        self.assertNotIn("K-MEN-29", self._слова(день, вишиванка, низ, жакет, вид="ремонт"))
        штани = "place bottom | kind trousers | hem {} | fit hips straight | toward hem even"
        self.assertIn("K-MEN-05", self._слова(день, _річ(штани.format("floor"), "д"), вид="опис"))
        for край in ("foot / floor", "ankle"):
            self.assertNotIn("K-MEN-05", self._слова(день, _річ(штани.format(край), край), вид="опис"), край)

    def test_спідниця_лише_його_або_названа_ним(self):
        """K-MEN-72: річ, яку чоловік сам назвав чи має, стилістка вдягає добре; каталожної йому не пояснюють."""
        рядки = "place bottom | kind skirt | hem below knee"
        день = _день(178, ЧОЛОВІК)
        self.assertNotIn("K-SIL-10", self._слова(день, _річ(рядки, "к")))
        self.assertIn("K-SIL-10", self._слова(день, replace(_річ(рядки, "ш"), чия="її")))
        self.assertIn("K-SIL-10", self._слова(день_прохання(день, kind=("skirt",)), _річ(рядки, "к")))
        self.assertIn("K-SIL-10", self._слова(_день(178), _річ(рядки, "к")))


class ПозначкиПостаті(unittest.TestCase):
    def _позначки(self, день, річ):
        return запит._рядок(1, річ, {"за": None}, день)["notes"]

    def test_край_на_її_зріст(self):
        def сукня(край, см):
            return _річ(f"place dress | hem {край}", f"{край}{см}", см)

        for зріст, край, см, слова in (
                (152, "widest calf", 122, "on her the hem falls below the calf"),
                (152, "below knee / widest calf", 122, "on her the hem falls below the calf"),
                (180, "floor", 95, None),
                (166, "widest hips", 75, "on her the hem falls hip to knee"),
                (180, "widest calf", 122, None), (None, "widest calf", 122, None),
                # Мірки крамниця не дала: край рахує фото й зріст моделей.
                (152, "widest calf", None, "on her the hem falls below the calf"), (172, "widest calf", None, None),
                (160, "widest calf", None, None), (154, "below knee", None, "on her the hem hits calf or just below"),
                (160, "ankle", None, "on her the hem reaches the floor"),
                (154, "widest calf / below calf", None, "on her the hem falls below the calf"), (165, "widest calf", None, None),
                (154, "below calf", None, "on her the hem reaches the ankle"), (185, "widest calf", None, "on her the hem falls knee to calf")):
            with self.subTest(зріст=зріст, край=край, см=см):
                self.assertEqual(self._позначки(_день(зріст), сукня(край, см)), [слова] if слова else [])

    def test_крок_і_тримання_без_її_слова_про_рух(self):
        вузька = _річ("place dress | kind dress | hem ankle | stride restricted", "в")
        бюстьє = _річ("place top | sleeve strapless | stays put may slip", "б")
        self.assertEqual(self._позначки(_день(), вузька), ["narrow hem shortens her step"])
        self.assertEqual(self._позначки(_день(), бюстьє), ["may slip when she moves"])
        self.assertEqual(self._позначки(_день(рух="sit"), вузька), [], "вона лише сидітиме")
        for поле in ({"поверхня": "stairs"}, {"рух": "kneel"}, {"рух": "sit", "поверхня": "stairs"}):
            self.assertEqual(self._позначки(_день(**поле), вузька), ["narrow hem: hard for her stairs or knees"], поле)
        self.assertEqual(self._позначки(_день(), _річ("place dress | kind dress | hem ankle | stride ?", "н")), [], "запис мовчить")


    def test_край_на_його_зріст_лише_з_сантиметрів(self):
        """Оцінка з фото рахує від зросту моделі-жінки, тож чоловікові її не кажемо."""
        for см, слова in ((122, ["on him the hem falls below the calf"]), (None, [])):
            пальто = _річ("place outer layer | kind coat | hem widest calf", f"п{см}", см)
            with self.subTest(см):
                self.assertEqual(self._позначки(_день(152, ЧОЛОВІК), пальто), слова)


class ЛініяВТон(unittest.TestCase):
    """K-SIL-07, K-SHO-04: за довшої лінії рядок низу каже, які речі запиту йдуть у його тон; тон двох речей рахує код."""
    КОРИЧНЕВИЙ, БЕЖЕВИЙ = ("c base, main, brown, brown, dark, muted, warm: brown\n", "c base, main, beige, beige, light, greyish, warm: beige\n")
    РЕЧІ = {
        "штани": _річ(КОРИЧНЕВИЙ + "place bottom | kind trousers | hem foot", "1"),
        "капрі": _річ(КОРИЧНЕВИЙ + "place bottom | kind trousers | hem below knee", "2"),
        "костюм": _річ(КОРИЧНЕВИЙ + "place set | kind trouser suit\n+\nplace outer layer | kind blazer\n+\n"
                       "place bottom | kind trousers | hem floor", "3"),
        "коричневі": _річ(КОРИЧНЕВИЙ + "place shoes | kind loafers", "4"),
        "бежеві": _річ(БЕЖЕВИЙ + "place shoes | kind loafers", "5"),
        "светр": _річ(КОРИЧНЕВИЙ + "place top | kind sweater", "6"),
        "блуза": _річ(БЕЖЕВИЙ + "place top | kind blouse", "7"),
    }

    def test_низ_називає_взуття_й_верх_свого_тону(self):
        пари = у_тон_низові(self.РЕЧІ, _день(**ВИЩЕ))
        self.assertEqual(пари["штани"], {"верх": ("светр",), "взуття": ("коричневі",)})
        self.assertEqual(пари["капрі"], {"верх": ("светр",)}, "між подолом і взуттям видно ногу: тон там дають колготки")
        self.assertNotIn("верх", пари.get("костюм", {}), "верх костюма — його піджак")
        self.assertEqual(у_тон_низові(self.РЕЧІ, _день()), {}, "довшої лінії вона не просила")

    def test_у_тон_судить_основну_барву(self):
        """Біла підошва, ґудзик і рант лінії не ділять, помітна смуга — ділить; дві білі речі — одна лінія."""
        чорний, білий = "c base, main, black, black, very dark, ?, neutral: чорний\n", "c base, main, white, white, very light, ?, {}: білий\n"
        штани = _річ(чорний + "place bottom | kind trousers | hem foot", "ч")
        for рядок, так in (("", True), ("c sole, noticeable, white, white, very light, ?, neutral: підошва\n", True),
                           ("c base, small, white, white, very light, ?, neutral: знак\n", True),
                           ("c pattern, noticeable, white, white, very light, ?, neutral: смуга\n", False)):
            with self.subTest(рядок):
                self.assertIs(у_тон(штани, _річ(чорний + рядок + "place shoes | kind sneakers", рядок or "п")), так)
        білі = [_річ(білий.format(тепло) + "place top | kind shirt", тепло) for тепло in ("warm / neutral", "neutral")]
        self.assertTrue(у_тон(*білі))
        self.assertFalse(у_тон(штани, білі[0]))

    def test_позначка_називає_лише_речі_цього_запиту(self):
        пари = {"верх": ("светр",), "взуття": ("коричневі",)}
        self.assertEqual(силует.позначка_лінії(пари, {"светр", "коричневі"}),
                         "for the longer line she wants: tops in its tone светр; shoes in its tone коричневі")
        self.assertEqual(силует.позначка_лінії(пари, {"коричневі"}),
                         "for the longer line she wants: shoes in its tone коричневі")
        self.assertIsNone(силует.позначка_лінії(пари, {"штани"}))


if __name__ == "__main__":
    unittest.main()
