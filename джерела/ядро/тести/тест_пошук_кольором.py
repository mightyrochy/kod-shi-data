"""Пошук у каталозі за кольором (`пошук_покупки.py`): модель шукає тими самими словами, якими колір записано."""
import unittest

from ядро import пошук_покупки as П, умови_речі
from ядро.покупка import _частками
from ядро.договір_розмови import ЗАПИС_ПОСИЛАННЯ, _частковий
from ядро.питання_речі import РЕДАКЦІЯ, слова as слова_питання
from ядро.річ import читати


def колір(родина, світлота="medium"):
    return f"c base, main, {родина}, {родина}, {світлота}, clear, neutral: {родина}"


def _рядок(ід, слот, рядки, редакція=РЕДАКЦІЯ):
    return {"id": ід, "слот": слот, "запис": {"редакція": редакція, "рядки": рядки}}


def річ(ід, *кольори, редакція=РЕДАКЦІЯ, ще=""):
    """Блуза каталогу з такими кольорами основи (`колір`)."""
    return _рядок(ід, "верх", "\n".join(("place top | kind blouse" + ще, *кольори)), редакція)


СИНЯ = колір("blue", "very dark")
ДЖИНСОВА = колір("blue", "dark")
ЖОВТА = колір("yellow", "light")


class ПошукКольором(unittest.TestCase):
    def знайти(self, умови, *речі):
        точні, ближчі, _ = П.знайти(речі, {"record": {"kind": ["blouse"], **умови}})
        return [з.рядок["id"] for з in точні], [з.рядок["id"] for з in sorted(ближчі, key=lambda з: з.близькість)]

    def test_модель_має_лише_слова_запису(self):
        """Окремого переліку кольорів пошук не має: колір — слова того самого запису, і кожне читається з запису речі."""
        self.assertNotIn("colour", П.ПАРАМЕТРИ)
        self.assertEqual(П.ПАРАМЕТРИ["colour_names"]["items"]["enum"], [*слова_питання("colours.plain name")])
        слова = умови_речі.СЛОВНИК["colours.family"]
        self.assertEqual(len(слова), len(set(слова)))
        for слово in слова:
            запис = читати(річ("т", колір(слово))).запис
            self.assertIs(умови_речі.звірити(запис, {"colours.family": [слово]}), умови_речі.Збіг.ТАК, слово)

    def test_нову_річ_знаходить_її_колір_а_сусідня_стоїть_ближче_за_далеку(self):
        речі = [річ("жовта", ЖОВТА), річ("джинсова", ДЖИНСОВА), річ("синя", СИНЯ)]
        темно_синя = {"colours.family": ["blue"], "colours.lightness": ["very dark"]}
        self.assertEqual(self.знайти(темно_синя, *речі), (["синя"], ["джинсова", "жовта"]))

    def test_давню_річ_знаходить_кожне_слово_її_кольору(self):
        речі = [річ("давня", ДЖИНСОВА, редакція=1)]
        for умови in ({"colours.family": ["blue"]}, {"colours.lightness": ["dark"]}):
            self.assertEqual(self.знайти(умови, *речі), (["давня"], []), умови)
        self.assertEqual(self.знайти({"colours.family": ["black"]}, *речі), ([], ["давня"]))

    def test_родина_бере_кожен_свій_відтінок(self):
        речі = [річ("бордо", колір("red", "very dark")), річ("червона", колір("red")), річ("синя", СИНЯ)]
        self.assertEqual(self.знайти({"colours.family": ["red"]}, *речі), (["бордо", "червона"], ["синя"]))
        self.assertEqual(self.знайти({"colours.family": ["blue"]}, *речі)[0], ["синя"])

    def test_рядок_найближчої_речі_каже_колір_словами(self):
        for кольори, назви in (((колір("white", "very light"), СИНЯ), ["white", "blue"]), ((ДЖИНСОВА,), ["blue"])):
            self.assertEqual(П.рядок_речі(читати(річ("т", *кольори)).запис)["colours.family"], назви)


class ПошукЗвичноюНазвою(unittest.TestCase):
    """«Бежеве» — і кемел, який запис кладе в родину коричневих, і кремове з родини білих; чисто-біле й шоколадне — ні."""

    КЕМЕЛ = "c base, main, camel, brown, medium, muted, warm: camel"
    КРЕМОВА = "c base, main, cream, white, very light, muted, warm: ivory"
    ШОКОЛАДНА = "c base, main, chocolate, brown, dark, muted, warm: chocolate"
    ЧОРНА_З_КЕМЕЛОМ = "c base, main, black, black, very dark: black\nc trim, small, camel, brown, medium: tan edge"

    def знайти(self, назви, *речі, **запис):
        точні, ближчі, _ = П.знайти(речі, {"record": {"kind": ["blouse"], **запис}, "colour_names": назви})
        return [з.рядок["id"] for з in точні], [з.рядок["id"] for з in sorted(ближчі, key=lambda з: з.близькість)]

    def test_назва_дістає_свої_відтінки_з_різних_родин(self):
        речі = [річ("біла", колір("white", "very light")), річ("кемел", self.КЕМЕЛ), річ("кремова", self.КРЕМОВА),
                річ("шоколадна", self.ШОКОЛАДНА), річ("кант", self.ЧОРНА_З_КЕМЕЛОМ)]
        точні, _ = self.знайти(["beige", "camel", "cream"], *речі)
        self.assertEqual(точні, ["кемел", "кремова"])
        # Родина, сказана поруч, назви не звужує.
        self.assertEqual(self.знайти(["beige", "camel", "cream"], *речі, **{"colours.family": ["beige"]})[0], точні)

    def test_іншої_назви_але_тієї_самої_родини_ближча(self):
        речі = [річ("синя", СИНЯ), річ("шоколадна", self.ШОКОЛАДНА), річ("кемел", self.КЕМЕЛ)]
        self.assertEqual(self.знайти(["camel"], *речі), (["кемел"], ["шоколадна", "синя"]))

    def test_відтінок_без_слова_в_переліку_судить_родина(self):
        речі = [річ("таупова", "c base, main, other: taupe, brown, medium, greyish, neutral: taupe"),
                річ("сіра", "c base, main, other: taupe grey, grey, dark, greyish, warm: taupe grey")]
        self.assertEqual(self.знайти(["brown", "chocolate"], *речі), (["таупова"], ["сіра"]))

    def певні(self, опис, *речі):
        """Ті, що мають назване цілком, і ті, що стоять після них."""
        точні, _, _ = П.знайти(речі, {"record": {"kind": ["blouse"]}, **опис})
        return [з.рядок["id"] for з in точні if з.певна], [з.рядок["id"] for з in точні if not з.певна]

    def test_сусідній_відтінок_після_названого(self):
        речі = [річ("кремова", self.КРЕМОВА), річ("бежева", "c base, main, beige, beige, light, muted, warm: beige"),
                річ("таупова", "c base, main, other: taupe, beige, medium, greyish, neutral: taupe")]
        self.assertEqual(self.певні({"colour_names": ["beige"], "edge_colour_names": ["cream", "camel"]}, *речі),
                         (["бежева"], ["кремова", "таупова"]))

    def test_річ_у_двох_кольорах_після_цілої_названого(self):
        зебра = "c pattern, main, black, black, very dark: black stripes"
        кант = "c trim, noticeable, black, black, very dark: black piping"
        речі = [річ("зебра", self.КРЕМОВА, зебра), річ("кант", self.КРЕМОВА, кант), річ("гладка", self.КРЕМОВА)]
        self.assertEqual(self.певні({"colour_names": ["cream"]}, *речі), (["кант", "гладка"], ["зебра"]))
        # Обидва кольори назвала сама — річ така вся.
        self.assertEqual(self.певні({"colour_names": ["cream", "black"]}, *речі)[0], ["зебра", "кант", "гладка"])

    def test_сусідня_довжина_й_ледь_видний_рисунок_після_названого(self):
        def сукня(ід, довжина, контраст, де):
            return _рядок(ід, "сукня", f"place dress | kind dress\nhem {довжина}\n"
                                       f"pattern floral; name flowers; contrast {контраст}; where {де}")
        речі = [сукня("міді", "below calf", "sharp", "all over"), сукня("мереживо", "floor", "quiet", "all over"),
                сукня("вишита", "floor", "sharp", "one spot"), сукня("квіткова", "floor", "sharp", "all over")]
        точні, _, _ = П.знайти(речі, {"record": {"kind": ["dress"], "hem": ["ankle", "foot", "floor"], "pattern.what": ["floral"]},
                                      "edge": {"hem": ["below calf"]}})
        self.assertEqual({з.рядок["id"]: з.певна for з in точні},
                         {"міді": False, "мереживо": False, "вишита": False, "квіткова": True})

    def test_назва_поза_переліком_не_проходить(self):
        for назви in (["бежевий"], [], "beige"):
            with self.assertRaises(ValueError, msg=назви):
                self.знайти(назви, річ("кемел", self.КЕМЕЛ))


class ПошукПозаСловником(unittest.TestCase):
    """Чого перелік не має, але запис каже вільними словами («palazzo»), пошук знаходить."""

    @staticmethod
    def штани(ід, *рядки):
        return _рядок(ід, "низ", "\n".join(("place bottom | kind trousers", *рядки)))

    def знайти(self, *поза):
        речі = [self.штани("палаццо", "more: long fluid wide-leg palazzo"),
                self.штани("пояс", "d elastic at waist, at once: wide waistband; one leg pocket"),
                self.штани("вузькі", "more: slim ankle trousers"),
                self.штани("складка", "d crease at front, at once: sharp crease down each Wide leg")]
        точні, ближчі, _ = П.знайти(речі, {"record": {"kind": ["trousers"]}, "beyond_record": list(поза)})
        return [з.рядок["id"] for з in точні], {з.рядок["id"]: з.не_сказано for з in ближчі}

    def test_слова_вислову_стоять_разом(self):
        мовчить = ("beyond_record",)
        self.assertEqual(self.знайти(["wide leg", "wide legs"]),
                         (["палаццо", "складка"], {"пояс": мовчить, "вузькі": мовчить}))

    def test_врозбивку_сказане_після_сказаного_поруч(self):
        речі = [self.штани("прямі", "more: wide straight trousers"), self.штани("широкі", "more: long wide trousers")]
        точні, _, _ = П.знайти(речі, {"record": {"kind": ["trousers"]}, "beyond_record": [["wide trousers"]]})
        self.assertEqual({з.рядок["id"]: з.певна for з in точні}, {"прямі": False, "широкі": True})

    def test_ремінець_до_сумки_після_сумки(self):
        речі = [_рядок("ремінець", "сумка", "place bag | kind other | kind note bag strap"),
                _рядок("сумка", "сумка", "place bag | kind tote")]
        точні, _, _ = П.знайти(речі, {"record": {"place": ["bag"]}})
        self.assertEqual({з.рядок["id"]: з.певна for з in точні}, {"ремінець": False, "сумка": True})

    def test_кожне_назване_має_бути_сказано(self):
        self.assertEqual(self.знайти(["wide leg"], ["palazzo", "palazzos"])[0], ["палаццо"])

    def test_без_слів_не_шукає(self):
        for поза in ([], ["…"]):
            with self.assertRaises(ValueError, msg=поза):
                self.знайти(поза)


def взуття(ід, вид, підбор, тепло):
    return _рядок(ід, "взуття", f"place shoes | kind {вид} | warms {тепло} | shoe heel {підбор}")


class ПошукЇїСловами(unittest.TestCase):
    """#7060: шукана річ — той самий частковий запис, що й названа в розмові. «Теплі чобітки без підборів» пошук доти
    брав за всі чоботи: ні тепла, ні підборів його власний словник не мав."""

    def знайти(self, речі, **запис):
        точні, ближчі, _ = П.знайти(речі, {"record": запис})
        return [з.рядок["id"] for з in точні], {з.рядок["id"]: (з.інше, з.не_сказано) for з in ближчі}

    def test_теплі_чобітки_без_підборів(self):
        речі = [взуття("теплі", "tall boots", "none", "well"),
                взуття("черевики", "flat ankle boots", "none", "well"),
                взуття("підбор", "tall boots", "block", "well"),
                взуття("голі", "tall boots", "none", "not at all")]
        точні, ближчі = self.знайти(речі, **{"kind": ["tall boots", "flat ankle boots"], "warms": ["well"], "shoe.heel": ["none"]})
        self.assertEqual(точні, ["теплі", "черевики"], "слова одного ключа — варіанти: підходить кожне")
        self.assertEqual(ближчі, {"підбор": (("shoe.heel",), ()), "голі": (("warms",), ())})

    def test_рисунок_хоч_який(self):
        речі = [річ("горох", СИНЯ, ще="\npattern dots; name горох"), річ("гладка", СИНЯ, ще=" | pattern none")]
        self.assertEqual(self.знайти(речі, kind=["blouse"], pattern=["any"]), (["горох"], {"гладка": (("pattern",), ())}))
        self.assertEqual(self.знайти(речі, kind=["blouse"], pattern=["none"])[0], ["гладка"])

    def test_обтислу_спідницю_знаходить_хоч_верху_в_неї_нема(self):
        речі = [_рядок(ід, "низ", f"place bottom | kind skirt\nfit waist fitted; hips {стегна}")
                for ід, стегна in (("олівець", "fitted"), ("кльош", "loose"))]
        обтисла = {зона: ["fitted"] for зона in умови_речі.ЗОНИ_ОБСЯГУ}
        self.assertEqual(self.знайти(речі, kind=["skirt"], **обтисла), (["олівець"], {"кльош": (("fit",), ())}))

    def test_непевний_вид_позаду_певних(self):
        """«Туфлі»: пара, про яку запис каже «черевики чи лофери», — знайдена, але не перша."""
        точні, _, _ = П.знайти([_рядок("п", "взуття", "place shoes | kind pumps"),
                                _рядок("?", "взуття", "place shoes | kind flat ankle boots / loafers"),
                                _рядок("л", "взуття", "place shoes | kind loafers")],
                               {"record": {"kind": ["pumps", "loafers"]}})
        self.assertEqual([(з.рядок["id"], з.певна, з.вид) for з in точні],
                         [("п", True, "pumps"), ("?", False, "loafers"), ("л", True, "loafers")])

    def test_початок_показує_види_тією_часткою_якою_їх_знайдено(self):
        ряд = _частками("л1 л2 л3 л4 т1 т2 т3 т4".split(), lambda ід: ід[0], {"т": 30, "л": 10})
        self.assertEqual(ряд, "т1 т2 л1 т3 т4 л2 л3 л4".split())
        self.assertEqual(_частками("л2 л1".split(), lambda ід: None, {None: 2}), ["л2", "л1"])

    def test_поля_спільні_з_розмовою(self):
        self.assertEqual(П.ПАРАМЕТРИ["record"]["$ref"], ЗАПИС_ПОСИЛАННЯ["$ref"])
        ключі = _частковий()["properties"]
        self.assertEqual(set(ключі), {*умови_речі.СЛОВНИК, умови_речі.СКЛАД})
        for ключ, слова in умови_речі.СЛОВНИК.items():
            self.знайти([], **{ключ: [слова[0]]})   # кожен ключ розмови пошук приймає

    def test_код_поза_словником_не_шукається(self):
        with self.assertRaises(ValueError):
            self.знайти([], вид=["tall boots"], гріє=["тепла"])


if __name__ == "__main__":
    unittest.main()
