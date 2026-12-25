"""Одна річ проти її колориту без дня (#6592): «чи личить мені?» — що код каже про колір речі, а чого не вигадує.

Запис речі — сукня з вирізом до ключиць (типово яскраво-зелена), профіль — з колоритом очей, волосся й шкіри
(`ПРОФІЛЬ_ГЛИБОКИЙ`). Моделі в тесті нема: суд речі — `покупка.оцінити` без дня."""
import copy
from dataclasses import replace
from unittest import TestCase

from ядро.вимір_кольору import lab_з_lch

from ядро import покупка, ситуація, суд
from ядро.величини import річ_проти_колориту
from ядро.під_день import День
from ядро.поняття import Факт
from ядро.тести.записи_проб import барва, вимір, місце_слота, рядок_запису
from ядро.тести.тест_одне_вікно import ПРОФІЛЬ_ГЛИБОКИЙ

_ДАТА = "2026-12-14"


def _профіль(очі="deep", колорит=True):
    профіль = copy.deepcopy(ПРОФІЛЬ_ГЛИБОКИЙ)
    if not колорит:
        del профіль["колір"]["колорит"]
    else:
        профіль["колір"]["колорит"]["поля"]["eye_depth"] = очі
    return профіль


def _сукня(колір="vivid_green", слот="сукня", вид="dress", *, вимірний=True):
    """`вимірний` — колір засвідчує ще й вимір фото, тож це саме блок `колір`; без нього — усі блоки слів."""
    рядки = f"place {місце_слота(слот)} | kind {вид} | neckline lowest collarbones | sleeve below elbow | hem mid-calf\n"
    return рядок_запису(f"р-{колір}", рядки + барва(колір), назва="Річ", **(вимір(колір) if вимірний else {}))


def _річ(профіль, запис, **вхід):
    результат = покупка.оцінити({"профіль": профіль, "для_дня": False, **вхід}, [запис])
    return результат["покупка"]["items"][0]


def _коди(річ, ключ="findings"):
    return {(в["rule"], в["code"]): в["values"] for в in річ[ключ]}


class КолірРечіПроти_її_колориту(TestCase):
    def test_колір_поза_вікнами_її_палітри_біля_обличчя_каже_про_хрому(self):
        """Яскраво-зелена сукня (виріз біля обличчя) проти палітри глибокої жінки з м'якою ясністю: заява з віссю."""
        річ = _річ(_профіль(), _сукня())
        self.assertEqual(_коди(річ)[("K-PAL-09", "item_colour_outside_her_palette_near_face")],
                         {"slot": "dress", "outside": ["chroma"]})

    def test_K_PAL_09_суперечливі_відповіді_не_доводять_відхилення_за_тоном(self):
        """За непевного підтону її — обидва боки тону; лише згодні відповіді роблять світло-волошкову чужою (#6672)."""
        відхилення = ("K-PAL-09", "item_colour_outside_her_palette_near_face")
        варіанти = (
            ({}, False),
            ({"метал": "золото", "білий": "вершковий", "нейтралі": "холодні"}, False),
            ({"метал": "срібло", "білий": "оптичний", "нейтралі": "теплі"}, False),
            ({"метал": "золото", "білий": "оптичний"}, False),
            ({"метал": "золото", "білий": "вершковий", "нейтралі": "теплі"}, True),
        )
        for самозвіт, відомо in варіанти:
            # Волошкова — холодна синя, чужа теплій; фіолетовій корпус боку не називає: межа.
            for відтінок, вимірний, холодна in (("light_purplish_blue", True, True), ("light_purplish_blue", False, True),
                                                ("light_violet", True, False), ("light_violet", False, False)):
                with self.subTest(самозвіт=самозвіт, відтінок=відтінок, вимірний=вимірний):
                    профіль = dict(_профіль(), драп=самозвіт)
                    річ = _річ(профіль, _сукня(відтінок, вимірний=вимірний))
                    self.assertEqual(_коди(річ).get(відхилення), {"slot": "dress", "outside": ["tone"]}
                                     if відомо and холодна else None)
                    self.assertEqual(("K-PAL-17", "item_colour_in_her_palette") in _коди(річ, "supports"), not відомо)
            for відтінок, вісь in (("vivid_green", "chroma"), ("very_light_green", "lightness")):
                self.assertIn(вісь, _коди(_річ(dict(_профіль(), драп=самозвіт), _сукня(відтінок)))[відхилення]["outside"])

    def test_клас_очей_веде_колір_напрямом_а_не_вироком(self):
        """Глибокі очі: насичений колір — за їхнім класом (опора), світлота середня — напряму не дає."""
        річ = _річ(_профіль(), _сукня())
        self.assertEqual(_коди(річ, "supports")[("R-COL-17", "item_colour_toward_eye_class")],
                         {"eyes": "deep", "eyes_source": "model_code", "lightness": "middle", "saturation": "toward"})
        self.assertFalse([в for в in річ["findings"] if в["rule"] == "R-COL-17"])

    def test_світлі_очі_проти_насиченого_кольору_напрям_проти(self):
        річ = _річ(_профіль(очі="light"), _сукня())
        self.assertEqual(_коди(річ)[("R-COL-17", "item_colour_away_from_eye_class")],
                         {"eyes": "light", "eyes_source": "model_code", "lightness": "middle", "saturation": "away"})
        self.assertNotIn(("R-COL-17", "item_colour_toward_eye_class"), _коди(річ, "supports"))

    def test_R_COL_17_тепло_згодне_з_глибиною_очей(self):
        """«Deep eyes: warmer, deeper colours»: тепла насичена — за глибокими очима, холодна насичена — ні за, ні проти."""
        за = ("R-COL-17", "item_colour_toward_eye_class")
        тепла, холодна = (_річ(_профіль(), _сукня(к)) for к in ("vivid_orange", "vivid_blue"))
        self.assertEqual(_коди(тепла, "supports")[за]["warmth"], "toward")
        self.assertNotIn(за, _коди(холодна, "supports"))
        self.assertFalse([в for в in холодна["findings"] if в["rule"] == "R-COL-17"])
        світлі = _річ(_профіль(очі="light"), _сукня("pale_blue"))
        self.assertIn(за, _коди(світлі, "supports"))

    def test_середні_очі_напряму_не_мають(self):
        річ = _річ(_профіль(очі="mid_lightness"), _сукня())
        self.assertFalse([в for в in річ["findings"] + річ["supports"] if в["rule"] == "R-COL-17"])
        self.assertNotIn("колорит очей", {м.get("input") for м in річ["missing"]})

    def test_колір_у_вікнах_палітри_опора_а_не_знахідка(self):
        """Виміряна точка фото (L* 45, C* 20, тон 150°) лежить у вікнах її палітри: опора K-PAL-17, знахідки K-PAL-09 нема.
        Колір лише за словом ISCC — блок ширший за вікно — «в палітрі» не доводить."""
        запис = покупка.річ_рядка(_сукня("moderate_green", вимірний=False))
        точка = replace(запис, поля={**запис.поля, "колір": Факт({"lab": tuple(lab_з_lch(45, 20, 150)), "hex": None}, "фото")})
        день, профіль = покупка._контекст({"профіль": _профіль(), "для_дня": False})
        вирок = суд.судити_річ(точка, день, профіль)
        заяви = {(з.правило, з.код): з.значення for з in вирок.заяви}
        self.assertTrue(заяви[("K-PAL-17", "item_colour_in_her_palette")]["опора"])
        self.assertFalse([з for з in вирок.заяви if з.правило == "K-PAL-09"])
        self.assertEqual(вирок.чекліст["K-PAL-17"]["стан"], "суджено")

    def test_поза_вікнами_далеко_від_обличчя_це_його_місце(self):
        взуття = _сукня(слот="взуття", вид="pumps")
        річ = _річ(_профіль(), взуття)
        self.assertEqual(_коди(річ, "supports")[("K-PAL-09", "item_colour_outside_her_palette_far_from_face")],
                         {"slot": "shoes", "outside": ["chroma"]})
        self.assertFalse([в for в in річ["findings"] if в["rule"] == "K-PAL-09"])

    def test_нейтраль_вікнами_палітри_не_міряють(self):
        річ = _річ(_профіль(), _сукня("black"))
        self.assertFalse([в for в in річ["findings"] + річ["supports"] if в["rule"] in ("K-PAL-09", "K-PAL-17")])

    def test_без_колориту_невідомо_а_не_тиша(self):
        """Профіль лише з hex: глибини очей і осей палітри код не бачить — каже, чого бракує про неї."""
        річ = _річ(_профіль(колорит=False), _сукня())
        self.assertFalse([в for в in річ["findings"] + річ["supports"] if в["rule"] in ("R-COL-17", "K-PAL-09", "K-PAL-17")])
        self.assertTrue({"колорит очей", "колорит"} <= {м.get("input") for м in річ["missing"]}, річ["missing"])

    def test_checked_by_code_каже_що_код_судив_і_нуль_теж(self):
        """Усе, чого в `checked_by_code`, `findings` і `supports` нема, — не перевірка коду, а думка стилістки."""
        перевірено = lambda річ: {п["rule"]: п["found"] for п in річ["checked_by_code"]}
        з_колоритом = перевірено(_річ(_профіль(), _сукня("vivid_yellow")))
        self.assertEqual({п: з_колоритом[п] for п in ("K-PAL-09", "K-PAL-17", "R-COL-16", "R-COL-17")},
                         {"K-PAL-09": 1, "K-PAL-17": 0, "R-COL-16": 0, "R-COL-17": 0})
        self.assertFalse({"K-FIT-03", "K-SIL-06"} & з_колоритом.keys(), "крій без мети й масштабу код не судив")
        без_колориту = перевірено(_річ(_профіль(колорит=False), _сукня()))
        self.assertFalse({"K-PAL-09", "K-PAL-17", "R-COL-17"} & без_колориту.keys())

    def test_колір_проти_очей_судить_той_самий_виріз_що_й_палітра(self):
        """«Біля обличчя» — одне визначення (`портрет.місце_слота`): сукня й верх без образу несуть виріз, тож R-COL-16
        судить їх так само, як K-PAL-09 каже про них «біля обличчя». Очі жовтого боку, синя сукня — холодний відтінок."""
        for слот in ("сукня", "верх"):
            синя = _річ(_профіль(), _сукня("vivid_blue", слот=слот, вид="dress" if слот == "сукня" else "blouse"))
            self.assertEqual(_коди(синя)[("R-COL-16", "item_near_face_opposite_eye_side")],
                             {"item_side": "cool", "eyes": "warm"}, слот)
            self.assertIn("R-COL-16", {п["rule"] for п in синя["checked_by_code"]}, слот)
            self.assertIn(("K-PAL-09", "item_colour_outside_her_palette_near_face"), _коди(синя), слот)
        жовта = _річ(_профіль(), _сукня("vivid_yellow"))
        self.assertEqual(next(п["found"] for п in жовта["checked_by_code"] if п["rule"] == "R-COL-16"), 0)
        зелена = _річ(_профіль(), _сукня())   # b* зеленої теплий, а слово запису — «cool»: боку не знаємо
        self.assertNotIn("R-COL-16", {п["rule"] for п in зелена["checked_by_code"]})

    def test_низ_далеко_від_обличчя_колір_проти_очей_не_судять(self):
        """Низ — далеко від обличчя в тій самій таблиці слотів: R-COL-16 не знаходить у нього нічого, K-PAL-09 каже «далеко»."""
        синя = _річ(_профіль(), _сукня("vivid_blue", слот="низ", вид="skirt"))
        self.assertFalse([в for в in синя["findings"] if в["rule"] == "R-COL-16"])
        self.assertIn(("K-PAL-09", "item_colour_outside_her_palette_far_from_face"), _коди(синя, "supports"))

    def test_широке_слово_судиться_за_типовою_точкою(self):
        """Слова запису — клітинка в кілька блоків: вирок той, що й за їхньою серединою, а не «невідомо» для кожної, що
        зачепила край вікна. Запис без кольору — справді невідомий."""
        річ = _річ(_профіль(), _сукня("brilliant_greenish_blue", вимірний=False))
        self.assertIn(("K-PAL-09", "item_colour_outside_her_palette_near_face"), _коди(річ))
        без_кольору = рядок_запису("р", "place dress | kind dress\n", назва="Річ")
        річ = _річ(_профіль(), без_кольору)
        self.assertFalse({"K-PAL-09", "K-PAL-17"} & {п["rule"] for п in річ["checked_by_code"]})
        self.assertIn("колір речі", {м.get("input") for м in річ["missing"]})

    def test_схема_не_її_про_схему_мовчить_а_не_питає(self):
        """K-PAL-03 і K-PAL-02 — лише за схемою, яку назвала вона сама: без неї суд про них не каже й не питає."""
        річ = _річ(_профіль(), _сукня())
        self.assertFalse([в for в in річ["findings"] + річ["supports"] if в["rule"] in ("K-PAL-03", "K-PAL-02")])
        self.assertNotIn("схема", {м.get("input") for м in річ["missing"]})
        self.assertNotIn("палітра.схема", {м.get("input") for м in річ["missing"]})

    def test_схема_названа_нею_вмикає_правило_схеми(self):
        з_її_схемою = ситуація.правка(ситуація.порожня(_ДАТА), "схема", "tonal", _ДАТА)
        запис = _сукня()
        день, профіль = покупка._контекст({"профіль": _профіль(), "для_дня": False, "ситуація": з_її_схемою.в_json()})
        вирок = суд.судити_річ(покупка.річ_рядка(запис), день, профіль)
        self.assertNotEqual(вирок.чекліст["K-PAL-03"], {"стан": "немає_входу", "поле": "образ"})
        день, профіль = покупка._контекст({"профіль": _профіль(), "для_дня": False})
        вирок = суд.судити_річ(покупка.річ_рядка(запис), день, профіль)
        self.assertEqual(вирок.чекліст["K-PAL-03"], {"стан": "немає_входу", "поле": "образ"})

    def test_правила_речі_містять_правила_кольору_проти_неї(self):
        self.assertLessEqual({"R-COL-16", "R-COL-17", "K-PAL-02", "K-PAL-03", "K-PAL-09", "K-PAL-10", "K-PAL-17"},
                             суд.правила_речі())

    def test_у_складі_образу_лише_колір_біля_обличчя(self):
        """У складі величина судить тільки колір при обличчі (K-PAL-09); решту кажуть інші величини й день, станів нема."""
        запис = покупка.річ_рядка(_сукня())
        день, _ = покупка._контекст({"профіль": _профіль(), "для_дня": False})
        вимір = річ_проти_колориту.виміряти((запис,), День(ситуація=день))
        self.assertEqual(річ_проти_колориту.стани(вимір), {})
        self.assertEqual([код for код, *_ in річ_проти_колориту.заяви(вимір)], ["item_colour_outside_her_palette_near_face"])
