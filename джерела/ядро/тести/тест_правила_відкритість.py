"""K-KOH-10 (одна відкрита зона) у доборі: м'яка вісь `правила_речі.відкритість` і її ярус у пулі (`пул._М_ЯКИЙ`).
Без мовної моделі: Ситуація складена з полів, речі — рядки нового запису."""
import unittest

from ядро import під_день, пул
from ядро.поняття import Етап, Річ, Ситуація, Факт
from ядро.правила_речі import відкритість as в, М_ЯКІ
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.річ_таблиці import Крамниця
from ядро.тести.записи_проб import день_прохання, речі_проб, рядок_запису, річ_запису

ПРИЧИНА = "more_exposed_zones_than_the_day_allows"
ДЕНЬ = Етап(уривок="удень", частина_дня="day")
ВЕЧІР = Етап(уривок="ввечері", частина_дня="evening")
ОФІС = Етап(уривок="в офісі", частина_дня="evening", місце="office")


def _ситуація(*етапи, подія=None, **сказала):
    поля = {"етапи": етапи} if етапи else {}
    if подія:
        поля["подія"] = Факт(подія, "форма")
    for ім, значення in сказала.items():
        поля[ім] = значення
    return Ситуація(1, поля)


_МІСЦЕ = {"сукня": "place dress | kind dress", "верх": "place top | kind cami or bandeau", "низ": "place bottom | kind skirt"}


def _рядки(*відповіді, місце="сукня"):
    return " | ".join((_МІСЦЕ[місце], *відповіді))


def _річ(*відповіді, місце="сукня", **поля):
    return річ_запису(_рядки(*відповіді, місце=місце), **поля)


# Міні (ноги), глибокий виріз (декольте), відкриті плечі й відкрита спина — зони корпусу K-KOH-10.
НОГИ = "hem mid-thigh"
ДЕКОЛЬТЕ = "neckline shape V; lowest bust"
ПЛЕЧІ = "neckline shape off shoulder; lowest collarbones"
СПИНА = "back open to waist"


def _вирок(річ, ситуація, прохання=None):
    день = під_день.день(ситуація)
    return dict(в.ПРАВИЛА)["K-KOH-10"](річ, день if прохання is None else день_прохання(день, **прохання))


class Зони(unittest.TestCase):
    def test_зона_одиниця_а_не_річ_міні_і_виріз_дві_зони_на_одній_сукні(self):
        self.assertEqual(в.відкриті_зони(_річ(НОГИ, ДЕКОЛЬТЕ)), ("legs", "decollete"))

    def test_прозоре_відкриває_лише_зони_які_запис_називає(self):
        """Прозорі рукави сукні ще не відкривають ні ніг, ні декольте; не сказано, що видно, — як було: усе, що вкрито."""
        for видно, зони in (("shoulder", ("shoulders_back",)), ("bust / legs", ("legs", "decollete")),
                             ("?", ("legs", "decollete", "shoulders_back"))):
            with self.subTest(видно):
                self.assertEqual(в.відкриті_зони(_річ("see-through sheer", f"skin shown {видно}")), зони)

    def test_пори_дня_не_названо_межу_каже_умова(self):
        """K-KOH-10: ліміту нема, та день знає, що вдень він був би один; спорт і діловий день умови не мають."""
        for назва, ситуація, якби in (("прогулянка", _ситуація(подія="walk"), True), ("вечір", _ситуація(ВЕЧІР), False),
                                      ("робота", _ситуація(подія="work"), False), ("спорт", _ситуація(подія="sport"), False)):
            with self.subTest(назва):
                self.assertEqual(bool(в.факти_дня(ситуація, None).get("якби_вдень")), якби)

    def test_плечі_й_спина_одна_зона(self):
        self.assertEqual(в.відкриті_зони(_річ(ПЛЕЧІ, СПИНА)), ("shoulders_back",))
        self.assertEqual(в.відкриті_зони(_річ("back open to shoulder blades")), ("shoulders_back",))
        self.assertEqual(в.відкриті_зони(_річ("back open to shoulder blades / closed")), ())

    def test_довжина_трохи_вище_коліна_ще_не_міні(self):
        for край in ("above knee", "mid-thigh / above knee", "knee", "below knee", "floor", "?"):
            with self.subTest(край=край):
                self.assertEqual(в.відкриті_зони(_річ(f"hem {край}")), ())
        for край in ("mid-thigh", "widest hips / mid-thigh"):
            with self.subTest(край=край):
                self.assertEqual(в.відкриті_зони(_річ(f"hem {край}")), ("legs",))

    def test_край_верху_ніг_не_відкриває(self):
        self.assertEqual(в.відкриті_зони(_річ("hem widest hips", місце="верх")), ())

    def test_виріз_що_не_сягає_грудей_декольте_не_відкриває(self):
        for низ in ("collarbones", "upper chest", "upper chest / bust", "?"):
            with self.subTest(низ=низ):
                self.assertEqual(в.відкриті_зони(_річ(f"neckline shape V; lowest {низ}")), ())

    def test_бретелі_й_одне_плече_відкривають_плечі_а_край_без_рукава_ні(self):
        for відповідь, зони in (("sleeve straps", ("shoulders_back",)), ("sleeve sleeveless", ()),
                                ("sleeve straps / sleeveless", ()), ("sleeve cap", ()),
                                ("neckline shape one shoulder; lowest upper chest", ("shoulders_back",)),
                                ("neckline shape halter; lowest collarbones", ("shoulders_back",))):
            with self.subTest(відповідь=відповідь):
                self.assertEqual(в.відкриті_зони(_річ(відповідь)), зони)

    def test_запис_що_мовчить_зони_не_додає(self):
        self.assertEqual(в.відкриті_зони(_річ()), ())
        self.assertIsNone(_вирок(Річ("р", "сукня"), _ситуація(ДЕНЬ)))

    def test_комплект_рахує_зони_речей_разом_а_верхній_шар_ні(self):
        def комплект(*речі):
            return річ_запису("\n+\n".join(("place set | kind matching set", *речі)))

        шорти, топ = "place bottom | kind shorts | hem mid-thigh", _рядки(ДЕКОЛЬТЕ, місце="верх")
        self.assertEqual(в.відкриті_зони(комплект(топ, шорти)), ("legs", "decollete"))
        жакет = f"place outer layer | kind blazer | {ДЕКОЛЬТЕ}"
        self.assertEqual(в.відкриті_зони(комплект(жакет, шорти)), ("legs",))


class ПрозореЙПроріз(unittest.TestCase):
    """Прозора тканина й проріз відкривають зони (#7023)."""

    РОБОТА = Етап(уривок="в офісі", частина_дня="day", місце="office")

    def _верх(self, *відповіді, **поля):
        return _річ("neckline shape комір; lowest neck", "sleeve wrist", *відповіді, місце="верх", **поля)

    def test_прозорий_верх_відкриває_дві_зони_офіс_ні_вечір_так(self):
        гольф = self._верх("see-through sheer")
        self.assertEqual(в.відкриті_зони(гольф), ("decollete", "shoulders_back"))
        self.assertEqual(_вирок(гольф, _ситуація(self.РОБОТА, подія="work"))[:2], (НЕ, ПРИЧИНА))
        self.assertEqual(_вирок(гольф, _ситуація(ВЕЧІР, подія="date"))[0], ТАК)

    def test_трохи_прозоре_підкладка_й_незнана_прозорість_зони_не_відкривають(self):
        for відповідь in ("see-through slightly", "see-through slightly / sheer", "see-through ?",
                          "see-through sheer\nmaterial вид тканина; where inside"):
            with self.subTest(відповідь=відповідь):
                self.assertEqual(в.відкриті_зони(self._верх(відповідь)), ())

    def test_підкладка_зі_слів_крамниці_закриває(self):
        for підкладка, зон in (("full", 0), ("partial", 0), ("none", 2), (None, 2)):
            with self.subTest(підкладка=підкладка):
                річ = self._верх("see-through sheer", дані_крамниці=Крамниця(підкладка=підкладка))
                self.assertEqual(len(в.відкриті_зони(річ)), зон)

    def test_прозора_сукня_відкриває_всі_три_а_спідниця_одну(self):
        сукня, спідниця = (_річ("see-through sheer", місце=м) for м in ("сукня", "низ"))
        self.assertEqual(в.відкриті_зони(сукня), ("legs", "decollete", "shoulders_back"))
        self.assertEqual(_вирок(сукня, _ситуація(ВЕЧІР, подія="date"))[:2], (НЕ, ПРИЧИНА))
        self.assertEqual(в.відкриті_зони(спідниця), ("legs",))
        self.assertEqual(_вирок(спідниця, _ситуація(self.РОБОТА, подія="work"))[0], ТАК)

    def test_проріз_відкриває_зону_на_якій_він_є(self):
        for де, зони in (("bust", ("decollete",)), ("shoulder", ("shoulders_back",)), ("back", ("shoulders_back",)),
                         ("bust / back", ("decollete", "shoulders_back")), ("belly", ()), ("sides", ()), ("arms", ()),
                         ("legs", ()), ("no", ())):
            with self.subTest(де=де):
                self.assertEqual(в.відкриті_зони(self._верх(f"skin shown {де}")), зони)

    def test_речі_проби(self):
        """Записи за фото: прозорий светр із сіткою на плечах і грудях; топ на бретелях із вирізом до грудей."""
        речі = речі_проб()
        for ід in ("ж-04448@likeangel.com.ua", "ж-03928@likeangel.com.ua"):
            with self.subTest(ід=ід):
                self.assertEqual(в.відкриті_зони(речі[ід]), ("decollete", "shoulders_back"))
                self.assertEqual(_вирок(речі[ід], _ситуація(self.РОБОТА, подія="work"))[:2], (НЕ, ПРИЧИНА))

    def test_прозоре_яке_вона_попросила_зон_не_додає(self):
        self.assertEqual(_вирок(self._верх("see-through sheer"), _ситуація(ДЕНЬ), {"see-through": ["sheer"]}), (ТАК, None))


class День(unittest.TestCase):
    """Ліміт зон дня: день і діловий контекст — одна, вечір — дві."""

    def test_міні_з_вирізом_в_офісі_удень_м_яке_не(self):
        річ = _річ(НОГИ, ДЕКОЛЬТЕ)
        для = _ситуація(Етап(уривок="в офісі", частина_дня="day", місце="office"), подія="work")
        self.assertEqual(_вирок(річ, для), (НЕ, ПРИЧИНА, {"zones": ["legs", "decollete"], "allowed": 1}))

    def test_те_саме_ввечері_проходить(self):
        self.assertEqual(_вирок(_річ(НОГИ, ДЕКОЛЬТЕ), _ситуація(ВЕЧІР, подія="date")), (ТАК, None))

    def test_діловий_контекст_тримає_ліміт_один_і_ввечері(self):
        self.assertEqual(_вирок(_річ(НОГИ, ДЕКОЛЬТЕ), _ситуація(ОФІС, подія="work"))[:2], (НЕ, ПРИЧИНА))
        self.assertEqual(_вирок(_річ(НОГИ, ДЕКОЛЬТЕ), _ситуація(ОФІС))[:2], (НЕ, ПРИЧИНА))

    def test_три_зони_ввечері_більше_за_дві(self):
        вирок = _вирок(_річ(НОГИ, ДЕКОЛЬТЕ, СПИНА), _ситуація(ВЕЧІР, подія="date"))
        self.assertEqual(вирок, (НЕ, ПРИЧИНА, {"zones": ["legs", "decollete", "shoulders_back"], "allowed": 2}))

    def test_одна_зона_проходить_будь_коли(self):
        for етап in (ДЕНЬ, ВЕЧІР):
            with self.subTest(етап=етап.частина_дня):
                self.assertEqual(_вирок(_річ(НОГИ), _ситуація(етап)), (ТАК, None))

    def test_кілька_етапів_судяться_за_найсуворішим(self):
        self.assertEqual(_вирок(_річ(НОГИ, ДЕКОЛЬТЕ), _ситуація(ДЕНЬ, ВЕЧІР))[:2], (НЕ, ПРИЧИНА))

    def test_частини_дня_нема_і_нагода_не_ділова_правило_мовчить(self):
        for для in (_ситуація(), _ситуація(подія="date"), _ситуація(Етап(уривок="десь"), подія="everyday")):
            with self.subTest(для=для):
                self.assertIsNone(_вирок(_річ(НОГИ, ДЕКОЛЬТЕ), для))

    def test_межі_корпусу_спорт_пляж_і_вечірній_дрес_код_правило_не_вмикають(self):
        річ = _річ(НОГИ, ДЕКОЛЬТЕ)
        self.assertIsNone(_вирок(річ, _ситуація(Етап(уривок="зал", частина_дня="day", місце="sport"))))
        self.assertIsNone(_вирок(річ, _ситуація(ДЕНЬ, подія="sport")))
        self.assertIsNone(_вирок(річ, _ситуація(Етап(уривок="пляж", частина_дня="day", місце="beach"))))
        self.assertIsNone(_вирок(річ, _ситуація(ДЕНЬ, письмовий_код=Факт("black_tie", "форма"))))

    def test_код_який_сам_нічого_не_відкриває_ліміту_не_знімає(self):
        річ = _річ(НОГИ, ДЕКОЛЬТЕ)
        for код, етап, проходить in (("cocktail", ДЕНЬ, False), ("cocktail", ВЕЧІР, True), ("smart_casual", ДЕНЬ, False),
                                     ("business_formal", ВЕЧІР, False)):
            with self.subTest(код=код, етап=етап.частина_дня):
                вирок = _вирок(річ, _ситуація(етап, письмовий_код=Факт(код, "форма")))
                self.assertEqual(вирок[0] == ТАК, проходить)

    def test_названа_нею_річ_і_відкрита_нею_зона_правило_пропускає(self):
        річ = _річ(НОГИ, ДЕКОЛЬТЕ)
        for прохання in ({}, {"hem": ["mid-thigh"]}, {"neckline.lowest": ["bust", "waist"]}):
            with self.subTest(прохання=прохання):
                self.assertEqual(_вирок(річ, _ситуація(ДЕНЬ), прохання), (ТАК, None))
        self.assertEqual(_вирок(річ, _ситуація(ДЕНЬ), {"kind": ["dress"]})[:2], (НЕ, ПРИЧИНА))

    def test_не_сукня_верх_без_низу_ліміт_не_порушує(self):
        самий_верх = _річ(ДЕКОЛЬТЕ, СПИНА, місце="верх")
        self.assertEqual(_вирок(самий_верх, _ситуація(ДЕНЬ))[:2], (НЕ, ПРИЧИНА))  # декольте + спина = дві зони
        self.assertEqual(_вирок(річ_запису("place bag | kind bag"), _ситуація(ДЕНЬ)), None)


class Ярус(unittest.TestCase):
    """Річ, що порушує м'яку вісь, іде в пул нижче за «запис мовчить» і лише до підлоги місця."""

    def test_вісь_м_яка_і_стоїть_у_осях_дня(self):
        self.assertIn("K-KOH-10", М_ЯКІ)
        self.assertIn("K-KOH-10", dict(під_день.ОСІ))

    def test_вирок_несе_м_яке_не_й_не_знімає_речі(self):
        вирок = під_день.судити(_річ(НОГИ, ДЕКОЛЬТЕ),
                                під_день.день(_ситуація(Етап(уривок="у кав'ярні", частина_дня="day", місце="cafe"))))
        self.assertEqual((вирок.вирок, вирок.м_які), (ТАК, (("K-KOH-10", ПРИЧИНА),)))

    def test_м_яке_не_гірше_за_запис_що_мовчить(self):
        мовчить = _річ()
        порушує = _річ(НОГИ, ДЕКОЛЬТЕ)
        день = під_день.день(_ситуація(Етап(уривок="в офісі", частина_дня="day", місце="office")))
        мовчить_вирок = під_день.судити(мовчить, день)
        self.assertEqual(мовчить_вирок.м_які, ())
        self.assertTrue(під_день.судити(порушує, день).м_які)
        self.assertLess(пул._МОВЧИТЬ, пул._М_ЯКИЙ)  # ярус пулу: м'яке «не» нижче за «запис мовчить»

    def test_знання_не_пише_заяву_про_м_яку_вісь(self):
        from ядро.знання import ПРАВИЛА_ДНЯ

        self.assertNotIn("K-KOH-10", ПРАВИЛА_ДНЯ)

    def test_місце_бере_порушницю_лише_до_підлоги(self):
        """20 речей без порушення — порушниця лишається поза пулом місця; менше за підлогу — її бере ярус «м'яко»."""
        ситуація = _ситуація(Етап(уривок="в офісі", частина_дня="day", місце="office"), подія="work")
        порушниці = [рядок_запису(f"п-{і}", _рядки(НОГИ, ДЕКОЛЬТЕ)) for і in range(5)]
        для_всіх = [рядок_запису(f"в-{і}", _рядки("hem knee")) for і in range(пул._ПІДЛОГА)]
        з_надлишком = пул.зібрати(ситуація, 1, 17, порушниці + для_всіх)
        мало = пул.зібрати(ситуація, 1, 17, порушниці + для_всіх[:3])
        self.assertEqual({р["ід"] for р in з_надлишком.відкинуто if р["межа"] == "K-KOH-10"},
                         {р["id"] for р in порушниці})
        self.assertEqual([р["ід"] for р in мало.відкинуто if р["межа"] == "K-KOH-10"], [])


if __name__ == "__main__":
    unittest.main()
