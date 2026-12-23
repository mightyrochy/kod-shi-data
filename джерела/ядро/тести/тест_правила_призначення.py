"""K-PUR-01: вузьке призначення речі проти її дня — м'яка вісь `K-PUR-01` і межа `K-PUR-02` (`правила_речі.призначення`).
Без мовної моделі: Ситуація складена з полів, речі — записи з відповіддю «призначення»."""
import unittest

from ядро import під_день, пул
from ядро.поняття import Етап, Річ, Ситуація, Факт
from ядро.правила_речі import призначення as п, М_ЯКІ
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.тести.записи_проб import день_прохання, рядок_запису, річ_запису

ПРИЧИНА = "narrow_purpose_off_the_occasion"
СОН = "sleepwear_off_home"
РОБОТА = Етап(уривок="в офісі", частина_дня="day", місце="office", подія="work")


def _ситуація(*етапи, подія=None, **сказала):
    поля = {"етапи": етапи} if етапи else {}
    if подія:
        поля["подія"] = Факт(подія, "форма")
    поля.update(сказала)
    return Ситуація(1, поля)


# Дім каже рівень: окремого слова «призначення» для нього нема.
_СЛОВА = {"sport": "purpose workout", "resort": "purpose beach and water", "sleep": "purpose sleep",
          "home": "purpose ordinary | dressiness home", "звичайне": "purpose ordinary"}


def _рядки(призначення):
    return "place top | kind cami or bandeau | " + _СЛОВА.get(призначення, f"purpose {призначення}")


def _річ(призначення="?"):
    return річ_запису(_рядки(призначення))


def _вирок(річ, ситуація, код="K-PUR-01", прохання=None):
    день = під_день.день(ситуація)
    return dict(п.ПРАВИЛА)[код](річ, день if прохання is None else день_прохання(день, **прохання))


class Мапа(unittest.TestCase):
    def test_мапа_дана_даними_і_позначена_нашою(self):
        self.assertIn("НАША мапа, не з корпусу", п.МАПА["_опис"])
        self.assertEqual(п.МАПА["нагоди"]["sport"], ["sport"])
        self.assertEqual(sorted(п.МАПА["нагоди"]["home"]), ["home", "sleep"])
        self.assertEqual(п.МАПА["нагоди"]["travel"], ["resort"])

    def test_вісь_м_яка_а_сон_межа(self):
        self.assertIn("K-PUR-01", М_ЯКІ)
        self.assertNotIn("K-PUR-02", М_ЯКІ)
        self.assertIn("K-PUR-01", dict(під_день.ОСІ))


class Вузька(unittest.TestCase):
    def test_спортивна_річ_підходить_лише_нагоді_спорт(self):
        річ = _річ("sport")
        self.assertEqual(_вирок(річ, _ситуація(подія="sport")), (ТАК, None))
        self.assertEqual(_вирок(річ, _ситуація(РОБОТА)), (НЕ, ПРИЧИНА, {"purpose": ["sport"]}))
        self.assertEqual(_вирок(річ, _ситуація(подія="travel"))[:2], (НЕ, ПРИЧИНА))

    def test_пляжна_річ_підходить_подорожі_й_прогулянці(self):
        річ = _річ("resort")
        self.assertEqual(_вирок(річ, _ситуація(подія="travel")), (ТАК, None))
        for подія in ("work", "date", "everyday", "sport", "walk"):
            with self.subTest(подія=подія):
                self.assertEqual(_вирок(річ, _ситуація(подія=подія))[:2], (НЕ, ПРИЧИНА))

    def test_домашня_річ_підходить_лише_home(self):
        річ = _річ("home")
        self.assertEqual(_вирок(річ, _ситуація(подія="home")), (ТАК, None))
        self.assertEqual(_вирок(річ, _ситуація(РОБОТА))[:2], (НЕ, ПРИЧИНА))

    def test_місце_етапу_теж_називає_призначення(self):
        self.assertEqual(_вирок(_річ("sport"), _ситуація(Етап(уривок="зал", місце="sport"))), (ТАК, None))

    def test_річ_що_підходить_хоч_одному_етапу_проходить(self):
        день = _ситуація(РОБОТА, Етап(уривок="потім в зал", місце="sport"))
        self.assertEqual(_вирок(_річ("sport"), день), (ТАК, None))

    def test_кілька_призначень_достатньо_одного_збігу(self):
        self.assertEqual(_вирок(_річ("workout / beach and water"), _ситуація(подія="sport")), (ТАК, None))
        self.assertEqual(_вирок(_річ("workout / beach and water"), _ситуація(подія="travel")), (ТАК, None))

    def test_не_вузька_річ_правило_не_чіпає(self):
        """«Звичайне / тренування» — обидва слова правдиві, і річ не вузька; дім — лише «домашнє» й нічого вище."""
        for рядки in ("purpose ordinary", "purpose ordinary / beach and water", "purpose workout / ordinary",
                      "purpose ordinary | dressiness home / everyday", "purpose ordinary | dressiness everyday",
                      "purpose ordinary / sleep | dressiness home"):
            with self.subTest(рядки=рядки):
                self.assertIsNone(_вирок(річ_запису("place top | kind cami or bandeau | " + рядки), _ситуація(РОБОТА)))

    def test_дня_чи_запису_нема_правило_мовчить(self):
        self.assertIsNone(_вирок(_річ("sport"), _ситуація()))
        self.assertIsNone(_вирок(_річ("sport"), _ситуація(Етап(уривок="десь"))))
        self.assertIsNone(_вирок(_річ(), _ситуація(РОБОТА)))
        self.assertIsNone(_вирок(Річ("р", "верх"), _ситуація(РОБОТА)))

    def test_названа_нею_річ_правило_пропускає(self):
        for прохання in ({}, {"purpose": ["beach and water"]}):
            self.assertEqual(_вирок(_річ("resort"), _ситуація(РОБОТА), прохання=прохання), (ТАК, None))
        self.assertEqual(_вирок(_річ("resort"), _ситуація(РОБОТА), прохання={"kind": ["cami or bandeau"]})[:2], (НЕ, ПРИЧИНА))
        self.assertEqual(_вирок(_річ("home"), _ситуація(РОБОТА), прохання={"dressiness": ["home"]}), (ТАК, None))


class Сон(unittest.TestCase):
    def test_річ_для_сну_поза_домом_межа_а_м_яке_правило_мовчить(self):
        річ = _річ("sleep")
        self.assertEqual(_вирок(річ, _ситуація(РОБОТА), "K-PUR-02"), (НЕ, СОН, {"purpose": ["sleep"]}))
        self.assertIsNone(_вирок(річ, _ситуація(РОБОТА), "K-PUR-01"))

    def test_у_домі_сон_проходить(self):
        річ = _річ("sleep")
        self.assertEqual(_вирок(річ, _ситуація(подія="home"), "K-PUR-02"), (ТАК, None))

    def test_домашня_без_сну_поза_домом_лише_м_яке(self):
        річ = _річ("home")
        self.assertIsNone(_вирок(річ, _ситуація(РОБОТА), "K-PUR-02"))
        self.assertEqual(_вирок(річ, _ситуація(РОБОТА))[:2], (НЕ, ПРИЧИНА))

    def test_сон_названа_нею_річ_проходить(self):
        self.assertEqual(_вирок(_річ("sleep"), _ситуація(РОБОТА), "K-PUR-02", {}), (ТАК, None))


КУПАЛЬНИК = "place swimwear | kind one-piece swimsuit | purpose beach and water"


def _купальник(призначення="beach and water"):
    # Вид доповнення каталог ще читає старим кодом (`види_доповнень.види_речі`).
    return річ_запису(f"place swimwear | kind one-piece swimsuit | purpose {призначення}",
                      код={"kind": Факт("swimsuit", "фото")}, url="https://x.ua/k")


def _погода(смуга, *етапи, подія=None):
    return _ситуація(*етапи, подія=подія, смуга_погоди=Факт(смуга, "форма"))


ПЛЯЖ = Етап(уривок="на пляжі", місце="beach")
ПЕРЕЛІТ = Етап(уривок="летимо", місце="flight")
ПРОГУЛЯНКА = Етап(уривок="гуляю", місце="walk", подія="walk")


class Прогулянка(unittest.TestCase):
    def test_пляжного_не_називає_ні_нагодою_ні_місцем(self):
        for день in (_погода("hot", ПРОГУЛЯНКА), _погода("hot", подія="walk")):
            self.assertEqual(_вирок(_річ("resort"), день)[:2], (НЕ, ПРИЧИНА))

    def test_літня_не_вузька_річ_проходить(self):
        self.assertIsNone(_вирок(_річ("beach and water / ordinary"), _погода("hot", ПРОГУЛЯНКА)))


class Купальник(unittest.TestCase):
    ПОЗА = ("K-PUR-04", "swimwear_off_beach")

    def test_поза_пляжем_і_подорожжю_ні_а_не_ярус(self):
        for призначення in ("beach and water", "workout", "beach and water / ordinary"):
            for ситуація in (_погода("hot", ПРОГУЛЯНКА), _ситуація(РОБОТА), _ситуація()):
                with self.subTest(призначення=призначення, ситуація=ситуація):
                    в = під_день.судити(_купальник(призначення), під_день.день(ситуація))
                    self.assertEqual((в.вирок, в.правило, в.причина), (НЕ, *self.ПОЗА))

    def test_на_пляж_і_в_подорож_проходить(self):
        for ситуація in (_погода("hot", ПЛЯЖ), _погода("cool", ПЛЯЖ), _погода("hot", подія="travel"),
                         _погода("frost", ПЕРЕЛІТ)):
            self.assertEqual(_вирок(_купальник(), ситуація, "K-PUR-04"), (ТАК, None))

    def test_на_її_прохання_в_будь_який_день(self):
        for прохання in ({}, {"place": ["swimwear"]}, {"kind": ["one-piece swimsuit"]}):
            for код in ("K-PUR-04", "K-PUR-01"):
                self.assertEqual(_вирок(_купальник(), _ситуація(РОБОТА), код, прохання), (ТАК, None))

    def test_пляжна_накидка_не_купальник(self):
        накидка = річ_запису("place swimwear | kind beach cover-up | purpose beach and water")
        self.assertIsNone(_вирок(накидка, _ситуація(РОБОТА), "K-PUR-04"))
        self.assertEqual(_вирок(накидка, _ситуація(РОБОТА))[:2], (НЕ, ПРИЧИНА))

    def test_резерв_доповнень_без_купальників(self):
        записи = [рядок_запису("к", КУПАЛЬНИК, url="https://x.ua/k",
                               мітки_речі={"місце": "інше", "код": {"kind": "swimsuit"}})]
        self.assertNotIn("к", пул.зібрати(_погода("frost", РОБОТА), 1, 17, записи).резерв_доповнень)
        self.assertIn("к", пул.зібрати(_погода("hot", ПЛЯЖ), 1, 17, записи).резерв_доповнень)


class Подорож(unittest.TestCase):
    def test_нелітня_погода_відсуває_пляжне_в_м_який_ярус(self):
        for ситуація in (_погода("cool", подія="travel"), _погода("deep_frost", ПЕРЕЛІТ)):
            self.assertEqual(_вирок(_річ("resort"), ситуація)[:2], (НЕ, ПРИЧИНА))

    def test_літня_чи_невідома_погода_і_пляж_як_раніше(self):
        for ситуація in (_погода("hot", подія="travel"), _ситуація(подія="travel"),
                         _погода("cool", ПЛЯЖ, ПЕРЕЛІТ)):
            self.assertEqual(_вирок(_річ("resort"), ситуація), (ТАК, None))

    def test_її_слово_сильніше(self):
        день = _ситуація(подія="travel", смуга_погоди=Факт("cool", "форма"))
        self.assertEqual(_вирок(_річ("resort"), день, прохання={}), (ТАК, None))


class Ярус(unittest.TestCase):
    def test_м_яке_не_не_знімає_речі_а_сон_знімає(self):
        день = під_день.день(_ситуація(РОБОТА))
        пляж = під_день.судити(_річ("resort"), день)
        self.assertEqual((пляж.вирок, пляж.м_які), (ТАК, (("K-PUR-01", ПРИЧИНА),)))
        сон = під_день.судити(_річ("sleep"), день)
        self.assertEqual(сон.вирок, НЕ)

    def test_знання_не_пише_заяву_про_м_яку_вісь_але_пише_про_сон(self):
        from ядро.знання import ПРАВИЛА_ДНЯ

        self.assertNotIn("K-PUR-01", ПРАВИЛА_ДНЯ)
        self.assertIn("K-PUR-02", ПРАВИЛА_ДНЯ)

    def test_місце_бере_пляжну_лише_до_підлоги(self):
        ситуація = _ситуація(РОБОТА)
        пляжні = [рядок_запису(f"п-{і}", _рядки("resort")) for і in range(5)]
        звичайні = [рядок_запису(f"в-{і}", _рядки("звичайне")) for і in range(пул._ПІДЛОГА)]
        достатньо = пул.зібрати(ситуація, 1, 17, пляжні + звичайні)
        мало = пул.зібрати(ситуація, 1, 17, пляжні + звичайні[:3])
        self.assertEqual({р["ід"] for р in достатньо.відкинуто if р["межа"] == "K-PUR-01"}, {р["id"] for р in пляжні})
        self.assertEqual([р["ід"] for р in мало.відкинуто if р["межа"] == "K-PUR-01"], [])


if __name__ == "__main__":
    unittest.main()
