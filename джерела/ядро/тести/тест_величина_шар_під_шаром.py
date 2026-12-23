"""Чи вміщає верхній шар річ під ним: припуск, товщина, об'єм (K-OUT-06/08/21/36, K-CRA-06)."""
from dataclasses import replace
from unittest import TestCase

from ядро.величини import шар_під_шаром as шар
from ядро.тести.величини_спільне import _погода, _р
from ядро.тести.записи_проб import місце_слота, питання_поля

# Рядки запису за назвою рядка; порожнє значення — запис про це не каже.
_ПАЛЬТО = dict(вид="coat", обсяг="top fitted; waist fitted", товщина="medium", застібка="front single-breasted",
               поверхня="smooth", свій_пояс="is none", край="widest calf")


def _річ(ід, місце, **поля):
    рядки = [f"place {місце_слота(місце)}", *(f"{питання_поля(назва)} {значення}" for назва, значення in поля.items() if значення)]
    return _р(ід, " | ".join(рядки))


def _пальто(ід="п", **зміни):
    return _річ(ід, "outer layer", **{**_ПАЛЬТО, **зміни})


def _верх(ід="в", **поля):
    return _річ(ід, "верх", **{"kind": "sweater", **поля})


def _заяви(речі, смуга="frost", вдягнено=None, **день):
    """({код: (факти, іди)}, стани правил) складу."""
    вимір = шар.виміряти(речі, replace(_погода(смуга), **день), вдягнено=вдягнено)
    заяви, _ = шар.причини(речі, None, вимір=вимір)
    return {код: (ф, іди) for код, ф, іди, _ in заяви}, шар.стани(вимір)


class Припуск(TestCase):
    def _під(self, під="voluminous", смуга="frost", як=None, **зміни):
        светр = _верх(обсяг=під and f"top {під}", товщина="medium")
        заяви, стани = _заяви([_пальто(**зміни), светр], смуга, {"п": як} if як else None)
        return "outer_will_not_fit_over_bulky" in заяви, стани["K-OUT-06"]["стан"]

    def test_вільне_під_прилеглим_застебнутим(self):
        """K-OUT-06: прилегле пальто не вміщає дуже вільного светра; шар не прилегліший за светр вміщає його, а на межі
        між ними таблиця сперечається, і правило не знає."""
        self.assertEqual(self._під(), (True, "суджено"))
        self.assertEqual(self._під("fitted"), (False, "суджено"))
        self.assertEqual(self._під(обсяг="top voluminous; waist fitted"), (False, "суджено"))
        self.assertEqual(self._під("straight"), (False, "немає_входу"))
        self.assertEqual(self._під(обсяг="top loose; waist fitted"), (False, "немає_входу"))

    def test_розстібнуте_не_судимо(self):
        """K-OUT-36: припуск потрібен лише зведеним полам. Однобортне поза холодом носять відкритим, двобортне — ні."""
        self.assertEqual(self._під(як={"unbuttoned": "yes"}), (False, "суджено"))
        self.assertEqual(self._під(смуга="cool"), (False, "суджено"))
        self.assertEqual(self._під(смуга="cool", застібка="front double-breasted"), (True, "суджено"))
        self.assertEqual(self._під(смуга="cool", застібка=""), (False, "немає_входу"))

    def test_запах_стретч_і_пуховик_поза_драбиною(self):
        """K-OUT-08 і межі таблиці: пояс міняє припуск, тканина тягнеться, об'єм дає наповнювач."""
        for зміни in (dict(застібка="front wrap", свій_пояс="is removable"),
                      dict(застібка="front does not meet", свій_пояс="is removable"), dict(тягнеться="well"),
                      dict(матеріал="sweater knit; where outside"), dict(поверхня="finely quilted")):
            with self.subTest(зміни=зміни):
                self.assertEqual(self._під(**зміни), (False, "суджено"))

    def test_без_посадки_не_знаємо(self):
        self.assertEqual(self._під(""), (False, "немає_входу"))
        self.assertEqual(self._під(обсяг=""), (False, "немає_входу"))

    def test_жакет_між_верхом_і_пальтом(self):
        """Вільний жакет під прилеглим пальтом — тісно; під вільним — ні."""
        for посадка, тісно in (("fitted", True), ("loose", False)):
            речі = [_пальто(обсяг=f"top {посадка}; waist fitted"),
                    _річ("ж", "outer layer", вид="blazer", обсяг="top loose", застібка="front single-breasted")]
            self.assertEqual("outer_will_not_fit_over_bulky" in _заяви(речі)[0], тісно)


class Товщина(TestCase):
    def test_товсте_під_тонким(self):
        """K-CRA-06: груба річ під певно тоншим шаром — зауваження; не груба чи шар певно не тонший — ні; на межі чи без
        слова товщини — «не знаю»."""
        for шару, верху, є, стан in (("thin", "thick", True, "суджено"), ("medium", "thick", True, "суджено"),
                                     ("thin / medium", "thick", True, "суджено"),
                                     ("thin", "medium / thick", True, "суджено"), ("thin", "medium", False, "суджено"),
                                     ("thin", "thin / thick", False, "суджено"), ("thick", "thin", False, "суджено"),
                                     ("medium", "medium / thick", False, "немає_входу"),
                                     ("thick", "thick", False, "суджено"), ("thin", "", False, "немає_входу"),
                                     ("medium", "", False, "немає_входу"), ("thick", "", False, "суджено"),
                                     ("", "thin", False, "суджено"), ("", "thick", False, "немає_входу")):
            with self.subTest(шар=шару, верх=верху):
                заяви, стани = _заяви([_пальто(обсяг="top loose", товщина=шару),
                                       _верх(обсяг="top straight", товщина=верху)])
                self.assertEqual("thick_layer_under_thin_outer" in заяви, є)
                self.assertEqual(стани["K-CRA-06"]["стан"], стан)

    def test_плащ_сам_просить_теплого_шару(self):
        """K-OUT-20 радить теплу річ під плащову оболонку, тож за неї не дорікаємо."""
        плащ = _пальто(обсяг="top loose", товщина="thin", матеріал="raincoat fabric; where outside")
        self.assertNotIn("thick_layer_under_thin_outer",
                         _заяви([плащ, _верх(обсяг="top straight", товщина="thick")])[0])


class Обсяг(TestCase):
    _ПУХОВИК = dict(обсяг="top voluminous; waist straight", поверхня="finely quilted", товщина="thick",
                    край="mid-thigh")
    _ШТАНИ = dict(вид="trousers", обсяг="hips voluminous", донизу="flares", край="floor")

    def _над(self, низ=None, смуга="frost", як=None, ще=(), **зміни):
        штани = _річ("н", "низ", **{**self._ШТАНИ, **(низ or {})})
        речі = [_пальто(**{**self._ПУХОВИК, **зміни}), _верх(обсяг="top straight", товщина="thin"), штани, *ще]
        заяви, стани = _заяви(речі, смуга, як)
        return заяви.get("volume_not_cancelled_by_volume"), стани["K-OUT-21"]["стан"]

    def test_обʼємний_шар_над_широким_низом(self):
        вільний = "top loose; waist straight"
        self.assertEqual(self._над(), (({"bulk": "cut"}, ("п", "н")), "суджено"))
        self.assertEqual(self._над(обсяг=вільний), (({"bulk": "filling"}, ("п", "н")), "суджено"))
        self.assertEqual(self._над(обсяг=вільний, поверхня="fluffy", рельєф="strong"),
                         (({"bulk": "pile"}, ("п", "н")), "суджено"))

    def test_обʼємну_річ_яку_вона_просила_не_судимо(self):
        речі = [_пальто(**self._ПУХОВИК), _верх(обсяг="top straight", товщина="thin"), _річ("н", "низ", **self._ШТАНИ)]
        for слово, мовчить in (("voluminous", True), ("loose", False)):
            with self.subTest(слово):
                прохання = {"source": "wishes", "her_wish": {"place": ("bottom",), "fit.hips": (слово,)}}
                заяви, _ = _заяви(речі, бажання=(прохання,))
                self.assertEqual("volume_not_cancelled_by_volume" not in заяви, мовчить)

    def test_ворс_обʼємний_за_звичайної_посадки(self):
        """K-OUT-22: ширина — крій плюс ворс. Оздоба ворсом, приталений контур і гладке пальто об'єму не дають."""
        шуба = dict(обсяг="top straight; waist straight", поверхня="fluffy", рельєф="strong")
        комір = "wool coating; where outside | material fur; where trim"
        ворс, нема, не_знаємо = (({"bulk": "pile"}, ("п", "н")), "суджено"), (None, "суджено"), (None, "немає_входу")
        for назва, зміни, очікуємо in (
                ("шуба", {}, ворс), ("букле", {"поверхня": "looped", "рельєф": "visible"}, ворс),
                ("хутро", {"material": "fur; where outside", "surface": "", "relief": "visible"}, ворс),
                ("начісана вовна", {"material": "wool coating; where outside", "relief": "visible"}, не_знаємо),
                ("хутряний комір", {"material": комір, "surface": "smooth"}, нема),
                ("комір на вільному пальті", {"material": комір, "surface": "smooth", "thickness": "medium",
                                              "fit": "top loose; waist straight"}, нема),
                ("короткий ворс", {"рельєф": "faint"}, нема), ("гладке", {"поверхня": "smooth"}, нема),
                ("приталена", {"обсяг": "top straight; waist fitted"}, нема),
                ("контур невідомий", {"обсяг": "top straight"}, не_знаємо),
                ("тісна", {"обсяг": "top fitted; waist straight"}, нема),
                ("посадки не знаємо", {"обсяг": "waist straight"}, ворс)):
            with self.subTest(назва):
                self.assertEqual(self._над(**{**шуба, **зміни}), очікуємо)

    def test_два_розвʼязки_й_видима_лінія(self):
        """Вужчий низ, коротший шар, відкрита нога, названа лінія — об'єм уже врівноважено."""
        for назва, дані in (("вужчий низ", dict(низ={"обсяг": "hips straight", "донизу": "even"})),
                            ("короткий шар", dict(край="waist")),
                            ("ногу видно", dict(низ={"вид": "skirt", "край": "above knee"})),
                            ("низ сховано", dict(край="floor")),
                            ("лінію названо", dict(як={"п": {"visible_line": "defined_waist"}}))):
            with self.subTest(назва):
                self.assertEqual(self._над(**дані), (None, "суджено"))

    def test_оверсайз_верх_видно_лише_між_полами(self):
        """K-OUT-21: «оверсайз-светр під оверсайз-пальтом» — теж об'єм на об'ємі, поки поли розведено."""
        речі = [_пальто(**self._ПУХОВИК), _верх(обсяг="top voluminous", товщина="medium"),
                _річ("н", "низ", вид="trousers", обсяг="hips straight", донизу="even", край="ankle")]
        for розстебнуто, очікуємо in (("yes", ({"bulk": "cut"}, ("п", "в"))), ("no", None)):
            заяви, _ = _заяви(речі, "cool", {"п": {"unbuttoned": розстебнуто}})
            self.assertEqual(заяви.get("volume_not_cancelled_by_volume"), очікуємо)

    def test_непевне_лишається_невідомим(self):
        пояс = _річ("я", "пояс", вид="пояс")
        for назва, дані in (("край на стегнах", dict(край="widest hips")),
                            ("низ без крою", dict(низ={"обсяг": "", "донизу": ""})),
                            ("пояс без слова", dict(ще=(пояс,))), ("відкрите над прилеглим верхом", dict(смуга="cool"))):
            with self.subTest(назва):
                self.assertEqual(self._над(**дані), (None, "немає_входу"))

    def test_на_холоді_міняють_низ(self):
        речі = [_пальто(**self._ПУХОВИК), _річ("н", "низ", **self._ШТАНИ)]
        for смуга, шар_можна in (("frost", False), ("cool", True)):
            вимір = шар.виміряти(речі, _погода(смуга))
            self.assertEqual([шар.можна_ремонтувати(вимір, ід) for ід in ("п", "н")], [шар_можна, True])


class РемонтОднієюЗаміною(TestCase):
    """Ремонт дає лише адреса, заміна якої сама прибирає причину: інакше код даремно міряє весь пул."""

    def test_дві_вільні_речі_під_пальтом(self):
        вільна = dict(вид="cardigan", обсяг="top voluminous", товщина="medium")
        пальто, верх = _пальто(), _верх(**{**вільна, "вид": "sweater"})
        for кофта, смуга, очікуємо in (
                (None, "frost", [False, True]), (вільна, "frost", [False, False]),
                ({**вільна, "обсяг": ""}, "frost", [False, False]),
                ({**вільна, "обсяг": "top straight"}, "frost", [False, True]), (вільна, "cool", [True, False])):
            with self.subTest(кофта=кофта, смуга=смуга):
                речі = [пальто, верх, *([_річ("к", "outer layer", **кофта)] if кофта else [])]
                вдягнено = {"п": {"unbuttoned": "no"}}
                вимір = шар.виміряти(речі, _погода(смуга), вдягнено=вдягнено)
                self.assertIn("outer_will_not_fit_over_bulky", {з[0] for з in шар.причини(речі, None, вимір=вимір)[0]})
                self.assertEqual([шар.можна_ремонтувати(вимір, ід) for ід in ("п", "в")], очікуємо)
