"""Слова й позначки погоди (`слова_правил/погода.py`): у який день і про яку річ вони доходять до стилістки."""
import json
import unittest
from dataclasses import replace

from ядро import запит, пул, під_день, слова_правил, суд
from ядро.величини.ноги import ХОЛОДНО_НОГАМ
from ядро.поняття import Етап, Збій, НЕВІДОМО, НазванаРіч, Образ, Ситуація, Факт
from ядро.річ_таблиці import Крамниця
from ядро.стать import ЧОЛОВІК
from ядро.тести.записи_проб import місце_слота, рядок_запису, річ_запису
from ядро.тести.ситуації import ситуація

СОНЦЕ, ПРИКРАСА = "hot in direct sun", "decorative, not warm"
ЗІПСУЄТЬСЯ = "spoils in today's rain or snow"


def _річ(слот, рядки=""):
    return річ_запису(f"place {місце_слота(слот)} | {рядки}", f"{слот} {рядки}")


def _день(погода=None, етапи=None, **сказала):
    с = ситуація("ж3")
    факти = {п: Факт(в, "форма") for п, в in сказала.items()}
    if погода is not None:
        факти["смуга_погоди"] = Факт(погода, "форма")
    if етапи is not None:
        факти["етапи"] = етапи
    return під_день.день(replace(с, сказала={**с.сказала, **факти}))


def _коди(день, *речі, вид="складання"):
    return {п["id"] for п in слова_правил.для(вид, день, речі)}


class ЙогоПогода(unittest.TestCase):
    """Чоловікові — термоштани, підошва й довгі штани: колготок і голих ніг йому не радять."""
    ШТАНИ, ШОРТИ, ДЖОГЕРИ = (_річ("низ", f"kind {в}") for в in ("trousers", "shorts", "joggers"))
    ПАРА, ПАЛЬТО = _річ("взуття", "kind loafers"), _річ("верхній_шар", "kind coat")

    def _він(self, погода, **сказала):
        return replace(_день(погода, **сказала), стать=ЧОЛОВІК)

    def _звірити(self, код, так, ні):
        for є, випадки in ((True, так), (False, ні)):
            for день, *речі in випадки:
                with self.subTest(код=код, є=є, погода=день.погода, стать=день.стать, речі=[р.ід for р in речі]):
                    self.assertEqual(код in _коди(день, *речі), є)

    def test_мороз(self):
        мороз, сильний, холод = (self._він(п) for п in ("frost", "deep_frost", "cold"))
        self._звірити("K-MEN-52", [(мороз, self.ПАЛЬТО), (сильний, self.ПАЛЬТО)], [(холод, self.ПАЛЬТО), (_день("frost"), self.ПАЛЬТО)])
        # термобілизни в приміщенні не знімеш: лише коли йде пішки чи чекає надворі
        self._звірити("K-WEA-07", [(self._він("frost", рух="walk"), self.ШТАНИ), (self._він("deep_frost", пішки_хв=20), self.ШТАНИ)],
                      [(мороз, self.ШТАНИ), (self._він("frost", рух="sit"), self.ШТАНИ), (self._він("cold", рух="walk"), self.ШТАНИ),
                       (_день("frost", рух="walk"), self.ШТАНИ)])
        верх = [next(п["rule"] for п in слова_правил.для("складання", д, (self.ПАЛЬТО,)) if п["id"] == "K-MEN-52")
                for д in (мороз, сильний)]
        self.assertIn("a coat or parka", верх[0])
        self.assertIn("a puffer or parka", верх[1], "нижче −8 вовняного пальта замало")

    def test_дощ_і_спека(self):
        self._звірити("K-MEN-53", [(self._він("cold", опади="rain"), self.ПАРА)],
                      [(self._він("cold", опади="none"), self.ПАРА), (_день("cold", опади="rain"), self.ПАРА),
                       (self._він("frost", опади="sleet"), self.ПАРА)])
        self._звірити("K-MEN-51", [(self._він("hot", подія="work"), self.ШТАНИ), (self._він("hot", подія="walk"), self.ШТАНИ)],
                      [(self._він("hot", подія="sport"), self.ШТАНИ), (self._він("warm", подія="work"), self.ШТАНИ),
                       (_день("hot", подія="work"), self.ШТАНИ)])

    def test_спека_не_сперечається_з_кодом_і_нагодою(self):
        """Де склад вбрання вже названо, спека міняє лише тканину: ні закочених рукавів, ні поло замість сорочки."""
        def слово(**сказала):
            return next(п["rule"] for п in слова_правил.для("складання", self._він("hot", **сказала), (self.ШТАНИ,))
                        if п["id"] == "K-MEN-51")
        self.assertIn("knitted polo", слово(подія="work"))
        for строго in ({"подія": "job_interview"}, {"подія": "work", "письмовий_код": "business_formal"}):
            with self.subTest(строго):
                self.assertNotIn("polo", слово(**строго))
                self.assertIn("unlined", слово(**строго))

    def test_шорти_й_джогери(self):
        прогулянка, офіс, холод = self._він("hot", подія="walk"), self._він("hot", подія="work"), self._він("cool", подія="walk")
        плавальні = річ_запису("place bottom | kind shorts / swim bottoms")
        self._звірити("K-MEN-44", [(офіс, self.ШОРТИ), (офіс, плавальні), (холод, self.ШОРТИ), (офіс, self.ДЖОГЕРИ),
                                   (self._він("mild", подія="date"), self.ДЖОГЕРИ)],
                      [(прогулянка, self.ШОРТИ, self.ДЖОГЕРИ), (прогулянка, плавальні), (холод, self.ДЖОГЕРИ), (офіс, self.ШТАНИ),
                       (_день("hot", подія="work"), self.ШОРТИ, self.ДЖОГЕРИ)])
        слово, = (п["rule"] for п in слова_правил.для("складання", офіс, (self.ДЖОГЕРИ,)) if п["id"] == "K-MEN-44")
        self.assertEqual(слово, "For this day he takes long trousers, not joggers.")


class ТемнеНаСонці(unittest.TestCase):
    """K-WEA-03: темне й облягле; число 55 і саме сонце — не для відсіву."""

    ЧОРНЕ = "c base, main, black, black, very dark, , neutral: чорна"
    ОБЛЯГЛЕ = річ_запису(f"place dress | fit top fitted; waist fitted; hips fitted \n{ЧОРНЕ}")

    def test_позначка_й_слово_в_спеку(self):
        день = _день("hot", (Етап("парк", місце="park", надворі=True, частина_дня="day"),))
        self.assertEqual(слова_правил.позначки(день, self.ОБЛЯГЛЕ), [СОНЦЕ])
        self.assertIn("K-WEA-03", _коди(день, self.ОБЛЯГЛЕ))

    def test_вільне_світле_чи_невідоме_без_позначки(self):
        день = _день("hot")
        облягає = "fit top fitted; waist fitted; hips fitted"
        світле_на_фото = replace(self.ОБЛЯГЛЕ, поля={"колір": Факт({"color": "gray", "lab": (60, 0, 0)}, "фото")})
        for річ in (річ_запису(f"place dress | fit top fitted; waist fitted; hips loose \n{self.ЧОРНЕ}"),
                    річ_запису(f"place dress | {облягає} \nc base, main, white, white, very light, , neutral: біла"),
                    річ_запису(f"place dress \n{self.ЧОРНЕ}"), річ_запису(f"place dress | {облягає}"), світле_на_фото,
                    річ_запису(f"place shoes | {облягає} \n{self.ЧОРНЕ}")):
            with self.subTest(річ=річ.запис.рядки):
                self.assertEqual(слова_правил.позначки(день, річ), [])
                self.assertNotIn("K-WEA-03", _коди(день, річ))

    def test_облягає_десь_певно_а_ніде_не_вільніше(self):
        """Між «облягає» й «прямо» — ще не вільна; комплект гріє тією своєю річчю, що облягає."""
        день = _день("hot", (Етап("парк", місце="park", надворі=True, частина_дня="day"),))
        костюм = "place set | kind skirt suit\n+\nplace outer layer | kind blazer | fit top loose\n" + self.ЧОРНЕ
        for рядки, є in ((f"place dress | fit top fitted; waist fitted; hips fitted / straight \n{self.ЧОРНЕ}", True),
                         (f"place dress | fit top fitted / straight; waist fitted / straight \n{self.ЧОРНЕ}", False),
                         (f"{костюм}\n+\nplace bottom | kind skirt | fit waist fitted; hips fitted\n{self.ЧОРНЕ}", True),
                         (f"{костюм}\n+\nplace bottom | kind skirt | fit waist straight; hips loose\n{self.ЧОРНЕ}", False)):
            with self.subTest(рядки):
                self.assertEqual(слова_правил.позначки(день, річ_запису(рядки)), [СОНЦЕ] if є else [])

    def test_не_спека_або_лише_вечір_без_позначки(self):
        вечір = (Етап("увечері в парку", місце="park", надворі=True, частина_дня="evening"),)
        for день in (_день("warm"), _день("hot", вечір)):
            self.assertEqual(слова_правил.позначки(день, self.ОБЛЯГЛЕ), [])

    def test_сонце_чи_затінок_з_її_слів(self):
        """#6765: етап каже, чи буде вона на сонці. Затінок знімає правило, лише коли він на кожному денному етапі надворі."""
        def парк(сонце=НЕВІДОМО, **ще):
            return Етап("парк", місце="park", сонце=сонце, **{"надворі": True, "частина_дня": "day", **ще})

        офіс = Етап("офіс", місце="office", надворі=False)
        for назва, етапи, діє in (
                ("на сонці", (парк("direct_sun"),), True),
                ("один етап у затінку, другий на сонці", (парк("shade"), парк("direct_sun")), True),
                ("сонце ввечері, бо так сказала", (парк("direct_sun", частина_дня="evening"),), True),
                ("не сказала", (парк(),), True),
                ("затінок і невідоме", (парк("shade"), парк()), True),
                ("у затінку", (парк("shade"), офіс), False),
                ("у затінку вдень, далі вечір", (парк("shade"), парк(частина_дня="evening")), False)):
            with self.subTest(назва):
                день = _день("hot", етапи)
                self.assertEqual("K-WEA-03" in _коди(день, self.ОБЛЯГЛЕ), діє)
                self.assertEqual(слова_правил.позначки(день, self.ОБЛЯГЛЕ), [СОНЦЕ] if діє else [])


class ШариТорса(unittest.TestCase):
    """K-WEA-01: у мороз кардиган — під пальтом, тонкий верх — під теплішим; слово є, лише коли є такий шар."""

    def test_лише_в_мороз_і_лише_коли_такий_шар_є(self):
        кардиган, футболка, пальто, светр = (річ_запису(f"place {рядки}", ід) for ід, рядки in (
            ("cardigan", "outer layer | kind cardigan | warms moderately"),
            ("t-shirt", "top | kind long-sleeve tee | warms slightly | sleeve wrist | hem hip bones | material fine jersey; "
                         "where outside"),
            ("coat", "outer layer | kind coat | warms well"), ("sweater", "top | kind sweater | warms well")))
        for вид in ("складання", "ремонт"):
            for смуга in ("frost", "deep_frost"):
                for річ in (кардиган, футболка):
                    with self.subTest(вид=вид, смуга=смуга, річ=річ.ід):
                        self.assertIn("K-WEA-01.layers", _коди(_день(смуга), пальто, светр, річ, вид=вид))
                self.assertNotIn("K-WEA-01.layers", _коди(_день(смуга), пальто, светр, вид=вид))
            for смуга in ("cold", "mild"):
                self.assertNotIn("K-WEA-01.layers", _коди(_день(смуга), пальто, кардиган, футболка, вид=вид))


class ШарНіг(unittest.TestCase):
    """K-WEA-07: у складанні стилістка називає колготки (K-HOS-01), і під штани в мороз; у ремонті й виборі назвати їх
    нема де, тож слово лише береже короткий низ."""

    def test_у_холод_про_низ_сукню_й_комплект(self):
        for слот in ("низ", "сукня", "комплект"):
            for вид, код in (("складання", "K-HOS-01"), *((в, "K-WEA-07") for в in ("ремонт", "вибір") if слот == "сукня")):
                with self.subTest(слот=слот, вид=вид):
                    річ = _річ(слот, "kind dress | hem knee" if слот == "сукня" else "")
                    self.assertIn(код, _коди(_день("frost", рух="walk"), річ, вид=вид))
                    self.assertNotIn(код, _коди(_день("frost", рух="walk"), _річ("верх"), вид=вид))
                    self.assertNotIn(код, _коди(_день("mild"), річ, вид=вид))

    def test_береже_короткий_низ_там_де_є_заява_і_картка_радить_колготки(self):
        """#7098: у прохолоду заява про голі ноги є, а слово мовчало (41 склад зі 120). Відмовилась від колготок — картка їх не
        радить, тож слово не каже «радить картка»."""
        сукня = річ_запису("place dress | kind dress | hem knee")
        for смуга in ХОЛОДНО_НОГАМ:
            день = _день(смуга)
            без = replace(день, відмови={"речі": ({"kind": ("tights",)},)})
            for вид in ("ремонт", "вибір"):
                with self.subTest(смуга=смуга, вид=вид):
                    self.assertIn("K-WEA-07", _коди(день, сукня, вид=вид))
                    self.assertNotIn("K-WEA-07", _коди(без, сукня, вид=вид))


class ЛегкийШарф(unittest.TestCase):
    """K-WEA-08: легка хустка в холод — прикраса, а не тепло."""

    def test_легка_хустка_в_холод_прикраса(self):
        хустка, теплий = (річ_запису(f"place scarf | warms {в}") for в in ("slightly", "well"))
        for смуга in ("cold", "frost", "deep_frost"):
            with self.subTest(смуга=смуга):
                день = _день(смуга)
                self.assertEqual(слова_правил.позначки(день, хустка), [ПРИКРАСА])
                self.assertEqual(слова_правил.позначки(день, теплий), [])
                self.assertIn("K-WEA-08", _коди(день, хустка, теплий, вид="ремонт"))
                self.assertNotIn("K-WEA-08", _коди(день, теплий, вид="ремонт"))
                # До складання те саме каже слово про тепло, коли є верхній шар, під який обирають шарф.
                пальто = _річ("верхній_шар", "kind coat")
                слово, = (п["rule"] for п in слова_правил.для("складання", день, (пальто, хустка)) if п["id"] == "K-WEA-02")
                self.assertIn("only decorates", слово)
                self.assertEqual("K-WEA-02" in _коди(день, пальто, теплий), смуга != "cold")

    def test_улітку_чи_без_запису_тепла_мовчить(self):
        self.assertEqual(слова_правил.позначки(_день("warm"), річ_запису("place scarf | warms slightly")), [])
        self.assertEqual(слова_правил.позначки(_день("frost"), річ_запису("place scarf | warms ? | season ?")), [])


class ПсуєтьсяВідОпадів(unittest.TestCase):
    """K-WEA-05: про опади дня рядок речі попереджає лише там, де запис певно каже «зіпсується»."""

    def test_річ_яку_зіпсують_опади(self):
        замша = "place shoes | kind flat ankle boots | rain and snow"
        for опади in ("rain", "sleet", "downpour", "snow"):
            for рядки in (f"{замша} gets ruined", "place bag | kind bag | rain and snow gets ruined"):
                self.assertEqual(слова_правил.позначки(_день("cool", опади=опади), річ_запису(рядки)), [ЗІПСУЄТЬСЯ], опади)

    def test_мовчить(self):
        замша, дощ = "place shoes | kind flat ankle boots | rain and snow", _день("cool", опади="rain")
        for відповідь in ("withstands", "protects", "withstands / gets ruined", "?"):
            self.assertEqual(слова_правил.позначки(дощ, річ_запису(f"{замша} {відповідь}")), [], відповідь)
        for опади in ("none", "possible_rain"):
            self.assertEqual(слова_правил.позначки(_день("cool", опади=опади), річ_запису(f"{замша} gets ruined")), [], опади)
        просочена = річ_запису(f"{замша} gets ruined", дані_крамниці=Крамниця(водостійкість="water_repellent"))
        self.assertEqual(слова_правил.позначки(дощ, просочена), [], "захист називає крамниця")


class СловаХолоду(unittest.TestCase):
    ПАЛЬТО = _річ("верхній_шар", "kind coat | warms well")

    def test_мороз(self):
        """K-OUT-01 — у K-WEA-02: у мороз довжину пальта вирішує тепло."""
        слово, = (п["rule"] for п in слова_правил.для("складання", _день("frost"), (self.ПАЛЬТО,)) if п["id"] == "K-WEA-02")
        self.assertIn("Warmth, not proportion, sets the coat's length", слово)
        # Шапка — не в кожен мороз (#5652): її кличе довгий час надворі або сам образ.
        self.assertIn("Add a hat, warm scarf or gloves where she spends real time outdoors, or where they make the look", слово)
        self.assertNotIn("K-WEA-02", _коди(_день("frost"), _річ("верх")))
        self.assertNotIn("K-WEA-02", _коди(_день("cool"), self.ПАЛЬТО))

    def test_плащ_у_холод(self):
        плащ = річ_запису("place outer layer | kind trench | material raincoat fabric; where outside")
        self.assertIn("K-OUT-20", _коди(_день("cold"), плащ))
        self.assertNotIn("K-OUT-20", _коди(_день("cool"), плащ))
        self.assertNotIn("K-OUT-20", _коди(_день("cold"), self.ПАЛЬТО))

    def test_вітер_лише_коли_вона_сказала(self):
        """K-OUT-24: «шкіра стримує вітер, утеплювач гріє» — лише про справжню шкіру з овчиною чи хутром усередині."""
        def шар(вид="coat", зовні="suede", всередині="shearling", походження="natural", вітер="protects"):
            return річ_запису(f"place outer layer | kind {вид} | material {зовні}; where outside | material {всередині}; where inside | "
                              f"origin {зовні} {походження} | origin {всередині} {походження} | wind {вітер}")

        дублянка, продуває = шар(), шар(вітер="lets through")
        self.assertIn("K-OUT-24", _коди(_день("frost", смуга_вітру="strong"), дублянка))
        for назва, інша in (("штучна", шар("shearling coat", всередині="fur", походження="artificial")),
                            ("технічна", шар("shearling coat", "technical sports")),
                            ("жилет", шар("vest")), ("без матеріалів", річ_запису("place outer layer | kind shearling coat"))):
            with self.subTest(назва):
                self.assertNotIn("K-OUT-24", _коди(_день("frost", смуга_вітру="strong"), інша))
        self.assertNotIn("K-OUT-24", _коди(_день("frost", смуга_вітру="strong"), продуває))
        self.assertNotIn("K-OUT-24", _коди(_день("frost"), дублянка))
        self.assertNotIn("K-OUT-24", _коди(_день("warm", смуга_вітру="strong"), дублянка))
        self.assertNotIn("K-OUT-24", _коди(_день("frost", смуга_вітру="strong"), self.ПАЛЬТО), "вітер стримує шкіра")

    def test_пальто_яке_продуває(self):
        """K-OUT-24, інший бік: вітер крізь пальто названо позначкою і порадою; запис мовчить — мовчимо й ми."""
        вітер = _день("cold", смуга_вітру="strong")
        продуває, тримає = (_річ("верхній_шар", f"kind coat | warms well | wind {в}") for в in ("lets through", "protects"))
        self.assertEqual(слова_правил.позначки(вітер, продуває), ["wind blows through"])
        self.assertIn("K-OUT-24.through", _коди(вітер, продуває, вид="ремонт"))
        self.assertNotIn("K-OUT-24.through", _коди(вітер, продуває))
        for день, річ in ((вітер, тримає), (вітер, self.ПАЛЬТО), (_день("cold"), продуває), (_день("warm", смуга_вітру="strong"), продуває)):
            with self.subTest(погода=день.погода, річ=річ.запис.рядки):
                self.assertNotIn("wind blows through", слова_правил.позначки(день, річ))
                self.assertNotIn("K-OUT-24.through", _коди(день, річ, вид="ремонт"))

    def test_аксесуар_під_парасолею(self):
        """K-WEA-08: шарф, капелюх і рукавички лишаються в доборі, тож у мокре стилістка каже, як їх вберегти."""
        дощ, сухо = _день("cold", опади="rain"), _день("cold")
        for слот in ("шарф", "головний_убір", "рукавички"):
            псується, витримає = (_річ(слот, f"rain and snow {в}") for в in ("gets ruined", "withstands"))
            with self.subTest(слот):
                self.assertIn("K-WEA-08.wet", _коди(дощ, псується, вид="опис"))
                self.assertNotIn("K-WEA-08.wet", _коди(дощ, витримає, вид="опис"))
                self.assertNotIn("K-WEA-08.wet", _коди(сухо, псується, вид="опис"))
        self.assertNotIn("K-WEA-08.wet", _коди(дощ, _річ("сумка", "rain and snow gets ruined"), вид="опис"))
        # «фетр боїться дощу» — про капелюх із фетру, хоч би запис і казав «витримає»; про фетрове пальто — ні
        for слот, матеріал, псується in (("головний_убір", "other: wool felt", True), ("головний_убір", "sweater knit", False),
                                         ("шарф", "other: felted knit", False)):
            with self.subTest(слот, матеріал=матеріал):
                річ = _річ(слот, f"material {матеріал}; where outside | rain and snow withstands")
                self.assertEqual("K-WEA-08.wet" in _коди(дощ, річ, вид="опис"), псується)

    def test_обсяг_слів_погоди_звичайного_дня(self):
        з_погоди = {с.код for с in слова_правил.ЧАСТИНИ["погода"].СЛОВА}
        речі = (self.ПАЛЬТО, річ_запису("place scarf | warms slightly"), _річ("сукня", "fit top fitted; waist fitted; hips fitted"))
        for смуга in ("deep_frost", "frost", "cold", "cool", "mild", "warm", "hot"):
            слова = [с for с in слова_правил.для("складання", _день(смуга), речі) if с["id"] in з_погоди]
            self.assertLess(sum(len(с["rule"]) for с in слова), 800, смуга)


class ТренчЗаСловомІСудом(unittest.TestCase):
    """K-OUT-20 (#6895): що радить слово в складанні, те суд приймає, на тих самих складах."""
    ПАЛЬТО, ШАР = "take a warm coat", "whose row says it warms well or strongly"

    def _день_і_пул(self, *верхні, названа=None, смуга="cold"):
        def товар(ід, рядки):
            return рядок_запису(ід, f"place {рядки}")

        светр = "top | kind sweater | material sweater knit; where outside | warms"
        взуття = "flat ankle boots | warms well | shoe top ends at" if смуга == "frost" else "pumps | shoe top ends at"
        речі = [товар("сукня", "dress | kind dress | hem knee | warms moderately"),
                товар("светр", f"{светр} well"), товар("легший", f"{светр} moderately"),
                товар("межовий", f"{светр} well / moderately"), товар("без тепла", f"{светр} ?"),
                товар("туфлі", f"shoes | kind {взуття} {'ankle' if смуга == 'frost' else 'foot'}")]
        речі += [товар(ід, f"outer layer | {рядки} | closure front single-breasted") for ід, рядки in верхні]
        факти = {"смуга_погоди": Факт(смуга, "форма")}
        if названа:
            факти["названі_речі"] = (НазванаРіч(названа, назва=названа, її_річ=False),)
        день = Ситуація(1, факти)
        return день, пул.зібрати(день, 1, 37, речі)

    def _слово(self, день, добір):
        тіло = json.loads(запит.запит("складання", добір, день, {}, без_фото=True).модель["messages"][0]["content"])
        слово, = (р["rule"] for р in тіло["style_rules"] if р["id"].startswith("K-OUT-20"))
        return слово

    def _приймає(self, день, добір, *іди):
        номери = {р.ід: н for н, р in добір.записи.items()}
        образ = Образ(ід="о1", номер="o1", рука=1, джерело="складання", версія_ситуації=день.версія,
                      речі=tuple({"н": номери[ід], "ід": ід} for ід in ("сукня", "туфлі", *іди)))
        return not isinstance(суд.судити(образ, день, добір, {}), Збій)

    ТРЕНЧ = ("trench", "kind trench | material raincoat fabric; where outside | warms slightly")
    ТЕПЛЕ = ("coat", "kind coat | material wool coating; where outside | warms well")

    def test_у_холод_плащ_над_теплим_шаром_знахідка_а_не_вето(self):
        """Корпус (т11:447): плащ поверх светра в холод носять масово. Гріє шар, чиє вище слово тепла — well."""
        вхід = self._день_і_пул(self.ТРЕНЧ, self.ТЕПЛЕ)
        слово = self._слово(*вхід)
        self.assertIn(self.ШАР, слово)
        self.assertNotIn(self.ПАЛЬТО, слово)
        for верх, приймає in (("светр", True), ("межовий", True), ("легший", False), ("без тепла", False)):
            with self.subTest(верх):
                self.assertIs(self._приймає(*вхід, верх, "trench"), приймає)
        без_пальта = self._день_і_пул(self.ТРЕНЧ)[1]
        for верх, нестача in (("светр", []), ("межовий", []), ("легший", ["outerwear"])):
            номери = {р.ід: н for н, р in без_пальта.записи.items()}
            рядки = [{"н": номери[ід], "ід": ід} for ід in (верх, "trench")]
            self.assertEqual([б["вид"] for б in без_пальта.виконання.нестача_на_картці(рядки, без_пальта.записи)
                              if б.get("вид") == "outerwear"], нестача)

    def test_у_мороз_слово_радить_тепле_пальто(self):
        день, добір = self._день_і_пул(self.ТРЕНЧ, self.ТЕПЛЕ, смуга="frost")
        слово = self._слово(день, добір)
        self.assertIn(self.ПАЛЬТО, слово)
        self.assertNotIn(self.ШАР, слово)
        self.assertTrue(self._приймає(день, добір, "coat"))
        self.assertFalse(self._приймає(день, добір, "светр", "trench"))

    def test_тренч_назвала_вона_або_теплого_нема_слово_радить_шар_під_ним(self):
        for назва, вхід in (("назвала", self._день_і_пул(self.ТРЕНЧ, self.ТЕПЛЕ, названа="trench")),
                            ("теплого нема", self._день_і_пул(self.ТРЕНЧ))):
            with self.subTest(назва):
                слово = self._слово(*вхід)
                self.assertIn(self.ШАР, слово)
                self.assertNotIn(self.ПАЛЬТО, слово)
                self.assertTrue(self._приймає(*вхід, "светр", "trench"))
