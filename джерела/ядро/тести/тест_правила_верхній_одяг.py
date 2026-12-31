"""Верхній одяг у доборі й суді. До записаних сцен і каталогу додано контрольні зміни
опадів, покриття дороги й матеріалу для розрізнення причин догляду."""
import json
import unittest
from dataclasses import replace
from pathlib import Path

from читання_запису import прочитати

from ядро import придатність, під_день, пул, ситуація, суд
from ядро.поняття import Річ, Ситуація, Факт
from ядро.правила_речі import верхній_одяг as в
from ядро.правила_речі.основа import МОВЧИТЬ, НЕ, ТАК
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.річ import читати
from ядро.річ_таблиці import Волокно, Крамниця
from ядро.тести.записи_проб import день_прохання, речі_проб, річ_запису, рядок_запису
from ядро.тести.ситуації import повна_відповідь, прогнати
from ядро.тести.тест_н2 import _запис

ДАТА = "2026-11-30"
def _шар(рядки="", **поля):
    """Верхній шар із відповідей запису; нові рядки — деталі."""
    return річ_запису("place outer layer | " + рядки, "шар", **поля)


ФІКСТУРА = json.loads((Path(__file__).parent / "фікстури" / "правила_верхній_одяг.json").read_text(encoding="utf-8"))
СЦЕНИ = ФІКСТУРА["сцени"]


def _день(назва, правки=None, ще=None, дописала=""):
    """День записаної сцени: її слова й складена відповідь розмови → Ситуація → `під_день.день`. `правки` — її рука на
    картці (поле → значення) після розмови, як поля форми сцени; `ще` — ключі, додані до відповіді розмови, з уривками
    з `дописала` — її слів, дописаних до слів сцени."""
    сцена = СЦЕНИ[назва]
    слова = сцена["слова"] + дописала
    відповідь = {**сцена["відповідь"], **(ще or {})}
    тіло = json.dumps(повна_відповідь({"reply": "Записала.", "need": "case", **відповідь}), ensure_ascii=False)
    с, збій, _ = прогнати([{"хто": "вона", "текст": слова}], [{"текст": тіло}], дата=ДАТА)
    assert збій is None, збій
    for поле, значення in {**сцена["форма"], **(правки or {})}.items():
        с = ситуація.правка(с, поле, значення, ДАТА)
    return під_день.день(с)


def _рядок(назва):
    ід = ФІКСТУРА["назви"][назва]
    return _запис(ід, "верхній_шар", тип=ФІКСТУРА["типи"][ід], фото=["https://example.com/a"],
                 запис=ФІКСТУРА["записи"][ід])


РЕЧІ = {назва: читати(_рядок(назва)) for назва in ФІКСТУРА["назви"]}
ПРАВИЛА = dict(в.ПРАВИЛА)


def _вісь(код, назва, д):
    return ПРАВИЛА[код](РЕЧІ[назва], д)


class Записи(unittest.TestCase):
    def test_речі_фікстури_читаються_верхнім_шаром_без_збоїв(self):
        for назва, річ in РЕЧІ.items():
            with self.subTest(річ=назва):
                self.assertEqual((річ.слот, річ.збої), ("верхній_шар", ()))


class Тренч(unittest.TestCase):
    """K-OUT-20: порада про утеплення для плащової оболонки."""

    def test_пальто_з_плащової_тканини_в_мороз_з_умовою(self):
        for сцена in ("ж8_зима", "ж3_мороз_зміна_з_чату", "ж7_мороз_без_відкритого"):
            with self.subTest(сцена=сцена):
                self.assertEqual(_вісь("K-OUT-20", "тренч", _день(сцена)), (ТАК, "trench_counted_as_warm_layer"))

    def test_застереження_стосується_плащової_оболонки_в_холодну_погоду(self):
        мороз = _день("ж3_мороз_зміна_з_чату")
        for назва in ("тренч утеплений", "вовняне пальто", "синтетичний жакет", "шкіряна куртка"):
            with self.subTest(річ=назва):
                self.assertIsNone(_вісь("K-OUT-20", назва, мороз))
        # Без її слів про погоду день бере одну погоду з норми місяця (#6433), тож ж7 тут — з названою теплою.
        for сцена, правки in (("ж1_робота_дощ_замша", None), ("ж7_звичайний_день_кеди", {"смуга_погоди": "mild"})):
            with self.subTest(сцена=сцена):
                self.assertIsNone(_вісь("K-OUT-20", "тренч", _день(сцена, правки)))

    def test_плащ_доступний_і_закриває_потребу_в_теплі_лише_за_теплим_записом(self):
        тренч, утеплений = (_рядок(назва) for назва in ("тренч", "тренч утеплений"))
        вовняний = dict(тренч, id="вовняний-тренч", запис=прочитати(
            тренч["запис"]["рядки"].replace("warms moderately", "warms well"), РЕДАКЦІЯ,
            Крамниця(склад=(Волокно("shell", "wool", 100),))).в_json())
        for смуга, опади in (("cold", "rain"), ("frost", "none")):
            with self.subTest(смуга=смуга):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "форма"), "опади": Факт(опади, "форма")})
                каталог = [тренч, утеплений, вовняний]
                добір = пул.зібрати(день, 1, 31, каталог)
                self.assertEqual({р["ід"] for р in добір.речі}, {р["id"] for р in каталог})
                self.assertEqual(добір.виконання.групи["outerwear"], (frozenset({утеплений["id"], вовняний["id"]}),))
                self.assertEqual(добір.осі_речей[тренч["id"]]["K-OUT-20"][:2],
                                 (ТАК, "trench_counted_as_warm_layer"))
                for теплий in (утеплений, вовняний):
                    self.assertNotIn("K-OUT-20", добір.осі_речей[теплий["id"]])


class ЛишеЗахист(unittest.TestCase):
    """K-OUT-20: плащова оболонка без вовни й утеплення; вид «тренч» каже це й тоді, коли тканини не видно."""
    БАВОВНА = {"склад": (Волокно("shell", "cotton", 100),)}

    @staticmethod
    def _рядки(вид="trench", матеріал="raincoat fabric; where outside", гріє="moderately"):
        return (f"place outer layer | kind {вид} | material {матеріал} | warms {гріє} | sleeve wrist | hem below knee | "
                "closure front double-breasted")

    def _захист(self, *рядки, крамниця=БАВОВНА, **зміни):
        return придатність.лише_захист(річ_запису(self._рядки(*рядки, **зміни), дані_крамниці=Крамниця(**крамниця)))

    def test_плащова_оболонка_лише_захищає(self):
        self.assertTrue(self._захист())
        self.assertTrue(self._захист(крамниця={}))   # «склад без вовни або не оголошений»
        self.assertTrue(self._захист(матеріал="?"))
        self.assertTrue(self._захист(вид="raincoat"))
        self.assertTrue(self._захист(вид="coat"))
        self.assertTrue(self._захист(гріє="moderately / well", крамниця={**self.БАВОВНА, "наповнювач": "none"}))

    def test_вовна_утеплення_й_пальтова_тканина_гріють(self):
        for крамниця, зміни in (({"склад": (Волокно("shell", "wool", 70),)}, {}),
                                ({"наповнювач": "down"}, {}), ({"наповнювач": "synthetic"}, {}),
                                (self.БАВОВНА, {"матеріал": "wool coating; where outside"}),
                                (self.БАВОВНА, {"матеріал": "raincoat fabric; where outside | material padding; where inside"}),
                                (self.БАВОВНА, {"гріє": "well"}), (self.БАВОВНА, {"вид": "jacket"})):
            with self.subTest(крамниця=крамниця, зміни=зміни):
                self.assertFalse(self._захист(крамниця=крамниця, **зміни))

    def test_пальто_з_іншої_чи_невідомої_тканини_не_плащ(self):
        for матеріал in ("smooth suiting; where outside", "?"):
            self.assertFalse(self._захист(вид="coat", матеріал=матеріал))

    def test_у_холод_доступний_без_закриття_потреби_а_в_мороз_його_знімає_тепло(self):
        тренч = рядок_запису("тренч", self._рядки(матеріал="woven cotton or viscose; where outside"))
        пальто = рядок_запису("coat", self._рядки("coat", "wool coating; where outside", "well"))
        for смуга, видно in (("cold", {"тренч", "coat"}), ("frost", {"coat"})):
            with self.subTest(смуга=смуга):
                добір = пул.зібрати(Ситуація(1, {"смуга_погоди": Факт(смуга, "форма")}), 1, 31, [тренч, пальто])
                self.assertEqual({р["ід"] for р in добір.речі}, видно)
                self.assertEqual(добір.виконання.групи["outerwear"], (frozenset({"coat"}),))


class ОтвориОверсайзу(unittest.TestCase):
    """K-OUT-38: холод іде крізь відкриті рукави й комір, а не крізь сам крій."""

    def _каже(self, рядки, вид="coat"):
        return ПРАВИЛА["K-OUT-38"](_шар(f"kind {вид} | fit top voluminous | {рядки}"), _день("ж8_зима"))

    def test_відкритий_рукав_чи_комір(self):
        for де, рядки in (("sleeves", "sleeve volume wide | collar type turtleneck"),
                          ("sleeves", "sleeve volume flared to wrist | collar type stand"),
                          ("neck", "sleeve volume straight | collar type lapels"),
                          ("neck", "sleeve volume straight | collar type none"),
                          ("sleeves_and_neck", "sleeve volume wide | collar type shawl"),
                          ("sleeves_and_neck",
                           "sleeve volume wide | collar type none\nd pocket at side, up close: кишені у швах")):
            with self.subTest(де=де, рядки=рядки):
                self.assertEqual(self._каже(рядки), (ТАК, "oversize_lets_wind_in", {"open": де}))

    def test_просторе_теж_вільне_а_пряме_ні(self):
        for обсяг, каже in (("loose", True), ("loose / voluminous", True), ("straight / loose", False), ("straight", False),
                            ("fitted", False), ("?", False)):
            with self.subTest(обсяг=обсяг):
                шар = _шар(f"kind coat | fit top {обсяг} | collar type lapels")
                self.assertEqual(ПРАВИЛА["K-OUT-38"](шар, _день("ж8_зима")) is not None, каже)

    def test_кофта_під_пальтом_вітру_не_ловить(self):
        self.assertIsNone(self._каже("sleeve volume wide | collar type none", вид="cardigan"))

    def test_стягнуті_манжети_й_закрита_шия_мовчать(self):
        for деталь in ("elastic", "tab or half-belt", "strap", "wide cuff"):
            with self.subTest(деталь=деталь):
                манжет = f"\nd {деталь} at cuff, at once: манжети"
                self.assertIsNone(self._каже("sleeve volume wide | collar type turtleneck" + манжет))
                self.assertIsNone(self._каже("sleeve volume wide | collar type lapels / hood" + манжет))

    def test_манжет_якого_запис_не_каже(self):
        """Пуховик, бомбер і вітрівка звично зібрані на зап'ястку: мовчання запису — не відкритий рукав."""
        for вид in ("puffer", "bomber", "windbreaker", "parka", "jacket / puffer"):
            with self.subTest(вид=вид):
                self.assertIsNone(self._каже("sleeve volume wide | collar type stand", вид))
                self.assertIsNotNone(self._каже("sleeve volume flared to wrist | collar type stand", вид))
                self.assertIsNotNone(self._каже("sleeve volume wide | collar type stand\nd turn-up at cuff, at once: відворот", вид))
        self.assertIsNone(self._каже("sleeve volume straight | collar type shawl; height to chin"))
        self.assertIsNone(self._каже("sleeve volume wide | collar type stand\nd tab or half-belt at sleeve, at once: ремінець"))
        self.assertEqual(self._каже("sleeve volume wide | collar type stand\nd tab or half-belt at sleeve, at once: хлястик підкоту"
                                    "\nd turn-up at cuff, at once: відворот"), (ТАК, "oversize_lets_wind_in", {"open": "sleeves"}))
        self.assertIsNotNone(self._каже("sleeve volume wide | collar type stand\nd wide cuff at sleeve, at once: край"))

    def test_запис_без_рукава_й_коміра_не_знає(self):
        self.assertIsNone(self._каже("sleeve volume ? | collar type ?"))
        self.assertIsNone(ПРАВИЛА["K-OUT-38"](Річ(ід="о", слот="верхній_шар"), _день("ж8_зима")))


class Оверсайз(unittest.TestCase):
    """K-OUT-38: оверсайз — не теплове рішення там, де верхній шар мусить гріти."""
    # «Пальто на затин з кашеміру»: просторе, рукав розширений донизу й зібраний у широкий манжет, лацкани
    ПАЛЬТО = речі_проб()["ж-05039@morandi.ua"]

    def test_оверсайз_на_пальтових_смугах_з_умовою(self):
        for сцена, правки in (("ж8_зима", None), ("ж3_мороз_зміна_з_чату", None),
                              ("ж1_робота_дощ_замша", {"смуга_погоди": "cold"})):
            with self.subTest(сцена=сцена):
                self.assertEqual(ПРАВИЛА["K-OUT-38"](self.ПАЛЬТО, _день(сцена, правки)),
                                 (ТАК, "oversize_lets_wind_in", {"open": "neck"}))
                self.assertIsNone(ПРАВИЛА["K-OUT-38"](речі_проб()["ж-02045@vmma.com.ua"], _день(сцена, правки)),
                                  "жакет — шар під зимовим")

    def test_не_оверсайз_чи_тепла_смуга_не_судяться(self):
        self.assertIsNone(ПРАВИЛА["K-OUT-38"](речі_проб()["ж-05111@sarahberlin.com"], _день("ж3_мороз_зміна_з_чату")))
        for сцена, правки in (("ж1_робота_дощ_замша", None), ("ж7_звичайний_день_кеди", {"смуга_погоди": "mild"})):
            with self.subTest(сцена=сцена):
                self.assertIsNone(ПРАВИЛА["K-OUT-38"](self.ПАЛЬТО, _день(сцена, правки)))


class Сіль(unittest.TestCase):
    """K-OUT-44: сіль на дорозі найгірше діє на вовну, шовк і шкіру; екошкіра й синтетика стійкіші."""

    def test_шкіра_вовна_й_дублянка_під_сіллю_з_умовою(self):
        for сцена in ("ж8_зима", "ж3_мороз_зміна_з_чату"):
            self.assertFalse(_день(сцена, {"смуга_погоди": "deep_frost"}).сіль, "сухий мороз: сіль не летить")
            д = _день(сцена, {"смуга_погоди": "frost"})
            self.assertTrue(д.сіль)
            for назва in ("шкіряна куртка", "вовняне пальто", "дублянка з ворсом"):
                with self.subTest(сцена=сцена, річ=назва):
                    self.assertEqual(_вісь("K-OUT-44", назва, д), (ТАК, "salt_slush_warmer_wears_faster"))

    def test_вовняна_тканина_без_записаного_складу(self):
        д = _день("ж8_зима", {"смуга_погоди": "frost"})
        for тканина, склад, очікувано in (("wool coating", None, True), ("tweed", None, True),
                                          ("smooth suiting", None, False), ("wool coating", "polyester", False)):
            річ = річ_запису(f"place outer layer | kind coat | material {тканина}; where outside", дані_крамниці=Крамниця(
                склад=(Волокно("shell", склад, 100),) if склад else ()))
            with self.subTest(тканина=тканина, склад=склад):
                self.assertEqual(ПРАВИЛА["K-OUT-44"](річ, д) is not None, очікувано)

    def test_екошкіра_синтетика_чи_день_без_солі_не_судяться(self):
        for назва in ("екошкіра з ворсом", "синтетичний жакет", "тренч"):
            with self.subTest(річ=назва):
                self.assertIsNone(_вісь("K-OUT-44", назва, _день("ж8_зима", {"смуга_погоди": "frost"})))
        дощ = _день("ж1_робота_дощ_замша")
        self.assertFalse(дощ.сіль)
        self.assertIsNone(_вісь("K-OUT-44", "шкіряна куртка", дощ))


class Ворс(unittest.TestCase):
    """П.17 продукту відрізняє підтверджену замшу від самої фактури."""

    def test_ворс_екошкіри_й_дублянки_не_дає_вето_або_поради_для_замші(self):
        for опади in ("rain", "downpour"):
            день = Ситуація(1, {"опади": Факт(опади, "форма"), "реагенти": Факт(True, "форма")})
            каталог = [_рядок(назва) for назва in ("екошкіра з ворсом", "дублянка з ворсом")]
            добір = пул.зібрати(день, 1, 31, каталог)
            self.assertEqual({р["ід"] for р in добір.речі}, {р["id"] for р in каталог})
            for р in каталог:
                осі = добір.осі_речей[р["id"]]
                self.assertNotIn("K-OUT-45", осі)
                self.assertNotIn("K-WEA-01-M", осі)

    def test_замшу_на_солоній_дорозі_чистять_фахівці(self):
        for справжнє in ("natural", "?"):
            пальто = _шар(f"kind coat | origin замша {справжнє} | material suede; where outside | rain and snow withstands")
            for опади, сіль, догляд in ((None, True, True), ("none", True, True), ("snow", True, True),
                                        ("rain", False, False), ("sleet", False, False),
                                        ("rain", True, True), ("sleet", True, True)):
                with self.subTest(origin=справжнє, опади=опади, сіль=сіль):
                    сказала = {"реагенти": Факт(сіль, "форма"), **({"опади": Факт(опади, "форма")} if опади else {})}
                    осі = під_день.судити(пальто, під_день.день(Ситуація(1, сказала))).свідчення
                    очікувано = (ТАК, "suede_under_salt_no_home_cleaning",
                                 {**({"precipitation": опади} if опади else {}), "salt": True})
                    self.assertEqual(осі.get("K-OUT-45"), очікувано if догляд else None)
                    # «почисти» без заборони води й оцту замші шкодить: загальної поради про сіль поруч нема
                    self.assertNotIn("K-OUT-44", осі)
        солоно = під_день.День(опади="rain", сіль=True)
        self.assertIsNone(_вісь("K-OUT-45", "шкіряна куртка", солоно))
        for рядки in ("origin suede imitation | material suede; where outside", "material suede; where trim"):
            self.assertIsNone(ПРАВИЛА["K-OUT-45"](_шар(f"kind coat | {рядки}"), солоно), рядки)

    def test_злива_виняток_лише_для_прохання_про_замшу_чи_ворс(self):
        пальто = рядок_запису("coat", "place outer layer | kind coat | material suede; where outside")
        for бажання, лишається in (({}, False), ({"kind": ("coat",)}, False),
                                  ({"material.what": ("suede",)}, True),
                                  ({"material.what": ("suede", "velvet", "corduroy")}, True)):
            with self.subTest(бажання=бажання):
                поля = {"опади": Факт("downpour", "форма"), **({"бажання": Факт((бажання,), "форма")} if бажання else {})}
                добір = пул.зібрати(Ситуація(1, поля), 1, 31, [пальто])
                self.assertEqual(([р["ід"] for р in добір.речі], [р["причина"] for р in добір.відкинуто]),
                                 (["coat"], []) if лишається else ([], ["pile_on_wet_road"]))


def _зона(*зони, джерело="форма", **сказала):
    """День, у який вона назвала зони, від яких відводить погляд."""
    поля = {п: Факт(в, "форма") for п, в in сказала.items()}
    if зони:
        поля["мета_зони"] = Факт(зони, джерело, None if джерело == "форма" else "зони")
    return під_день.день(Ситуація(1, поля))


class ЗаЇїЗоною(unittest.TestCase):
    """K-OUT-12, K-OUT-39, K-OUT-40, K-OUT-46: м'які «не» лише за зоною, яку назвала вона."""

    ГЛУХЕ = "collar type turtleneck | closure front double-breasted"
    КИШЕНІ = "kind coat\nd patch pocket at hips, at once: накладні кишені"
    ПЛЕЧИКИ = "shoulder padded"

    def _вирок(self, код, д, рядки):
        вирок = ПРАВИЛА[код](_шар(рядки), д)
        return None if вирок is None else вирок[0]

    def test_без_її_зони_правила_нема(self):
        for д in (_зона(), _зона("belly"), _зона("bust", "shoulders", "hips", джерело="вивела")):
            for код, запис in (("K-OUT-12", self.ГЛУХЕ), ("K-OUT-39", self.ПЛЕЧИКИ), ("K-OUT-46", self.КИШЕНІ)):
                self.assertIsNone(self._вирок(код, д, запис), код)

    def test_груди(self):
        д = _зона("bust")
        for комір, застібка, вирок in (
                ("turtleneck", "double-breasted", НЕ), ("stand", "does not open", НЕ), ("lapels", "single-breasted", ТАК),
                ("shawl", "single-breasted", ТАК), ("lapels", "double-breasted", None), ("turtleneck", "single-breasted", None),
                ("stand", "does not meet", None), ("?", "does not open", None), ("stand", "?", None)):
            with self.subTest(комір=комір, застібка=застібка):
                self.assertEqual(self._вирок("K-OUT-12", д, f"collar type {комір} | closure front {застібка}"), вирок)

    def test_груди_за_висотою_застібки(self):
        """K-OUT-12: вище найповнішої точки — полиця, нижче — вертикаль; комір свідчить, коли точки нема чи вона на грудях."""
        холод, прохолода = _зона("bust", смуга_погоди="cold"), _зона("bust", смуга_погоди="cool")
        for точка, решта, у_холод, у_прохолоду in (
                ("neck", "closure front single-breasted | collar type stand", НЕ, None),
                ("collarbones / upper chest", "closure front single-breasted | collar type lapels", НЕ, None),
                ("upper chest / bust", "closure front double-breasted | collar type lapels", НЕ, НЕ),
                ("bust / under bust", "closure front double-breasted | collar type lapels", ТАК, ТАК),
                ("under bust", "closure front double-breasted | collar type stand", ТАК, ТАК),
                ("waist", "closure front single-breasted", ТАК, ТАК),
                ("bust", "closure front single-breasted | collar type lapels", ТАК, ТАК),
                ("bust", "closure front double-breasted | collar type lapels", None, None)):
            with self.subTest(точка=точка, решта=решта):
                рядки = f"closure top point {точка} | {решта}"
                self.assertEqual([self._вирок("K-OUT-12", д, рядки) for д in (холод, прохолода)], [у_холод, у_прохолоду])

    def test_плечі_і_знімне(self):
        """Знімний капюшон чи комір можна зняти, тож пальто зі знімною опушкою лишається."""
        д = _зона("shoulders")
        опушка = "\nd fur at collar, at once: опушка"
        for запис, вирок in (
                (self.ПЛЕЧИКИ, НЕ), ("shoulder natural / padded", None), ("shoulder natural", None),
                ("collar type hood | removable none" + опушка, НЕ),
                ("collar type hood | removable fur trim" + опушка, None),
                ("collar type hood | removable hood" + опушка, None),
                ("collar type hood | removable ?" + опушка, None),
                ("collar type fur | removable none", НЕ), ("collar type fur | removable fur trim", None),
                ("collar type none | removable none\nd fur at cuff, at once: хутро на манжетах", None),
                ("collar type lapels | removable ? | adds width shoulders | sleeve volume wide", НЕ),
                ("collar type lapels | removable ? | adds width shoulders / bust | sleeve volume wide", НЕ),
                ("collar type lapels | removable ? | adds width shoulders / nowhere | sleeve volume wide", None),
                ("collar type lapels | adds width shoulders\nd epaulettes at shoulders, at once: погони", НЕ),
                # Т9-5: хитку відповідь про ширину більше ніщо не підтверджує
                ("collar type lapels | removable ? | adds width shoulders | sleeve volume straight", МОВЧИТЬ),
                ("collar type hood | removable hood | adds width shoulders", None),
                ("collar type hood | removable hood | adds width shoulders / bust | sleeve volume wide", НЕ),
                ("collar type lapels | adds width shoulders / nowhere", None), ("collar type lapels | adds width hips", None),
                ("shoulder raglan", None), ("", None)):
            with self.subTest(запис=запис):
                self.assertEqual(self._вирок("K-OUT-39", д, запис), вирок)

    def test_стегна(self):
        д = _зона("hips")
        for види, де, вирок in ((("patch pocket",), "hips", НЕ), (("flap", "pocket"), "hips", НЕ),
                                (("cargo pocket",), "front", НЕ), (("pocket",), "hips", ТАК),
                                (("patch pocket",), "front", None), (("flap",), "bust", None), ((), "", None)):
            with self.subTest(види=види, де=де):
                self.assertEqual(self._вирок("K-OUT-46", д, "kind coat" + "".join(
                    f"\nd {вид} at {де}, at once: {вид}" for вид in види)), вирок)

    def test_річ_яку_назвала_вона_правило_пропускає(self):
        for запис_бажання, вирок in (({}, ТАК), ({"kind": ("coat",)}, НЕ)):
            for код, зона, запис in (("K-OUT-12", "bust", self.ГЛУХЕ), ("K-OUT-39", "shoulders", self.ПЛЕЧИКИ),
                                     ("K-OUT-46", "hips", self.КИШЕНІ)):
                with self.subTest(код=код, бажання=запис_бажання):
                    self.assertEqual(self._вирок(код, день_прохання(_зона(зона), **запис_бажання), запис), вирок)

    def test_черга_пулу_міняється_лише_за_її_зоною(self):
        """Два пальта: із накладними кишенями на стегнах і з прорізними. Без її слова ярус у них один."""
        def пальто(ід, вид):
            return рядок_запису(ід, "place outer layer | kind coat | warms well | closure front single-breasted\n"
                                    f"d {вид} at hips, at once: кишені")
        каталог = [пальто("накладні", "patch pocket"), пальто("прорізні", "pocket")]
        for зони, інший in (((), False), (("hips",), True)):
            день = Ситуація(1, {"смуга_погоди": Факт("cold", "форма"),
                                **({"мета_зони": Факт(зони, "форма")} if зони else {})})
            д = під_день.день(день)
            накладні, прорізні = (під_день.судити(читати(р), д) for р in каталог)
            self.assertEqual(накладні.вирок, прорізні.вирок)
            self.assertEqual(накладні.м_які, (("K-OUT-46", "raised_pockets_at_hips"),) if інший else ())
            self.assertEqual(прорізні.м_які, ())
            добір = пул.зібрати(день, 1, 31, каталог)
            self.assertEqual({р["ід"] for р in добір.речі}, {"накладні", "прорізні"}, "м'яке «не» речі не знімає")


class Примірка(unittest.TestCase):
    """K-OUT-30, K-OUT-07, K-OUT-41: що перевірити на примірці."""

    ТІСНЕ = "fit top fitted | stretch no"

    def test_зимове_прилегле_поверх_светра(self):
        мороз, м_який = _зона(смуга_погоди="frost"), _зона(смуга_погоди="mild")
        правило, порада = ПРАВИЛА["K-OUT-30"], (ТАК, "close_winter_layer_needs_room")
        тісне = f"kind coat | {self.ТІСНЕ}"
        # корпус виймає лише оголошений оверсайз; таблиця припусків — для нееластичного
        for рядки, каже in ((тісне, True), ("kind coat | fit top loose | stretch no", True),
                            ("kind coat | fit top ? | stretch ?", True), (f"kind puffer | {self.ТІСНЕ}", True),
                            ("kind coat | fit top voluminous | stretch no", False),
                            ("kind coat | fit top fitted | stretch slightly", False),
                            (f"kind blazer | {self.ТІСНЕ}", False)):
            with self.subTest(рядки=рядки):
                self.assertEqual(правило(_шар(рядки), мороз), порада if каже else None)
        self.assertIsNone(правило(_шар(тісне), м_який))
        self.assertIsNone(правило(_шар(тісне, чия="її"), мороз), "своє пальто вона вже міряла")

    # спущене чи непевне плече, реглан, без рукава, невідоме — шва на краю плеча не чекаємо
    БЕЗ_ПЛЕЧА = ("shoulder dropped", "shoulder raglan", "shoulder cut in one", "shoulder natural / dropped", "shoulder ?",
                 "sleeve sleeveless | shoulder natural")

    def test_рухливий_день_і_плече_лише_перед_купівлею(self):
        рух = _зона(рух=("walk_a_lot",))
        сидить = _зона(рух=("sit",))
        жакет = _шар(f"kind blazer | shoulder natural | {self.ТІСНЕ}")
        for д, руки, плече in ((replace(рух, окрема_річ=True), True, True),
                               (replace(сидить, окрема_річ=True), False, True), (рух, True, False)):
            self.assertEqual(ПРАВИЛА["K-OUT-07"](жакет, д), (ТАК, "close_cut_limits_arms") if руки else None)
            self.assertEqual(ПРАВИЛА["K-OUT-41"](жакет, д), (ТАК, "set_in_shoulder_hard_to_alter") if плече else None)
        for рядки in ("fit top loose | stretch no", "fit top straight | stretch slightly",
                      "fit top ? | stretch no"):
            self.assertIsNone(ПРАВИЛА["K-OUT-07"](_шар(f"kind blazer | {рядки}"), рух), рядки)
        окрема = replace(рух, окрема_річ=True)
        for плече in ("natural", "padded", "natural / padded"):
            self.assertIsNotNone(ПРАВИЛА["K-OUT-41"](_шар(f"kind coat | shoulder {плече}"), окрема), плече)
        for рядки in self.БЕЗ_ПЛЕЧА:
            self.assertIsNone(ПРАВИЛА["K-OUT-41"](_шар(f"kind coat | {рядки}"), окрема), рядки)

    def test_безрукавці_не_радять_підняти_руки(self):
        """#7108: 57 жилетів і накидок діставали «підніми й зведи руки», хоч рукава в них нема. Рукав є чи запис пальта
        про нього мовчить — порада про руки стоїть."""
        рух, руки, груди = _зона(рух=("walk_a_lot",)), "close_cut_limits_arms", "close_cut_limits_chest_shoulders"
        for вид, рукав, причина in (("vest", "sleeveless", груди), ("vest", "straps", груди),
                                    ("cape", "sleeveless", груди), ("cape", "cap", груди),
                                    ("vest", "?", груди), ("blazer", "sleeveless", груди),
                                    ("blazer", "wrist", руки), ("coat", "?", руки), ("vest", "wrist", руки)):
            with self.subTest(вид=вид, рукав=рукав):
                шар = _шар(f"kind {вид} | sleeve {рукав} | {self.ТІСНЕ}")
                self.assertEqual(ПРАВИЛА["K-OUT-07"](шар, рух), (ТАК, причина))
                речення = в.речення_примірки(шар, {причина})
                self.assertEqual("руки" in речення, причина == руки)
                self.assertEqual("в грудях і плечах" in речення, причина == груди)
        self.assertEqual(в.речення_примірки(_шар("kind vest"), {груди}),
                         "Якщо примірятимеш, застебнися, глибоко вдихни, зведи плечі й перевір, чи не тисне в грудях і "
                         "плечах.")

    def test_примірка_одним_реченням(self):
        """#6721: плече, шари й рух — одне речення без назви речі (воно стоїть при ній); нема чого перевіряти — None."""
        пальто = _шар("kind coat | shoulder natural")
        без_плеча = _шар("kind coat | shoulder dropped")
        шари, рух = "close_winter_layer_needs_room", "close_cut_limits_arms"
        глянь = "глянь, чи шов рукава лежить на краю плеча, бо його переробити найважче"
        знизу = "вдягни знизу те, що справді носитимеш,"
        очікувані = (
            (пальто, (), f"Якщо примірятимеш, {глянь}."),
            (_шар("kind jacket | shoulder padded"), (), f"Якщо примірятимеш, {глянь}."),
            (пальто, (шари,), f"Якщо примірятимеш, спершу {глянь}, а тоді {знизу} застебнися й перевір, чи вільно "
                              "рухатися."),
            (пальто, (рух,), f"Якщо примірятимеш, спершу {глянь}, а тоді застебнися, підніми й зведи руки й перевір, "
                             "чи вільно рухатися."),
            (пальто, (шари, рух), f"Якщо примірятимеш, спершу {глянь}, а тоді {знизу} застебнися, підніми й зведи "
                                  "руки й перевір, чи вільно рухатися."),
            (без_плеча, (шари,), f"Якщо примірятимеш, {знизу} застебнися й перевір, чи вільно рухатися."),
            (без_плеча, (рух,), "Якщо примірятимеш, застебнися, підніми й зведи руки й перевір, чи вільно рухатися."),
            (без_плеча, (шари, рух), f"Якщо примірятимеш, {знизу} застебнися, підніми й зведи руки й перевір, чи "
                                     "вільно рухатися."),
            (без_плеча, ("oversize_lets_wind_in",), None),
            (без_плеча, (), None),
            (без_плеча, ("salt_slush_warmer_wears_faster",), None),
        )
        for річ, коди, речення in очікувані:
            with self.subTest(коди=коди, плече=річ is пальто):
                self.assertEqual(в.речення_примірки(річ, set(коди)), речення)
        for інший in self.БЕЗ_ПЛЕЧА:
            with self.subTest(плече=інший):
                self.assertIsNone(в.речення_примірки(_шар(f"kind coat | {інший}"), set()))
        self.assertIsNone(в.речення_примірки(_шар("kind vest | shoulder natural"), set()), "лише пальто чи жакет")


class Пул(unittest.TestCase):
    def test_поради_про_захист_і_догляд_залишають_речі_у_доборі(self):
        день = Ситуація(1, {"смуга_погоди": Факт("cold", "форма"), "опади": Факт("rain", "форма"),
                            "реагенти": Факт(True, "форма")})
        замша = рядок_запису("замша", "place outer layer | kind coat | warms well | sleeve wrist | "
                                      "fit top voluminous | collar type lapels | closure front single-breasted | "
                                      "material suede; where outside | rain and snow withstands")
        тренч = _рядок("тренч")
        добір = пул.зібрати(день, 1, 31, [тренч, замша])
        self.assertEqual({р["ід"] for р in добір.речі}, {тренч["id"], "замша"})
        for річ, поради in (
                (тренч, {"K-OUT-20": "warm_layer_under_or_instead_of_trench"}),
                (замша, {"K-OUT-38": "cover_wrists_and_neck_not_warmer_than_close",
                         "K-OUT-45": "professional_cleaning_or_suede_spray"})):
            вирок = суд.судити_річ(читати(річ), день, {})
            for правило, порада in поради.items():
                self.assertEqual(добір.осі_речей[річ["id"]][правило][0], ТАК)
                заява, = (з for з in вирок.заяви if з.правило == правило)
                self.assertEqual(заява.значення["ремонт"], порада)
                self.assertIsNone(заява.значення["регістр"])


if __name__ == "__main__":
    unittest.main()
