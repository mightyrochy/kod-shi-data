"""Її відмова, про яку запис речі мовчить: така річ чекає нестачі, а картка каже, чого не знаємо."""
import unittest

from ядро import придатність, відмови, незнане_відмови as нв, під_день, пул, ситуація, умови_речі
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import Ситуація
from ядро.річ import читати
from ядро.тести.записи_проб import місце_слота
from ядро.тести.тест_н2 import _запис
from ядро.тести.тест_правила_погода import _нова
from ядро.умови_речі import Збіг

ДАТА = "2026-12-21"
def _річ(ід, вид="t-shirt", рядки="", місце="верх", склад=None):
    """Рядок каталогу з записом таблиці: `рядки` — решта запису після місця й виду, `склад` — волокна верху з даних
    крамниці."""
    крамниця = {"крамниця": {"склад": [["shell", волокно, 100] for волокно in склад]}} if склад else {}
    return _запис(ід, місце, назва=ід,
                  запис={"редакція": РЕДАКЦІЯ, "рядки": f"place {місце_слота(місце)} | kind {вид}" + рядки, **крамниця})


def _взуття(ід, рядки=""):
    return _річ(ід, "heeled ankle boots", рядки, "взуття")


def _колір(ід, *пункти):
    """Футболка з такими кольорами: (де, скільки, родина, світлота, чистота)."""
    return читати(_річ(ід, рядки="".join(
        f"\nc {де}, {скільки}, {родина}, {родина}, {світлота}, {чистота}, neutral: {родина}"
        for де, скільки, родина, світлота, чистота in пункти)))


def _основний(родина, світлота="medium", чистота="clear"):
    return ("base", "main", родина, світлота, чистота)


def _день(межі):
    факт = відмови.факт(межі, {ід: "її слова" for ід, _, _ in відмови.умови(межі)})
    return ситуація.скласти(1, {"відмови": факт}, ДАТА)


def _умови(рядок, межі):
    return [у[1:] for у in нв.незнане(читати(рядок), межі)]


class Незнане(unittest.TestCase):
    def test_виріз(self):
        межі = {"зона": ["neckline"]}
        self.assertEqual(_умови(_річ("a"), межі), [("зона", "neckline")])
        self.assertEqual(_умови(_річ("b", рядки=" | neckline shape round; lowest collarbones\nskin shown none"), межі), [])
        self.assertEqual(_умови(_взуття("c"), межі), [])

    def test_закрита_спина_відома(self):
        межі = {"зона": ["back"]}
        self.assertEqual(_умови(_річ("a"), межі), [("зона", "back")])
        self.assertEqual(_умови(_річ("b", рядки=" | back closed\nskin shown none"), межі), [])
        self.assertEqual(_умови(_річ("c", рядки=" | back closed\nskin shown belly"), межі), [])

    def test_вовна(self):
        вовна = {"composition": ["wool"]}, {"material.what": ["wool suiting", "wool coating"]}
        мовчить, бавовна, вовняна = (
            _річ("a", "sweater"),
            _річ("b", "sweater", "\nmaterial woven cotton or viscose; where outside", склад=("cotton",)),
            _річ("c", "sweater", "\nmaterial wool coating; where outside", склад=("wool",)))
        for умова in вовна:
            with self.subTest(умова=умова):
                межі = {"речі": [умова]}
                self.assertTrue(_умови(мовчить, межі))
                self.assertFalse(_умови(бавовна, межі))
                self.assertFalse(_умови(вовняна, межі))
        сумка = _річ("d", "bag", "\nmaterial leather; where outside", "сумка")
        self.assertFalse(_умови(сумка, {"речі": [вовна[1]]}))

    def test_не_певний_між_переліками(self):
        """Запис не знає, який рисунок чи матеріал, — мовчить. Два слова в записі — «або те, або те»: таку річ її відмова
        порушує (`Збіг.МЕЖА`), тож вона вже не «не знаємо»."""
        квіти = {"pattern.what": ["floral"]}
        вовна = {"material.what": ["wool suiting", "wool coating"]}
        for ід, умова, рядки, збіг in (
                ("a", квіти, "\npattern ?", Збіг.НЕ_ЗНАЄМО), ("b", квіти, "\npattern what floral / stripe", Збіг.МЕЖА),
                ("c", квіти, "\npattern what stripe", Збіг.НІ), ("d", квіти, "\npattern what stripe / ?", Збіг.НЕ_ЗНАЄМО),
                ("e", вовна, "\nmaterial wool coating / linen", Збіг.МЕЖА),
                ("f", вовна, "\nmaterial woven cotton or viscose / linen", Збіг.НІ)):
            with self.subTest(рядки=рядки):
                рядок = _річ(ід, рядки=рядки)
                self.assertIs(умови_речі.порушує(читати(рядок).запис, "речі", умова), збіг)
                self.assertEqual(bool(_умови(рядок, {"речі": [умова]})), збіг is Збіг.НЕ_ЗНАЄМО)

    def test_підбор_що_перетинає_межу(self):
        self.assertTrue(_умови(_взуття("a"), {"підбор_до_см": 5}))
        self.assertFalse(_умови(_взуття("b", " | shoe heel none"),
                                {"речі": [{"shoe.heel": ["wedge", "block", "tapered", "stiletto"]}]}))

    def test_ознака_цілком(self):
        """#6785: на відмову від будь-якого рисунка річ без запису про рисунок — «запис мовчить»: ні знята, ні чиста;
        так само «не певний», однотонна вона чи з рисунком."""
        межі = {"речі": [{"pattern": ["any"]}]}
        for ід, рядки, знята, мовчить in (("мовчить", "", False, True), ("однотонна", " | pattern none", False, False),
                                          ("floral", "\npattern what floral", True, False),
                                          ("не_певний", "\npattern ?", False, True)):
            with self.subTest(ід):
                рядок = _річ(ід, рядки=рядки)
                self.assertEqual(під_день.відмова(читати(рядок), межі) == "запис", знята)
                self.assertEqual(bool(_умови(рядок, межі)), мовчить)

    def test_інший_вид_не_мовчить(self):
        self.assertFalse(_умови(_річ("a", "trousers", місце="низ"),
                                {"речі": [{"kind": ["skirt"], "hem": ["mid-thigh"]}]}))


    def test_довжина_проміжком(self):
        """«Без коротких спідниць»: 118 із 372 коротких проходили — поділ записано проміжком чи коротшим щаблем."""
        межі = {"речі": [{"kind": ["skirt"], "hem": ["mid-thigh", "above knee"]}]}
        for поділ, знята, мовчить in (("mid-thigh", True, False), ("mid-thigh / above knee", True, False),
                                      ("widest hips / mid-thigh", True, False),
                                      ("widest hips", True, False),
                                      ("above knee / knee", True, False), ("knee / ?", False, True),
                                      ("knee", False, False), ("below knee / widest calf", False, False)):
            with self.subTest(поділ):
                рядок = _річ("с", "skirt", " | hem " + поділ, "низ")
                self.assertEqual(під_день.відмова(читати(рядок), межі) == "запис", знята)
                self.assertEqual(bool(_умови(рядок, межі)), мовчить)

    def test_проміжок_це_кожен_щабель(self):
        """Названо обидва краї проміжку — певно (#6994). Названо один із двох — її відмову порушує; названо щабель, якого
        в записі нема, — ні."""
        річ = _річ("с", "dress", " | hem above knee / below knee", "сукня")
        for довжини, знята, неможливо in ((["above knee", "below knee"], True, False),
                                          (["knee"], False, True),
                                          (["above knee", "knee"], True, False),
                                          (["ankle"], False, True)):
            with self.subTest(довжини):
                межа = {"hem": довжини}
                self.assertEqual(під_день.відмова(читати(річ), {"речі": [межа]}) == "запис", знята)
                self.assertFalse(_умови(річ, {"речі": [межа]}))
                self.assertEqual(придатність.збіг_прохання(читати(річ), {"her_wish": межа}) is Збіг.НІ, неможливо)

    def test_коротше_лише_там_де_поділ(self):
        """Довга туніка їй не до вподоби — коротший верх лишається; «без міді» коротких спідниць не бере."""
        self.assertIsNone(під_день.відмова(читати(_річ("a", "shirt", " | hem widest hips")),
                                           {"речі": [{"hem": ["mid-thigh"]}]}))
        self.assertIsNone(під_день.відмова(читати(_річ("b", "skirt", " | hem mid-thigh", "низ")),
                                           {"речі": [{"hem": ["below knee", "widest calf"]}]}))

    def test_рожеве_вся_родина(self):
        """«Без рожевого» знімає й фуксію, і малинове (рішення менеджера 22.12); фуксію, яку вона просила, — ні."""
        межі = {"речі": [{"colours.family": ["pink"]}]}
        фуксія = ({"colours.family": ["pink"], "colours.purity": ["vivid"]},)
        рожева = _колір("рожева", _основний("pink"))
        for назва, річ in (("рожева", рожева), ("фуксія", _колір("ф", _основний("pink / purple"))),
                           ("малинова", _колір("м", _основний("red / pink")))):
            with self.subTest(назва):
                self.assertEqual(під_день.відмова(річ, межі), "запис")
        self.assertIsNone(під_день.відмова(_колір("ч", _основний("red")), межі))
        self.assertIsNone(під_день.відмова(_колір("ф", _основний("pink", чистота="vivid")), межі, бажані=фуксія))
        self.assertEqual(під_день.відмова(рожева, межі, бажані=фуксія), "запис")

    def test_родина_в_частині_тла(self):
        """Бордові рукави чорної сукні — червоне; бордовий рисунок і бордо, яке вона просила, — ні."""
        def річ(де):
            return _колір("a", ("base", "main", "black", "very dark", "clear"),
                          (де, "noticeable", "red", "very dark", "clear"))
        межі = {"речі": [{"colours.family": ["red"]}]}
        бордо = ({"colours.family": ["red"], "colours.lightness": ["very dark"]},)
        self.assertEqual(під_день.відмова(річ("base"), межі), "запис")
        self.assertIsNone(під_день.відмова(річ("pattern"), межі))
        self.assertIsNone(під_день.відмова(річ("base"), межі, бажані=бордо))

    def test_кожен_колір_уся_родина(self):
        """Відмова від кольору — вся родина; відтінок на межі двох знімають обидві; просила сама — лишається (22.12)."""
        def знято(річ, умови, бажані):
            return під_день.відмова(річ, {"речі": [умови]}, бажані=бажані) == "запис"
        бордо = {"colours.family": ["red"], "colours.lightness": ["very dark"]}
        темно_синій = {"colours.family": ["blue"], "colours.lightness": ["very dark"]}
        camel = {"colours.family": ["brown"], "colours.lightness": ["medium"]}
        for умови, бажані, знімає, лишає in (
                ("red", (), ("red", "red / purple"), ("pink",)),
                ("green", (), ("green", "olive / green", "green / turquoise"), ("blue",)),
                ("blue", (), ("blue", "green / blue"), ("green",)),
                (бордо, (), (("red", "very dark"),), ("red",)),
                ("orange", (), ("orange", "red / orange"), ("brown", "beige")),
                ("beige", (), ("brown / beige",), ("brown",)),
                ("pink", (), ("purple / pink",), ("red / purple",)),
                ("brown", (camel,), (("brown", "dark"),), ("brown",)),
                (темно_синій, ({"colours.family": ["blue"]},), (("blue", "very dark"),), ("blue",))):
            умови = {"colours.family": [умови]} if isinstance(умови, str) else умови
            for відтінок in знімає + лишає:
                родина = (відтінок,) if isinstance(відтінок, str) else відтінок
                with self.subTest(умови=умови, відтінок=відтінок):
                    річ = _колір("a", _основний(*родина))
                    self.assertEqual(знято(річ, умови, бажані), відтінок in знімає)


class ДобірІКартка(unittest.TestCase):
    МЕЖІ = {"речі": [{"composition": ["wool"]}]}

    def _пул(self, чистих, мовчазних=5):
        каталог = ([_річ(f"ч{i}", склад=("cotton",)) for i in range(чистих)]
                   + [_річ(f"м{i}") for i in range(мовчазних)]
                   + [_річ("вовна", склад=("wool",))])
        return пул.зібрати(_день(self.МЕЖІ), 1, 7, каталог)

    def test_мовчазна_чекає_нестачі(self):
        іди = {р["ід"] for р in self._пул(пул._ПІДЛОГА).речі}
        self.assertEqual(іди, {f"ч{i}" for i in range(пул._ПІДЛОГА)})

    def test_бракує_чистих_ідуть_усі_мовчазні_після_них(self):
        добір = self._пул(3)
        іди = [р["ід"] for р in добір.речі]
        self.assertNotIn("вовна", іди)
        self.assertEqual({р["ід"] for р in добір.речі if р["_ярус"] == пул._НЕ_ЗНАЄ_ВІДМОВИ}, {f"м{i}" for i in range(5)})
        self.assertEqual({і[0] for і in іди[:3]}, {"ч"})

    def test_картка_каже_чого_не_знає(self):
        добір = self._пул(0, 1)
        річ = next(iter(добір.записи.values()))
        рядки = нв.для_картки(річ, добір.осі_речей[річ.ід], відмови.уривки(_день(self.МЕЖІ).сказала["відмови"]))
        self.assertEqual(рядки, ({"код": нв.ПРИЧИНА, "річ": "м0", "тема": "склад тканини",
                                  "значення": {"her_refusal": "її слова"}},))

    def test_картка_й_її_запит(self):
        from ядро import запит, картка, розбір, суд
        from ядро.тести.тест_н2 import _збір

        день = Ситуація(1, {"відмови": _день(self.МЕЖІ).сказала["відмови"]})
        добір = пул.зібрати(день, 1, 7, [
            _річ("сукня", "dress", місце="сукня"),
            _річ("пара", "pumps", "\nmaterial leather; where outside", "взуття", склад=("polyester",))])
        образ, = розбір.прочитати(_збір(добір, "сукня", "пара"), "складання", добір)
        готова = картка.зібрати(образ, суд.судити(образ, день, добір, {}), None, добір, {}, ситуація=день)
        свої = [р for р in готова.невідоме if р["код"] == нв.ПРИЧИНА]
        self.assertEqual([(р["річ"], р["тема"]) for р in свої], [("сукня", "склад тканини")])
        факти = [ф for ф in запит.межа_картки(готова, день).факти.values() if ф.get("code") == нв.ПРИЧИНА]
        self.assertEqual([(ф["topic"], ф["values"], len(ф["items"])) for ф in факти],
                         [("склад тканини", {"her_refusal": "її слова"}, 1)])

    def test_суд_речі_називає_модель_чого_не_знає(self):
        from ядро import покупка

        вхід = {"ситуація": _день(self.МЕЖІ).в_json(), "дата": ДАТА}
        речі = покупка.оцінити(вхід, [_річ("а"), _річ("б", склад=("cotton",))])
        брак = [[б for б in р["missing"] if б["input"] == нв.ПРИЧИНА] for р in речі["покупка"]["items"]]
        self.assertEqual(брак, [[{"input": нв.ПРИЧИНА, "refusal": {"kind": "item", "value": {"composition": ["wool"]}},
                                  "her_words": "її слова"}], []])

    def test_без_відмови_мовчання_нічого_не_міняє(self):
        річ = читати(_річ("м"))
        вирок = під_день.судити(річ, під_день.день(ситуація.скласти(1, {}, ДАТА)))
        self.assertFalse(вирок.не_знає_відмови)


class СумнівВідмови(unittest.TestCase):
    def test_її_відмова_бачить_сумнів_голі_плечі_й_не_головний_колір_тла(self):
        def к(де, скільки, родина):
            return f"c {де}, {скільки}, {родина}, {родина}, medium, ?, neutral: {родина}"

        чорне, великий = {"речі": [{"colours.family": ["black"]}]}, {"речі": [{"pattern.size": ["large"]}]}
        for відмова, рядки, знято in (
                ({"зона": ["neckline"]}, ["neckline lowest collarbones / bust"], "зона"),
                ({"зона": ["neckline"]}, ["neckline lowest collarbones"], None),
                ({"зона": ["shoulders"]}, ["neckline shape off shoulder"], "зона"),
                ({"зона": ["belly"]}, ["hem under bust / waist"], "зона"),
                (великий, ["pattern what floral; size medium / large"], "запис"),
                (чорне, [к("base", "main", "white"), к("top part", "noticeable", "black")], "запис"),
                (чорне, [к("base", "main", "white"), к("trim", "small", "black")], None),
                (чорне, [к("base", "main", "black"), к("pattern", "noticeable", "white")], "запис")):
            with self.subTest(відмова=відмова, рядки=рядки):
                р = читати({"id": "р", "слот": "верх", "запис": _нова("cami or bandeau", *рядки)})
                self.assertEqual(знято, під_день.відмова(р, відмова))
