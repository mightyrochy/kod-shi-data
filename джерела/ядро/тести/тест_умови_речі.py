"""Одна звірка її прохань і відмов із записом речі: слова переліків, сусідні сходинки, списки, комплект, крамниця."""
import unittest

from ядро import питання_речі as таблиця, слова_умов
from ядро.річ_таблиці import Волокно, Крамниця
from ядро.тести.тест_річ_таблиці import записи
from ядро.умови_речі import (БЕЗ_ПІДБОРІВ, ДАНІ, ЗОНИ, ЗОНИ_ОБСЯГУ, СЛОВНИК, Збіг, відмовлені_відтінки, з_її_слів, звірити,
                              порушує, слова, тема, чинні)
from читання_запису import прочитати

НІ, НЕ_ЗНАЄМО, МЕЖА, ТАК = Збіг


def річ(рядки, редакція=таблиця.РЕДАКЦІЯ, **крамниця):
    return прочитати(рядки, редакція, Крамниця(**крамниця))


def колір(родина, світлота="medium", де="base", скільки="main", чистота="clear"):
    return f"c {де}, {скільки}, {родина}, {родина}, {світлота}, {чистота}, neutral: {родина}"


class Словник(unittest.TestCase):
    def test_дані_говорять_словами_таблиці(self):
        for ключ, назви in ((к, с) for умови in ЗОНИ.values() for у in умови for к, с in у.items()):
            self.assertLessEqual(set(назви), set(слова(ключ)), ключ)
        for питання, випадки in ДАНІ["пункт"].items():
            for частина, назви in ((ч, с) for в in випадки.values() for ч, с in в.items()):
                self.assertLessEqual(set(назви), set(слова(f"{питання}.{частина}")), питання)
        for ключ, край in ДАНІ["далі"].items():
            self.assertLessEqual({край["від"], край.get("до", край["від"])}, set(слова(ключ)))
        self.assertEqual(tuple(ДАНІ["підбор_см"]), слова("shoe.heel height"))
        self.assertEqual(set(ДАНІ["зона_темою"]), set(ЗОНИ))

    def test_кожне_слово_стоїть_на_картці_українською(self):
        """Латинкою лише «V» — форма вирізу."""
        for ключ, коди in СЛОВНИК.items():
            for названі in (*((код,) for код in коди), коди):
                показано = слова_умов.умова({ключ: названі})
                self.assertTrue(показано, (ключ, названі))
                self.assertNotRegex(показано, "[A-UW-Za-z]|[.]" + "|: (так|ні)$" * (len(названі) == 1), (ключ, названі))

    def test_деталей_не_записано_матеріал_відомий(self):
        гладка = "place bottom | kind skirt\nmaterial satin or silk; where outside"
        for редакція in (1, 2):
            self.assertIs(звірити(річ(гладка, редакція), {"material.what": ["fur"]}, відмова=True), НІ)
            self.assertIs(звірити(річ("place bottom | kind skirt", редакція), {"material.what": ["fur"]}, відмова=True),
                          НЕ_ЗНАЄМО)

    def test_без_синтетики_про_тканину_й_пару(self):
        """Сережки й сумка про волокна мовчать завжди, а підкладка пари торкається ноги: не названа — «не знаємо»."""
        синтетика = {"composition": ["polyester", "polyamide", "acrylic"]}
        for текст, збіг in (("place earrings | kind studs", НІ), ("place bag | kind tote", НІ),
                            ("place shoes | kind pumps", НЕ_ЗНАЄМО), ("place bottom | kind skirt", НЕ_ЗНАЄМО)):
            self.assertIs(звірити(річ(текст), синтетика, відмова=True), збіг, текст)

    def test_усе_крім_одного_місця_картка_каже_винятком(self):
        решта = [місце for місце in слова("place") if місце != "shoes"]
        for місця in (решта, [місце for місце in решта if місце != "set"]):
            self.assertEqual(слова_умов.умова({"place": місця, "colours.family": ["black"]}),
                             "чорний, усюди, крім: взуття")
        self.assertEqual(слова_умов.умова({"place": ["shoes"], "colours.family": ["black"]}), "взуття, чорний")

    def test_місце_не_стоїть_поруч_зі_словом_що_його_називає(self):
        підбори = [код for код in слова("shoe.heel") if код not in ("none", "even platform")]
        for умови, картка in (({"place": ["shoes"], "shoe.heel": підбори}, "підбори"),
                              ({"place": ["bottom"], "kind": ["skirt"]}, "спідниця"),
                              ({"place": ["shoes"], "shoe.heel": підбори, "colours.family": ["black"]},
                               "взуття, підбори, чорний"),
                              ({"place": ["bag"], "bag.size": ["tiny"]}, "сумка, розмір: крихітна")):
            self.assertEqual(слова_умов.умова(умови), картка)

    def test_обсяг_усієї_речі_одним_словом(self):
        for код in слова("fit.top"):
            картка = слова_умов.умова({"kind": ["skirt"], **{зона: [код] for зона in ЗОНИ_ОБСЯГУ}})
            self.assertRegex(картка, "^спідниця, (в обтяжку|[^:]+ крою)$", код)

    def test_усі_види_її_слова_на_картці_одним_словом(self):
        куртки = ["puffer", "parka", "biker jacket", "bomber", "denim jacket", "windbreaker", "jacket", "shirt jacket"]
        self.assertEqual(слова_умов.умова({"kind": куртки, "material.what": ["leather", "patent leather", "suede"]}),
                         "куртка, шкіра")
        self.assertEqual(слова_умов.умова({"kind": ["puffer"]}), "пуховик")

    def test_нема_можна_попросити_там_де_порожнє_це_каже(self):
        self.assertIn("none", слова("metal"))
        self.assertEqual(слова("pattern"), ("none", "any"))
        self.assertNotIn("none", слова("hem"))


class ЗагальнеСлово(unittest.TestCase):
    def test_сукня_це_кожна_сукня(self):
        """«Хочу чорну сукню» розмова часом записує самим `dress`: сукня-сорочка теж сукня, а відмова діє й на неї."""
        сорочка, спідниця = річ("place dress | kind shirt dress"), річ("place bottom | kind skirt")
        for відмова in (False, True):
            self.assertIs(звірити(сорочка, {"kind": ["dress"]}, відмова=відмова), ТАК)
            self.assertIs(звірити(спідниця, {"kind": ["dress"]}, відмова=відмова), НІ)
            self.assertIs(звірити(річ("place dress | kind dress"), {"kind": ["shirt dress"]}, відмова=відмова), НІ)


class ДваКольориРазом(unittest.TestCase):
    """«Чорно-жовтий пуховик» — обидва кольори на одній речі, а не «чорний чи жовтий»."""
    РАЗОМ = {"kind": ["puffer"], "colours.family": ["black"], "colours.second": ["yellow"]}
    НАВПАКИ = {"kind": ["puffer"], "colours.family": ["yellow"], "colours.second": ["black"]}
    ЧОРНИЙ, ЖОВТИЙ = колір("black", "very dark"), колір("yellow")

    @staticmethod
    def пуховик(*кольори):
        return річ("\n".join(("place outer layer | kind puffer", *кольори)))

    def test_обидва_кольори_видно_на_самій_речі(self):
        for кольори, збіг in (((self.ЧОРНИЙ,), НІ), ((self.ЖОВТИЙ,), НІ),
                              ((self.ЧОРНИЙ, колір("yellow", де="top part", скільки="noticeable")), ТАК),
                              ((self.ЖОВТИЙ, колір("black", де="pattern", скільки="noticeable")), ТАК),
                              ((self.ЧОРНИЙ, колір("yellow", де="reverse", скільки="noticeable")), НІ),
                              ((self.ЧОРНИЙ, колір("yellow", де="trim", скільки="small")), НІ),
                              ((колір("red"), колір("black", де="sleeves", скільки="noticeable"),
                                колір("yellow", де="collar", скільки="noticeable")), НІ)):
            for умови in (self.РАЗОМ, self.НАВПАКИ):
                self.assertIs(звірити(self.пуховик(*кольори), умови), збіг, кольори)
        або = {"kind": ["puffer"], "colours.family": ["black", "yellow"]}
        self.assertIs(звірити(self.пуховик(self.ЧОРНИЙ), або), ТАК)

    def test_відмова_від_поєднання_лишає_кожен_із_кольорів(self):
        відмова = {к: с for к, с in self.РАЗОМ.items() if к != "kind"}
        двоколірний = self.пуховик(self.ЧОРНИЙ, колір("yellow", де="sleeves", скільки="noticeable"))
        self.assertIs(порушує(двоколірний, "речі", відмова), ТАК)
        self.assertIs(порушує(self.пуховик(self.ЧОРНИЙ), "речі", відмова), НІ)
        self.assertFalse(відмовлені_відтінки({"речі": [відмова]}))

    def test_просить_двоколірну_попри_відмову_від_одного_з_кольорів(self):
        без_жовтого = {"colours.family": ["yellow"]}
        жовті_рукави = колір("yellow", де="sleeves", скільки="noticeable")
        for основа, збіг in ((self.ЧОРНИЙ, НІ), (колір("red"), ТАК)):
            self.assertIs(порушує(self.пуховик(основа, жовті_рукави), "речі", без_жовтого, просила=(self.РАЗОМ,)), збіг)
        self.assertFalse(чинні({"речі": [без_жовтого]}, self.РАЗОМ))
        for прохання in (self.РАЗОМ, self.НАВПАКИ):  # порядок двох кольорів палітри не міняє
            self.assertFalse(відмовлені_відтінки({"речі": [без_жовтого]}, (прохання,)))

    def test_комплект_двоколірний_своїми_речами(self):
        костюм = {"place": ["set"], "colours.family": ["black"], "colours.second": ["white"]}
        for низ, збіг in (("white", ТАК), ("black", НІ)):
            запис = річ("place set | kind trouser suit\n+\nplace top | kind blazer\n" + self.ЧОРНИЙ
                        + "\n+\nplace bottom | kind trousers\n" + колір(низ))
            self.assertIs(звірити(запис, костюм), збіг, низ)

    def test_картка_й_названа_річ_кажуть_обидва(self):
        self.assertEqual(слова_умов.умова(self.РАЗОМ), "пуховик, чорний і жовтий разом")
        її = з_її_слів(self.РАЗОМ)
        for умови in (self.РАЗОМ, self.НАВПАКИ):
            self.assertIs(звірити(її, умови), ТАК)
        self.assertIs(звірити(її, {"colours.family": ["black"], "colours.second": ["white"]}), НІ)


class Прохання(unittest.TestCase):
    def test_між_названою_сходинкою_й_сусідньою(self):
        р = річ("place dress | kind dress | hem knee / below knee")
        self.assertIs(звірити(р, {"hem": ["knee", "below knee"]}), ТАК)
        self.assertIs(звірити(р, {"hem": ["knee"]}), МЕЖА)
        self.assertIs(звірити(р, {"hem": ["ankle"]}), НІ)
        self.assertIs(звірити(р, {"sleeve": ["elbow"]}), НЕ_ЗНАЄМО)
        self.assertIs(звірити(р, {}), НЕ_ЗНАЄМО)
        self.assertIs(звірити(None, {"hem": ["knee"]}), НЕ_ЗНАЄМО)

    def test_питання_не_до_цієї_речі_це_ні_а_давніший_запис_не_знаємо(self):
        self.assertIs(звірити(річ("place bag | kind tote"), {"hem": ["knee"]}), НІ)
        self.assertIs(звірити(річ("place bag | kind tote", 1), {"fit.belly": ["fitted"]}), НІ)
        self.assertIs(звірити(річ("place dress | kind dress", 1), {"fit.belly": ["fitted"]}), НЕ_ЗНАЄМО)
        взуття = річ("place shoes | kind plimsolls | shoe heel none")
        self.assertIs(звірити(взуття, {"shoe.heel height": ["5–8"]}), НІ)
        self.assertIs(звірити(річ("place shoes | kind pumps"), {"shoe.heel height": ["5–8"]}), НЕ_ЗНАЄМО)

    def test_частини_списку_збігаються_на_одному_пункті(self):
        р = річ("place dress | kind dress\n" + колір("black", "dark") + "\n"
                + колір("white", "light", "collar", "small"))
        self.assertIs(звірити(р, {"colours.family": ["black"]}), ТАК)
        self.assertIs(звірити(р, {"colours.family": ["white"]}), НІ)
        self.assertIs(звірити(р, {"colours.family": ["white"], "colours.where": ["collar"]}), ТАК)
        self.assertIs(звірити(р, {"colours.family": ["black"], "colours.lightness": ["light"]}), НІ)

    def test_матеріал_зверху_а_оздоба_лише_названа(self):
        р = річ("place outer layer | kind coat\nmaterial wool coating\nmaterial fur; where trim | origin fur imitation"
                "\ndetails none")
        self.assertIs(звірити(р, {"material.what": ["fur"]}), НІ)
        self.assertIs(звірити(р, {"material.what": ["fur"], "material.where": ["trim"]}), ТАК)
        self.assertIs(звірити(р, {"material.what": ["fur"]}, відмова=True), ТАК)
        self.assertIs(звірити(р, {"material.what": ["fur"], "origin": ["natural"]}, відмова=True), НІ)

    def test_обтисла_вся_річ_це_зони_які_в_неї_є(self):
        def обтисле(рядки, редакція=таблиця.РЕДАКЦІЯ):
            return порушує(річ(рядки, редакція), "речі", {зона: ["fitted"] for зона in ЗОНИ_ОБСЯГУ})

        спідниця = "place bottom | kind skirt\nfit waist fitted; hips "
        self.assertIs(обтисле(спідниця + "fitted"), ТАК)  # верху й живота запис не називає
        self.assertIs(обтисле(спідниця + "fitted / straight"), МЕЖА)
        self.assertIs(обтисле(спідниця + "loose"), НІ)
        self.assertIs(обтисле("place dress | kind dress\nfit top fitted; waist fitted; hips fitted", 1), ТАК)
        self.assertIs(обтисле("place dress | kind dress\nfit top fitted; waist fitted; belly ?; hips fitted"), НЕ_ЗНАЄМО)
        self.assertIs(обтисле("place top | kind top"), НЕ_ЗНАЄМО)
        self.assertIs(обтисле("place bag | kind tote"), НІ)

    def test_широкі_штани_широкі_в_стегнах_хоч_у_поясі_прилягають(self):
        широкі = {зона: ["loose", "voluminous"] for зона in ЗОНИ_ОБСЯГУ}
        self.assertIs(звірити(річ("place bottom | kind trousers\nfit waist fitted; belly straight; hips loose"), широкі), ТАК)
        self.assertIs(звірити(річ("place bottom | kind trousers\nfit waist fitted; belly straight; hips straight"), широкі), НІ)
        self.assertIs(звірити(річ("place dress | kind dress\nfit top loose; waist fitted; belly loose; hips loose"), широкі), НІ)

    def test_рисунок(self):
        гладка = річ("place dress | kind dress | pattern none")
        квіти = річ("place dress | kind dress\npattern floral; name ромашки; size large")
        меланж = річ("place top | kind sweater\npattern melange; name сірий меланж")
        мовчить = річ("place dress | kind dress")
        for р, нема in ((гладка, ТАК), (квіти, НІ), (меланж, ТАК), (мовчить, НЕ_ЗНАЄМО)):
            self.assertIs(звірити(р, {"pattern": ["none"]}), нема)
        self.assertIs(порушує(квіти, "речі", {"pattern": ["any"]}), ТАК)
        self.assertIs(порушує(квіти, "речі", {"pattern.size": ["large"]}), ТАК)
        self.assertIs(порушує(гладка, "речі", {"pattern.size": ["large"]}), НІ)
        self.assertIs(порушує(мовчить, "речі", {"pattern.size": ["large"]}), НЕ_ЗНАЄМО)

    def test_нема_металу(self):
        self.assertIs(звірити(річ("place bag | kind tote | metal none"), {"metal": ["none"]}), ТАК)
        self.assertIs(звірити(річ("place bag | kind tote | metal gold"), {"metal": ["none"]}), НІ)

    def test_комплект(self):
        костюм = річ("place set | kind trouser suit\n+\nplace top | kind blazer\n" + колір("black")
                     + "\npattern check; name клітинка\n+\nplace bottom | kind trousers | hem ankle\n" + колір("white"))
        self.assertIs(звірити(костюм, {"place": ["bottom"], "hem": ["ankle"]}), ТАК)
        self.assertIs(звірити(костюм, {"place": ["bottom"], "colours.family": ["black"]}), НІ)
        self.assertIs(звірити(костюм, {"place": ["set"], "pattern.what": ["check"]}), ТАК)
        self.assertIs(звірити(костюм, {"place": ["set"], "colours.family": ["black"]}), НІ)
        self.assertIs(порушує(костюм, "речі", {"colours.family": ["black"]}), ТАК)
        двійка = річ("place set | kind matching set\n+\nplace top | kind blouse\n+\nplace bottom | kind trousers")
        self.assertIs(порушує(двійка, "речі", {"kind": ["trousers", "trouser suit"]}), ТАК)

    def test_комплект_поруч_з_іншими_місцями(self):
        """«Нічого коротшого за коліно»: модель то додає до сукні й низу комплект, то ні, а піджак — не спідниця."""
        короткі = СЛОВНИК["hem"][:СЛОВНИК["hem"].index("knee")]

        def костюм(довжина):
            return річ("place set | kind skirt suit\n+\nplace outer layer | kind blazer | hem hip bones\n+\n"
                       "place bottom | kind skirt | hem " + довжина)
        for комплект in ([], ["set"]):
            відмова = {"place": ["dress", "bottom", *комплект], "hem": короткі}
            self.assertIs(порушує(костюм("below knee"), "речі", відмова), НІ, комплект)
            self.assertIs(порушує(костюм("mid-thigh"), "речі", відмова), ТАК, комплект)
        for вид in (["skirt"], ["skirt", "skirt suit"]):
            self.assertIs(порушує(костюм("below knee"), "речі", {"kind": вид, "hem": короткі}), НІ, вид)

    def test_паєтки_й_мереживо_тканиною_чи_оздобою(self):
        оздоба = річ("place bottom | kind skirt\nmaterial satin or silk; where outside\ndetails sequins; where waist; seen так")
        тканина = річ("place bottom | kind skirt\nmaterial sequins; where outside\ndetails none")
        for р in (оздоба, тканина):
            for ключ in ("material.what", "details.what"):
                self.assertIs(звірити(р, {"kind": ["skirt"], ключ: ["sequins"]}), ТАК)
                self.assertIs(порушує(р, "речі", {ключ: ["sequins"]}), ТАК)
        self.assertIs(звірити(тканина, {"details.what": ["sequins"], "details.where": ["waist"]}), НІ)
        self.assertIs(звірити(оздоба, {"material.what": ["linen"]}), НІ)

    def test_дані_крамниці(self):
        светр = "place top | kind sweater"
        суміш = (Волокно("shell", "wool", 70), Волокно("shell", "polyamide", 30), Волокно("lining", "silk", 100))
        self.assertIs(звірити(річ(светр, склад=суміш), {"composition": ["wool"]}), ТАК)
        self.assertIs(звірити(річ(светр, склад=суміш), {"composition": ["silk"]}), НІ)
        self.assertIs(порушує(річ(светр, склад=суміш), "речі", {"composition": ["polyester", "polyamide"]}), ТАК)
        self.assertIs(порушує(річ(светр), "речі", {"composition": ["polyamide"]}), НЕ_ЗНАЄМО)
        туфлі = "place shoes | kind pumps | shoe heel block; heel height 3–5"
        self.assertIs(звірити(річ(туфлі, підбор_см=7), {"shoe.heel height": ["5–8"]}), ТАК)
        self.assertIs(звірити(річ(туфлі, підбор_см=5), {"shoe.heel height": ["5–8"]}), МЕЖА)


class Відмови(unittest.TestCase):
    def test_коротше_й_глибше_за_назване_теж(self):
        без_коротких = {"hem": ["mid-thigh"]}
        for вид, край, збіг in (("bottom | kind skirt", "widest hips", ТАК), ("bottom | kind skirt", "knee", НІ),
                                ("top | kind blouse", "hip bones", НІ)):
            self.assertIs(порушує(річ(f"place {вид} | hem {край}"), "речі", без_коротких), збіг, край)
        без_довгих = {"hem": ["ankle"]}
        self.assertIs(порушує(річ("place bottom | kind skirt | hem knee"), "речі", без_довгих), НІ)
        блуза = річ("place top | kind blouse | neckline shape V; lowest under bust")
        self.assertIs(порушує(блуза, "речі", {"neckline.lowest": ["bust"]}), ТАК)

    def test_без_підборів_знімає_й_низький(self):
        def пара(підбор):
            return порушує(річ("place shoes | kind loafers | shoe heel " + підбор), "речі", БЕЗ_ПІДБОРІВ)
        self.assertIs(пара("block; heel height up to 3 cm"), ТАК)
        self.assertIs(пара("none"), НІ)
        self.assertIs(пара("even platform; heel height 3–5"), НІ)

    def test_підбор_не_вище(self):
        туфлі = "place shoes | kind pumps | shoe heel block; heel height "
        for висота, см, до, збіг in (("3–5", None, 5, НІ), ("5–8", None, 5, ТАК), ("3–5", None, 4, НЕ_ЗНАЄМО),
                                     ("3–5", 4.5, 4, ТАК), ("5–8", 4, 4, НІ), ("?", None, 4, НЕ_ЗНАЄМО)):
            self.assertIs(порушує(річ(туфлі + висота, підбор_см=см), "підбор_до_см", до), збіг, (висота, см, до))
        for межа, збіг in ((4, НІ), (3, НЕ_ЗНАЄМО)):  # крамниця каже лише «до 4 см»
            self.assertIs(порушує(річ(туфлі + "?", підбор_до_см=4), "підбор_до_см", межа), збіг, межа)
        self.assertIs(порушує(річ("place shoes | kind plimsolls | shoe heel none"), "підбор_до_см", 3), НІ)
        self.assertIs(порушує(річ("place bag | kind tote"), "підбор_до_см", 3), НІ)

    def test_її_вужче_прохання_сильніше_за_ширшу_відмову(self):
        пудрова = річ("place dress | kind dress\n" + колір("pink", "light", чистота="muted"))
        без_рожевого, пудровий = {"colours.family": ["pink"]}, {"colours.family": ["pink"],
                                                                 "colours.purity": ["muted"]}
        self.assertIs(порушує(пудрова, "речі", без_рожевого), ТАК)
        self.assertIs(порушує(пудрова, "речі", без_рожевого, просила=(пудровий,)), НІ)
        self.assertIs(порушує(пудрова, "речі", пудровий, просила=(без_рожевого,)), ТАК)

    def test_трохи_спортивне_відмови_не_порушує(self):
        р = річ("place top | kind sweatshirt | style streetwear clearly / sporty slightly")
        self.assertIs(порушує(р, "речі", {"style": ["sporty"]}), НІ)
        self.assertIs(порушує(р, "речі", {"style": ["streetwear"]}), ТАК)
        # Прохання «хочу спортивне» — виконує, але після речі, яка спортивна ясно (K-REG-02).
        self.assertIs(звірити(р, {"style": ["sporty"]}), МЕЖА)
        self.assertIs(звірити(р, {"style": ["sporty", "streetwear"]}), ТАК)

    def test_зони_й_чого_не_знаємо(self):
        міні = річ("place dress | kind dress | hem mid-thigh | sleeve wrist | skin shown none")
        self.assertIs(порушує(міні, "зона", "legs"), ТАК)
        self.assertIs(порушує(міні, "зона", "arms"), НІ)
        self.assertIs(порушує(міні, "зона", "back"), НЕ_ЗНАЄМО)
        self.assertEqual(тема(міні, "зона", "back"), "чи закрита спина")
        self.assertEqual(тема(міні, "речі", {"place": ["dress"], "shine.amount": ["mirror"]}), "блиск речі")
        self.assertIs(порушує(річ("place bag | kind tote"), "зона", "arms"), НІ)

    def test_кожна_відповідь_звіряється_на_справжніх_записах(self):
        """340 записів: жодне слово жодного питання не ламає звірки, а відповідь моделі збігається сама з собою
        (стиль, названий лише «трохи», — межею)."""
        for р in записи().values():
            for ключ in таблиця.ВІДПОВІДІ:
                for слово in слова(ключ)[:2]:
                    self.assertIsInstance(порушує(р, "речі", {ключ: [слово]}), Збіг)
            for ч in р.речі or (р,):
                for ключ, в in ч.сказане.items():
                    if ключ in таблиця.ВІДПОВІДІ and (свої := set(в.слова) & set(слова(ключ))) == set(в.слова) and свої:
                        трохи = ключ == "style" and all(сила == "slightly" for _, сила in ч.стилі)
                        self.assertIs(звірити(ч, {ключ: в.слова}), МЕЖА if трохи else ТАК, (ключ, в.слова))
