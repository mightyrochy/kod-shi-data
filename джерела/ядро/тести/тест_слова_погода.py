"""Слова й позначки погоди (`слова_правил/погода.py`): у який день і про яку річ вони доходять до стилістки."""
import json
import unittest
from dataclasses import replace

from ядро import запит, пул, під_день, слова_правил, суд
from ядро.поняття import Етап, Збій, НЕВІДОМО, НазванаРіч, Образ, Річ, Ситуація, Факт
from ядро.тести.ситуації import ситуація
from ядро.тести.тест_величина_дощ import _товар

СОНЦЕ, ПРИКРАСА = "hot in direct sun", "decorative, not warm"


def _річ(слот, колір="black", **код):
    барва = {"color": колір, "відтінки": [(колір, 1.0)]}
    return Річ(ід=f"{слот}-{колір}-{код}", слот=слот, код={п: Факт(в, "крамниця") for п, в in код.items()},
               поля={"колір": Факт(барва, "крамниця") if колір else Факт()})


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


class ТемнеНаСонці(unittest.TestCase):
    """K-WEA-03: темне й облягле; число 55 і саме сонце — не для відсіву."""

    ОБЛЯГЛЕ = _річ("сукня", fit="tight")

    def test_позначка_й_слово_в_спеку(self):
        день = _день("hot", (Етап("парк", місце="park", надворі=True, частина_дня="day"),))
        self.assertEqual(слова_правил.позначки(день, self.ОБЛЯГЛЕ), [СОНЦЕ])
        self.assertIn("K-WEA-03", _коди(день, self.ОБЛЯГЛЕ))

    def test_вільне_світле_чи_невідоме_без_позначки(self):
        день = _день("hot")
        for річ in (_річ("сукня", fit="relaxed"), _річ("сукня", "white", fit="tight"), _річ("сукня"),
                    _річ("сукня", None, fit="tight"), _річ("взуття", fit="tight")):
            with self.subTest(річ=річ.ід):
                self.assertEqual(слова_правил.позначки(день, річ), [])
                self.assertNotIn("K-WEA-03", _коди(день, річ))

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
        кардиган = _річ("верхній_шар", kind="cardigan", warmth="medium")
        футболка = _річ("верх", kind="t_shirt", warmth="light", sleeve_length="wrist")
        пальто = _річ("верхній_шар", kind="coat", warmth="warm")
        светр = _річ("верх", kind="pullover", warmth="warm")
        for вид in ("складання", "ремонт"):
            for смуга in ("frost", "deep_frost"):
                for річ in (кардиган, футболка):
                    with self.subTest(вид=вид, смуга=смуга, річ=річ.ід):
                        self.assertIn("K-WEA-01.layers", _коди(_день(смуга), пальто, светр, річ, вид=вид))
                self.assertNotIn("K-WEA-01.layers", _коди(_день(смуга), пальто, светр, вид=вид))
            for смуга in ("cold", "mild"):
                self.assertNotIn("K-WEA-01.layers", _коди(_день(смуга), пальто, кардиган, футболка, вид=вид))


class ШарНіг(unittest.TestCase):
    """K-WEA-07: під штани в мороз — теплі колготки; слово доходить у холод і лише коли є що вкривати ноги."""

    def test_у_холод_про_низ_сукню_й_комплект(self):
        for слот in ("низ", "сукня", "комплект"):
            for вид, код in (("складання", "K-HOS-01"), ("ремонт", "K-WEA-07"), ("вибір", "K-WEA-07")):
                with self.subTest(слот=слот, вид=вид):
                    річ = _річ(слот, **({"kind": "dress", "length": "knee"} if слот == "сукня" else {}))
                    self.assertIn(код, _коди(_день("frost"), річ, вид=вид))
                    self.assertNotIn(код, _коди(_день("frost"), _річ("верх"), вид=вид))
                    self.assertNotIn(код, _коди(_день("mild"), річ, вид=вид))


class ЛегкийШарф(unittest.TestCase):
    """K-WEA-08: легка хустка в холод — прикраса, а не тепло."""

    def test_легка_хустка_в_холод_прикраса(self):
        хустка, теплий = _річ("шарф", warmth="light"), _річ("шарф", warmth="warm")
        for смуга in ("cold", "frost", "deep_frost"):
            with self.subTest(смуга=смуга):
                день = _день(смуга)
                self.assertEqual(слова_правил.позначки(день, хустка), [ПРИКРАСА])
                self.assertEqual(слова_правил.позначки(день, теплий), [])
                self.assertIn("K-WEA-08", _коди(день, хустка, теплий, вид="ремонт"))
                self.assertNotIn("K-WEA-08", _коди(день, теплий, вид="ремонт"))
                # До складання те саме каже слово про тепло, коли є верхній шар, під який обирають шарф.
                пальто = _річ("верхній_шар", kind="coat")
                слово, = (п["rule"] for п in слова_правил.для("складання", день, (пальто, хустка)) if п["id"] == "K-WEA-02")
                self.assertIn("only decorates", слово)
                self.assertEqual("K-WEA-02" in _коди(день, пальто, теплий), смуга != "cold")

    def test_улітку_чи_без_запису_тепла_мовчить(self):
        self.assertEqual(слова_правил.позначки(_день("warm"), _річ("шарф", warmth="light")), [])
        self.assertEqual(слова_правил.позначки(_день("frost"), _річ("шарф")), [])


class СловаХолоду(unittest.TestCase):
    ПАЛЬТО = _річ("верхній_шар", kind="coat", warmth="warm")

    def test_мороз(self):
        """K-OUT-01 — у K-WEA-02: у мороз довжину пальта вирішує тепло."""
        слово, = (п["rule"] for п in слова_правил.для("складання", _день("frost"), (self.ПАЛЬТО,)) if п["id"] == "K-WEA-02")
        self.assertIn("Warmth, not proportion, sets the coat's length", слово)
        self.assertNotIn("K-WEA-02", _коди(_день("frost"), _річ("верх")))
        self.assertNotIn("K-WEA-02", _коди(_день("cool"), self.ПАЛЬТО))
        self.assertIn("K-OUT-16", _коди(_день("frost"), вид="вибір"))
        self.assertNotIn("K-OUT-16", _коди(_день("mild"), вид="вибір"))

    def test_плащ_у_холод(self):
        плащ = _річ("верхній_шар", kind="coat", fabric_type="raincoat_fabric", insulation="none")
        self.assertIn("K-OUT-20", _коди(_день("cold"), плащ))
        self.assertNotIn("K-OUT-20", _коди(_день("cool"), плащ))
        self.assertNotIn("K-OUT-20", _коди(_день("cold"), self.ПАЛЬТО))

    def test_вітер_лише_коли_вона_сказала(self):
        дублянка = _річ("верхній_шар", kind="coat", material="shearling", warmth="warm")
        self.assertIn("K-OUT-24", _коди(_день("frost", смуга_вітру="strong"), дублянка))
        self.assertNotIn("K-OUT-24", _коди(_день("frost"), дублянка))
        self.assertNotIn("K-OUT-24", _коди(_день("warm", смуга_вітру="strong"), дублянка))
        self.assertNotIn("K-OUT-24", _коди(_день("frost", смуга_вітру="strong"), self.ПАЛЬТО), "вітер стримує шкіра")

    def test_обсяг_слів_погоди_звичайного_дня(self):
        з_погоди = {с.код for с in слова_правил.ЧАСТИНИ["погода"].СЛОВА}
        речі = (self.ПАЛЬТО, _річ("шарф", warmth="light"), _річ("сукня", fit="tight"))
        for смуга in ("deep_frost", "frost", "cold", "cool", "mild", "warm", "hot"):
            слова = [с for с in слова_правил.для("складання", _день(смуга), речі) if с["id"] in з_погоди]
            self.assertLess(sum(len(с["rule"]) for с in слова), 800, смуга)


class ТренчЗаСловомІСудом(unittest.TestCase):
    """K-OUT-20 (#6895): що радить слово в складанні, те суд приймає, на тих самих складах."""
    ПАЛЬТО, ШАР = "take a warm coat", "put a layer whose row says warm beneath it"

    def _день_і_пул(self, *верхні, названа=None, смуга="cold"):
        речі = [_товар("сукня", "сукня", kind="dress", construction="woven", length="knee", warmth="medium"),
                _товар("светр", "верх", kind="pullover", construction="knit", warmth="warm"),
                _товар("легший", "верх", kind="pullover", construction="knit", warmth="medium"),
                _товар("без тепла", "верх", kind="pullover", construction="knit"),
                _товар("туфлі", "взуття", **({"kind": "boots", "warmth": "warm", "shoe_height": "ankle"} if смуга == "frost"
                                             else {"kind": "shoes"}))]
        речі += [_товар(ід, "верхній_шар", kind="coat", front_closure="single_breasted", **код) for ід, код in верхні]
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

    ТРЕНЧ = ("тренч", {"fabric_type": "raincoat_fabric", "insulation": "none", "warmth": "light"})
    ТЕПЛЕ = ("пальто", {"fabric_type": "coating_wool", "warmth": "warm"})

    def test_у_холод_плащ_над_теплим_шаром_знахідка_а_не_вето(self):
        """Корпус (т11:447): плащ поверх светра в холод носять масово. Гріє лише шар, чиє тепло певне."""
        вхід = self._день_і_пул(self.ТРЕНЧ, self.ТЕПЛЕ)
        слово = self._слово(*вхід)
        self.assertIn(self.ШАР, слово)
        self.assertNotIn(self.ПАЛЬТО, слово)
        for верх, приймає in (("светр", True), ("легший", False), ("без тепла", False)):
            with self.subTest(верх):
                self.assertIs(self._приймає(*вхід, верх, "тренч"), приймає)
        без_пальта = self._день_і_пул(self.ТРЕНЧ)[1]
        for верх, нестача in (("светр", []), ("легший", ["outerwear"])):
            номери = {р.ід: н for н, р in без_пальта.записи.items()}
            рядки = [{"н": номери[ід], "ід": ід} for ід in (верх, "тренч")]
            self.assertEqual([б["вид"] for б in без_пальта.виконання.нестача_на_картці(рядки, без_пальта.записи)
                              if б.get("вид") == "outerwear"], нестача)

    def test_у_мороз_слово_радить_тепле_пальто(self):
        день, добір = self._день_і_пул(self.ТРЕНЧ, self.ТЕПЛЕ, смуга="frost")
        слово = self._слово(день, добір)
        self.assertIn(self.ПАЛЬТО, слово)
        self.assertNotIn(self.ШАР, слово)
        self.assertTrue(self._приймає(день, добір, "пальто"))
        self.assertFalse(self._приймає(день, добір, "светр", "тренч"))

    def test_тренч_назвала_вона_або_теплого_нема_слово_радить_шар_під_ним(self):
        for назва, вхід in (("назвала", self._день_і_пул(self.ТРЕНЧ, self.ТЕПЛЕ, названа="тренч")),
                            ("теплого нема", self._день_і_пул(self.ТРЕНЧ))):
            with self.subTest(назва):
                слово = self._слово(*вхід)
                self.assertIn(self.ШАР, слово)
                self.assertNotIn(self.ПАЛЬТО, слово)
                self.assertTrue(self._приймає(*вхід, "светр", "тренч"))
