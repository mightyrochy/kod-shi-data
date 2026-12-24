"""Верхній шар, взуття й тепло на записах каталогу 22.12 (#6917): що правило каже про справжню річ."""
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase

from ядро import картка, запит, під_день, факти_речі
from ядро.величини import тепло, шар_під_шаром
from ядро.поняття import Ситуація, Факт
from ядро.правила_речі import ЧАСТИНИ
from ядро.річ import читати
from ядро.річ_таблиці import Волокно, Крамниця
from читання_запису import прочитати
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.тести.величини_спільне import _погода, _р
from ядро.тести.тест_н2 import _запис

_РЯДКИ = json.loads(Path(__file__).with_name("фікстури").joinpath("верхній_шар_6917.json").read_text(encoding="utf-8"))["речі"]
РЕЧІ = {назва: читати(_запис(р["id"], р["слот"], тип=р["тип"], мітки_речі=р["мітки_речі"])) for назва, р in _РЯДКИ.items()}
# Крій за таблицею для тих самих речей.
_КРІЙ = {
    "пальто": "place outer layer | kind coat | fit top straight; waist straight | closure front single-breasted",
    "вузьке пальто": "place outer layer | kind coat | fit top fitted; waist fitted | closure front single-breasted",
    "светр": "place top | kind sweater | fit top voluminous; waist loose",
    "букле": "place outer layer | kind coat | fit top straight; waist straight | surface looped | relief visible | "
             "closure front single-breasted | own belt is none | hem knee",
    "пуховик": "place outer layer | kind puffer | fit top straight; waist straight | surface puffer quilted | "
               "thickness thick | closure front single-breasted | own belt is none | hem knee",
    "рукави": "place outer layer | kind jacket | fit top voluminous | sleeve volume wide | collar type stand",
    "оверсайз": "place outer layer | kind coat | fit top voluminous | sleeve volume straight | collar type lapels",
    "рукави й комір": "place outer layer | kind coat | fit top voluminous | sleeve volume wide | collar type lapels",
    "незнімний пояс": "place outer layer | kind blazer | fit top voluminous | sleeve volume straight | collar type lapels",
    "штани": "place bottom | kind trousers | fit hips loose | toward hem flares | hem floor",
}


def _крій(назва):
    return replace(РЕЧІ[назва], запис=прочитати(_КРІЙ[назва], РЕДАКЦІЯ))


ПРАВИЛА = {к: п for частина in ("верхній_одяг", "погода", "взуття_й_сумки") for к, п in ЧАСТИНИ[частина].ПРАВИЛА}


def _день(погода=None, профіль=None, **сказала):
    поля = {п: Факт(в, "форма") for п, в in {"смуга_погоди": погода, **сказала}.items() if в is not None}
    return під_день.день(Ситуація(1, поля), профіль=профіль)


class ПравилаРечі(TestCase):
    def test_оверсайз_називає_що_саме_відкрите(self):
        """K-OUT-38: картка радить закрити саме ті отвори, крізь які дме."""
        холод = _день("cold")
        for назва, де, чим in (("рукави", "sleeves", ("рукавички",)), ("оверсайз", "neck", ("шарф",)),
                               ("рукави й комір", "sleeves_and_neck", ("рукавички", "шарф"))):
            with self.subTest(назва):
                вирок = ПРАВИЛА["K-OUT-38"](_крій(назва), холод)
                self.assertEqual(вирок, ("так", "oversize_lets_wind_in", {"open": де}))
                речення = картка.слова_знахідки(*вирок[1:])["дія"]
                self.assertEqual([с for с in ("рукавички", "шарф") if с in речення], list(чим))
        self.assertIsNone(ПРАВИЛА["K-OUT-38"](_крій("вузьке пальто"), холод))

    def test_оверсайз_не_радить_того_що_вже_вдягнено(self):
        """Звірка #6942: у 147 із 625 складів картка радила шарф чи рукавички, які в образі вже є."""
        від = {"open": "sleeves_and_neck"}
        for місця, лишилось in (((), від), (("сукня", "взуття"), від), (("шарф",), {"open": "sleeves"}),
                                (("рукавички",), {"open": "neck"}), (("шарф", "рукавички"), None)):
            with self.subTest(місця=місця):
                self.assertEqual(картка._без_прикритого(від, місця), лишилось)
        заява = SimpleNamespace(ід="з1", код="oversize_lets_wind_in", правило="K-OUT-38", речі=(1,), адресат="картка",
                                значення={"факти": {"open": "neck"}})
        for місця, скільки in ((("взуття",), 1), (("шарф",), 0)):
            знахідки, _ = картка._заяви_вироку(SimpleNamespace(заяви=(заява,)), {1: "п"}, (), місця=місця)
            self.assertEqual(len(знахідки), скільки)

    def test_зимове_міряють_поверх_шарів_і_за_звичайної_посадки(self):
        """K-OUT-30: корпус виймає лише оголошений оверсайз і те, що тягнеться."""
        for назва in ("пальто", "вузьке пальто", "пуховик"):
            with self.subTest(назва):
                self.assertEqual(ПРАВИЛА["K-OUT-30"](_крій(назва), _день("frost")),
                                 ("так", "close_winter_layer_needs_room"))
                self.assertIsNone(ПРАВИЛА["K-OUT-30"](_крій(назва), _день("mild")))
        for назва in ("оверсайз", "незнімний пояс"):    # оверсайз; піджак — шар під зимовим
            self.assertIsNone(ПРАВИЛА["K-OUT-30"](_крій(назва), _день("frost")), назва)

    def test_сіль_лише_там_де_сніг_тане(self):
        """K-OUT-44: сухий мороз реагентом не роз'їдає, якщо вона сама про сіль не сказала."""
        вовняне = replace(РЕЧІ["накинути"], запис=прочитати("place outer layer | material wool coating; where outside", РЕДАКЦІЯ))

        def каже(**день):
            return ПРАВИЛА["K-OUT-44"](вовняне, _день(опади="snow", **день)) is not None

        self.assertEqual([каже(погода=п) for п in ("frost", "deep_frost")], [True, False])
        self.assertTrue(каже(погода="deep_frost", реагенти=True))
        self.assertIn("одразу після виходу", картка.слова_знахідки("salt_slush_warmer_wears_faster", {})["дія"])

    def test_шовк_у_сніг(self):
        """K-WEA-08: мокрий шовк втрачає вигляд; у суху погоду хустка просто прикраса."""
        хустка = _р("хустка", "place scarf | kind square scarf | material satin or silk; where outside", дані_крамниці=Крамниця(
            склад=(Волокно("shell", "silk", 100),)))
        for опади, каже in (("snow", True), ("sleet", True), ("none", False)):
            with self.subTest(опади=опади):
                вирок = ПРАВИЛА["K-WEA-08"](хустка, _день("frost", опади=опади))
                self.assertEqual((вирок or (0, 0))[1] == "silk_scarf_in_snow", каже)
        self.assertIsNotNone(картка.слова_знахідки("silk_scarf_in_snow", {"precipitation": "snow"}))


class ШарПідШаром(TestCase):
    def _заяви(self, шар, *під, смуга="frost"):
        вимір = шар_під_шаром.виміряти([_крій(шар), *(_крій(п) for п in під)], _погода(смуга))
        return вимір, {код: факти for код, факти, _ in вимір.заяви}

    def test_спірна_пара_не_вміщає_і_не_відмовляє(self):
        """K-OUT-06: таблиця викрійників сперечається про напівприлегле пальто над вільним светром."""
        вимір, заяви = self._заяви("пальто", "светр")
        self.assertNotIn("outer_will_not_fit_over_bulky", заяви)
        self.assertEqual(шар_під_шаром.стани(вимір)["K-OUT-06"], {"стан": "немає_входу", "поле": "припуск"})
        # ремонт такої пари не боїться: причини, яку він лагодить, у ній нема
        self.assertNotIn("outer_will_not_fit_over_bulky", шар_під_шаром.причини((), None, вимір=вимір)[1])
        self.assertIn("outer_will_not_fit_over_bulky", self._заяви("вузьке пальто", "светр")[1])

    def test_букле_й_пуховик_об_ємні_за_звичайної_посадки(self):
        """K-OUT-21, K-OUT-22: об'єм дає вид речі, а не лише вільний крій."""
        for шар, чим in (("букле", "pile"), ("пуховик", "filling")):
            with self.subTest(шар):
                self.assertEqual(self._заяви(шар, "штани")[1].get("volume_not_cancelled_by_volume"), {"bulk": чим})

    def test_довжину_проти_краю_під_нею_вирішило_тепло(self):
        """K-OUT-01: у мороз картка каже про довжину лише там, де край сходиться з подолом під ним."""
        букле = replace(РЕЧІ["букле"], запис=прочитати(
            "place outer layer | kind coat | hem knee | closure front single-breasted", РЕДАКЦІЯ))
        сукні = {рівень: _р("с", f"place dress | kind dress | hem {рівень}") for рівень in ("knee", "floor")}
        for рівень, каже in (("knee", True), ("floor", False)):
            with self.subTest(рівень):
                речі, день = [букле, сукні[рівень]], _погода("frost")
                факти, = (ф for код, ф, _, _ in тепло.причини(речі, день, вдягнено={"с": {"hem_visible": "yes"}})[0]
                          if код == "outer_length_state_chosen_for_warmth")
                self.assertEqual("hems_meet_at" in факти, каже)
                self.assertEqual("заради тепла" in (картка.слова_знахідки("outer_length_state_chosen_for_warmth", факти) or ""),
                                 каже)


class НосокНаКартці(TestCase):
    def test_форма_носка_є_фактом_вигляду(self):
        """K-SHO-12: пояснити вибір пари носком можна лише тоді, коли картка бачить його в записі."""
        for рядки, слово in (("place shoes | kind pumps | shoe toe shape pointed", "гострий"),
                             ("place shoes | kind pumps | shoe toe shape ?", None),
                             ("place scarf | kind square scarf", None)):
            with self.subTest(рядки):
                вигляд = факти_речі.для_картки(SimpleNamespace(запис=прочитати(рядки, РЕДАКЦІЯ)), погода=False)[1]
                self.assertEqual(вигляд.get("toe"), слово)
        self.assertIn("toe", запит.ПОЛЯ_ВИГЛЯДУ)
