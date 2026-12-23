"""Верхній одяг у доборі й суді. До записаних сцен і каталогу додано контрольні зміни
опадів, покриття дороги й матеріалу для розрізнення причин догляду."""
import json
import unittest
from dataclasses import replace
from pathlib import Path

from ядро import картка, придатність, під_день, пул, ситуація, суд
from ядро.поняття import Річ, Ситуація, Факт
from ядро.правила_речі import верхній_одяг as в
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.річ import читати
from ядро.тести.ситуації import повна_відповідь, прогнати
from ядро.тести.тест_н2 import _запис
from ядро.тести.тест_правила_погода import _нова
from ядро.тести.записи_проб import річ_запису

ДАТА = "2026-11-30"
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
                 мітки_речі=ФІКСТУРА["речі"][ід])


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
        запис = тренч["мітки_речі"]
        вовняний = dict(тренч, id="вовняний-тренч", мітки_речі={**запис, "код": {
            **запис["код"], "warmth": "warm", "fiber": [{"part": "shell", "fiber": "wool", "share": 100}]}})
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


class ТренчЗаБудовою(unittest.TestCase):
    """K-OUT-20: оболонку видно з будови запису, коли тканину названо не плащовою. Записи каталогу 2026-12-21."""
    ТРЕНЧ = {"kind": "coat", "fabric_type": "plain", "surface": "smooth", "warmth": "medium",
             "fiber": [{"part": "shell", "fiber": "cotton", "share": 100}],
             "details": [{"what": "epaulettes", "where": "shoulders"}],
             "extras": [{"what": "belt", "detachable": "yes"}]}

    def _захист(self, **код):
        записи = {к: з for к, з in {**self.ТРЕНЧ, **код}.items() if з is not None}
        річ = _запис("т", "верхній_шар", мітки_речі={"місце": "верхній_шар", "код": записи})
        return придатність.лише_захист(читати(річ))

    def test_тренч_без_плащової_тканини_лише_захищає(self):
        self.assertTrue(self._захист())
        self.assertTrue(self._захист(fiber=None))   # «склад без вовни або не оголошений»
        self.assertTrue(self._захист(details=None))  # бавовна з поясом
        self.assertTrue(self._захист(details=None, extras=None, insulation="none"))
        self.assertTrue(self._захист(insulation="none", warmth="medium–warm"))

    def test_вовна_утеплення_й_пальтова_тканина_гріють(self):
        for код in ({"fiber": [{"part": "shell", "fiber": "wool", "share": 70}]}, {"fabric_type": "coating_wool"},
                    {"insulation": {"degree": "warm"}}, {"insulation": {"degree": "light"}}, {"warmth": "warm"},
                    {"surface": "short_pile"}, {"kind": "outer_jacket"},
                    {"fabric_type": "raincoat_fabric", "insulation": {"degree": "light"}},
                    {"fabric_type": "raincoat_fabric", "warmth": "medium–warm"}):
            with self.subTest(код=код):
                self.assertFalse(self._захист(**код))

    def test_у_холод_доступний_без_закриття_потреби_а_в_мороз_його_знімає_тепло(self):
        тренч = _запис("тренч", "верхній_шар", мітки_речі={"місце": "верхній_шар", "код": self.ТРЕНЧ})
        пальто = _запис("пальто", "верхній_шар", мітки_речі={"місце": "верхній_шар", "код": {
            **self.ТРЕНЧ, "warmth": "warm", "fabric_type": "coating_wool", "details": "none"}})
        for смуга, видно in (("cold", {"тренч", "пальто"}), ("frost", {"пальто"})):
            with self.subTest(смуга=смуга):
                добір = пул.зібрати(Ситуація(1, {"смуга_погоди": Факт(смуга, "форма")}), 1, 31, [тренч, пальто])
                self.assertEqual({р["ід"] for р in добір.речі}, видно)
                self.assertEqual(добір.виконання.групи["outerwear"], (frozenset({"пальто"}),))

    def test_без_ознак_будови_не_знає(self):
        поліестер = [{"part": "shell", "fiber": "polyester", "share": 100}]
        self.assertFalse(self._захист(fiber=поліестер, details=None))   # пояс на поліестері має й пальто
        self.assertFalse(self._захист(fiber=None, details=None))
        self.assertFalse(self._захист(surface=None))


class ОтвориОверсайзу(unittest.TestCase):
    """K-OUT-38: холод іде крізь відкриті рукави й комір, а не крізь сам крій."""

    def _каже(self, **код):
        річ = читати(_запис("о", "верхній_шар", мітки_речі={"місце": "верхній_шар", "код": {
            "kind": "coat", "fit": "oversized", **код}}))
        return ПРАВИЛА["K-OUT-38"](річ, _день("ж8_зима"))

    def test_відкритий_рукав_чи_комір(self):
        for де, код in (("sleeves", dict(sleeve_shape="wide", details="none", collar="turtleneck", hood="none")),
                        ("neck", dict(sleeve_shape="straight", collar="lapels", hood="none")),
                        ("sleeves_and_neck", dict(sleeve_shape="wide", details="none", collar="lapels", hood="none"))):
            with self.subTest(де=де):
                self.assertEqual(self._каже(**код), (ТАК, "oversize_lets_wind_in", {"open": де}))

    def test_кофта_під_пальтом_вітру_не_ловить(self):
        self.assertIsNone(self._каже(kind="cardigan", sleeve_shape="wide", details="none", collar="lapels", hood="none"))

    def test_стягнуті_манжети_й_закрита_шия_мовчать(self):
        гумка = [{"what": "elastic", "where": "cuffs"}]
        self.assertIsNone(self._каже(sleeve_shape="wide", details=гумка, collar="turtleneck", hood="none"))
        self.assertIsNone(self._каже(sleeve_shape="wide", details=гумка, collar="lapels", hood="yes"))

    def test_запис_без_рукава_й_коміра_не_знає(self):
        self.assertIsNone(self._каже())
        self.assertIsNone(self._каже(sleeve_shape="wide", collar="turtleneck", hood="none"))


class Оверсайз(unittest.TestCase):
    """K-OUT-38: оверсайз — не теплове рішення там, де верхній шар мусить гріти."""
    # «Пальто-піджак вовна в кольорі беж» каталогу 22.12
    ПАЛЬТО = читати(_запис("ж-04827@feelyou.com.ua", "верхній_шар", мітки_речі=json.loads(
        (Path(__file__).parent / "фікстури" / "верхній_шар_6917.json").read_text(encoding="utf-8"))["речі"]["оверсайз"]["мітки_речі"]))

    def test_оверсайз_на_пальтових_смугах_з_умовою(self):
        for сцена, правки in (("ж8_зима", None), ("ж3_мороз_зміна_з_чату", None),
                              ("ж1_робота_дощ_замша", {"смуга_погоди": "cold"})):
            with self.subTest(сцена=сцена):
                self.assertEqual(ПРАВИЛА["K-OUT-38"](self.ПАЛЬТО, _день(сцена, правки)),
                                 (ТАК, "oversize_lets_wind_in", {"open": "neck"}))
                self.assertIsNone(_вісь("K-OUT-38", "оверсайз", _день(сцена, правки)), "жакет — шар під зимовим")

    def test_не_оверсайз_чи_тепла_смуга_не_судяться(self):
        self.assertIsNone(_вісь("K-OUT-38", "синтетичний жакет", _день("ж3_мороз_зміна_з_чату")))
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
        for тканина, склад, очікувано in (("coating_wool", None, True), ("tweed", None, True), ("plain", None, False),
                                          ("coating_wool", "polyester", False)):
            код = {"kind": "coat", "fabric_type": тканина,
                   **({"fiber": [{"part": "shell", "fiber": склад, "share": 100}]} if склад else {})}
            річ = читати(_запис("в", "верхній_шар", мітки_речі={"місце": "верхній_шар", "код": код}))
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
        for назва in ("suede", "nubuck"):
            запис = {"місце": "верхній_шар", "код": {"kind": "coat", "material": назва}}
            пальто = читати(_запис("пальто", "верхній_шар", мітки_речі=запис))
            for опади, сіль, догляд in ((None, True, True), ("none", True, True), ("snow", True, True),
                                        ("rain", False, False), ("sleet", False, False),
                                        ("rain", True, True), ("sleet", True, True)):
                with self.subTest(матеріал=назва, опади=опади, сіль=сіль):
                    сказала = {"реагенти": Факт(сіль, "форма"), **({"опади": Факт(опади, "форма")} if опади else {})}
                    осі = під_день.судити(пальто, під_день.день(Ситуація(1, сказала))).свідчення
                    очікувано = (ТАК, "suede_under_salt_no_home_cleaning",
                                 {**({"precipitation": опади} if опади else {}), "salt": True})
                    self.assertEqual(осі.get("K-OUT-45"), очікувано if догляд else None)
                    # «почисти» без заборони води й оцту замші шкодить: загальної поради про сіль поруч нема
                    self.assertNotIn("K-OUT-44", осі)
        self.assertIsNone(_вісь("K-OUT-45", "шкіряна куртка", під_день.День(опади="rain", сіль=True)))

    def test_злива_виняток_лише_для_прохання_про_замшу_чи_ворс(self):
        запис = {"місце": "верхній_шар", "код": {"kind": "coat", "material": "suede"}}
        пальто = _запис("пальто", "верхній_шар", мітки_речі=запис, запис=_нова("пальто", "матеріал замша; де зверху"))
        for бажання, лишається in (({}, False), ({"вид": ("пальто",)}, False),
                                  ({"матеріал.що": ("замша",)}, True),
                                  ({"матеріал.що": ("замша", "оксамит", "вельвет")}, True)):
            with self.subTest(бажання=бажання):
                поля = {"опади": Факт("downpour", "форма")}
                if бажання:
                    поля["бажання"] = Факт((бажання,), "форма")
                добір = пул.зібрати(Ситуація(1, поля), 1, 31, [пальто])
                self.assertEqual(bool(добір.речі), лишається)
                if лишається:
                    self.assertEqual(добір.осі_речей["пальто"].get("K-WEA-01-M"),
                                     (ТАК, "pile_on_wet_road", {"precipitation": "downpour"}))
                else:
                    self.assertEqual([р["причина"] for р in добір.відкинуто], ["pile_on_wet_road"])


def _шар(чия=None, **код):
    запис = {п: Факт(в, "крамниця") for п, в in код.items() if в != "невідомо"}
    новий = річ_запису("місце верхній шар | вид пальто").запис if код.get("kind") == "coat" else None
    return Річ(ід="шар", слот="верхній_шар", чия=чия, код=запис, запис=новий)


def _зона(*зони, джерело="форма", **сказала):
    """День, у який вона назвала зони, від яких відводить погляд."""
    поля = {п: Факт(в, "форма") for п, в in сказала.items()}
    if зони:
        поля["мета_зони"] = Факт(зони, джерело, None if джерело == "форма" else "зони")
    return під_день.день(Ситуація(1, поля))


class ЗаЇїЗоною(unittest.TestCase):
    """K-OUT-12, K-OUT-39, K-OUT-40, K-OUT-46: м'які «не» лише за зоною, яку назвала вона."""

    ГЛУХЕ = dict(collar="turtleneck", front_closure="double_breasted")
    КИШЕНІ = dict(pockets=[{"kind": "patch", "where": "hip"}])
    ПЛЕЧИКИ = dict(details=[{"what": "shoulder_pads", "where": "shoulders"}])

    def _вирок(self, код, д, **запис):
        вирок = ПРАВИЛА[код](_шар(**запис), д)
        return None if вирок is None else вирок[0]

    def test_без_її_зони_правила_нема(self):
        for д in (_зона(), _зона("belly"), _зона("bust", "shoulders", "hips", джерело="вивела")):
            for код, запис in (("K-OUT-12", self.ГЛУХЕ), ("K-OUT-39", self.ПЛЕЧИКИ), ("K-OUT-46", self.КИШЕНІ)):
                self.assertIsNone(self._вирок(код, д, **запис), код)

    def test_груди(self):
        д = _зона("bust")
        for комір, застібка, вирок in (
                ("turtleneck", "double_breasted", НЕ), ("band", "closed", НЕ), ("lapels", "single_breasted", ТАК),
                ("shawl", "single_breasted", ТАК), ("lapels", "double_breasted", None),
                ("turtleneck", "single_breasted", None), ("band", "open", None), ("невідомо", "closed", None)):
            with self.subTest(комір=комір, застібка=застібка):
                self.assertEqual(self._вирок("K-OUT-12", д, collar=комір, front_closure=застібка), вирок)

    def test_плечі_і_знімне(self):
        """Знімний капюшон чи комір можна зняти, тож пальто зі знімною опушкою лишається."""
        д = _зона("shoulders")
        опушка = [{"what": "fur_trim", "where": "hood"}]
        for запис, вирок in (
                (self.ПЛЕЧИКИ, НЕ), (dict(details=опушка, hood="yes"), НЕ),
                (dict(details=опушка, hood="detachable"), None),
                (dict(details=[{"what": "fur_trim", "where": "neckline"}]), НЕ),
                (dict(details=[{"what": "fur_trim", "where": "cuffs"}]), None),
                (dict(details=[{"what": "fur_trim", "where": {"не_певний": ["cuffs", "neckline"]}}]), None),
                (dict(extras=[{"what": "fur_collar", "detachable": "no"}]), НЕ),
                (dict(extras=[{"what": "fur_collar", "detachable": "yes"}]), None),
                (dict(details="none"), None), (dict(armhole="raglan"), None), ({}, None)):
            with self.subTest(запис=запис):
                self.assertEqual(self._вирок("K-OUT-39", д, **запис), вирок)

    def test_стегна(self):
        д = _зона("hips")
        for види, де, вирок in ((("patch",), "hip", НЕ), (("flap", "welt"), "hip", НЕ), (("in_seam",), "hip", ТАК),
                                (("welt",), "hip", ТАК), (("patch",), "front", None), (("flap",), "bust", None),
                                (("невідомо",), "hip", None), (({"не_певний": ["patch", "flap"]},), "hip", НЕ),
                                (({"не_певний": ["patch", "welt"]},), "hip", None),
                                (("patch",), {"не_певний": ["hip", "front"]}, None)):
            with self.subTest(види=види, де=де):
                кишені = [{"kind": вид, "where": де} for вид in види]
                self.assertEqual(self._вирок("K-OUT-46", д, pockets=кишені), вирок)
        self.assertIsNone(self._вирок("K-OUT-46", д, pockets="none"))

    def test_річ_яку_назвала_вона_правило_пропускає(self):
        for джерело, вирок in (("named_items", ТАК), ("wishes", НЕ)):
            for код, зона, запис in (("K-OUT-12", "bust", self.ГЛУХЕ), ("K-OUT-39", "shoulders", self.ПЛЕЧИКИ),
                                     ("K-OUT-46", "hips", self.КИШЕНІ)):
                д = під_день.День(бажання=((джерело, {"вид": ("пальто",)}, None),), частини=_зона(зона).частини)
                self.assertEqual(self._вирок(код, д, kind="coat", **запис), вирок)

    def test_черга_пулу_міняється_лише_за_її_зоною(self):
        """Два пальта: із накладними кишенями на стегнах і з прорізними. Без її слова ярус у них один."""
        def пальто(ід, вид):
            return _запис(ід, "верхній_шар", фото=["https://example.com/a"], мітки_речі={"місце": "верхній_шар", "код": {
                "kind": "coat", "warmth": "warm", "pockets": [{"kind": вид, "where": "hip"}]}})
        каталог = [пальто("накладні", "patch"), пальто("прорізні", "welt")]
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

    ТІСНЕ = dict(kind="coat", fit="tight", stretch="no_stretch")

    def test_зимове_прилегле_поверх_светра(self):
        мороз, м_який = _зона(смуга_погоди="frost"), _зона(смуга_погоди="mild")
        правило = ПРАВИЛА["K-OUT-30"]
        self.assertEqual(правило(_шар(**self.ТІСНЕ), мороз), (ТАК, "close_winter_layer_needs_room"))
        # корпус виймає лише оголошений оверсайз; таблиця припусків — для нееластичного
        for зміни in ({"fit": "relaxed"}, {"fit": "невідомо"}, {"stretch": "невідомо"}, {"kind": "outer_jacket"}):
            self.assertIsNotNone(правило(_шар(**{**self.ТІСНЕ, **зміни}), мороз), зміни)
        for зміни in ({"fit": "oversized"}, {"stretch": "stretch"}, {"kind": "jacket"}):
            self.assertIsNone(правило(_шар(**{**self.ТІСНЕ, **зміни}), мороз), зміни)
        self.assertIsNone(правило(_шар(**self.ТІСНЕ), м_який))
        self.assertIsNone(правило(_шар(чия="її", **self.ТІСНЕ), мороз), "своє пальто вона вже міряла")

    ПЛЕЧЕ = dict(armhole="set_in", shoulder_position="at_shoulder")
    # спущене чи непевне плече, реглан, невідомий рукав — шва на краю плеча не чекаємо
    БЕЗ_ПЛЕЧА = ({"armhole": "set_in", "shoulder_position": "dropped"}, {"armhole": "raglan"},
                  {"armhole": "raglan", "shoulder_position": "at_shoulder"},
                  {"shoulder_position": "at_shoulder"},
                  {"armhole": "set_in", "shoulder_position": {"не_певний": ["at_shoulder", "dropped"]}})

    def test_рухливий_день_і_плече_лише_перед_купівлею(self):
        рух = _зона(рух=("walk_a_lot",))
        сидить = _зона(рух=("sit",))
        жакет = _шар(**{**self.ТІСНЕ, "kind": "jacket", "armhole": "set_in"})
        for д, руки, плече in ((replace(рух, окрема_річ=True), True, True),
                               (replace(сидить, окрема_річ=True), False, True), (рух, True, False)):
            self.assertEqual(ПРАВИЛА["K-OUT-07"](жакет, д), (ТАК, "close_cut_limits_arms") if руки else None)
            self.assertEqual(ПРАВИЛА["K-OUT-41"](жакет, д), (ТАК, "set_in_shoulder_hard_to_alter") if плече else None)
        реглан = _шар(kind="coat", armhole="raglan")
        окрема = replace(рух, окрема_річ=True)
        self.assertIsNone(ПРАВИЛА["K-OUT-41"](реглан, окрема))
        # Спущене плече має іншу геометрію: шва на краю плеча там і не має бути; де плече — запис мовчить, порада стоїть.
        for плече, каже in ((None, True), ("at_shoulder", True), ("dropped", False), ("other", False),
                            ({"не_певний": ["at_shoulder", "dropped"]}, False)):
            пальто = _шар(kind="coat", armhole="set_in", **({"shoulder_position": плече} if плече else {}))
            self.assertEqual(ПРАВИЛА["K-OUT-41"](пальто, окрема) is not None, каже, плече)

    def test_безрукавці_не_радять_підняти_руки(self):
        """#7108: 57 жилетів і накидок діставали «підніми й зведи руки», хоч рукава в них нема. Рукав є чи запис пальта
        про нього мовчить — порада про руки стоїть."""
        рух, руки, груди = _зона(рух=("walk_a_lot",)), "close_cut_limits_arms", "close_cut_limits_chest_shoulders"
        for вид, рукав, причина in (("vest", "sleeveless", груди), ("vest", "straps", груди), ("cape", "sleeveless", груди),
                                    ("cape", "shoulder", груди), ("vest", "невідомо", груди), ("jacket", "sleeveless", груди),
                                    ("jacket", "wrist", руки), ("coat", "невідомо", руки), ("vest", "wrist", руки)):
            with self.subTest(вид=вид, рукав=рукав):
                шар = _шар(**{**self.ТІСНЕ, "kind": вид, "sleeve_length": рукав})
                self.assertEqual(ПРАВИЛА["K-OUT-07"](шар, рух), (ТАК, причина))
                речення = в.речення_примірки(шар, {причина})
                self.assertEqual("руки" in речення, причина == руки)
                self.assertEqual("в грудях і плечах" in речення, причина == груди)
        self.assertEqual(в.речення_примірки(_шар(kind="vest"), {груди}),
                         "Якщо примірятимеш, застебнися, глибоко вдихни, зведи плечі й перевір, чи не тисне в грудях і "
                         "плечах.")

    def test_примірка_одним_реченням(self):
        """#6721: плече, шари й рух — одне речення без назви речі (воно стоїть при ній); нема чого перевіряти — None."""
        пальто = _шар(kind="coat", **self.ПЛЕЧЕ)
        без_плеча = _шар(kind="coat", **self.БЕЗ_ПЛЕЧА[0])
        шари, рух = "close_winter_layer_needs_room", "close_cut_limits_arms"
        глянь = "глянь, чи шов рукава лежить на краю плеча, бо його переробити найважче"
        знизу = "вдягни знизу те, що справді носитимеш,"
        очікувані = (
            (пальто, (), f"Якщо примірятимеш, {глянь}."),
            (_шар(kind="outer_jacket", armhole="set_in"), (), f"Якщо примірятимеш, {глянь}."),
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
                self.assertIsNone(в.речення_примірки(_шар(**{"kind": "coat", **інший}), set()))
        self.assertIsNone(в.речення_примірки(_шар(kind="vest", **self.ПЛЕЧЕ), set()), "лише пальто чи жакет")


class Пул(unittest.TestCase):
    def test_поради_про_захист_і_догляд_залишають_речі_у_доборі(self):
        день = Ситуація(1, {"смуга_погоди": Факт("cold", "форма"), "опади": Факт("rain", "форма"),
                            "реагенти": Факт(True, "форма")})
        запис = {"місце": "верхній_шар", "код": {"kind": "coat", "material": "suede", "fit": "oversized",
                                                   "collar": "lapels", "hood": "none",
                                                   "warmth": "warm", "sleeve_length": "wrist"}}
        замша = _запис("замша", "верхній_шар", мітки_речі=запис)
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
