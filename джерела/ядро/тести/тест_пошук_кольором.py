"""Пошук у каталозі за кольором (`пошук_покупки.py`): модель шукає тими самими словами, якими колір записано."""
import json
import unittest

from ядро import договір_розмови, інструменти_розмови, пошук_покупки as П, ситуація, умови_речі
from ядро.покупка import _частками
from ядро.договір_розмови import ЗАПИС_ПОСИЛАННЯ, _частковий
from ядро.питання_речі import РЕДАКЦІЯ, слова as слова_питання
from ядро.річ import читати
from ядро.стать import ЖІНКА
from ядро.тести.записи_проб import до_кінця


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
        self.assertEqual(договір_розмови.схема()["$defs"]["colour_name"]["enum"], [*слова_питання("colours.plain name")])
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

    def test_рядок_знайденої_речі_несе_запис_дослівно(self):
        """П'ята чоловіча, випадки 5 і 6 (#7601): зі слів «shearling, fleece» вийшло «з хутряною та флісовою підкладкою», а
        з оцінки за фото — «за описом витримують дощ та сніг»."""
        лінії = ("c base, main, black, black, very dark, -, neutral: black", "place shoes | kind flat ankle boots",
                 "material leather", "material shearling / fleece; where inside", "rain and snow withstands | warms well",
                 "more: lining offered as sheepskin or flannelette by choice")
        рядок = П.рядок_речі(читати(_рядок("ч", "взуття", "\n".join(лінії))).запис)
        for лінія in (лінії[0], "kind flat ankle boots", *лінії[2:4], "warms well", лінії[5]):
            self.assertIn(лінія, рядок["record"].splitlines())
        self.assertNotIn("rain", рядок["record"], "оцінка з фото — не слово крамниці")
        self.assertNotIn("shop_water", рядок)

    def test_слово_крамниці_про_матеріал_без_волокон(self):
        """П'ята жіноча, випадок 4 (#7603): «склад не вказаний», а крамниця пише «текстиль»."""
        сумка = {**_рядок("с", "сумка", "place bag | kind bag"), "матеріал": "текстиль"}
        for звідки, чекаємо in ((["param склад"], "текстиль"), (["назва"], None), (None, None)):
            рядок = {**сумка, "матеріал_за_чим": звідки}
            self.assertEqual(П.від_крамниці(рядок, читати(рядок).запис).get("shop_material"), чекаємо, звідки)


class СкладІзЧастками(unittest.TestCase):
    def test_рядок_речі_каже_частки_крамниці_за_частинами(self):
        """#7485, випадок 5: «частка вовни невідома», а крамниця пише 55 %."""
        пальто = _рядок("пальто", "верхній_шар", "place outer layer | kind coat")
        пальто["запис"]["крамниця"] = {"склад": [["shell", "wool", 55], ["shell", "polyester", 40], ["shell", "acrylic", 5],
                                                 ["lining", "viscose", None]], "наповнювач": "synthetic"}
        запис = читати(пальто).запис
        склад = ["55% wool, 40% polyester, 5% acrylic", "lining: viscose", "filling synthetic"]
        for названо in ((), ("composition",)):
            self.assertEqual(П.рядок_речі(запис, названо)["composition"], склад)
        self.assertEqual(інструменти_розмови._із_чого(читати(пальто))["shop_fibres"], ["55% wool", "40% polyester", "5% acrylic"])
        self.assertNotIn("composition", П.рядок_речі(читати(_рядок("м", "верхній_шар", "place outer layer | kind coat")).запис))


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

    def test_два_кольори_на_одній_речі(self):
        """«Біло-синю блузу» — ні білої, ні синьої серед точних нема."""
        смуга = "c pattern, noticeable, cobalt, blue, medium, clear, cool: cobalt"
        біла = "c base, main, white, white, very light, muted, neutral: white"
        речі = [річ("біла", біла), річ("синя", СИНЯ), річ("біло-синя", біла, смуга)]
        for опис in ({"colour_names": ["white"], "record": {"colours.second": ["blue"]}},
                     {"record": {"colours.family": ["blue"], "colours.second": ["white"]}}):
            точні, ближчі, _ = П.знайти(речі, опис)
            self.assertEqual([з.рядок["id"] for з in точні], ["біло-синя"])
            self.assertTrue(точні[0].певна)
            self.assertEqual({з.рядок["id"] for з in ближчі}, {"біла", "синя"})

    def test_сусідній_відтінок_після_названого(self):
        речі = [річ("кремова", self.КРЕМОВА), річ("бежева", "c base, main, beige, beige, light, muted, warm: beige"),
                річ("таупова", "c base, main, other: taupe, beige, medium, greyish, neutral: taupe")]
        self.assertEqual(self.певні({"colour_names": ["beige"], "edge_colour_names": ["cream", "camel"]}, *речі),
                         (["бежева"], ["кремова", "таупова"]))

    def test_річ_яку_картка_назве_іншим_кольором_не_та(self):
        вагання = [річ("шоколадна", "c base, main, chocolate / burgundy, brown, very dark, muted, warm: dark brown"),
                   річ("бордова", "c base, main, burgundy / chocolate, red, very dark, muted, warm: burgundy")]
        self.assertEqual(self.певні({"colour_names": ["burgundy"]}, *вагання), ([], ["бордова"]))
        self.assertEqual(self.знайти(["burgundy"], *вагання), (["бордова"], ["шоколадна"]))
        self.assertEqual(self.певні({"colour_names": ["burgundy"], "edge_colour_names": ["chocolate"]}, *вагання),
                         ([], ["шоколадна", "бордова"]))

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


class ПошукЗаБрендом(unittest.TestCase):
    """«Щось від Вовк»: котрі з назв каталогу це — каже модель (тут заглушка), код лише відбирає за ними."""

    def знайти(self, *відповіді, **опис):
        ряд = (("своя", "VOVK", "a.ua"), ("премія", "Vovk Premium", "a.ua"), ("чужа", "Gepur", "a.ua"),
               ("без бренду", None, "b.ua"), ("крамниці", None, "vovk.com"))
        каталог = [{**_рядок(ід, "низ", "place bottom | kind trousers\n" + колір("black")), "назва": ід, "бренд": бренд,
                    "магазин": магазин, "фото": [f"https://a.ua/{н}.jpg"], "ціна": 900}
                   for н, (ід, бренд, магазин) in enumerate(ряд)]
        запити, черга = [], list(відповіді)

        def модель(з):
            запити.append(json.loads(з.модель["messages"][0]["content"]))
            if (так := черга.pop(0)) is None:
                return {"збій": {"вид": "час"}}
            номер = {назва: н for н, назва in запити[-1]["names"]}
            return {"текст": json.dumps({"yes": [номер[н] for н in так], "near": []})}

        дані, картка, _ = до_кінця(інструменти_розмови._пошук({"made_by": ["Vovk"], **опис}, ситуація.порожня("2026-12-25"),
                                                              {"дата": "2026-12-25", "каталог": каталог, "профіль": {}}), модель)
        return запити, дані, картка

    def test_знаходить_і_за_брендом_і_за_крамницею(self):
        (запит,), дані, картка = self.знайти(("VOVK", "Vovk Premium", "vovk.com"))
        self.assertEqual(запит["she_names"], ["Vovk"])
        self.assertEqual([назва for _, назва in запит["names"]], ["VOVK", "a.ua", "Vovk Premium", "Gepur", "b.ua", "vovk.com"])
        self.assertCountEqual([в["id"] for в in картка["варіанти"]], ["своя", "премія", "крамниці"])
        self.assertEqual({р["shop_title"]: (р.get("differs", []), р.get("not_stated", [])) for р in дані["closest"]},
                         {"чужа": (["made_by"], []), "без бренду": ([], ["made_by"])})

    def test_бренду_в_каталозі_нема(self):
        _, дані, картка = self.знайти(())
        self.assertEqual((дані["made_by_unknown"], дані["search"]["result"], картка["варіанти"]),
                         (["Vovk"], "catalogue_has_none", []))
        _, дані, картка = self.знайти((), record={"kind": ["trousers"]})
        self.assertEqual((дані["made_by_unknown"], len(картка["варіанти"])), (["Vovk"], 5), "річ від інших — із застереженням")

    def test_не_звірено_не_те_саме_що_нема(self):
        запити, дані, _ = self.знайти(None, None)
        self.assertEqual((len(запити), дані["done"], "made_by_unknown" in дані), (2, False, False))


class ПошукПозаСловником(unittest.TestCase):
    """Чого перелік не має («палаццо»), те в описах речей читає модель: код звужує каталог рештою названого, а слів не
    читає. Модель тут — заглушка: тест міряє, що їй дано і що стає з її відповіді."""

    ШТАНИ = {"палаццо": "black", "дзвін": "black", "вузькі": "black", "червоні": "red", "мовчазні": "black"}
    СЛОВА = {"палаццо": "long fluid palazzo", "дзвін": "wide bell legs", "вузькі": "slim ankle legs", "червоні": "red palazzo"}

    def знайти(self, *відповіді, поза=None, **запис):
        каталог = [{**_рядок(ід, "низ", "\n".join(("place bottom | kind trousers", колір(барва),
                                                    "d pleats at waist, at once: deep pleats",
                                                    *((f"more: {self.СЛОВА[ід]}",) if ід in self.СЛОВА else ())))),
                    "назва": ід, "фото": [f"https://shop.example/{ід}.jpg"], "ціна": 900}
                   for ід, барва in self.ШТАНИ.items()]
        запити, черга = [], list(відповіді)

        def модель(з):
            запити.append(json.loads(з.модель["messages"][0]["content"]))
            відповідь = черга.pop(0)
            return відповідь if isinstance(відповідь, dict) else {"текст": відповідь(dict(map(reversed, запити[-1]["items"])))}

        дані, картка, _ = до_кінця(інструменти_розмови._пошук(
            {"record": {"kind": ["trousers"], **запис}, "beyond_record": поза or {"what": "palazzo trousers"}},
            ситуація.порожня("2026-12-25"),
            {"дата": "2026-12-25", "каталог": каталог, "профіль": {"мірки": {"зріст": 168}}}), модель)
        return запити, [в["id"] for в in картка["варіанти"]], {
            р.get("shop_title") or р["name"]: (р.get("differs", []), р.get("not_stated", [])) for р in дані.get("closest", ())}

    @staticmethod
    def вибір(так=(), близькі=()):
        return lambda номер: json.dumps({"yes": [номер[с] for с in так], "near": [номер[с] for с in близькі]})

    def test_такі_речі_називає_модель_за_описами(self):
        with self.subTest("усе назване — картками, решта — найближчими, і видно чому"):
            (запит,), картки, найближчі = self.знайти(self.вибір(["long fluid palazzo", "red palazzo"], ["wide bell legs"]),
                                                      **{"colours.family": ["black"]})
            self.assertEqual(запит["she_means"], "palazzo trousers")
            self.assertCountEqual([с for _, с in запит["items"]], self.СЛОВА.values(), "річ без вільних слів не питають")
            self.assertEqual(запит["items"][-1][1], "red palazzo", "що має решту названого — першим")
            self.assertEqual(картки, ["палаццо"])
            поза = ["beyond_record"]
            self.assertEqual(найближчі, {"червоні": (["colours"], []), "дзвін": ([], поза), "мовчазні": ([], поза),
                                         "вузькі": (поза, [])})
            self.assertEqual(list(найближчі)[-1], "вузькі")

    def test_названий_список_запису_теж_читають(self):
        (запит,), *_ = self.знайти(self.вибір(), поза={"what": "deep pleats", "lists": ["details"]})
        self.assertIn("long fluid palazzo; deep pleats", [с for _, с in запит["items"]])
        self.assertIn("deep pleats", [с for _, с in запит["items"]])

    def test_без_відповіді_пошук_лишається(self):
        for відповіді in (({"збій": {"вид": "час"}},) * 2, (lambda _: "No.",) * 2):
            запити, картки, найближчі = self.знайти(*відповіді)
            self.assertEqual((len(запити), картки), (2, []))
            self.assertEqual({н[1][0] for н in найближчі.values()}, {"beyond_record"})
        запити, картки, _ = self.знайти({"збій": {"вид": "час"}}, self.вибір(["long fluid palazzo"]))
        self.assertEqual((len(запити), картки), (2, ["палаццо"]))

    def test_не_за_формою_не_шукає(self):
        for поза in ({}, {"what": ""}, {"what": "palazzo", "lists": ["hem"]}, ["palazzo"]):
            with self.assertRaises(ValueError, msg=поза):
                П.знайти([], {"record": {"kind": ["trousers"]}, "beyond_record": поза})


class ПошукЗаМісцем(unittest.TestCase):
    def test_ремінець_до_сумки_після_сумки(self):
        речі = [_рядок("ремінець", "сумка", "place bag | kind other | kind note bag strap"),
                _рядок("сумка", "сумка", "place bag | kind tote")]
        точні, _, _ = П.знайти(речі, {"record": {"place": ["bag"]}})
        self.assertEqual({з.рядок["id"]: з.певна for з in точні}, {"ремінець": False, "сумка": True})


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
        ключі = _частковий(ЖІНКА)["properties"]
        self.assertEqual(set(ключі), {*умови_речі.СЛОВНИК, умови_речі.СКЛАД})
        for ключ, слова in умови_речі.СЛОВНИК.items():
            self.знайти([], **{ключ: [слова[0]]})   # кожен ключ розмови пошук приймає

    def test_код_поза_словником_не_шукається(self):
        with self.assertRaises(ValueError):
            self.знайти([], вид=["tall boots"], гріє=["тепла"])


if __name__ == "__main__":
    unittest.main()
