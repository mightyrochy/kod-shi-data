"""Величина складеного образу «Тепло всіх шарів» — `ядро/величини/тепло.py` (договір теки — її `__init__.py`).
Моделей тест не кличе."""
import unittest
from dataclasses import replace
from math import inf

from ядро import величини
from ядро.величини import тепло as величина
from ядро.поняття import НЕВІДОМО
from ядро.тести.величини_спільне import _одяг, _погода


# Сукня без рукава до коліна з тонкої тканини й туфлі — найлегший запис рядків таблиці; светр — кардиган із довгим
# рукавом; пальто середнього тепла (демісезонне) рядка не має, та не тепліше за зимове — проміжок рядків пальта, пуховика й
# парки.
def _сукня(ід="с", warmth="light"):
    return _одяг(ід, "сукня", kind="dress", construction="woven", sleeve_length="sleeveless", length="knee",
                 warmth=warmth)


def _туфлі(ід="т"):
    return _одяг(ід, "взуття", kind="shoes")


def _кардиган(ід="к", warmth="warm"):
    return _одяг(ід, "верхній_шар", kind="cardigan", construction="knit", sleeve_length="wrist", warmth=warmth)


def _пальто(ід="п", warmth="medium"):
    return _одяг(ід, "верхній_шар", kind="coat", construction="woven", sleeve_length="wrist", warmth=warmth)


class ТеплоОбразу(unittest.TestCase):
    """Тепло всіх шарів — рішення менеджера 07.12 (5): одна величина цілого образу з рядків таблиці ASHRAE за будовою
    речі, звичне — модель одягу UTCI на смузі дня ± SE; мовчазна річ — не нуль."""

    def test_рядок_за_будовою_запису_а_не_за_назвою(self):
        # кардиган із довгим рукавом — рядок светра (рішення, п.3); тонкий — 0,25, теплий — 0,36; середнє тепло —
        # між ними
        self.assertEqual(величина.тепло_речі(_кардиган(warmth="warm")), (0.36, 0.36))
        self.assertEqual(величина.тепло_речі(_кардиган(warmth="light")), (0.25, 0.25))
        self.assertEqual(величина.тепло_речі(_кардиган(warmth="medium")), (0.25, 0.36))
        # той самий запис тепла — та сама цифра, хоч як річ названо
        for назва in ("Легка сукня", "Зимова пухова сукня"):
            self.assertEqual(величина.тепло_речі(replace(_сукня(), назва=назва)), (0.23, 0.23))
        # без запису тепла — поле товщини, як у пулі (`придатність.смуги_запису`)
        self.assertEqual(величина.тепло_речі(_одяг("ш", "низ", kind="trousers", construction="woven",
                                                   length="ankle", thickness="thick")), (0.24, 0.24))

    def test_між_рядками_межі_а_не_найближчий_рядок(self):
        # светр із коротким рукавом: рядка нема — між жилетом і довгим рукавом тієї самої товщини
        self.assertEqual(величина.тепло_речі(_одяг("с", "верх", construction="knit", sleeve_length="elbow",
                                                   warmth="light")), (0.13, 0.25))
        # спідниця коротша за коліно — не тепліша за рядок; довша — не легша й вкриває ще хіба гомілки (ISO 9920:
        # 0,0061 clo на відсоток тіла, гомілки — 14)
        спідниця = dict(kind="skirt", construction="woven", warmth="warm")
        self.assertEqual(величина.тепло_речі(_одяг("а", "низ", length="above_knee", **спідниця)), (0.0, 0.23))
        self.assertEqual(величина.тепло_речі(_одяг("б", "низ", length="mid_calf", **спідниця)),
                         (0.23, 0.23 + 0.0061 * 14))

    def test_від_до_й_кандидати_запису_несуть_межі_всіх_своїх_щаблів(self):
        # «від–до» шкали — тепло всіх щаблів між межами, а не мовчазна річ: міді (`below_knee–mid_calf`) — не легша
        # за рядок, як і кожен її щабель; коротша за коліно — не тепліша
        спідниця = dict(kind="skirt", construction="woven", warmth="warm")
        self.assertEqual(величина.тепло_речі(_одяг("а", "низ", length="below_knee–mid_calf", **спідниця)),
                         (0.23, 0.23 + 0.0061 * 14))
        self.assertEqual(величина.тепло_речі(_одяг("б", "низ", length="mid_thigh–above_knee", **спідниця)),
                         (0.0, 0.23))
        # «не певний» із «від–до» серед кандидатів — межі всіх кандидатів, а не лише того, що без тире
        светр = dict(construction="knit", warmth="light")
        self.assertEqual(величина.тепло_речі(_одяг("в", "верх", sleeve_length="shoulder–above_elbow", **светр)),
                         (0.13, 0.25))
        self.assertEqual(величина.тепло_речі(_одяг("г", "верх", sleeve_length={
            "uncertain": ["shoulder–above_elbow", "sleeveless"]}, **светр)), (0.13, 0.25))

    def test_річ_без_рядка_має_верх_а_не_нуль_і_не_безмежність(self):
        # рядка нема, та відомо, що річ вкриває: демісезонне пальто й накидка — не тепліші за найтепліший рядок
        # вуличного (парка, 0,70), шарф — за ISO 9920 від шиї й тулуба, шапка — від голови й шиї; сумка тепла не несе
        for річ, верх in ((_пальто(), 0.70), (_одяг("н", "верхній_шар", kind="cape", warmth="medium"), 0.70),
                          (_одяг("ш", "шарф", kind="scarf", warmth="warm"), 0.0061 * 28),
                          (_одяг("г", "головний_убір", kind="beanie", warmth="warm"), 0.0061 * 9)):
            with self.subTest(річ=річ.ід):
                self.assertEqual(величина.тепло_речі(річ)[0], 0.0)
                self.assertAlmostEqual(величина.тепло_речі(річ)[1], верх)
        self.assertIsNone(величина.тепло_речі(_одяг("м", "сумка", kind="bag")))
        # комбінезон — верх і штани одним полотном: сума їхніх рядків
        комбінезон = величина.тепло_речі(_одяг("к", "сукня", kind="jumpsuit", construction="woven", warmth="light",
                                               sleeve_length="wrist", length="ankle"))
        self.assertAlmostEqual(комбінезон[0], 0.25 + 0.15)
        self.assertAlmostEqual(комбінезон[1], 0.25 + 0.15)
        # речі, місця якої запис не каже, код не знає: межі нема, і вона мовчить
        т = величина.тепло([_сукня(), _туфлі(), _одяг("?", НЕВІДОМО)], _погода("cold"))
        self.assertEqual((т.образ[1], т.мовчить, т.бік), (inf, 1, None))

    def test_шарф_і_шапка_не_ховають_образу_без_пальта(self):
        # склади приладу `правила_діють` на морозі: сукня чи светр зі спідницею, чоботи й шарф, а пальта нема
        шарф, шапка = _одяг("ш", "шарф", kind="scarf", warmth="warm"), _одяг("г", "головний_убір", kind="beanie")
        чоботи = _одяг("ч", "взуття", kind="boots")
        тепла_сукня = _одяг("с", "сукня", kind="dress", construction="woven", sleeve_length="wrist",
                            length="mid_calf", warmth="warm")
        for смуга in ("frost", "deep_frost"):
            with self.subTest(смуга=смуга):
                self.assertEqual(величина.тепло([тепла_сукня, чоботи, шарф, шапка], _погода(смуга)).бік, "lighter")
                # під зимовим пальтом той самий образ уже не певно легший
                self.assertIsNone(величина.тепло([тепла_сукня, чоботи, шарф, шапка, _пальто(warmth="warm")],
                                                 _погода(смуга)).бік)

    def test_мовчить_лише_річ_без_запису_тепла(self):
        # пальто з записаним «medium» каже тепло, хоч рядка й не має; сукня без тепла в записі — мовчить, але певному
        # «легше» не заважає
        день = _погода("cold")
        self.assertEqual(величина.тепло([_сукня(), _туфлі(), _пальто()], день).мовчить, 0)
        без_тепла = _одяг("с", "сукня", kind="dress", construction="woven", sleeve_length="sleeveless", length="knee")
        т = величина.тепло([без_тепла, _туфлі()], день)
        self.assertEqual((т.мовчить, т.бік), (1, "lighter"))
        комплект = _одяг("к", "комплект", parts=[{"kind": "pullover", "construction": "knit"},
                                                  {"kind": "trousers", "construction": "woven", "warmth": "warm"}])
        self.assertEqual(величина.тепло([комплект, _туфлі()], день).мовчить, 1)

    def test_доповнення_без_коду_виду_не_одяг(self):
        # «килимок для йоги» (ж2_йога_зранку, 19.12) і парасоля: коди виду перелічують увесь одяг. Вони не роблять
        # тепло образу невідомим; «легше» лише рахує, що під таким словом могла бути спідня річ (0,20 + 0,15)
        день = _погода("cold")
        без = величина.тепло([_сукня(), _туфлі()], день)
        з = величина.тепло([_сукня(), _туфлі()], день, поза_каталогом=1)
        self.assertEqual((з.мовчить, з.бік), (0, "lighter"))
        self.assertAlmostEqual(з.образ[1] - без.образ[1], 0.35)
        # де образ бракує до звичного менше за спідню річ, «легше» не кажуть
        одяг = [_сукня(warmth="warm"), _кардиган(), _туфлі()]
        self.assertEqual(величина.тепло(одяг, день).бік, "lighter")
        self.assertIsNone(величина.тепло(одяг, день, поза_каталогом=1).бік)

    def test_в_язані_штани_між_прямими_й_трикотажними(self):
        # легінси з начосом і штани комплекту з прогону 19.12 — в'язані (`knit`) чи без полотна в записі: рядка саме в'язаних
        # штанів нема, тож межі — рядки прямих і трикотажних штанів тієї самої товщини, а не (0, ∞)
        def штани(**код):
            return _одяг("ш", "низ", kind="trousers", length="ankle", **код)

        self.assertEqual(величина.тепло_речі(штани(construction="knit", warmth="medium–warm")), (0.15, 0.28))
        self.assertEqual(величина.тепло_речі(штани(construction="knit", warmth="light")), (0.15, 0.15))
        self.assertEqual(величина.тепло_речі(штани(construction="knit", warmth="warm")), (0.24, 0.28))
        self.assertEqual(величина.тепло_речі(штани(warmth="medium")), (0.15, 0.28))
        комплект = _одяг("к", "комплект", parts=[
            {"kind": "pullover", "construction": {"uncertain": ["jersey", "knit"]}, "sleeve_length": "wrist",
             "warmth": "medium–warm"},
            {"kind": "trousers", "construction": {"uncertain": ["jersey", "knit"]}, "length": "ankle",
             "warmth": "medium"}])
        lo, hi = величина.тепло_речі(комплект)
        self.assertAlmostEqual(lo, 0.35)
        self.assertAlmostEqual(hi, 0.64)

    def test_без_довжини_штани_не_довші_за_рядок(self):
        # рядок штанів — на всю довжину, довшими за підлогу вони не бувають: без довжини в записі верх відомий, а низ —
        # ні (можуть бути короткі). Спідниця без довжини буває довша за рядок «до коліна» — ще на гомілки
        запис = dict(construction="woven", warmth="warm")
        self.assertEqual(величина.тепло_речі(_одяг("ш", "низ", kind="trousers", **запис)), (0.0, 0.24))
        self.assertEqual(величина.тепло_речі(_одяг("с", "низ", kind="skirt", **запис)), (0.0, 0.23 + 0.0061 * 14))

    def test_в_язані_штани_між_прямими_й_трикотажними(self):
        # легінси з начосом і штани комплекту з прогону 19.12 — в'язані (`knit`) чи без полотна в записі: рядка саме в'язаних
        # штанів нема, тож межі — рядки прямих і трикотажних штанів тієї самої товщини, а не (0, ∞)
        def штани(**код):
            return _одяг("ш", "низ", kind="trousers", length="ankle", **код)

        self.assertEqual(величина.тепло_речі(штани(construction="knit", warmth="medium–warm")), (0.15, 0.28))
        self.assertEqual(величина.тепло_речі(штани(construction="knit", warmth="light")), (0.15, 0.15))
        self.assertEqual(величина.тепло_речі(штани(construction="knit", warmth="warm")), (0.24, 0.28))
        self.assertEqual(величина.тепло_речі(штани(warmth="medium")), (0.15, 0.28))
        комплект = _одяг("к", "комплект", parts=[
            {"kind": "pullover", "construction": {"uncertain": ["jersey", "knit"]}, "sleeve_length": "wrist",
             "warmth": "medium–warm"},
            {"kind": "trousers", "construction": {"uncertain": ["jersey", "knit"]}, "length": "ankle",
             "warmth": "medium"}])
        lo, hi = величина.тепло_речі(комплект)
        self.assertAlmostEqual(lo, 0.35)
        self.assertAlmostEqual(hi, 0.64)

    def test_без_довжини_штани_не_довші_за_рядок(self):
        # рядок штанів — на всю довжину, довшими за підлогу вони не бувають: без довжини в записі верх відомий, а низ —
        # ні (можуть бути короткі). Спідниця без довжини буває довша за рядок «до коліна» — верх невідомий
        запис = dict(construction="woven", warmth="warm")
        self.assertEqual(величина.тепло_речі(_одяг("ш", "низ", kind="trousers", **запис)), (0.0, 0.24))
        self.assertEqual(величина.тепло_речі(_одяг("с", "низ", kind="skirt", **запис)), (0.0, inf))

    def test_вуличний_одяг_рядками_ISO_7730_за_відтвореннями(self):
        # зимове пальто чи куртка — запис не розрізняє пальта (0,60), пуховика (0,55) й парки (0,70): проміжок рядків;
        # тонше за зимове — рядка нема; утеплений жилет — не костюмний рядок, але й не тепліший за вуличні
        self.assertEqual(величина.тепло_речі(_пальто(warmth="warm")), (0.55, 0.70))
        self.assertEqual(величина.тепло_речі(_одяг("к", "верхній_шар", kind="outer_jacket", warmth="warm")),
                         (0.55, 0.70))
        self.assertEqual(величина.тепло_речі(_одяг("ж", "верхній_шар", kind="vest", construction="woven",
                                                   insulation={"degree": "warm"}, warmth="warm")), (0.0, 0.70))
        self.assertEqual(величина.тепло_речі(_одяг("ж", "верхній_шар", kind="vest", construction="woven",
                                                   warmth="warm")), (0.0, 0.70))
        self.assertEqual(величина.тепло_речі(_одяг("ж", "верхній_шар", kind="vest", construction="woven",
                                                   insulation="none", lining="full", warmth="warm")), (0.17, 0.17))
        # рукавички, шкарпетки, взуття — рядки «Sundries»; тонкі колготи — між «Panty hose» і «Nylon stockings»
        self.assertEqual(величина.тепло_речі(_одяг("р", "рукавички", kind="gloves")), (0.05, 0.05))
        # місця запис не каже — місце її виду: рукавички бувають лише в «рукавичках»
        self.assertEqual(величина.тепло_речі(_одяг("р", НЕВІДОМО, kind="gloves")), (0.05, 0.05))
        self.assertEqual(величина.тепло_речі(_одяг("ш", "інше", kind="socks")), (0.02, 0.10))
        self.assertEqual(величина.тепло_речі(_туфлі()), (0.02, 0.04))
        self.assertEqual(величина.тепло_речі(_одяг("о", "інше", kind="tights", warmth="light")), (0.02, 0.03))
        # тонка сукня й туфлі під зимовим пальтом — до 1,01 clo: у frost легше, ніж зазвичай (від 1,17), і за
        # верхньої межі проміжку пальта; під демісезонним — так само: воно не тепліше за зимове
        self.assertEqual(величина.тепло([_сукня(), _туфлі(), _пальто(warmth="warm")], _погода("frost")).бік,
                         "lighter")
        self.assertEqual(величина.тепло([_сукня(), _туфлі(), _пальто()], _погода("frost")).бік, "lighter")

    def test_плащова_оболонка_дає_те_саме_свідчення_тепла_що_й_її_відсутність(self):
        плащ = _одяг("п", "верхній_шар", kind="coat", fabric_type="raincoat_fabric", warmth="medium")
        светр = _одяг("в", "верх", construction="knit", sleeve_length="wrist", warmth="warm")
        основа = [_сукня(warmth="warm"), светр, _туфлі()]
        день = _погода("frost")
        без_плаща = величина.тепло(основа, день)
        self.assertEqual(без_плаща.бік, "lighter")
        self.assertIsNone(величина.тепло_речі(плащ))
        self.assertEqual(величина.тепло([*основа, плащ], день), без_плаща)
        self.assertEqual(величина.причини([*основа, плащ], день), величина.причини(основа, день))
        self.assertIsNone(величина.тепло([*основа, _пальто(warmth="warm")], день).бік)

        фото = replace(день, лише_видиме=True)
        self.assertEqual(величина.тепло([*основа, плащ], фото), величина.тепло(основа, фото))

    def test_та_сама_межа_для_частини_комплекту_з_вовною_або_утепленням(self):
        плащ = {"kind": "coat", "fabric_type": "raincoat_fabric", "warmth": "medium"}
        сукня = {"kind": "dress", "construction": "woven", "sleeve_length": "sleeveless", "length": "knee",
                 "warmth": "light"}
        комплект = _одяг("к", "комплект", parts=[плащ, сукня])
        self.assertEqual(величина.тепло_речі(комплект), величина.тепло_речі(_сукня()))
        self.assertIsNone(величина.тепло_речі(_одяг("к", "комплект", parts=[плащ])))
        self.assertEqual(величина.тепло_речі(_одяг("к", "комплект")), (0.0, inf))

        # «Пальто зимове з плащівки»: тепло «warm», про утеплення запис мовчить — тепла річ не втрачає.
        for виняток in ({}, {"fiber": [{"fiber": "wool", "part": "shell", "share": 100}]},
                        {"insulation": {"degree": "warm"}}):
            with self.subTest(виняток=виняток):
                теплий = {**плащ, "warmth": "warm", **виняток}
                self.assertEqual(величина.тепло_речі(_одяг("п", "верхній_шар", **теплий)), (0.55, 0.70))
                self.assertEqual(величина.тепло_речі(_одяг("к", "комплект", parts=[теплий])), (0.55, 0.70))

    def test_звичне_з_UTCI_на_краях_смуги(self):
        # Havenith et al. (2012), Icl = 1.372 − .01866t − .0004849t² − .000009333t³.
        # На теплішому краї cold (10 °C) віднімаємо 0.16 clo, на холоднішому (2 °C) додаємо.
        нижня, верхня = величина.звичне_тепло(("cold",))
        self.assertAlmostEqual(нижня, 0.967577)
        self.assertAlmostEqual(верхня, 1.492665736)
        # У глибокий мороз нижню межу дає край польових даних 1.43 − 0.16 clo.
        self.assertEqual(величина.звичне_тепло(("deep_frost",)), (1.27, inf))
        разом = величина.звичне_тепло(("deep_frost", "frost", "cold"))
        self.assertAlmostEqual(разом[0], 0.967577)
        self.assertEqual(разом[1], inf)

    def test_у_морозі_тепліше_не_кажуть(self):
        # двобортний піджак на підкладці, светр, кардиган, тепла сукня з довгим рукавом і чоботи: 1,77–1,81 clo — вище
        # за звичне і в cold (до 1,49), і в frost (до 1,66); у frost і deep_frost «тепліше» нема
        речі = [_одяг("п", "верхній_шар", kind="jacket", construction="woven", sleeve_length="wrist",
                      front_closure="double_breasted", lining="full", warmth="warm"),
                _одяг("в", "верх", construction="knit", sleeve_length="wrist", warmth="warm"), _кардиган(),
                _одяг("с", "сукня", kind="dress", construction="knit", sleeve_length="wrist", length="knee",
                      warmth="warm"), _одяг("ч", "взуття", kind="boots")]
        self.assertEqual(величина.тепло(речі, _погода("cold")).бік, "warmer")
        self.assertIsNone(величина.тепло(речі, _погода("frost")).бік)
        self.assertIsNone(величина.тепло(речі, _погода("deep_frost")).бік)
        # без піджака й сукні — 1,10 clo: у frost це легше, ніж зазвичай (нижня межа 1,17)
        self.assertEqual(величина.тепло(речі[1:3] + [_одяг("ш", "низ", kind="trousers", construction="woven",
                                                          length="ankle", warmth="warm"), речі[4]],
                                        _погода("frost")).бік, "lighter")

    def test_лише_вулиця(self):
        from ядро.поняття import Етап
        речі = [_сукня(), _туфлі()]
        вдома = (Етап("вдома", місце="home", надворі=False),)
        self.assertIsNone(величина.тепло(речі, _погода("cold", етапи=вдома)).бік)
        self.assertEqual(величина.причини([*речі, _пальто(warmth="warm")], _погода("frost", етапи=вдома))[0], ())
        з_дорогою = (*вдома, Етап("іду пішки", місце="walk", надворі=True))
        self.assertEqual(величина.тепло(речі, _погода("cold", етапи=з_дорогою)).бік, "lighter")
        # смуги нема й пори нема — порівняння нема
        self.assertIsNone(величина.тепло(речі, _погода()).звичне)

    def test_заява_легше_з_ремонтом_тепліших_речей_а_тепліше_без_ремонту(self):
        речі = [_сукня(), _туфлі()]
        причини, _, _ = величини._причини(речі, _погода("cold"))
        self.assertEqual(причини["outfit_lighter_than_weather"], ({"weather_band": ["cold"]}, ("с", "т")))
        # Тепліша сукня і чоботи поліпшують тепло. Пальто має інше місце, легша сукня й сукня без меж не допомагають.
        заміни = {"1": _одяг("с2", "сукня", kind="dress", construction="woven", sleeve_length="wrist",
                             length="knee", warmth="warm"),
                  "2": _пальто("п2"), "3": _сукня("с3", warmth="light"), "4": _одяг("ч", "взуття", kind="boots"),
                  "5": _одяг("с4", "сукня", kind="dress")}
        варіанти = dict(величини.варіанти(речі, _погода("cold"), заміни, сід=3)["outfit_lighter_than_weather"])
        self.assertEqual(варіанти, {"с": ("1",), "т": ("4",)})
        важкі = [_кардиган(), _одяг("в", "верх", construction="knit", sleeve_length="wrist", warmth="warm"),
                 _одяг("ш", "низ", kind="trousers", construction="woven", length="ankle", warmth="warm"),
                 _одяг("ч", "взуття", kind="boots")]
        self.assertIn("outfit_warmer_than_weather", величини._причини(важкі, _погода("mild"))[0])
        легший = _кардиган("к2", warmth="light")
        день = _погода("mild")
        self.assertLess(величина.тепло([легший, *важкі[1:]], день).образ[0], величина.тепло(важкі, день).образ[0])
        self.assertEqual(величини.варіанти(важкі, день, {"1": легший}, сід=3), {})

    def test_суд_рахує_тепло_названого_доповнення(self):
        from ядро import пул, розбір, суд
        from ядро.поняття import Збій, Ситуація, Факт
        from ядро.тести.тест_н2 import _збір

        рядки = [{"id": ід, "слот": слот, "назва": ід, "ціна": 1200, "мітки_речі": {"місце": слот, "код": код}}
                 for ід, слот, код in (("с", "сукня", dict(kind="dress", construction="woven", warmth="medium",
                                                           sleeve_length="wrist", length="knee")),
                                        ("т", "взуття", dict(kind="shoes")))]
        день = Ситуація(1, {"смуга_погоди": Факт("cold", "її_слова", "холодно")})
        кандидати = пул.зібрати(день, 1, 37, рядки)
        образ, = розбір.прочитати(_збір(кандидати, "с", "т"), "складання", кандидати)
        до = суд.судити(образ, день, кандидати, {})
        коди = [з.код for з in до.заяви]
        self.assertIn("outfit_lighter_than_weather", коди)
        # стилістка назвала вбрання, якого в каталозі нема, — код виду каже, що воно вкриває: пальто може дати тепло,
        # якого бракує, а запису про нього нема, тож «легше» вже не певне; шапка чи парасоля стільки не додасть
        def з_доповненням(назва, слот, *коди):
            додаток = {"н": "a1", "ід": "a1", "назва": назва, "слот": слот, "без_каталогу": True, "коди_виду": коди}
            return суд.судити(replace(образ, додатки=(додаток,)), день, кандидати, {})

        for вирок in (з_доповненням("шапка", "головний_убір", "beanie"), з_доповненням("парасоля", НЕВІДОМО)):
            self.assertNotIsInstance(вирок, Збій)
            self.assertIn("outfit_lighter_than_weather", [з.код for з in вирок.заяви])
            self.assertEqual(вирок.чекліст["K-WEA-01"]["стан"], "суджено")
        вирок = з_доповненням("пальто", "верхній_шар", "coat")
        self.assertNotIn("outfit_lighter_than_weather", [з.код for з in вирок.заяви])
        self.assertEqual(вирок.чекліст["K-WEA-01"], {"стан": "немає_входу", "поле": "тепло шарів"})
        self.assertFalse(суд.зберігає_свідчення(до, вирок))

    def test_мороз_пояснює_довжину_й_носіння_верхнього_шару(self):
        # ж7_мороз_без_відкритого, рука 1, filter_and_rank_01. Поля з каталогу записів цієї речі.
        пальто = _одяг("ж53-01abb7c39deff1b37932@yulashop.com.ua", "верхній_шар", kind="coat", warmth="warm",
                      construction="woven", sleeve_length="wrist", length="knee", front_closure="single_breasted")
        код = "outer_length_state_chosen_for_warmth"
        причини, _, _ = величини._причини([пальто], _погода("frost"))
        self.assertEqual(причини[код], ({"weather_band": "frost"}, (пальто.ід,)))
        self.assertEqual(величини.ПРАВИЛА[код], "K-OUT-01")
        self.assertNotIn(код, величини._причини([пальто], _погода("cold"))[0])
        self.assertNotIn(код, величини._причини([], _погода("frost"))[0])

    def test_мороз_радить_шар_під_штани_яких_запис_не_засвідчує_теплими(self):
        # ж7_мороз_без_відкритого, рука 2 (прогін 21.12): −15, штани класичні medium–warm без ступеня утеплення.
        код = "trousers_only_layer_on_legs_in_frost"
        def штани(**поля):
            return _одяг("ш", "низ", **{"kind": "trousers", "construction": "woven", "length": "ankle",
                                        "warmth": "medium–warm", **поля})
        def каже(*речі, погода="deep_frost"):
            return величини._причини([_пальто(warmth="warm"), *речі], _погода(погода))[0].get(код)

        self.assertEqual(каже(штани()), ({"weather_band": "deep_frost"}, ("ш",)))
        self.assertIsNotNone(каже(_одяг("ш", "сукня", kind="jumpsuit", warmth="medium"), погода="frost"))
        self.assertIsNotNone(каже(штани(), _одяг("н", "інше", kind="socks")))
        # запис каже про тепло сам
        self.assertIsNone(каже(штани(warmth="warm")))
        # утеплення комплекту — одне на всі частини
        частини = [{"kind": "sweatshirt", "warmth": "medium"},
                   {"kind": "trousers", "warmth": "medium"}]
        self.assertIsNotNone(каже(_одяг("ш", "комплект", kind="set", parts=частини)))
        self.assertIsNone(каже(_одяг("ш", "комплект", kind="set", parts=частини, insulation={"degree": "warm"})))
        # шар під штанами вже є або може бути
        for вид in ("tights", "underwear", "невідомо"):
            with self.subTest(вид=вид):
                self.assertIsNone(каже(штани(), _одяг("н", "інше", kind=вид)))
        # не мороз, не штани
        self.assertIsNone(каже(штани(), погода="cold"))
        self.assertIsNone(каже(_одяг("ш", "низ", kind="skirt", warmth="medium")))
        self.assertEqual(величини.ПРАВИЛА[код], "K-WEA-07")
        self.assertIn(код, величина.ПІДКАЗКИ)

    def test_речення_картки_тепла(self):
        self.assertEqual(величини.слова("outfit_lighter_than_weather", {"weather_band": ["cold"]}),
                         "образ легший, ніж зазвичай вдягають у таку погоду")
        self.assertEqual(величини.слова("outfit_warmer_than_weather", {"weather_band": ["mild"]}),
                         "образ тепліший, ніж зазвичай вдягають у таку погоду")


class СвідченняШарів(unittest.TestCase):
    @staticmethod
    def верх(ід, **ознаки):
        return _одяг(ід, "верхній_шар", kind="coat", warmth="warm", **ознаки)

    def test_довжина_й_будова_в_ремонті_не_диктують_наступну_річ(self):
        до = self.верх("а", length="mid_thigh", sleeve_length="wrist", insulation={"degree": "warm"})
        інша = self.верх("б", length="knee", sleeve_length="elbow")
        без = self.верх("в", length="knee", sleeve_length="elbow", insulation="none")
        а, б, в = (величина.тепло([р], _погода("deep_frost")) for р in (до, інша, без))
        self.assertEqual(а.образ, б.образ)
        self.assertTrue(величина.зберігає(а, б, до.ід, інша.ід))
        self.assertEqual(величина.зміна_захисту(а, б), {"hem": ["mid_thigh", "knee"], "sleeve": ["wrist", "elbow"],
                                                     "insulation": [[["warm"]], [None]]})
        self.assertEqual(величина.зміна_захисту(б, в), {"insulation": [[None], [["none"]]]})
        # Лише `cold`: колишній другий день тесту — пора з двох морозних смуг без однієї — скасовано, день має одну
        # погоду з норми місяця (#6433), і названий frost каже про довжину й рукав так само, як deep_frost.
        for день in (_погода("cold"),):
            self.assertEqual(величина.зміна_захисту(*(величина.тепло([р], день) for р in (до, інша))), {})

    def test_фактичне_носіння_і_відсутність_носіння_дають_різні_висновки(self):
        а = self.верх("а", front_closure="single_breasted")
        б = self.верх("б", front_closure="open")
        день = _погода("frost")
        закрито = величина.тепло([а], день, вдягнено={"а": {"unbuttoned": "no"}})
        відкрито = величина.тепло([а], день, вдягнено={"а": {"unbuttoned": "yes"}})
        self.assertFalse(величина.зберігає(закрито, відкрито, None, None))
        self.assertTrue(величина.зберігає(закрито, величина.тепло([а], день), None, None))
        self.assertNotIn("outer_state", величина.причини([б], день)[0][-1][1])
        з_другим = величина.тепло([а, б], день, вдягнено={"а": {"unbuttoned": "no"}})
        self.assertTrue(величина.зберігає(закрито, з_другим, None, None))

    def test_захист_частини_комплекту_має_адресу_комплекту(self):
        р = _одяг("к", "комплект", parts=[{"slot": "верхній_шар", "kind": "coat", "length": "ankle",
                                            "warmth": "warm", "sleeve_length": "wrist"}])
        виміри = величини.виміри([р], _погода("frost"), вдягнено={"к": {"unbuttoned": "yes"}})
        п = виміри[величина].покриття
        self.assertEqual(п.розстібнуті, ("к",))
        self.assertIsNotNone(п.поділ)

    def test_мовчазний_шар_не_ховає_зміну_певної_нижньої_межі_цілого(self):
        день = _погода("frost")
        верх = self.верх("а", length="knee")
        речі = [_одяг("ш", НЕВІДОМО), верх]
        до = величина.тепло([*речі, _кардиган("к"), _кардиган("л")], день)
        після = величина.тепло(речі, день)
        self.assertEqual(до.образ[1], inf)
        self.assertEqual(після.образ[1], inf)
        self.assertGreaterEqual(до.образ[0], до.звичне[0])
        self.assertLess(після.образ[0], після.звичне[0])
        self.assertFalse(величина.зберігає(до, після, None, None))
        self.assertTrue(величина.зберігає(після, до, None, None))
        # Зміна способу утеплення без утрати доведеного висновку про ціле не дає окремого вето.
        заміна = величина.тепло([речі[0], _пальто("б", "medium–warm")], день)
        self.assertTrue(величина.зберігає(після, заміна, "а", "б"))

    def test_поглиблення_тієї_самої_нестачі(self):
        день = _погода("frost")
        легше = величина.тепло([_сукня()], день)
        тепліше = величина.тепло([_сукня(), _кардиган()], день)
        self.assertEqual(легше.бік, "lighter")
        self.assertEqual(тепліше.бік, "lighter")
        self.assertFalse(величина.зберігає(тепліше, легше, None, None))
        self.assertTrue(величина.зберігає(легше, тепліше, None, None))


if __name__ == "__main__":
    unittest.main()
