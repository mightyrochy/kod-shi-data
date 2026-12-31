"""Запрошення про те, що в її дні міняє образ (#6765): умова теми, поле сонця етапу, подані теми. Без моделі."""
import json
from unittest import TestCase

from ядро import запит, ситуація, теми_поради
from ядро.поняття import НЕВІДОМО, Етап, Факт
from ядро.тести.ситуації import _в, прогнати

ЛІТО, ЗИМА = "2026-07-10", "2026-12-22"
ВАЖЛИВЕ = "what_matters_to_her_that_day_and_what_she_will_not_wear"


def день(*етапи, **факти):
    """День із фактами її слів: `подія="work"` чи готовий `Факт`."""
    сказала = {п: в if isinstance(в, Факт) else Факт(в, "її_слова", "слово") for п, в in факти.items()}
    return ситуація.скласти(1, {**сказала, **({"етапи": етапи} if етапи else {})}, ЛІТО)


def етап(місце=НЕВІДОМО, **ще):
    return Етап("слово", місце=місце, **ще)


def діють(с):
    """Теми, про які модель може запросити без жодної умови від неї."""
    return [т for т in теми_поради.теми(с) if isinstance(т, str)]


ПРОГУЛЯНКА = етап("walk", надворі=True)
# тема → (дні, де вона діє; дні, де її нема)
ТАБЛИЦЯ = {
    "direct_sun_or_shade": (
        [день(ПРОГУЛЯНКА, смуга_погоди="hot"), день(етап("cafe", надворі=True, частина_дня="day"), смуга_погоди="warm")],
        [день(ПРОГУЛЯНКА, смуга_погоди="cool"), день(етап("office", надворі=False), смуга_погоди="hot"),
         день(етап("walk", надворі=True, частина_дня="evening"), смуга_погоди="hot"),
         # надворі ввечері, а вдень у приміщенні — сонця нема на жодному етапі
         день(етап("office", надворі=False, частина_дня="day"), етап("walk", надворі=True, частина_дня="night"),
              смуга_погоди="hot"),
         день(етап("walk", надворі=True, сонце="shade"), смуга_погоди="hot")]),
    "dancing": (
        [день(подія="wedding_guest"), день(подія="celebration"), день(етап("club")), день(етап("house_party"))],
        [день(подія="work"), день(етап("cafe"), подія="date"), день(подія="wedding_guest", рух="dance")]),
    "hours_on_her_feet_and_the_ground": (
        [день(подія="work"), день(подія="walk"), день(подія="formal_event")],
        [день(подія="home"), день(подія="work", рух="sit"), день(подія="work", тривалість=8),
         день(подія="walk", пішки_хв=20), день(подія="walk", поверхня="ice")]),
    "invitation_wording_or_requested_colours": (
        [день(подія="wedding_guest"), день(подія="wedding_guest", роль="guest"), день(подія="formal_event")],
        [день(подія="wedding_guest", роль="main_person"), день(подія="date"),
         день(подія="wedding_guest", письмовий_код="cocktail")]),
    "day_or_evening": (
        [день(подія="formal_event"), день(етап("restaurant_casual"), подія="date")],
        [день(подія="work"), день(етап("restaurant_casual", частина_дня="evening"), подія="date")]),
    "how_long_outdoors_in_the_frost": (
        [день(ПРОГУЛЯНКА, смуга_погоди="frost"), день(ПРОГУЛЯНКА, смуга_погоди="deep_frost", рух="walk")],
        [день(ПРОГУЛЯНКА, смуга_погоди="cold"), день(етап("office", надворі=False), смуга_погоди="frost"),
         день(ПРОГУЛЯНКА, смуга_погоди="frost", тривалість=2), день(ПРОГУЛЯНКА, смуга_погоди="frost", пішки_хв=20)]),
}


class Теми(TestCase):
    def test_кожна_тема_лише_за_своєю_умовою_і_раз(self):
        self.assertEqual(set(ТАБЛИЦЯ), {т.код for т in теми_поради.ТЕМИ if not т.щодня})
        for тема, (є, нема) in ТАБЛИЦЯ.items():
            for н, с in enumerate(є):
                with self.subTest(тема, є=н):
                    # серед умов, що ще не відомі, лишаються лише ті, які справджуються й без її слова
                    подане = [т for т in теми_поради.теми(с) if тема in (т, т["topic"] if isinstance(т, dict) else т)]
                    self.assertEqual(len(подане), 1)
                    self.assertTrue(isinstance(подане[0], str)
                                    or all("unknown" in коди for коди in подане[0]["when"].values()))
                    вже = ситуація.replace(с, запропоновано=(тема,))
                    self.assertNotIn(тема, json.dumps(теми_поради.теми(вже)))
            for н, с in enumerate(нема):
                with self.subTest(тема, нема=н):
                    self.assertNotIn(тема, json.dumps(теми_поради.теми(с)))

    def test_погода_й_важливе_щодня_і_в_порядку_ваги(self):
        """K-IO-01, K-PER-00: погоду й «що важливо, чого не вдягне» питають і тоді, коли день має конкретнішу тему.
        Було: загальні теми йшли, лише коли конкретної нема, — погоди не питали у 32 випадках із 57."""
        self.assertEqual(діють(день(подія="work")), ["weather", ВАЖЛИВЕ, "hours_on_her_feet_and_the_ground"])
        self.assertEqual(діють(день(подія="home")), [ВАЖЛИВЕ])
        без_дороги = день(етап("office", надворі=False), подія="work", пішки_хв=0)
        self.assertNotIn("weather", діють(без_дороги))
        self.assertEqual(діють(день(етап("home"), етап("cafe"), подія="home")), ["weather", ВАЖЛИВЕ])
        self.assertEqual(діють(ситуація.порожня(ЗИМА)), ["occasion", "weather", ВАЖЛИВЕ])
        self.assertNotIn("weather", діють(день(подія="work", смуга_погоди="cold")))

    def test_важливе_питають_доки_бракує_мети_чи_меж(self):
        відмови, мета = Факт((), "її_слова", "без обмежень"), {"мета_важливо": ("comfort",)}
        for назва, факти, є in (("нічого", {}, True), ("лише відмови", {"відмови": відмови}, True), ("лише мета", мета, True),
                                ("і мета, і відмови", {"відмови": відмови, **мета}, False)):
            with self.subTest(назва):
                self.assertEqual(ВАЖЛИВЕ in діють(день(подія="home", **факти)), є)

    def test_запит_пропускає_вже_сказану_частину_питання(self):
        def тема(**поля):
            return теми_поради.для_моделі(день(подія="home", **поля))[0]["topic"]

        self.assertEqual(тема(мета_важливо=("comfort",)), "what_she_will_not_wear")
        self.assertEqual(тема(відмови=Факт((), "її_слова", "без обмежень")), "what_matters_to_her_that_day")

    def test_чоловіка_про_клуб_питаємо_про_враження_а_не_про_тіло(self):
        import слова_про_нього

        def отримати(стать, **поля):
            с = день(етап("club"), подія="celebration", смуга_погоди="warm", **поля)
            зап = запит.запит_голосу(с, [{"хто": "вона", "текст": "Іду в клуб"}], стать=стать)
            модель = слова_про_нього.запит("розмова", зап.модель) if стать == "man" else зап.модель
            тіло = json.loads(модель["messages"][0]["content"])
            return тіло["still_unknown"], next(р for р in тіло["task"]["rules"] if "still_unknown" in р)

        вона, запрошення = отримати("woman")
        self.assertEqual(вона[0], {"topic": ВАЖЛИВЕ, "for": "what the look brings out, what is left out"})
        self.assertIn("ask about it, one question a turn: with neither occasion nor place, where she is going", запрошення)
        він, запрошення = отримати("man")
        self.assertEqual(він[0]["topic"], "how_he_wants_to_look_and_what_he_will_not_wear")
        self.assertIn("relaxed, polished or noticeable", він[0]["for"])
        self.assertIn("ask about it, one question a turn: with neither occasion nor place, where he is going", запрошення)
        self.assertIn("never ask what to reveal", він[0]["for"])
        self.assertIn("dancing", [т["topic"] for т in він])
        self.assertEqual(отримати("man", мета_важливо=("comfort",))[0][0]["topic"], "what_he_will_not_wear")
        self.assertEqual(отримати("man", відмови=Факт((), "її_слова", "нічого"))[0][0]["topic"], "how_he_wants_to_look")
        усі = json.dumps(слова_про_нього.тіло({"still_unknown": теми_поради.для_моделі(ситуація.порожня(ЛІТО))}))
        self.assertIn("help him choose", запрошення)
        for слово in ("_her_", "she ", "_she_", "heels", "skirt", "brings out"):
            self.assertNotIn(слово, усі)

    def test_нема_питання_без_поля_відповіді(self):
        with self.assertRaises(ValueError):
            теми_поради.Тема("carrying_or_leading", "bag, free hands", ())

    def test_щоденна_забирає_лише_себе(self):
        """Після питання про погоду лишається питання про важливе, а після нього — одне про сам день."""
        с, черга = день(подія="celebration"), []
        while дано := теми_поради.подані(с, с):
            черга.append(дано)
            с = ситуація.replace(с, запропоновано=(*(с.запропоновано or ()), *дано))
        self.assertEqual(черга[:2], [("weather",), (ВАЖЛИВЕ,)])
        self.assertEqual(len(черга), 3)
        self.assertIn("dancing", черга[2])
        # письмовий код весілля задає рівень усього образу, тож він перед її метою
        гостя = ситуація.replace(день(подія="wedding_guest"), запропоновано=("weather",))
        self.assertEqual(теми_поради.подані(гостя, гостя)[0], "invitation_wording_or_requested_colours")

    def test_запит_каже_що_змінить_відповідь(self):
        for т in теми_поради.для_моделі(день(подія="wedding_guest")):
            self.assertTrue(т["for"], т["topic"])

    def test_порядок_за_вагою_відповіді(self):
        весілля = [т["topic"] if isinstance(т, dict) else т for т in теми_поради.теми(день(подія="wedding_guest"))]
        self.assertEqual([т for т in весілля if т in ("dancing", "day_or_evening", "hours_on_her_feet_and_the_ground")
                          or т.startswith("invitation")],
                         ["invitation_wording_or_requested_colours", "dancing", "day_or_evening",
                          "hours_on_her_feet_and_the_ground"])


def хід(тексти, до=None, **записи):
    с, збій, запити = прогнати([{"хто": "вона", "текст": т} for т in тексти], [{"текст": _в(**записи)}], до, ЛІТО)
    assert збій is None, збій
    день = до or ситуація.порожня(ЛІТО)
    return с, json.loads(запит.запит_голосу(день, [{"хто": "вона", "текст": т} for т in тексти]).модель["messages"][0]["content"])


СКАЗАЛА = "завтра плюс тридцять, гуляю центром"
ЦЕНТР = {"place": "walk", "outdoors": True, "quote": "гуляю центром"}
СПЕКА = {"weather_band": {"value": "hot", "quote": "плюс тридцять"}}


class Сонце(TestCase):
    def test_тема_першої_репліки_йде_з_умовою_а_після_ходу_вже_подана(self):
        с, тіло = хід([СКАЗАЛА], facts=СПЕКА, stages=[ЦЕНТР])
        # день ще не записано: умову теми модель звіряє сама
        self.assertIn({"topic": "direct_sun_or_shade", "for": "dark tight items",
                       "when": {"weather_band": ["warm", "hot"], "outdoors": [True],
                                "part_of_day": ["morning", "day", "unknown"]}}, тіло["still_unknown"])
        # погоду сказано, тож першим іде питання про важливе; сонце лишається наступному ходу
        self.assertEqual(с.запропоновано, (ВАЖЛИВЕ,))
        с, _ = хід([СКАЗАЛА, "без різниці"], с)
        self.assertIn("direct_sun_or_shade", с.запропоновано)
        self.assertNotIn("dancing", с.запропоновано)
        _, далі = хід([СКАЗАЛА, "без різниці", "дякую"], с)
        self.assertNotIn("direct_sun_or_shade", json.dumps(далі["still_unknown"]))

    def test_доки_нема_нагоди_решта_тем_не_згоряє(self):
        с, _ = хід(["привіт"])
        self.assertIsNone(с.запропоновано)
        self.assertEqual(теми_поради.теми(с)[0], "occasion")

    def _у_тіні(self):
        с, _ = хід([СКАЗАЛА], facts=СПЕКА, stages=[ЦЕНТР])
        return хід([СКАЗАЛА, "здебільшого в тіні"], с,
                   stages=[{"place": "walk", "outdoors": True, "sun": "shade", "words": [4, 5, 6, 7, 8]}])[0]

    def test_відповідь_на_картці_й_у_стилістки(self):
        from ядро import запит

        с = self._у_тіні()
        рядок, = [р for р in ситуація.картка_сценарію(с, [])["рядки"] if р["поле"] == "сонце"]
        self.assertEqual((рядок["значення"], рядок["джерело"], рядок["уривок"]),
                         ("shade", "її_слова", с.сказала["етапи"][0].уривок))
        self.assertEqual(запит._день(с)["stages"][0]["sun"], "shade")
        self.assertEqual(ситуація.з_json(json.loads(json.dumps(с.в_json()))).сказала["етапи"], с.сказала["етапи"])

    def test_прибране_рукою_старе_слово_не_вертає(self):
        с = ситуація.правка(self._у_тіні(), "сонце", None, ЛІТО)
        етап_, = с.сказала["етапи"]
        self.assertEqual((етап_.сонце, етап_.місце, етап_.рукою), (НЕВІДОМО, "walk", ("сонце",)))
        тексти = [СКАЗАЛА, "здебільшого в тіні", "дякую"]
        старе, тіло = хід(тексти, с, stages=[{**ЦЕНТР, "sun": "shade"}])
        self.assertEqual(старе.сказала["етапи"][0].сонце, НЕВІДОМО)
        self.assertEqual(тіло["situation_so_far"]["stages"][0]["by_hand"], ["sun"])
        нове, _ = хід([*тексти, "ні, буду на сонці"], старе,
                      stages=[{**ЦЕНТР, "sun": "direct_sun", "quote": "буду на сонці"}])
        self.assertEqual(нове.сказала["етапи"][0].сонце, "direct_sun")

    def test_сонце_на_картці_з_того_етапу_про_який_сказано(self):
        с = день(етап("walk", надворі=True, сонце="direct_sun"), етап("restaurant_casual", надворі=False))
        рядки = {р["поле"]: р["значення"] for р in ситуація.картка_сценарію(с, [])["рядки"]}
        self.assertEqual((рядки["місце"], рядки["сонце"]), ("restaurant_casual", "direct_sun"))
        без = ситуація.правка(с, "сонце", None, ЛІТО)
        self.assertEqual([е.сонце for е in без.сказала["етапи"]], [НЕВІДОМО, НЕВІДОМО])
        # місце змінено рукою — сонце того місця з ним іде
        інше = ситуація.правка(день(етап("park", надворі=True, сонце="shade")), "місце", "cafe", ЛІТО)
        self.assertEqual(інше.сказала["етапи"][0].сонце, НЕВІДОМО)
