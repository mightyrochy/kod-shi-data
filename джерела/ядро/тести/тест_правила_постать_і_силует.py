"""Частина знань «постать і силует» (`ядро/правила_речі/постать_і_силует.py`; наряд Суд-наново, частина А).

Моделей, мосту й ноутбука тест не кличе. Речі — записи речей каталогу (`каталог_повний.xml.gz`) з тим полем, яке читає
правило (`length`), під їхніми ід; день — сцена сталого набору «просто погуляти з дітьми в парку» (`аудит/проби/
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

from ядро import під_день, пул, річ, ситуація
from ядро.правила_речі import постать_і_силует
from ядро.поняття import Факт
from ядро.правила_речі.основа import МОВЧИТЬ, НЕ, ТАК
from ядро.тести import ситуації
from ядро.тести.записи_проб import річ_запису
from ядро.питання_речі import РЕДАКЦІЯ

СКРИПТИ = Path(__file__).resolve().parents[3] / "аудит" / "проби" / "добір-наново-0612" / "скрипти"

# Ід речі каталогу → (місце, код `length` її запису) — як їх записано в каталозі на `main`.
ЗАПИСАНІ = {
    "ж53-858656a26c82953530f0@dolcedonna.com.ua": ("верх", "hip"),
    "ж-04246@solmar.com.ua": ("верх", "waist"),
    "ж-01826@bella-bicchi.com": ("верх", {"не_певний": ["underbust", "waist"]}),
    "ж-00004@vmma.com.ua": ("сукня", "mid_calf"),
    "ж-00010@feelyou.com.ua": ("сукня", "knee"),
    "ж-04756@alot.com.ua": ("верхній_шар", "mid_calf"),
    "ж-00024@maxa.ua": ("низ", "ankle"),
    "ж-00047@sunwin-store.com": ("комплект", None),
    "ж-01636@emmeliedelage.com": ("верхній_шар", "hip"),
    "ж-04836@bella-bicchi.com": ("верхній_шар", "knee"),
    "ж-00056@alot.com.ua": ("сукня", None),
}


# Записи новою таблицею речей, яких вона сама просить у `УПулі`.
ПРОШЕНІ = {
    "ж-03179@vilni.store": {"редакція": РЕДАКЦІЯ, "крамниця": {"склад": [["shell", "wool", 65], ["shell", "acrylic", 35]]},
                            "рядки": "місце верхній шар | вид накидка | край найширше місце стегон"},
    "ж-00017@gepur.com": {"редакція": РЕДАКЦІЯ, "рядки": "місце сукня | вид сукня | край найширше місце литки"},
    "ж-16545@wearme.ua": {"редакція": РЕДАКЦІЯ, "рядки": "місце сукня | вид сарафан | край найширше місце литки\n"
                          "матеріал шкіра; де зверху\nсправжнє шкіра штучне"},
}


def _річ(ід, місце=None, довжина=None, *, виріз=None):
    місце, довжина = ЗАПИСАНІ[ід] if місце is None else (місце, довжина)
    код = {} if довжина is None else {"length": довжина}
    if виріз is not None:
        код["neckline"] = виріз
    return річ.читати({"id": ід, "слот": місце, "назва": ід, "ціна": 100,
                       "мітки_речі": {"місце": місце, "код": код}})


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


def _день(зони=None, бажання=None):
    с = _сцена()
    if зони is not None:
        с = ситуація.правка(с, "мета_зони", зони, None)
    д = під_день.день(с)
    if бажання:
        д = type(д)(**{**д.__dict__, "бажання": tuple(("wishes", б, None) for б in бажання)})
    return д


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
        self.assertEqual(_вісь(_річ("ж-01636@emmeliedelage.com"), д), (НЕ, "hem_at_widest_point_of_goal_zone"))
        for ід in ("ж-04836@bella-bicchi.com", "ж-00004@vmma.com.ua", "ж-00010@feelyou.com.ua",
                   "ж-04756@alot.com.ua", "ж-00024@maxa.ua"):
            with self.subTest(ід=ід):
                self.assertEqual(_вісь(_річ(ід), д), (ТАК, None))

    def test_ноги_поділ_на_найширшому_місці_литки_не_під_день(self):
        д = _день(["legs"])
        for ід in ("ж-00004@vmma.com.ua", "ж-04756@alot.com.ua"):
            with self.subTest(ід=ід):
                self.assertEqual(_вісь(_річ(ід), д), (НЕ, "hem_at_widest_point_of_goal_zone"))
        for ід in ("ж-01636@emmeliedelage.com", "ж-00010@feelyou.com.ua", "ж-00024@maxa.ua"):
            with self.subTest(ід=ід):
                self.assertEqual(_вісь(_річ(ід), д), (ТАК, None))

    def test_зони_поза_межею_краю_нічого_не_кажуть(self):
        д = _день(["arms", "belly", "shoulders", "neckline", "back"])
        self.assertEqual(д.частини["постать_і_силует"]["краї"], {})
        self.assertIsNone(_вісь(_річ("ж-01636@emmeliedelage.com"), д))

    def test_краю_запис_не_каже_мовчить(self):
        д = _день(["hips"])
        self.assertEqual(_вісь(_річ("ж-00056@alot.com.ua"), д), (МОВЧИТЬ, "hem_position_unknown"))
        # «Від–до» через найширше місце — край може лягти й на нього: правило не вгадує.
        self.assertEqual(_вісь(_річ("ж-04836@bella-bicchi.com", "верхній_шар", {"не_певний": ["high_hip", "hip"]}),
                               д), (МОВЧИТЬ, "hem_near_widest_point_of_goal_zone"))

    def test_край_який_ховає_спосіб_носіння_пул_не_судить(self):
        # Верх заправляють чи ховають шаром зверху, комплект має верх серед частин: чи видно край — каже лише
        # складений образ (частина Б, разом із K-FIT-04).
        д = _день(["hips", "legs"])
        for ід in ("ж53-858656a26c82953530f0@dolcedonna.com.ua", "ж-04246@solmar.com.ua",
                   "ж-01826@bella-bicchi.com", "ж-00047@sunwin-store.com"):
            with self.subTest(ід=ід):
                self.assertIsNone(_вісь(_річ(ід), д))

    def test_місця_без_шкали_краю_не_судить(self):
        д = _день(["hips", "legs"])
        for місце in ("взуття", "сумка", "шарф"):
            with self.subTest(місце=місце):
                self.assertIsNone(_вісь(_річ("ж-00004@vmma.com.ua", місце, "mid_calf"), д))

    def test_річ_яку_вона_сама_попросила_з_тим_краєм_під_день(self):
        д = _день(["hips"], бажання=[{"край": ["найширше місце стегон"]}])
        р = replace(_річ("ж-01636@emmeliedelage.com"),
                    запис=річ_запису("місце верхній шар | вид жакет | край найширше місце стегон").запис)
        self.assertEqual(_вісь(р, д), (ТАК, None))


class ВирізНаГрудях(unittest.TestCase):
    def test_суд_вирізу_залежить_від_названої_зони_незалежно_від_місця(self):
        від_грудей = _день(["bust"])
        квадратний = {"shape": "square", "depth": "bust"}
        for місце in ("верх", "сукня", "верхній_шар", "комплект"):
            with self.subTest(місце=місце):
                р = _річ("річ", місце, виріз=квадратний)
                self.assertEqual(постать_і_силует.виріз(р, від_грудей), (НЕ, постать_і_силует.ВИРІЗ))
                if місце in ("верх", "комплект"):
                    self.assertIsNone(_вісь(р, від_грудей))
        верх = _річ("річ", "верх", виріз=квадратний)
        for зони in (None, ["hips", "legs"], ["neckline"]):
            with self.subTest(зони=зони):
                self.assertIsNone(постать_і_силует.виріз(верх, _день(зони)))

    def test_виріз_мовчить_коли_збіг_можливий_але_не_доведений(self):
        квадратний = {"shape": "square", "depth": "bust"}
        косий = {"shape": "v", "depth": "bust"}
        від_грудей = _день(["bust"])
        for виріз in (None, {"shape": "square"}, {"depth": "bust"},
                      {"не_певний": [квадратний, косий]},
                      {"не_певний": [квадратний, "невідомо"]},
                      {"shape": {"не_певний": ["square", "v"]}, "depth": "bust"},
                      {"shape": "square", "depth": "collarbone–underbust"}):
            with self.subTest(виріз=виріз):
                р = _річ("річ", "сукня", виріз=виріз)
                self.assertFalse(р.збої)
                self.assertEqual(постать_і_силует.виріз(р, від_грудей), (МОВЧИТЬ, "neckline_position_unknown"))
                self.assertIsNone(_вісь(р, від_грудей))
        for виріз in (косий, {"shape": "square", "depth": "underbust"},
                      {"не_певний": [косий, {"shape": "square", "depth": "neck"}]}):
            with self.subTest(виріз=виріз):
                р = _річ("річ", "сукня", виріз=виріз)
                self.assertEqual(постать_і_силует.виріз(р, від_грудей), (ТАК, None))

    def test_непевний_виріз_у_пулі_не_заступає_певний_поділ(self):
        р = _річ("річ", "сукня", "hip", виріз={"shape": "square"})
        self.assertEqual(_вісь(р, _день(["bust", "hips"])), (НЕ, "hem_at_widest_point_of_goal_zone"))


class УПулі(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Завантажує офери з незміненими кодами з `каталог_записи_речей_v1.json.gz`."""
        шлях = Path(__file__).with_name("фікстури") / "мета_зони_записи_каталогу.json.gz"
        with gzip.open(шлях, "rt", encoding="utf-8") as файл:
            cls.каталог = [dict(р, запис=ПРОШЕНІ[р["id"]]) if р["id"] in ПРОШЕНІ else р for р in json.load(файл)]

    def test_певний_край_названої_зони_знімає_річ_якщо_її_не_попросила(self):
        """Порівнює ід реальних речей у пулі після плитки мети й після її прямого прохання."""
        випадки = (
            ("hips", "ж-03179@vilni.store", "ж-05067@wearme.ua", "hem_at_widest_point_of_goal_zone",
             {"вид": ["накидка"], "склад": ["wool"]}, "вовняне пончо", "vilni.store"),
            ("legs", "ж-00017@gepur.com", "ж-05559@ricamare.com.ua", "hem_at_widest_point_of_goal_zone",
             {"вид": ["сукня"], "край": ["найширше місце литки"]}, "сукню міді", "gepur.com"),
            ("bust", "ж-16545@wearme.ua", "ж-13893@wearme.ua", "neckline_edge_at_widest_point_of_goal_zone",
             {"вид": ["сарафан"], "матеріал.що": ["шкіра"], "справжнє": ["штучне"]}, "сарафан з екошкіри", "wearme.ua"),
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
        в = під_день.судити(_річ("ж-01636@emmeliedelage.com"), _день(["hips"]))
        self.assertEqual((в.вирок, в.правило, в.причина), (НЕ, "K-FIT-03", "hem_at_widest_point_of_goal_zone"))
        в = під_день.судити(_річ("ж-01636@emmeliedelage.com"), _день())
        self.assertNotIn("K-FIT-03", [вісь for вісь, *_ in в.осі])

    def test_суд_не_дублює_край_як_окреме_правило_дня(self):
        """K-FIT-03 дає судові одна величина. Рішення добору не дублює заяву про поділ."""
        from ядро import знання

        self.assertNotIn("K-FIT-03", знання.ПРАВИЛА_ДНЯ)
        с = ситуація.правка(_сцена(), "мета_зони", ["hips"], None)
        осі = знання.осі_дня(с, [_річ("ж-01636@emmeliedelage.com")])["ж-01636@emmeliedelage.com"]
        self.assertNotIn("K-FIT-03", осі)


def _код(ід, місце, **код):
    return річ.читати({"id": ід, "слот": місце, "назва": ід, "ціна": 100, "мітки_речі": {"місце": місце, "код": код}})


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
        сукня = {"kind": "dress", "length": "knee"}
        self._звірити("K-MAT-06", _дня(мета_зони=("hips",)), (
            ("облягає", _код("a", "сукня", fit="tight", silhouette="fitted", **сукня), НЕ),
            ("від стегон вільна", _код("b", "сукня", fit="tight", silhouette="a_line", **сукня), ТАК),
            ("вільна", _код("c", "сукня", fit="relaxed", **сукня), ТАК),
            ("запис мовчить", _код("d", "сукня", **сукня), МОВЧИТЬ),
            ("зони не вкриває", _код("e", "верх", kind="shirt", fit="tight", length="waist"), None),
            ("легінси", _код("f", "низ", kind="trousers", fit="tight", silhouette="tapered"), НЕ),
            ("штани кльош", _код("g", "низ", kind="trousers", fit="tight", silhouette="flared"), МОВЧИТЬ),
        ))
        self._звірити("K-MAT-06", _дня(мета_зони=("arms",)), (
            ("вузький рукав", _код("h", "верх", kind="shirt", sleeve_length="wrist", sleeve_shape="slim"), НЕ),
            ("ліхтарик", _код("i", "верх", kind="shirt", fit="tight", sleeve_length="wrist", sleeve_shape="lantern"), ТАК),
            ("без рукава", _код("j", "верх", kind="shirt", fit="tight", sleeve_length="sleeveless"), None),
        ))

    def test_комплект_судять_його_частини(self):
        р = _код("k", "комплект", parts=[{"kind": "shirt", "slot": "верх", "fit": "relaxed", "length": "hip"},
                                         {"kind": "trousers", "slot": "низ", "fit": "tight", "silhouette": "tapered"}])
        self._звірити("K-MAT-06", _дня(мета_зони=("hips",)), (("вузький низ", р, НЕ),))
        self._звірити("K-MAT-06", _дня(мета_зони=("bust",)), (("вільний верх", р, ТАК),))

    def test_мотив_на_названій_зоні(self):
        def верх(ід, **принт):
            return _код(ід, "верх", kind="t_shirt", length="hip", print=[{"motif": "floral", **принт}])

        self._звірити("R-PRN-07", _дня(мета_зони=("bust",)), (
            ("мотив на грудях", верх("a", placement="placed", where="bust"), НЕ),
            ("мотив на рукаві", верх("b", placement="placed", where="sleeves"), ТАК),
            ("усією річчю", верх("c", placement="all_over"), ТАК),
            ("без рисунка", _код("d", "верх", kind="t_shirt", print="none"), ТАК),
            ("де — не сказано", верх("e", placement="placed"), МОВЧИТЬ),
            ("запис мовчить", _код("f", "верх", kind="t_shirt"), МОВЧИТЬ),
        ))
        кайма = [{"motif": "ornament", "placement": "border", "where": "hem"}]
        self._звірити("R-PRN-07", _дня(мета_зони=("legs",)), (
            ("кайма на литці", _код("g", "низ", kind="skirt", length="mid_calf", print=кайма), НЕ),
            ("край невідомий", _код("h", "низ", kind="skirt", print=кайма), МОВЧИТЬ),
        ))

    def test_блиск_на_названій_зоні(self):
        def низ(ід, **код):
            return _код(ід, "низ", kind="trousers", **код)

        self._звірити("K-COL-08", _дня(мета_зони=("hips",)), (
            ("паєтки", низ("a", shine="sparkly"), НЕ),
            ("атлас", низ("b", shine="glossy"), НЕ),
            ("м'який полиск", низ("c", shine="silky"), ТАК),
            ("матове", низ("d", shine="matte"), ТАК),
            ("запис мовчить", низ("e"), МОВЧИТЬ),
            ("блискучий верх зони не вкриває", _код("f", "верх", kind="shirt", length="waist", shine="glossy"), None),
            ("довжина верху невідома", _код("g", "верх", kind="shirt", shine="glossy"), МОВЧИТЬ),
        ))
        self._звірити("K-COL-08", _дня(мета_зони=("neckline",)), (
            ("кольє в декольте", _код("h", "кольє", shine="glossy", drop="collarbone"), НЕ),
            ("кольє до талії", _код("i", "кольє", shine="glossy", drop="waist"), None),
            ("край кольє невідомий", _код("j", "кольє", shine="glossy"), МОВЧИТЬ),
            ("сережки", _код("k", "сережки", shine="glossy"), None),
        ))
        self._звірити("K-COL-08", _дня(мета_зони=("belly",)), (
            ("пояс на талії", _код("l", "пояс", shine="mirror", worn_at="waist"), НЕ),))

    def test_блиск_який_вона_просила(self):
        р = replace(_код("a", "низ", kind="skirt", shine="sparkly"),
                    запис=річ_запису("місце низ | вид спідниця\nблиск скільки блищить").запис)
        self.assertEqual(_осі(р, _день(["hips"]))[1]["K-COL-08"][0], НЕ)
        self.assertNotIn("K-COL-08", _осі(р, _день(["hips"], бажання=[{"блиск.скільки": ["блищить"]}]))[1])

    def test_посадка_за_довшої_лінії(self):
        self._звірити("K-FIT-04", _дня(мета_важливо=("taller",)), (
            ("низька", _код("a", "низ", kind="trousers", rise="low"), НЕ),
            ("висока", _код("b", "низ", kind="trousers", rise="high"), ТАК),
            ("запис мовчить", _код("c", "низ", kind="trousers"), МОВЧИТЬ),
            ("верх", _код("d", "верх", kind="shirt"), None),
        ))


class КрайТеплогоВерхньогоШару(unittest.TestCase):
    """K-OUT-01 (тема 11): у холод довжина теплого верхнього шару поступається теплу — нижчий ярус, а не «ні»."""

    ТЕПЛЕ = {"kind": "coat", "warmth": "warm", "sleeve_length": "wrist", "front_closure": "single_breasted"}

    @staticmethod
    def _у_погоду(смуга, зони=("hips",)):
        return replace(_дня(мета_зони=зони), погода=смуга)

    def test_теплий_шар_лишається_нижчим_ярусом(self):
        for смуга in ("cold", "frost", "deep_frost"):
            for зона, край in (("hips", "hip"), ("legs", "mid_calf")):
                with self.subTest(смуга=смуга, зона=зона):
                    в, осі = _осі(_код("п", "верхній_шар", length=край, **self.ТЕПЛЕ), self._у_погоду(смуга, (зона,)))
                    self.assertNotEqual(в.вирок, НЕ)
                    self.assertEqual(осі["K-FIT-03"][0], ТАК)
                    self.assertIn("K-FIT-03-M", [к for к, _ in в.м_які])
        # край деінде — яруса не втрачає
        в, _ = _осі(_код("п", "верхній_шар", length="knee", **self.ТЕПЛЕ), self._у_погоду("frost"))
        self.assertNotIn("K-FIT-03-M", [к for к, _ in в.м_які])

    def test_решта_як_була(self):
        тепле = _код("п", "верхній_шар", length="hip", **self.ТЕПЛЕ)
        легке = _код("л", "верхній_шар", length="hip", kind="jacket", warmth="light")
        сукня = _код("с", "сукня", length="hip", kind="dress", warmth="warm")
        for назва, р, смуга in (("теплий день", тепле, "mild"), ("прохолодно", тепле, "cool"), ("нетеплий", легке, "frost"),
                                ("сукня", сукня, "frost")):
            with self.subTest(назва):
                self.assertEqual(_вісь(р, self._у_погоду(смуга)), (НЕ, "hem_at_widest_point_of_goal_zone"))
                self.assertIsNone(постать_і_силует._край_по_теплу(р, self._у_погоду(смуга)))

    def test_виріз_тепло_не_виправдовує(self):
        р = _код("п", "верхній_шар", length="hip", neckline={"shape": "square", "depth": "bust"}, **self.ТЕПЛЕ)
        self.assertEqual(_вісь(р, self._у_погоду("frost", ("hips", "bust"))), (НЕ, постать_і_силует.ВИРІЗ))


class РухДня(unittest.TestCase):
    """K-P0-01: її слово про танець, довгу ходьбу чи спорт — межа; виведений рух і мовчання запису нічого не знімають."""

    ВУЗЬКА = {"kind": "dress", "length": "mid_calf", "stride_room": "restricted"}

    def _вісь(self, р, д):
        в, осі = _осі(р, д)
        return в, осі.get("K-P0-01")

    def test_вузький_крок_і_верх_що_сповзає_не_беремо(self):
        сукня = _код("a", "сукня", **self.ВУЗЬКА)
        бюстьє = _код("b", "верх", kind="top", hold_security="may_slip", sleeve_length="sleeveless",
                      neckline={"shape": "sweetheart", "depth": "bust"})
        for рух in ("dance", "walk_a_lot", "sport"):
            for р, причина in ((сукня, "narrow_step_on_active_day"), (бюстьє, "may_slip_on_active_day")):
                with self.subTest(рух=рух, ід=р.ід):
                    в, вісь = self._вісь(р, _дня(рух=рух))
                    self.assertEqual((в.вирок, вісь), (НЕ, (НЕ, причина)))
        for рух in ("sit", "walk"):
            self.assertIsNone(self._вісь(сукня, _дня(рух=рух))[1])

    def test_не_знає_й_мовчить(self):
        день = _дня(рух="walk_a_lot")
        в, вісь = self._вісь(_код("c", "сукня", kind="dress", length="ankle"), день)
        self.assertEqual(вісь, (МОВЧИТЬ, "freedom_of_movement_unknown"))
        self.assertNotEqual(в.правило, "K-P0-01", "мовчання запису місця не відбирає")
        self.assertEqual(self._вісь(_код("d", "сукня", kind="dress", length="ankle", silhouette="a_line"), день)[1], (ТАК, None))
        for назва, р in (
                ("рукав на плечі тримає верх", _код("e", "верх", kind="shirt", hold_security="may_slip",
                                                   sleeve_length="wrist")),
                ("виріз на плечах тримає верх", _код("f", "верх", kind="shirt", hold_security="may_slip",
                                                    neckline={"shape": "round", "depth": "neck"})),
                ("у штанів ноги нарізно", _код("g", "низ", kind="trousers", length="ankle", stride_room="restricted")),
                ("міні кроку не вкорочує", _код("h", "сукня", kind="dress", length="mid_thigh"))):
            with self.subTest(назва):
                self.assertEqual(self._вісь(р, день)[1], (ТАК, None))

    def test_комплект_судять_його_частини(self):
        р = _код("k", "комплект", parts=[{"kind": "shirt", "slot": "верх"},
                                         {"kind": "skirt", "slot": "низ", "stride_room": "restricted"}])
        self.assertEqual(self._вісь(р, _дня(рух="walk_a_lot"))[1], (НЕ, "narrow_step_on_active_day"))

    def test_виведений_рух_не_її_слово(self):
        с = _сцена()
        с = replace(с, сказала={**с.сказала, "рух": Факт("walk_a_lot", "вивела", "екскурсія")})
        self.assertIsNone(self._вісь(_код("a", "сукня", **self.ВУЗЬКА), під_день.день(с))[1])


class КрайНаЇїЗріст(unittest.TestCase):
    """K-LEN-01: та сама сукня міді на низькій жінці сягає нижче литки, і K-FIT-03 судить її край, а не край моделі."""

    @staticmethod
    def _сукня(см=None):
        р = _код("a", "сукня", kind="dress", length="mid_calf")
        if см is None:
            return р
        мірка = {"value": см, "unit": "cm", "reference": "лінія_плеча", "uncertainty_cm": 9.4}
        return replace(р, поля={**р.поля, "довжина_виробу": Факт(мірка, "крамниця")})

    def test_край_міняється_з_її_зростом(self):
        for зріст, см, вирок in ((152, 122, ТАК), (180, 122, НЕ), (180, 85, ТАК), (152, None, НЕ), (None, 122, НЕ)):
            with self.subTest(зріст=зріст, см=см):
                день = _дня(зріст and {"зріст": зріст}, мета_зони=("legs",))
                self.assertEqual(_вісь(self._сукня(см), день)[0], вирок)

    def test_край_лише_коли_певний(self):
        from ядро.мірка_подолу import край_на_ній
        from ядро.мірки import профіль_суду

        профіль = профіль_суду({"зріст": 152})
        self.assertIsNone(край_на_ній(self._сукня(), профіль), "мірки крамниці нема")
        self.assertIsNone(край_на_ній(self._сукня(122), None), "зросту нема")
        self.assertEqual(край_на_ній(self._сукня(122), профіль)[0], "low_calf")
        self.assertIn("mid_calf", край_на_ній(self._сукня(105), профіль))


if __name__ == "__main__":
    unittest.main()
