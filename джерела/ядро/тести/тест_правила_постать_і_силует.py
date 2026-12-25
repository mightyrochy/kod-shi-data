"""Частина знань «постать і силует» (`ядро/правила_речі/постать_і_силует.py`; наряд Суд-наново, частина А).

Моделей, мосту й ноутбука тест не кличе. Речі — рядки запису з тими відповідями, які читає правило; день — сцена сталого набору «просто погуляти з дітьми в парку» (`аудит/проби/
добір-наново-0612/скрипти/сцени.py`, ж7_звичайний_день_кеди) тим самим ходом Ситуації, що в продукті, і зони мети —
плитками форми (`ситуація.правка`, «відвести погляд від зони»). Перевіряє K-FIT-03: поділ на найширшому місці названої
зони — не під день; поділ деінде — під день; поділ, якого запис не каже чи каже «від–до» через найширше місце, —
«мовчить»; без названої зони правило мовчить про день; річ, яку вона сама попросила з тим краєм, — під день; край, який
ховає спосіб носіння (верх, комплект), пул не судить (рішення менеджера 10.12); і що вісь діє в пулі
(`під_день.судити`) під своїм кодом."""
import gzip
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

from ядро import під_день, пул, ситуація
from ядро.правила_речі import постать_і_силует
from ядро.поняття import Факт
from ядро.правила_речі.основа import МОВЧИТЬ, НЕ, ТАК
from ядро.тести import ситуації
from ядро.тести.записи_проб import день_прохання, збережений, місце_слота, питання_поля, річ_запису

СКРИПТИ = Path(__file__).resolve().parents[3] / "аудит" / "проби" / "добір-наново-0612" / "скрипти"

# Назва речі → (місце запису, відповідь «край»).
ЗАПИСАНІ = {
    "светр": ("верх", "widest hips"),
    "короткий светр": ("верх", "waist"),
    "топ": ("верх", "under bust / waist"),
    "сукня міді": ("сукня", "widest calf"),
    "сукня до коліна": ("сукня", "knee"),
    "пальто міді": ("outer layer", "widest calf"),
    "штани": ("низ", "ankle"),
    "костюм": ("комплект", None),
    "куртка": ("outer layer", "widest hips"),
    "пальто до коліна": ("outer layer", "knee"),
    "сукня без відповіді": ("сукня", "?"),
}


def _річ(назва, місце=None, край=None, *, виріз=None):
    місце, край = ЗАПИСАНІ[назва] if місце is None else (місце, край)
    return _за(назва, місце, край=край, виріз=виріз)


def _за(ід, місце, *рядки, речі=(), **відповіді):
    """`Річ` з рядків запису: `відповіді` — «питання: слова», `рядки` — готові; `речі` — рядки речей комплекту."""
    рядки = [f"place {місце_слота(місце)}", *(f"{питання_поля(п)} {с}" for п, с in відповіді.items() if с is not None), *рядки]
    return річ_запису("\n".join((*рядки, *(f"+ {н}\n{ч}" for н, ч in enumerate(речі, 1)))), ід)


def _сцена(назва="ж7_звичайний_день_кеди", прохання=None):
    """Читає слова сталої сцени й, за потреби, її названу річ через договір розмови."""
    sys.path.insert(0, str(СКРИПТИ))
    try:
        from сцени import СЦЕНИ
    finally:
        sys.path.remove(str(СКРИПТИ))
    _жінка, слова, відповідь, *_ = СЦЕНИ[назва]
    if прохання:
        слова += ". Хочу " + прохання["quote"]
        відповідь = {**відповідь, "named_items": [прохання]}
    тіло = json.dumps(ситуації.повна_відповідь({"reply": "Записала.", "need": "case", **відповідь}),
                      ensure_ascii=False)
    с, збій, _ = ситуації.прогнати([{"хто": "вона", "текст": слова}], [{"текст": тіло}], дата=None)
    # Дня без дати й погоди: з датою грудневий день узяв би одну погоду з норми місяця (#6433), `frost`, і зняв би
    # пончо й подібне ще до зон, а ці тести — про зони уваги й силует, не про погоду.
    assert збій is None, збій
    return с


def _день(зони=None, просить=None):
    с = _сцена()
    if зони is not None:
        с = ситуація.правка(с, "мета_зони", зони, None)
    д = під_день.день(с)
    return д if просить is None else день_прохання(д, **просить)


def _вісь(р, д):
    вісь = постать_і_силует._край(р, д)
    return вісь[:2] if вісь else None


class КрайНаЗоні(unittest.TestCase):
    def test_без_названої_зони_правило_про_день_мовчить(self):
        д = _день()
        self.assertEqual(д.частини["постать_і_силует"]["краї"], {})
        for ід in ЗАПИСАНІ:
            with self.subTest(ід=ід):
                self.assertIsNone(_вісь(_річ(ід), д))

    def test_стегна_поділ_на_найповнішій_лінії_не_під_день(self):
        д = _день(["hips"])
        self.assertEqual(_вісь(_річ("куртка"), д), (НЕ, "hem_at_widest_point_of_goal_zone"))
        for ід in ("пальто до коліна", "сукня міді", "сукня до коліна",
                   "пальто міді", "штани"):
            with self.subTest(ід=ід):
                self.assertEqual(_вісь(_річ(ід), д), (ТАК, None))

    def test_ноги_поділ_на_найширшому_місці_литки_не_під_день(self):
        д = _день(["legs"])
        for ід in ("сукня міді", "пальто міді"):
            with self.subTest(ід=ід):
                self.assertEqual(_вісь(_річ(ід), д), (НЕ, "hem_at_widest_point_of_goal_zone"))
        for ід in ("куртка", "сукня до коліна", "штани"):
            with self.subTest(ід=ід):
                self.assertEqual(_вісь(_річ(ід), д), (ТАК, None))

    def test_зони_поза_межею_краю_нічого_не_кажуть(self):
        д = _день(["arms", "belly", "shoulders", "neckline", "back"])
        self.assertEqual(д.частини["постать_і_силует"]["краї"], {})
        self.assertIsNone(_вісь(_річ("куртка"), д))

    def test_краю_запис_не_каже_мовчить(self):
        д = _день(["hips"])
        self.assertEqual(_вісь(_річ("сукня без відповіді"), д), (МОВЧИТЬ, "hem_position_unknown"))
        # «Від–до» через найширше місце — край може лягти й на нього: правило не вгадує.
        self.assertEqual(_вісь(_річ("пальто до коліна", "outer layer", "hip bones / widest hips"),
                               д), (МОВЧИТЬ, "hem_near_widest_point_of_goal_zone"))

    def test_край_який_ховає_спосіб_носіння_пул_не_судить(self):
        # Верх заправляють чи ховають шаром зверху, комплект має верх серед частин: чи видно край — каже лише
        # складений образ (частина Б, разом із K-FIT-04).
        д = _день(["hips", "legs"])
        for ід in ("светр", "короткий светр",
                   "топ", "костюм"):
            with self.subTest(ід=ід):
                self.assertIsNone(_вісь(_річ(ід), д))

    def test_місця_без_шкали_краю_не_судить(self):
        д = _день(["hips", "legs"])
        for місце in ("shoes", "bag", "scarf"):
            with self.subTest(місце=місце):
                self.assertIsNone(_вісь(_річ("сукня міді", місце, "widest calf"), д))

    def test_річ_яку_вона_сама_попросила_з_тим_краєм_під_день(self):
        д = _день(["hips"], {"hem": ["widest hips"]})
        self.assertEqual(_вісь(_річ("куртка"), д), (ТАК, None))


class ВирізНаГрудях(unittest.TestCase):
    def test_суд_вирізу_залежить_від_названої_зони_незалежно_від_місця(self):
        від_грудей = _день(["bust"])
        for місце in ("top", "dress", "outer layer"):
            with self.subTest(місце=місце):
                р = _річ("річ", місце, виріз="square; lowest bust")
                self.assertEqual(постать_і_силует.виріз(р, від_грудей), (НЕ, постать_і_силует.ВИРІЗ))
                if місце == "top":
                    self.assertIsNone(_вісь(р, від_грудей))
        верх = _річ("річ", "верх", виріз="square; lowest bust")
        for зони in (None, ["hips", "legs"], ["neckline"]):
            with self.subTest(зони=зони):
                self.assertIsNone(постать_і_силует.виріз(верх, _день(зони)))

    def test_виріз_мовчить_коли_збіг_можливий_але_не_доведений(self):
        від_грудей = _день(["bust"])
        for виріз in (None, "?; lowest bust", "square", "square; lowest upper chest / bust"):
            with self.subTest(виріз=виріз):
                р = _річ("річ", "сукня", виріз=виріз)
                self.assertEqual(постать_і_силует.виріз(р, від_грудей), (МОВЧИТЬ, "neckline_position_unknown"))
                self.assertIsNone(_вісь(р, від_грудей))
        for виріз in ("V; lowest bust", "square; lowest under bust", "square; lowest collarbones"):
            with self.subTest(виріз=виріз):
                р = _річ("річ", "сукня", виріз=виріз)
                self.assertEqual(постать_і_силует.виріз(р, від_грудей), (ТАК, None))

    def test_непевний_виріз_у_пулі_не_заступає_певний_поділ(self):
        р = _річ("річ", "сукня", "widest hips", виріз="square")
        self.assertEqual(_вісь(р, _день(["bust", "hips"])), (НЕ, "hem_at_widest_point_of_goal_zone"))


# Рядки каталогу цього тесту записані старою таблицею: ті самі край і виріз — рядками нової.
ЗАПИСИ_КАТАЛОГУ = {
    "ж-16545@wearme.ua": ("place dress\nkind sundress\nneckline square; lowest bust\nhem widest calf\n"
                          "material leather; where outside\norigin leather imitation"),
    "ж-13893@wearme.ua": "place dress\nkind dress\nneckline ?\nhem widest calf",
    "ж-00450@vilni.store": "place dress\nkind sundress\nneckline V; lowest bust\nhem widest calf",
    "ж-03248@25union.com.ua": "place top\nkind cami or bandeau\nneckline square; lowest bust\nhem waist",
    "ж-03179@vilni.store": "place outer layer\nkind cape\nneckline high neck; lowest neck\nhem widest hips",
    "ж-05067@wearme.ua": "place outer layer\nkind puffer\nneckline high neck; lowest neck\nhem ?",
    "ж-00017@gepur.com": "place dress\nkind dress\nneckline high neck; lowest neck\nhem widest calf",
    "ж-05559@ricamare.com.ua": "place dress\nkind dress\nneckline high neck; lowest collarbones\nhem ?",
}


class УПулі(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Завантажує офери з кодами каталогу й додає їм записи."""
        шлях = Path(__file__).with_name("фікстури") / "мета_зони_записи_каталогу.json.gz"
        with gzip.open(шлях, "rt", encoding="utf-8") as файл:
            cls.каталог = [{**р, "запис": збережений(ЗАПИСИ_КАТАЛОГУ[р["id"]])} for р in json.load(файл)]
        for р in cls.каталог:
            if р["id"] == "ж-03179@vilni.store":  # склад — дані крамниці, а не відповідь моделі
                р["запис"]["крамниця"] = {"склад": [["shell", "wool", 65], ["shell", "acrylic", 35]]}

    def test_певний_край_названої_зони_знімає_річ_якщо_її_не_попросила(self):
        """Порівнює ід реальних речей у пулі після плитки мети й після її прямого прохання."""
        випадки = (
            ("hips", "ж-03179@vilni.store", "ж-05067@wearme.ua", "hem_at_widest_point_of_goal_zone",
             {"kind": ["cape"], "composition": ["wool"]}, "вовняне пончо", "vilni.store"),
            ("legs", "ж-00017@gepur.com", "ж-05559@ricamare.com.ua", "hem_at_widest_point_of_goal_zone",
             {"kind": ["dress"], "hem": ["widest calf"]}, "сукню міді", "gepur.com"),
            ("bust", "ж-16545@wearme.ua", "ж-13893@wearme.ua", "neckline_edge_at_widest_point_of_goal_zone",
             {"kind": ["sundress"], "material.what": ["leather"], "origin": ["imitation"]}, "сарафан з екошкіри", "wearme.ua"),
        )
        початок = _сцена()
        база = {р["ід"] for р in пул.зібрати(початок, 1, 3, self.каталог).речі}
        for зона, край, мовчить, причина, ознаки, слова, крамниця in випадки:
            with self.subTest(зона=зона):
                self.assertLessEqual({край, мовчить}, база)
                день = ситуація.правка(початок, "мета_зони", [зона], None)
                п = пул.зібрати(день, 1, 3, self.каталог)
                допущені = {р["ід"] for р in п.речі}
                self.assertNotIn(край, допущені)
                self.assertIn(мовчить, допущені)
                знято = {р["ід"]: (р["межа"], р["причина"]) for р in п.відкинуто}
                self.assertEqual(знято[край], ("K-FIT-03", причина))
                попросила = _сцена(прохання={"record": ознаки, "quote": f"{слова} з {крамниця}", "shop": крамниця})
                день_з_проханням = ситуація.правка(попросила, "мета_зони", [зона], None)
                п = пул.зібрати(день_з_проханням, 1, 3, self.каталог)
                self.assertIn(край, {р["ід"] for р in п.речі})

    def test_погляд_від_грудей_лишає_речі_без_певного_поперечного_краю(self):
        """Пул лишає V-виріз тієї самої глибини та верх, який може перекрити наступний шар."""
        день = ситуація.правка(_сцена(), "мета_зони", ["bust"], None)
        п = пул.зібрати(день, 1, 3, self.каталог)
        self.assertLessEqual({"ж-00450@vilni.store", "ж-03248@25union.com.ua"}, {р["ід"] for р in п.речі})

    def test_купити_річ_несе_визначення_причини_про_виріз(self):
        """Перевіряє код і його визначення в результаті суду речі, який бачить модель розмови (`judge_item`)."""
        from внутрішня_мова import ЗАЯВИ
        from ядро import інструменти_розмови, покупка

        офер = next(р for р in self.каталог if р["id"] == "ж-16545@wearme.ua")
        сцена = _сцена()
        код = "neckline_edge_at_widest_point_of_goal_zone"
        for зона in ("bust", "neckline"):
            with self.subTest(зона=зона):
                день = ситуація.правка(сцена, "мета_зони", [зона], None)
                дані = інструменти_розмови._з_кодами(покупка.оцінити({"ситуація": день.в_json()}, [офер])["покупка"])
                річ = дані["items"][0]
                словник = дані.get("statement_codes", {})
                if зона == "bust":
                    self.assertEqual(річ["day_limit"], {"rule": "K-FIT-03", "code": код})
                    self.assertIn(код, словник)
                    self.assertEqual(словник[код], ЗАЯВИ[код])
                else:
                    self.assertNotIn("day_limit", річ)
                    self.assertNotIn(код, словник)

    def test_вісь_судить_у_пулі_під_своїм_кодом(self):
        from ядро import правила_речі

        self.assertIn("K-FIT-03", dict(правила_речі.ПРАВИЛА))
        в = під_день.судити(_річ("куртка"), _день(["hips"]))
        self.assertEqual((в.вирок, в.правило, в.причина), (НЕ, "K-FIT-03", "hem_at_widest_point_of_goal_zone"))
        в = під_день.судити(_річ("куртка"), _день())
        self.assertNotIn("K-FIT-03", [вісь for вісь, *_ in в.осі])

    def test_суд_не_дублює_край_як_окреме_правило_дня(self):
        """K-FIT-03 дає судові одна величина. Рішення добору не дублює заяву про поділ."""
        from ядро import знання

        self.assertNotIn("K-FIT-03", знання.ПРАВИЛА_ДНЯ)
        с = ситуація.правка(_сцена(), "мета_зони", ["hips"], None)
        осі = знання.осі_дня(с, [_річ("куртка")])["куртка"]
        self.assertNotIn("K-FIT-03", осі)


def _дня(профіль=None, **сказала):
    """День сталої сцени з її відповідями: зони, пріоритети, рух."""
    from ядро.мірки import профіль_суду

    с = _сцена()
    с = replace(с, сказала={**с.сказала, **{п: Факт(в, "форма") for п, в in сказала.items()}})
    return під_день.день(с, профіль=профіль and профіль_суду(профіль))


def _осі(р, д):
    в = під_день.судити(р, д)
    return в, {код: (вирок, причина) for код, (вирок, причина, _факти) in в.свідчення.items()}


class ЧергаЗаЇїМетою(unittest.TestCase):
    """М'які правила: річ не знята, а йде нижче; без її слова й без запису черга та сама."""

    def _звірити(self, правило, день, випадки):
        for назва, р, чекаємо in випадки:
            with self.subTest(правило=правило, випадок=назва):
                в, осі = _осі(р, день)
                self.assertEqual(осі.get(правило, (None,))[0], чекаємо)
                self.assertEqual(правило in [к for к, _ in в.м_які], чекаємо == НЕ)
                self.assertNotEqual((в.вирок, в.правило), (НЕ, правило))
                self.assertNotEqual((в.вирок, в.правило), (МОВЧИТЬ, правило), "мовчання запису місця не відбирає")
                self.assertNotIn(правило, _осі(р, _дня())[1], "без її слова правило мовчить")

    def test_тканина_на_названій_зоні(self):
        сукня = {"kind": "dress", "hem": "knee"}
        self._звірити("K-MAT-06", _дня(мета_зони=("hips",)), (
            ("облягає", _за("a", "сукня", обсяг="hips fitted", **сукня), НЕ),
            ("від талії вільна", _за("b", "сукня", обсяг="waist fitted; hips loose", **сукня), ТАК),
            ("між облягає й прямо", _за("c", "сукня", обсяг="hips fitted / straight", **сукня), МОВЧИТЬ),
            ("запис мовчить", _за("d", "сукня", **сукня), МОВЧИТЬ),
            ("зони не вкриває", _за("e", "верх", вид="shirt", обсяг="top fitted", край="waist"), None),
            ("вузькі штани", _за("f", "низ", вид="trousers", обсяг="hips fitted", донизу="tapers"), НЕ),
            ("край на межі зони", _за("g", "верх", вид="t-shirt", обсяг="hips straight",
                                      край="hip bones / widest hips"), МОВЧИТЬ),
        ))
        self._звірити("K-MAT-06", _дня(мета_зони=("arms",)), (
            ("вузький рукав", _за("h", "верх", рукав="wrist", рукав_обсяг="narrow"), НЕ),
            ("ліхтарик", _за("i", "верх", обсяг="top fitted", рукав="wrist", рукав_обсяг="puffed at top"), ТАК),
            ("без рукава", _за("j", "верх", обсяг="top fitted", рукав="sleeveless"), None),
        ))

    def test_ноги_й_живіт_кажуть_сусідні_відповіді(self):
        міді = {"hem": "below calf", "fit": "hips fitted"}
        self._звірити("K-MAT-06", _дня(мета_зони=("legs",)), (
            ("легінси", _за("a", "низ", вид="leggings", край="ankle"), НЕ),
            ("вузька спідниця", _за("b", "низ", вид="skirt", донизу="even", **міді), НЕ),
            ("спідниця-кльош", _за("c", "низ", вид="skirt", донизу="flares", **міді), ТАК),
            ("штани: про литки не питаємо", _за("d", "низ", вид="trousers", донизу="tapers", **міді), МОВЧИТЬ),
            ("вільні штани", _за("e", "низ", вид="trousers", край="ankle", обсяг="hips loose"), ТАК),
        ))
        self._звірити("K-MAT-06", _дня(мета_зони=("belly",)), (
            ("живіт сказано", _за("f", "сукня", край="knee", обсяг="waist fitted; belly loose"), ТАК),
            ("живота не сказано — талія", _за("g", "сукня", край="knee", обсяг="waist fitted"), НЕ),
        ))

    def test_комплект_судять_його_частини(self):
        р = _за("k", "комплект", речі=("place top\nkind shirt\nfit top loose; hips loose\nhem mid-thigh",
                                       "place bottom\nkind trousers\nfit hips fitted\nrise low"))
        self._звірити("K-MAT-06", _дня(мета_зони=("hips",)), (("вузький низ", р, НЕ),))
        self._звірити("K-MAT-06", _дня(мета_зони=("bust",)), (("вільний верх", р, ТАК),))
        self._звірити("K-FIT-04", _дня(мета_важливо=("taller",)), (("посадка його штанів", р, НЕ),))

    def test_оздоба_на_названій_зоні(self):
        """R-PRN-07: «front» — груди верху, стегна й ноги низу; низ краю — зона, де він кінчається; є й плечі."""
        def з(ід, місце, де, край=None):
            return _за(ід, місце, f"d beads or pearls at {де}, main: намистини", рисунок="none", край=край)

        for зона, речі in (
                ("shoulders", (("плечі", з("а", "верх", "shoulders"), НЕ), ("груди", з("б", "верх", "bust"), ТАК))),
                ("bust", (("перед верху", з("в", "верх", "front"), НЕ), ("перед низу", з("г", "низ", "front"), ТАК))),
                ("legs", (("перед низу", з("д", "низ", "front"), НЕ), ("поділ", з("е", "сукня", "bottom edge", "mid-thigh"), НЕ),
                          ("поділ верху", з("є", "верх", "bottom edge", "waist"), ТАК)))):
            self._звірити("R-PRN-07", _дня(мета_зони=(зона,)), речі)

    def test_мотив_на_названій_зоні(self):
        def верх(ід, рисунок, край="widest hips"):
            return _за(ід, "верх", рисунок=f"троянди; what floral; {рисунок}", край=край)

        self._звірити("R-PRN-07", _дня(мета_зони=("bust",)), (
            ("мотив на грудях", верх("a", "where one spot; spot bust"), НЕ),
            ("мотив на рукаві", верх("b", "where one spot; spot arm"), ТАК),
            ("усією річчю", верх("c", "where all over"), ТАК),
            ("без рисунка", _за("d", "верх", рисунок="none"), ТАК),
            ("місця не сказано", верх("e", "where one spot"), МОВЧИТЬ),
            ("на межі зон", верх("f", "where one spot; spot upper chest / bust"), МОВЧИТЬ),
            ("запис мовчить", _за("g", "верх", вид="t-shirt"), МОВЧИТЬ),
        ))
        self._звірити("R-PRN-07", _дня(мета_зони=("back",)), (
            ("напис на спині", верх("h", "where one spot; spot back"), НЕ),))
        кайма = "кайма; what folk ornament; where edge"
        self._звірити("R-PRN-07", _дня(мета_зони=("legs",)), (
            ("кайма на литці", _за("i", "низ", вид="skirt", край="widest calf", рисунок=кайма), НЕ),
            ("край невідомий", _за("j", "низ", вид="skirt", рисунок=кайма), МОВЧИТЬ),
        ))

    def test_блиск_на_названій_зоні(self):
        def низ(ід, блиск):
            return _за(ід, "низ", вид="trousers", блиск=блиск)

        self._звірити("K-COL-08", _дня(мета_зони=("hips",)), (
            ("паєтки", низ("a", "faint; sparkles yes"), НЕ),
            ("атлас", низ("b", "shiny"), НЕ),
            ("м'який полиск", низ("c", "faint"), ТАК),
            ("матове", низ("d", "matte"), ТАК),
            ("блищать дрібні місця", низ("e", "shiny; where small areas"), МОВЧИТЬ),
            ("запис мовчить", низ("f", None), МОВЧИТЬ),
            ("блискучий верх зони не вкриває", _за("g", "верх", край="waist", блиск="shiny"), None),
            ("довжина верху невідома", _за("h", "верх", блиск="shiny"), МОВЧИТЬ),
        ))
        self._звірити("K-COL-08", _дня(мета_зони=("legs",)), (
            ("блищить лише верх сукні", _за("i", "сукня", край="ankle", блиск="shiny; where top part"), ТАК),
            ("блищить поділ", _за("j", "сукня", край="ankle", блиск="shiny; where bottom part"), НЕ),
        ))
        self._звірити("K-COL-08", _дня(мета_зони=("neckline",)), (
            ("кольє в декольте", _за("k", "кольє", блиск="shiny", прикраса="hangs to collarbones"), НЕ),
            ("кольє до талії", _за("l", "кольє", блиск="shiny", прикраса="hangs to waist"), None),
            ("край кольє невідомий", _за("m", "кольє", блиск="shiny"), МОВЧИТЬ),
            ("сережки", _за("n", "сережки", блиск="shiny"), None),
        ))
        self._звірити("K-COL-08", _дня(мета_зони=("belly",)), (
            ("пояс на талії", _за("o", "пояс", блиск="mirror", доповнення="worn on waist"), НЕ),))

    def test_блиск_який_вона_просила(self):
        р = _за("a", "низ", вид="skirt", блиск="shiny; sparkles yes")
        self.assertEqual(_осі(р, _день(["hips"]))[1]["K-COL-08"][0], НЕ)
        self.assertNotIn("K-COL-08", _осі(р, _день(["hips"], {"shine.sparkles": ["yes"]}))[1])

    def test_посадка_за_довшої_лінії(self):
        self._звірити("K-FIT-04", _дня(мета_важливо=("taller",)), (
            ("низька", _за("a", "низ", пояс_низу="low"), НЕ),
            ("висока", _за("b", "низ", пояс_низу="high"), ТАК),
            ("між середньою й високою", _за("c", "низ", пояс_низу="mid / high"), ТАК),
            ("між низькою й середньою", _за("d", "низ", пояс_низу="low / mid"), МОВЧИТЬ),
            ("запис мовчить", _за("e", "низ", вид="trousers"), МОВЧИТЬ),
            ("верх", _за("f", "верх", вид="shirt"), None),
        ))


class КрайТеплогоВерхньогоШару(unittest.TestCase):
    """K-OUT-01 (тема 11): у холод довжина теплого верхнього шару поступається теплу — нижчий ярус, а не «ні»."""

    @staticmethod
    def _шар(край, *, місце="outer layer", **відповіді):
        return _за("п", місце, край=край, **{"kind": "coat", "warms": "well", "closure": "front single-breasted", **відповіді})

    @staticmethod
    def _у_погоду(смуга, зони=("hips",)):
        return replace(_дня(мета_зони=зони), погода=смуга)

    def test_теплий_шар_лишається_нижчим_ярусом(self):
        for смуга in ("cold", "frost", "deep_frost"):
            for зона, край in (("hips", "widest hips"), ("legs", "widest calf")):
                with self.subTest(смуга=смуга, зона=зона):
                    в, осі = _осі(self._шар(край), self._у_погоду(смуга, (зона,)))
                    self.assertNotEqual(в.вирок, НЕ)
                    self.assertEqual(осі["K-FIT-03"][0], ТАК)
                    self.assertIn("K-FIT-03-M", [к for к, _ in в.м_які])
        # край деінде — яруса не втрачає
        в, _ = _осі(self._шар("knee"), self._у_погоду("frost"))
        self.assertNotIn("K-FIT-03-M", [к for к, _ in в.м_які])

    def test_решта_як_була(self):
        стегна = "widest hips"
        тепле, сукня = self._шар(стегна), self._шар(стегна, місце="сукня", вид="dress")
        легке = self._шар(стегна, вид="blazer", гріє="slightly")
        for назва, р, смуга in (("теплий день", тепле, "mild"), ("прохолодно", тепле, "cool"), ("нетеплий", легке, "frost"),
                                ("сукня", сукня, "frost")):
            with self.subTest(назва):
                self.assertEqual(_вісь(р, self._у_погоду(смуга)), (НЕ, "hem_at_widest_point_of_goal_zone"))
                self.assertIsNone(постать_і_силует._край_по_теплу(р, self._у_погоду(смуга)))

    def test_виріз_тепло_не_виправдовує(self):
        р = self._шар("widest hips", виріз="square; lowest bust")
        self.assertEqual(_вісь(р, self._у_погоду("frost", ("hips", "bust"))), (НЕ, постать_і_силует.ВИРІЗ))


class РухДня(unittest.TestCase):
    """K-P0-01: її слово про танець, довгу ходьбу чи спорт — межа; виведений рух і мовчання запису нічого не знімають."""

    ВУЗЬКА = {"kind": "dress", "hem": "widest calf", "stride": "restricted"}

    def _вісь(self, р, д):
        в, осі = _осі(р, д)
        return в, осі.get("K-P0-01")

    def test_вузький_крок_і_верх_що_сповзає_не_беремо(self):
        сукня = _за("a", "сукня", **self.ВУЗЬКА)
        бюстьє = _за("b", "верх", рукав="strapless", виріз="sweetheart; lowest bust", тримається="may slip")
        for рух in ("dance", "walk_a_lot", "sport"):
            for р, причина in ((сукня, "narrow_step_on_active_day"), (бюстьє, "may_slip_on_active_day")):
                with self.subTest(рух=рух, ід=р.ід):
                    в, вісь = self._вісь(р, _дня(рух=рух))
                    self.assertEqual((в.вирок, вісь), (НЕ, (НЕ, причина)))
        for рух in ("sit", "walk"):
            self.assertIsNone(self._вісь(сукня, _дня(рух=рух))[1])

    def test_не_знає_й_мовчить(self):
        день = _дня(рух="walk_a_lot")
        на_плечах = {"sleeve": "wrist", "neckline": "round; lowest collarbones"}
        в, вісь = self._вісь(_за("c", "сукня", вид="dress", крок="free / restricted", **на_плечах), день)
        self.assertEqual(вісь, (МОВЧИТЬ, "freedom_of_movement_unknown"))
        self.assertNotEqual(в.правило, "K-P0-01", "мовчання запису місця не відбирає")
        self.assertEqual(self._вісь(_за("d", "верх", рукав="strapless"), день)[1], вісь, "чи тримається, не сказано")
        for назва, р in (
                ("про крок не сказано — звичайний", _за("e", "сукня", вид="dress", край="ankle", **на_плечах)),
                ("плечі тримають верх", _за("f", "верх", тримається="may slip", **на_плечах)),
                ("бретелі, питання не стояло", _за("g", "верх", рукав="straps", виріз="V; lowest bust")),
                ("у штанів ноги нарізно", _за("h", "низ", вид="trousers", край="ankle", крок="restricted"))):
            with self.subTest(назва):
                self.assertEqual(self._вісь(р, день)[1], (ТАК, None))

    def test_комплект_судять_його_частини(self):
        р = _за("k", "комплект", речі=("place top\nkind shirt\nsleeve wrist", "place bottom\nkind skirt\nstride restricted"))
        self.assertEqual(self._вісь(р, _дня(рух="walk_a_lot"))[1], (НЕ, "narrow_step_on_active_day"))

    def test_сходи_й_коліна_опускають_вузький_крок_а_не_знімають(self):
        сукня = _за("a", "сукня", **self.ВУЗЬКА)
        for сказала in ({"поверхня": "stairs"}, {"рух": "kneel"}, {"рух": "sit", "поверхня": "stairs"}):
            with self.subTest(сказала=сказала):
                день = _дня(**сказала)
                в, осі = _осі(сукня, день)
                self.assertEqual(в.м_які, (("K-P0-01-M", "narrow_step_on_stairs_or_knees"),))
                self.assertNotEqual(в.вирок, НЕ)
                self.assertNotIn("K-P0-01", осі)
                for назва, р, чекаємо in (
                        ("вільний крок", _за("b", "сукня", вид="dress", крок="free"), ТАК),
                        ("запис мовчить", _за("c", "сукня", вид="dress", крок="free / restricted"), МОВЧИТЬ),
                        ("штани", _за("d", "низ", вид="trousers", край="ankle"), ТАК)):
                    в, осі = _осі(р, день)
                    self.assertEqual((осі["K-P0-01-M"][0], в.м_які), (чекаємо, ()), назва)
                    self.assertNotEqual(в.правило, "K-P0-01-M", "мовчання запису місця не відбирає")
                self.assertEqual(_осі(сукня, день_прохання(день, stride=["restricted"]))[0].м_які, (), "сама просила")
        for сказала in ({}, {"рух": "walk"}, {"поверхня": "cobblestones"}):
            self.assertNotIn("K-P0-01-M", _осі(сукня, _дня(**сказала))[1], сказала)
        в, осі = _осі(сукня, _дня(рух=("dance", "kneel"), поверхня="stairs"))
        self.assertEqual((в.вирок, в.правило, "K-P0-01-M" in осі), (НЕ, "K-P0-01", False), "танець лишається межею")

    def test_виведений_рух_не_її_слово(self):
        с = _сцена()
        с = replace(с, сказала={**с.сказала, "рух": Факт("walk_a_lot", "вивела", "екскурсія")})
        self.assertIsNone(self._вісь(_за("a", "сукня", **self.ВУЗЬКА), під_день.день(с))[1])
        с = replace(с, сказала={**с.сказала, "поверхня": Факт("stairs", "вивела", "екскурсія")})
        self.assertNotIn("K-P0-01-M", _осі(_за("a", "сукня", **self.ВУЗЬКА), під_день.день(с))[1])


class КрайНаЇїЗріст(unittest.TestCase):
    """K-LEN-01: та сама сукня міді на низькій жінці сягає нижче литки, і K-FIT-03 судить її край, а не край моделі."""

    @staticmethod
    def _сукня(см=None):
        р = _за("a", "сукня", вид="dress", край="widest calf")
        if см is None:
            return р
        мірка = {"value": см, "unit": "cm", "reference": "лінія_плеча", "uncertainty_cm": 9.4}
        return replace(р, поля={**р.поля, "довжина_виробу": Факт(мірка, "крамниця")})

    def test_край_міняється_з_її_зростом(self):
        for зріст, см, вирок in ((152, 122, ТАК), (180, 122, НЕ), (180, 92, ТАК), (152, None, ТАК), (175, None, НЕ),
                                 (None, 122, НЕ)):
            with self.subTest(зріст=зріст, см=см):
                день = _дня(зріст and {"зріст": зріст}, мета_зони=("legs",))
                self.assertEqual(_вісь(self._сукня(см), день)[0], вирок)

    def test_край_лише_коли_певний(self):
        from ядро.мірка_подолу import край_на_ній
        from ядро.мірки import профіль_суду

        профіль = профіль_суду({"зріст": 152})
        self.assertIsNone(край_на_ній(self._сукня(122), None), "зросту нема")
        self.assertEqual(край_на_ній(self._сукня(122), профіль)[0], "below calf")
        self.assertIn("widest calf", край_на_ній(self._сукня(105), профіль))

    def test_край_за_фото_коли_крамниця_мірки_не_дала(self):
        """Та сама річ коротшою чи довшою не стає: на нижчій за модель жінці край фото сягає нижче, на вищій — вище."""
        from ядро.мірка_подолу import край_на_ній
        from ядро.мірки import профіль_суду

        def край(зріст, місце, слот="сукня", вид="dress"):
            return край_на_ній(_за("a", слот, вид=вид, край=місце), профіль_суду({"зріст": зріст}))

        self.assertEqual(край(154, "widest calf"), ("below calf",))
        self.assertEqual(край(154, "above knee"), ("knee",))
        self.assertEqual(край(160, "knee", "низ", "skirt"), ("knee", "below knee"))
        self.assertEqual(край(185, "widest calf"), ("below knee",))
        self.assertEqual(край(154, "below knee", "верхній_шар", "coat"), ("widest calf", "below calf"))
        self.assertIsNone(край(172, "widest calf"), "вона зросту моделей")
        self.assertIsNone(край(154, "ankle", "низ", "trousers"), "штани підшивають")
        self.assertIsNone(край(154, "?"), "краю на фото не видно")


if __name__ == "__main__":
    unittest.main()
