"""Краї шарів теми 11 проходять від записаних речей і носіння до картки й запиту."""
import json
from pathlib import Path
from unittest import TestCase

from ядро import картка, запит, знання, пул, розбір, суд
from ядро.величини import краї_шарів
from ядро.тести.величини_спільне import _із_записами, _погода, _р
from ядро.поняття import Ситуація, Вирок
from ядро.річ_таблиці import Крамниця
from ядро.тести.тест_н2 import _відповідь, _запис, _облік
from ядро.тести.записи_проб import місце_слота

_ФІКСТУРИ = Path(__file__).with_name("фікстури")
_ПАЛЬТО = "ж-04769@bella-bicchi.com"
_СУКНЯ = "ж-00001@bella-bicchi.com"
_ВЗУТТЯ = "ж-08682@emmeliedelage.com"
_ВЕРХ = "ж-01634@bella-bicchi.com"
_БЛИЗЬКО = "outer_edges_nearly_coincide"
_ПУНКТ = "excess.layer_hems_apart"
_ПРАВИЛА = ("K-OUT-03", "K-OUT-04", "K-OUT-43")
# Нові записи речей, що йдуть добором: мірки крамниці лишаються з рядка каталогу.
_ЗАПИСИ = {
    _ПАЛЬТО: "place outer layer | kind coat | hem {} | sleeve below elbow | surface smooth | "
             "material wool coating; where outside | closure front single-breasted",
    _СУКНЯ: "place dress | kind dress | hem {} | sleeve cap | material woven cotton or viscose; where outside",
    _ВЗУТТЯ: "place shoes | kind flat ankle boots | shoe top ends at ankle",
    _ВЕРХ: "place top | kind blouse | hem widest hips | sleeve below elbow",
}
_КРАЇ = {_ПАЛЬТО: "mid-thigh / knee", _СУКНЯ: "widest calf / floor"}
# Пуховик, шуба з екохутра, дублянка, лляний тренч і пальта, яких вид прямо не називає.
ВКОРОТИТИ = (
    ("kind puffer | material raincoat fabric; where outside", Крамниця(), "no"),
    ("kind fur coat | surface fluffy | material fur; where outside", Крамниця(), "no"),
    ("kind shearling coat | material shearling; where outside", Крамниця(), "no"),
    ("kind trench | surface smooth | material linen; where outside", Крамниця(), "yes"),
    ("kind coat | material raincoat fabric; where outside | material padding; where inside", Крамниця(), "no"),
    ("kind jacket | material raincoat fabric; where outside", Крамниця(наповнювач="synthetic"), "no"),
    ("kind jacket | surface looped | material fleece; where outside", Крамниця(), "no"),
    ("kind coat | surface looped | material boucle; where outside", Крамниця(), "no"),
    # короткий ворс пальтової вовни — рівна тканина; той самий ворс овчини чи над утепленням — ні
    ("kind coat | surface short pile | material wool coating; where outside", Крамниця(), "yes"),
    ("kind coat | surface short pile / fluffy | material wool coating; where outside", Крамниця(), "no"),
    ("kind coat | surface short pile | material shearling; where outside", Крамниця(), "no"),
    ("kind coat | surface short pile | material wool coating; where outside", Крамниця(наповнювач="synthetic"), "no"),
)


def _мітка(рядок, **зміни):
    """Змінює тільки поля мірки довжини у вже записаній речі."""
    мірки = рядок["мірки_крамниці"]
    довжина = {**мірки["довжина_виробу"], **зміни}
    return dict(рядок, мірки_крамниці={**мірки, "довжина_виробу": довжина})


class КраїШарів(TestCase):
    @classmethod
    def setUpClass(cls):
        """Бере записи з двох зафіксованих доборів Bella Bicchi й запис сорочки."""
        cls.рядки = {}
        for назва in ("тканини_картки.json", "назва_речі_з_запису.json"):
            дані = json.loads((_ФІКСТУРИ / назва).read_text(encoding="utf-8"))
            for рядок in дані["рядки"]:
                if рядок["id"] in (_ПАЛЬТО, _СУКНЯ, _ВЗУТТЯ):
                    cls.рядки[рядок["id"]] = dict(рядок, ціна=1200)
        cls.рядки[_ВЕРХ] = _запис(_ВЕРХ, "верх", мірки_крамниці={"довжина_виробу": dict(
            cls.рядки[_ПАЛЬТО]["мірки_крамниці"]["довжина_виробу"], value=114, uncertainty_cm=0)})

    def _вирок(self, пальто=None, сукня=None, *, зовні="yes", під="yes", видно=None, третій=False, зріст=None, краї=_КРАЇ):
        """Читає відповідь складання з мірками й видимістю кожного подолу."""
        день = Ситуація(1)
        рядки = [пальто or self.рядки[_ПАЛЬТО], сукня or self.рядки[_СУКНЯ], self.рядки[_ВЗУТТЯ]]
        if третій:
            рядки.append(self.рядки[_ВЕРХ])
        добір = _із_записами(пул.зібрати(день, 1, 37, рядки),
                             {ід: запис.format(краї.get(ід)) for ід, запис in _ЗАПИСИ.items()})
        адреси = _облік(добір)
        носіння = [{"item": адреси[_ПАЛЬТО], "hem_visible": зовні},
                   {"item": адреси[_СУКНЯ], "hem_visible": під, "visible_under_coat": видно}]
        if третій:
            носіння.append({"item": адреси[_ВЕРХ], "hem_visible": "yes"})
        відповідь = _відповідь(outfits=[{"id": "o1", "items": list(адреси.values()), "worn": носіння}])
        образ, = розбір.прочитати(відповідь, "складання", добір)
        профіль = знання.профіль_суду({"мірки": {"зріст": зріст}})
        вирок = суд.судити(образ, день, добір, профіль)
        self.assertIsInstance(вирок, Вирок, вирок)
        return вирок, образ, добір, день, адреси

    def _стан(self, вирок, стан):
        """Звіряє стан правила і спільного пункту про краї."""
        self.assertEqual(вирок.чекліст["K-OUT-03"]["стан"], стан)
        self.assertEqual(вирок.чекліст[_ПУНКТ]["стан"], стан)
        self.assertFalse([з for з in вирок.заяви if з.правило in _ПРАВИЛА])

    def test_два_подоли_однієї_покупки(self):
        """K-OUT-03. Один запис про видимий край не визначає, чи видно обидва подоли."""
        сукня = "place dress | kind dress | hem knee"
        жакет = "place outer layer | kind blazer | hem knee"
        окремо = [_р("0", сукня), _р("1", жакет)]
        комплект = [_р("к", f"place set | kind matching set\n+\n{сукня}\n+\n{жакет}")]
        for речі, як in ((окремо, {}), (комплект, {}), (комплект, {"к": {"hem_visible": "yes"}})):
            with self.subTest(запис=речі[0].слот, як=як):
                вимір = краї_шарів.виміряти(речі, None, вдягнено=як)
                self.assertEqual(краї_шарів.стани(вимір)["K-OUT-03"],
                                 {"стан": "немає_входу", "поле": "видимість обох подолів"})

    def test_збіг_рівня_доходить_до_вибору_з_порадою_підшити(self):
        """K-OUT-03 і K-OUT-43: краї на одному рівні — зауваження з ремонтом; стилістка читає, що довший край можна підшити.
        Картка про вигляд країв мовчить (#6778)."""
        вирок, образ, добір, день, адреси = self._вирок(
            сукня=_мітка(self.рядки[_СУКНЯ], value=95), краї=dict.fromkeys(_КРАЇ, "knee"))
        заява, = [з for з in вирок.заяви if з.правило in _ПРАВИЛА]
        self.assertEqual((заява.код, заява.значення["факти"]),
                         (_БЛИЗЬКО, {"level": "knee", "outer_can_be_shortened": "yes"}))
        self.assertCountEqual(заява.речі, [адреси[_ПАЛЬТО], адреси[_СУКНЯ]])
        склад = картка.зібрати(образ, вирок, None, добір, (), ситуація=день)
        self.assertFalse([з for з in склад.заяви_картки if з["код"] == _БЛИЗЬКО and "для_неї" in з])
        вибір = запит.запит("вибір", добір, день, {}, образи=(образ,), вироки={образ.ід: вирок})
        тіло = json.loads(вибір.модель["messages"][0]["content"])
        for частина in ("can be hemmed", "moves the pockets, lapels and fastening"):
            self.assertIn(частина, тіло["task"]["statement_codes"][_БЛИЗЬКО])
        знахідка, = [з for з in тіло["verdict"][0]["findings"] if з["code"] == _БЛИЗЬКО]
        self.assertEqual(знахідка["values"]["outer_can_be_shortened"], "yes")

    def test_пуховик_хутро_й_дублянку_не_вкорочують(self):
        """K-OUT-43: пуховик, шуба, дублянка й утеплене дістають «no», полотно — «yes»."""
        for запис, крамниця, можна in ВКОРОТИТИ:
            with self.subTest(запис=запис, крамниця=крамниця.наповнювач):
                шар = _р("п", f"place outer layer | hem knee | {запис}", дані_крамниці=крамниця)
                сукня = _р("с", "place dress | kind dress | hem knee")
                вимір = краї_шарів.виміряти([шар, сукня], _погода("cool"), вдягнено={"п": {"unbuttoned": "yes"}})
                (факти, _), = вимір.близькі
                self.assertEqual(факти["outer_can_be_shortened"], можна)

    def test_без_двох_видимих_країв_немає_заяви(self):
        """Відрізняє невідомий поділ від явно прихованого."""
        for носіння, стан in (({"під": "no"}, "нема_чого"), ({"видно": "no"}, "нема_чого")):
            with self.subTest(носіння=носіння):
                вирок, *_ = self._вирок(**носіння)
                self._стан(вирок, стан)

    def test_подол_під_шаром_видно_за_довжиною_й_полами(self):
        """K-OUT-03. Край верхнього шару видно завжди. Довший подол видно з-під нього, коротший — лише за розведених піл."""
        рівно = {"сукня": _мітка(self.рядки[_СУКНЯ], value=95), "краї": dict.fromkeys(_КРАЇ, "knee")}
        for назва, пара, носіння, заяв in (
                ("різні", {}, {"зовні": None, "під": None}, 0),
                ("рівно, про пальто не сказано", рівно, {"зовні": None}, 1),
                ("рівно під однобортним, яке носять відкритим", рівно, {"під": None}, 1)):
            with self.subTest(назва):
                вирок, *_ = self._вирок(**пара, **носіння)
                self.assertEqual(вирок.чекліст["K-OUT-03"]["стан"], "суджено")
                self.assertEqual(вирок.чекліст[_ПУНКТ]["стан"], "суджено")
                self.assertEqual(len([з for з in вирок.заяви if з.код == _БЛИЗЬКО]), заяв)

    def test_без_рівня_мірки_не_свідчать_про_збіг(self):
        """Крамнична довжина доводить лише велику різницю: рівня нема — однакові числа лишають правило без входу."""
        без_рівня = dict.fromkeys(_КРАЇ, "?")
        вирок, *_ = self._вирок(dict(self.рядки[_ПАЛЬТО], мірки_крамниці={}), краї=без_рівня)
        self._стан(вирок, "немає_входу")
        сукня = _мітка(self.рядки[_СУКНЯ], uncertainty_cm=0)
        for поля in ({}, {"reference": "талія"}, {"reference": None}, {"uncertainty_cm": None}, {"uncertainty_cm": 2},
                     {"value": 119, "uncertainty_cm": 1}, {"value": [119, 121]}, {"by_size": {"S": 119, "M": 120}}):
            with self.subTest(поля=поля):
                пальто = _мітка(self.рядки[_ПАЛЬТО], **{"value": 120, "uncertainty_cm": 0, **поля})
                вирок, *_ = self._вирок(пальто, сукня, краї=без_рівня)
                self._стан(вирок, "немає_входу")

    def test_велика_різниця_мірок_спростовує_збіг_рівня(self):
        """K-OUT-03: «at least four inches» у будь-який бік між серединами мірок — різниця, хоч рівень той самий чи сусідній і
        хоч яка похибка мірки: дві названі довжини певніші за сходинку, прочитану з двох різних фото."""
        for похибка in (0, 9.4):
            пальто, сукня = (_мітка(self.рядки[ід], uncertainty_cm=похибка) for ід in (_ПАЛЬТО, _СУКНЯ))
            for розрив, заяв in ((-10.2, 0), (-10, 0), (-9, 1), (0, 1), (9.8, 1), (10, 0), (10.8, 0)):
                with self.subTest(розрив=розрив, похибка=похибка):
                    вирок, *_ = self._вирок(_мітка(пальто, value=120 + розрив), сукня, краї=dict.fromkeys(_КРАЇ, "knee"))
                    self.assertEqual(вирок.чекліст["K-OUT-03"]["стан"], "суджено")
                    self.assertEqual(len([з for з in вирок.заяви if з.правило in _ПРАВИЛА]), заяв)

    def test_рівень_на_тілі_судить_без_сантиметрів(self):
        """Той самий рівень — зауваження; певні сусідні — різниця понад долоню корпусу; пів щабля — м'яке «близько» без
        замін; два сусідні слова — край між ними, і через щабель від такого самого — «не знаю», як і без довжини."""
        def стан(пальто, подол, вид="dress", **як):
            місце = "сукня" if вид == "dress" else "низ"
            речі = [_р("п", f"place outer layer | kind coat | hem {пальто} | closure front single-breasted"),
                    _р("с", f"place {місце_слота(місце)} | kind {вид} | hem {подол}")]
            вимір = краї_шарів.виміряти(речі, _погода(як.pop("смуга", "cool")), вдягнено={"п": як} if як else None)
            заяви, _ = краї_шарів.причини(речі, None, вимір=вимір)
            return краї_шарів.стани(вимір)["K-OUT-03"], [(код, ф, іди) for код, ф, іди, _ in заяви]

        литка, стегна, коліно = "widest calf", "widest hips", "knee"
        # тканини цей запис не каже, тож підшивати не радимо
        близько = [(_БЛИЗЬКО, {"level": "mid_calf", "outer_can_be_shortened": "no"}, ("п", "с"))]
        суджено = {"стан": "суджено"}
        self.assertEqual(стан(литка, литка), (суджено, близько))
        self.assertEqual(стан(литка, литка, "skirt"), (суджено, близько))
        self.assertEqual(стан(литка, литка, "trousers"), ({"стан": "нема_чого"}, []))
        self.assertEqual(стан(стегна, литка), (суджено, []))
        self.assertEqual(стан("floor", литка), (суджено, []))
        майже = [(_БЛИЗЬКО, {"gap": "close", "outer_can_be_shortened": "no"}, ("п", "с"))]
        for пальто, подол, вихід in (
                (коліно, "below knee", (суджено, [])), ("below knee", коліно, (суджено, [])),
                ("ankle", "below calf", (суджено, [])), ("mid-thigh", "mid-thigh / above knee", (суджено, майже)),
                ("knee / below knee", "below knee / widest calf", ({"стан": "немає_входу", "поле": "точніші мірки подолів"}, []))):
            with self.subTest(пальто=пальто, подол=подол):
                self.assertEqual(стан(пальто, подол), вихід)
        self.assertEqual(стан("mid-thigh / above knee", коліно), (суджено, []))    # півтора щабля — уже видно різницю
        # подол, нижчий за застебнуте пальто, визирає; вищий схований
        self.assertEqual(стан(коліно, "knee / below knee", смуга="cold"), (суджено, майже))
        self.assertEqual(стан("below knee", коліно, unbuttoned="no"), (суджено, []))
        self.assertEqual(стан("?", коліно), ({"стан": "немає_входу", "поле": "довжина виробу"}, []))
        невидимо = {"стан": "немає_входу", "поле": "видимість обох подолів"}
        self.assertEqual(стан(литка, литка, смуга="cold"), (невидимо, []))
        self.assertEqual(стан(литка, литка, unbuttoned="no"), (невидимо, []))
        self.assertEqual(стан(литка, литка, смуга="cold", unbuttoned="yes"), (суджено, близько))
        # K-OUT-01: у мороз довжину вирішує тепло, і про краї правило мовчить
        for смуга in ("frost", "deep_frost"):
            self.assertEqual(стан(литка, литка, смуга=смуга, unbuttoned="yes"), ({"стан": "нема_чого"}, []))
            self.assertEqual(стан("?", коліно, смуга=смуга), ({"стан": "нема_чого"}, []))
            # куртка до стегон довжиною не гріє: про її край кажемо, як завжди
            self.assertEqual(стан("widest hips", "widest hips / mid-thigh", смуга=смуга), (суджено, майже))

    def test_на_холоді_міняють_подол_а_не_пальто(self):
        """K-OUT-01: довжину верхнього шару в холод вибирає тепло, тож заміну шукаємо для спідниці чи сукні."""
        речі = [_р("п", "place outer layer | kind coat | hem widest calf"),
                _р("с", "place dress | kind dress | hem widest calf")]
        for смуга, пальто in (("cold", False), ("cool", True)):
            вимір = краї_шарів.виміряти(речі, _погода(смуга), вдягнено={"п": {"unbuttoned": "yes"}})
            self.assertEqual([краї_шарів.можна_ремонтувати(вимір, ід) for ід in ("п", "с")], [пальто, True])

    def test_другий_непевний_подол_лишає_причину(self):
        """Заміна спідниці не прибирає причини, доки під тим самим пальтом є подол, про який вона теж стоїть."""
        пальто = _р("п", "place outer layer | kind coat | hem widest calf")
        спідниця = _р("с", "place bottom | kind skirt | hem widest calf")
        туніка = _р("в", "place top | kind tunic | hem below calf / ankle / floor")
        видно = {"п": {"unbuttoned": "yes"}, "в": {"hem_visible": "yes"}}
        for речі, очікуємо in (([пальто, спідниця], [False, True]), ([пальто, спідниця, туніка], [False, False])):
            with self.subTest(речей=len(речі)):
                вимір = краї_шарів.виміряти(речі, _погода("cold"), вдягнено=видно)
                self.assertTrue(вимір.близькі)
                self.assertEqual([краї_шарів.можна_ремонтувати(вимір, ід) for ід in ("п", "с")], очікуємо)

    def test_пальто_закриває_піджак(self):
        """K-OUT-05: подол чи рукав піджака з-під коротшого шару — зауваження; під довшим — ні; кофту не судимо."""
        def заяви(шар, під):
            речі = [_р("ш", f"place outer layer | {шар}"), _р("п", f"place outer layer | {під}")]
            вимір = краї_шарів.виміряти(речі, _погода("cool"))
            return ([(код, ф["edge"]) for код, ф, _, _ in краї_шарів.причини(речі, None, вимір=вимір)[0]],
                    краї_шарів.стани(вимір)["K-OUT-05"]["стан"])

        def річ(вид, край, рукав="wrist"):
            return f"kind {вид} | hem {край} | sleeve {рукав}"

        стегна, талія = "widest hips", "waist"
        піджак, коротка = річ("blazer", стегна), річ("jacket", талія)
        код = "jacket_peeks_under_coat"
        self.assertEqual(заяви(коротка, піджак), ([(код, "hem")], "суджено"))
        self.assertEqual(заяви(річ("jacket", "knee"), піджак), ([], "суджено"))
        self.assertEqual(заяви(річ("jacket", "knee", "elbow"), піджак), ([(код, "sleeve")], "суджено"))
        self.assertEqual(заяви(річ("jacket", "knee", "sleeveless"), піджак), ([], "суджено"))
        self.assertEqual(заяви(річ("jacket", стегна), піджак), ([], "суджено"))    # обидва до стегон: не визирає
        self.assertEqual(заяви(коротка, річ("cardigan", стегна)), ([], "нема_чого"))
        self.assertEqual(заяви(річ("cardigan", талія), піджак), ([], "нема_чого"))    # пальта над жакетом нема

    def test_хто_поверх_кого(self):
        """K-OUT-05: пальто — поверх куртки, куртка — поверх жакета; верх комплекту — під окремою річчю того самого щабля."""
        костюм = "place set | kind matching set\n+\nplace outer layer | kind {}\n+\nplace bottom | kind trousers"
        for верх, під, зовні in (("coat", "jacket", "а"), ("puffer", "bomber", "а"), ("jacket", "blazer", "а"),
                                 ("jacket", "blazer / jacket", None), ("coat", "blazer / jacket", "а"),
                                 ("jacket", "denim jacket", None), ("coat", "trench", None), ("cardigan", "blazer", None)):
            for окремо in (True, False):
                а = _р("а", f"place outer layer | kind {верх}")
                б = _р("б", f"place outer layer | kind {під}" if окремо else костюм.format(під))
                шари = [ш for ш in краї_шарів.шари((б, а), {}) if ш.слот == "верхній_шар"]
                порядок = краї_шарів._порядок(шари)
                очікуємо = "а" if not окремо and верх in ("jacket", "coat") else зовні
                with self.subTest(верх=верх, під=під, окремо=окремо):
                    self.assertEqual(порядок and порядок[0].ід, очікуємо)

    def test_щабель_high_hip_проти_hip_жакет_не_визирає(self):
        """Куртка біля кісток таза над жакетом по стегнах — щабель, узятий на око: не знаємо, не кажемо."""
        def вимір(шар, під):
            речі = [_р("ш", f"place outer layer | kind jacket | hem {шар} | sleeve wrist"),
                    _р("п", f"place outer layer | kind blazer | hem {під} | sleeve wrist")]
            в = краї_шарів.виміряти(речі, _погода("cool"))
            return [ф["edge"] for _, ф, _, _ in краї_шарів.причини(речі, None, вимір=в)[0]], \
                краї_шарів.стани(в)["K-OUT-05"]["стан"]

        таз, стегна = "hip bones", "widest hips"
        self.assertEqual(вимір(таз, стегна), ([], "немає_входу"))
        self.assertEqual(вимір(таз, "mid-thigh"), (["hem"], "суджено"))
        self.assertEqual(вимір("waist", стегна), (["hem"], "суджено"))

    def test_три_краї_можуть_бути_каскадом(self):
        """K-OUT-04: три видимі краї, крок між якими запис не розрізняє, можуть бути задумом — «не знаю», без докору. Коли
        внутрішній край певно далеко, каскаду нема, і про збіг кажемо."""
        def заяви(сорочка):
            речі = [_р("п", "place outer layer | kind coat | hem widest calf"),
                    _р("с", "place dress | kind dress | hem widest calf"),
                    _р("в", f"place top | kind tunic | hem {сорочка}")]
            видно = {"п": {"unbuttoned": "yes"}, "в": {"hem_visible": "yes"}}
            вимір = краї_шарів.виміряти(речі, _погода("cool"), вдягнено=видно)
            return (len(краї_шарів.причини(речі, None, вимір=вимір)[0]), краї_шарів.стани(вимір)["K-OUT-04"]["стан"])

        self.assertEqual(заяви("widest calf"), (0, "немає_входу"))
        self.assertEqual(заяви("widest hips"), (1, "суджено"))
