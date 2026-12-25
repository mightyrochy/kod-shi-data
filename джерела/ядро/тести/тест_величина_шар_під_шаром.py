"""Чи вміщає верхній шар річ під ним: припуск, товщина, об'єм (K-OUT-06/08/21/36, K-CRA-06)."""
from dataclasses import replace
from unittest import TestCase

from ядро.величини import шар_під_шаром as шар
from ядро.тести.величини_спільне import _погода, _р
from ядро.тести.записи_проб import місце_слота, питання_поля

# Рядки запису за назвою рядка; порожнє значення — запис про це не каже.
_ПАЛЬТО = dict(kind="coat", fit="top fitted; waist fitted", thickness="medium", closure="front single-breasted",
               surface="smooth", own_belt="is none", hem="widest calf")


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
        светр = _верх(fit=під and f"top {під}", thickness="medium")
        заяви, стани = _заяви([_пальто(**зміни), светр], смуга, {"п": як} if як else None)
        return "outer_will_not_fit_over_bulky" in заяви, стани["K-OUT-06"]["стан"]

    def test_вільне_під_прилеглим_застебнутим(self):
        """K-OUT-06: прилегле пальто не вміщає дуже вільного светра; шар не прилегліший за светр вміщає його, а на межі
        між ними таблиця сперечається, і правило не знає."""
        self.assertEqual(self._під(), (True, "суджено"))
        self.assertEqual(self._під("fitted"), (False, "суджено"))
        self.assertEqual(self._під(fit="top voluminous; waist fitted"), (False, "суджено"))
        self.assertEqual(self._під("straight"), (False, "немає_входу"))
        self.assertEqual(self._під(fit="top loose; waist fitted"), (False, "немає_входу"))

    def test_на_межі_відповідає_запис_шару(self):
        """K-OUT-06: де таблиця припусків сперечається, шар сам каже, що вміщає: светр — усе; топ — ні грубого, ні
        об'ємного; незастебнуте лишається за полами."""
        for вміщає, посадка, товщина, очікуємо in (
                ("chunky sweater", "voluminous", "thick", (False, "суджено")),
                ("thin top", "voluminous", "medium", (True, "суджено")),
                ("thin top", "loose", "thick", (True, "суджено")),
                ("thin top", "straight", "thin", (False, "суджено")),
                ("only a tank or cami", "loose", "thin", (True, "суджено")),
                ("thin top", "loose", "medium", (False, "немає_входу"))):
            with self.subTest(вміщає=вміщає, посадка=посадка, товщина=товщина):
                речі = [_пальто(fit="top straight; waist straight" if посадка != "straight" else "top fitted; waist fitted",
                                fits_under=вміщає), _верх(fit=f"top {посадка}", thickness=товщина)]
                заяви, стани = _заяви(речі)
                self.assertEqual(("outer_will_not_fit_over_bulky" in заяви, стани["K-OUT-06"]["стан"]), очікуємо)

    def test_розстібнуте_не_судимо(self):
        """K-OUT-36: припуск потрібен лише зведеним полам. Однобортне поза холодом носять відкритим, двобортне — ні."""
        self.assertEqual(self._під(як={"unbuttoned": "yes"}), (False, "суджено"))
        self.assertEqual(self._під(смуга="cool"), (False, "суджено"))
        self.assertEqual(self._під(смуга="cool", closure="front double-breasted"), (True, "суджено"))
        self.assertEqual(self._під(смуга="cool", closure=""), (False, "немає_входу"))

    def test_запах_стретч_і_пуховик_поза_драбиною(self):
        """K-OUT-08 і межі таблиці: пояс міняє припуск, тканина тягнеться, об'єм дає наповнювач."""
        for зміни in (dict(closure="front wrap", own_belt="is removable"),
                      dict(closure="front does not meet", own_belt="is removable"), dict(тягнеться="well"),
                      dict(material="sweater knit; where outside"), dict(surface="finely quilted")):
            with self.subTest(зміни=зміни):
                self.assertEqual(self._під(**зміни), (False, "суджено"))

    def test_без_посадки_не_знаємо(self):
        self.assertEqual(self._під(""), (False, "немає_входу"))
        self.assertEqual(self._під(fit=""), (False, "немає_входу"))

    def test_жакет_між_верхом_і_пальтом(self):
        """Вільний жакет під прилеглим пальтом — тісно; під вільним — ні."""
        for посадка, тісно in (("fitted", True), ("loose", False)):
            речі = [_пальто(fit=f"top {посадка}; waist fitted"),
                    _річ("ж", "outer layer", kind="blazer", fit="top loose", closure="front single-breasted")]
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
                заяви, стани = _заяви([_пальто(fit="top loose", thickness=шару),
                                       _верх(fit="top straight", thickness=верху)])
                self.assertEqual("thick_layer_under_thin_outer" in заяви, є)
                self.assertEqual(стани["K-CRA-06"]["стан"], стан)

    def test_середнє_чи_грубе_під_шаром_що_грубого_не_вміщає(self):
        """K-CRA-06: товщина на межі, та запис шару каже, що грубий светр під нього не влазить, — зауваження; влазить — гаразд."""
        for шару, вміщає, є, стан in (("medium", "thin top", True, "суджено"), ("medium", "", False, "немає_входу"),
                                      ("medium", "chunky sweater", False, "суджено"),
                                      ("medium", "thin top / chunky sweater", False, "немає_входу"),
                                      ("medium / thick", "thin top", False, "немає_входу")):
            with self.subTest(шар=шару, вміщає=вміщає):
                заяви, стани = _заяви([_пальто(fit="top loose", thickness=шару, fits_under=вміщає),
                                       _верх(fit="top straight", thickness="medium / thick")])
                self.assertEqual(("thick_layer_under_thin_outer" in заяви, стани["K-CRA-06"]["стан"]), (є, стан))

    def test_плащ_сам_просить_теплого_шару(self):
        """K-OUT-20 радить теплу річ під плащову оболонку, тож за неї не дорікаємо."""
        плащ = _пальто(fit="top loose", thickness="thin", material="raincoat fabric; where outside")
        self.assertNotIn("thick_layer_under_thin_outer",
                         _заяви([плащ, _верх(fit="top straight", thickness="thick")])[0])


class Обсяг(TestCase):
    _ПУХОВИК = dict(fit="top voluminous; waist straight", surface="finely quilted", thickness="thick",
                    hem="mid-thigh")
    _ШТАНИ = dict(kind="trousers", fit="hips voluminous", toward_hem="flares", hem="floor")

    def _над(self, низ=None, смуга="frost", як=None, ще=(), **зміни):
        штани = _річ("н", "низ", **{**self._ШТАНИ, **(низ or {})})
        речі = [_пальто(**{**self._ПУХОВИК, **зміни}), _верх(fit="top straight", thickness="thin"), штани, *ще]
        заяви, стани = _заяви(речі, смуга, як)
        return заяви.get("volume_not_cancelled_by_volume"), стани["K-OUT-21"]["стан"]

    def test_обʼємний_шар_над_широким_низом(self):
        вільний = "top loose; waist straight"
        self.assertEqual(self._над(), (({"bulk": "cut"}, ("п", "н")), "суджено"))
        self.assertEqual(self._над(fit=вільний), (({"bulk": "filling"}, ("п", "н")), "суджено"))
        self.assertEqual(self._над(fit=вільний, surface="fluffy", relief="strong"),
                         (({"bulk": "pile"}, ("п", "н")), "суджено"))

    def test_обʼємну_річ_яку_вона_просила_не_судимо(self):
        речі = [_пальто(**self._ПУХОВИК), _верх(fit="top straight", thickness="thin"), _річ("н", "низ", **self._ШТАНИ)]
        for слово, мовчить in (("voluminous", True), ("loose", False)):
            with self.subTest(слово):
                прохання = {"source": "wishes", "her_wish": {"place": ("bottom",), "fit.hips": (слово,)}}
                заяви, _ = _заяви(речі, бажання=(прохання,))
                self.assertEqual("volume_not_cancelled_by_volume" not in заяви, мовчить)

    def test_ворс_обʼємний_за_звичайної_посадки(self):
        """K-OUT-22: ширина — крій плюс ворс. Оздоба ворсом, приталений контур і гладке пальто об'єму не дають."""
        шуба = {"fit": "top straight; waist straight", "surface": "fluffy", "relief": "strong"}
        комір = "wool coating; where outside | material fur; where trim"
        ворс, нема, не_знаємо = (({"bulk": "pile"}, ("п", "н")), "суджено"), (None, "суджено"), (None, "немає_входу")
        for назва, зміни, очікуємо in (
                ("шуба", {}, ворс), ("букле", {"surface": "looped", "relief": "visible"}, ворс),
                ("хутро", {"material": "fur; where outside", "surface": "", "relief": "visible"}, ворс),
                ("начісана вовна", {"material": "wool coating; where outside", "relief": "visible"}, не_знаємо),
                ("хутряний комір", {"material": комір, "surface": "smooth"}, нема),
                ("комір на вільному пальті", {"material": комір, "surface": "smooth", "thickness": "medium",
                                              "fit": "top loose; waist straight"}, нема),
                ("короткий ворс", {"relief": "faint"}, нема), ("гладке", {"surface": "smooth"}, нема),
                ("приталена", {"fit": "top straight; waist fitted"}, нема),
                ("контур невідомий", {"fit": "top straight"}, не_знаємо),
                ("тісна", {"fit": "top fitted; waist straight"}, нема),
                ("посадки не знаємо", {"fit": "waist straight"}, ворс)):
            with self.subTest(назва):
                self.assertEqual(self._над(**{**шуба, **зміни}), очікуємо)

    def test_два_розвʼязки_й_видима_лінія(self):
        """Вужчий низ, коротший шар, відкрита нога, названа лінія — об'єм уже врівноважено."""
        for назва, дані in (("вужчий низ", dict(низ={"fit": "hips straight", "toward_hem": "even"})),
                            ("короткий шар", dict(hem="waist")),
                            ("до стегон — теж короткий", dict(hem="hip bones / widest hips")),
                            ("ногу видно", dict(низ={"kind": "skirt", "hem": "above knee"})),
                            ("низ сховано", dict(hem="floor")),
                            ("лінію названо", dict(як={"п": {"visible_line": "defined_waist"}}))):
            with self.subTest(назва):
                self.assertEqual(self._над(**дані), (None, "суджено"))

    def test_оверсайз_верх_видно_лише_між_полами(self):
        """K-OUT-21: «оверсайз-светр під оверсайз-пальтом» — теж об'єм на об'ємі, поки поли розведено."""
        речі = [_пальто(**self._ПУХОВИК), _верх(fit="top voluminous", thickness="medium"),
                _річ("н", "низ", kind="trousers", fit="hips straight", toward_hem="even", hem="ankle")]
        for розстебнуто, очікуємо in (("yes", ({"bulk": "cut"}, ("п", "в"))), ("no", None)):
            заяви, _ = _заяви(речі, "cool", {"п": {"unbuttoned": розстебнуто}})
            self.assertEqual(заяви.get("volume_not_cancelled_by_volume"), очікуємо)

    def test_непевне_лишається_невідомим(self):
        пояс = _річ("я", "пояс", kind="belt")
        for назва, дані in (("край невідомий", dict(hem="")),
                            ("низ без крою", dict(низ={"fit": "", "toward_hem": ""})),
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
        вільна = {"kind": "cardigan", "fit": "top voluminous", "thickness": "medium"}
        пальто, верх = _пальто(), _верх(**{**вільна, "kind": "sweater"})
        for кофта, смуга, очікуємо in (
                (None, "frost", [False, True]), (вільна, "frost", [False, False]),
                ({**вільна, "fit": ""}, "frost", [False, False]),
                ({**вільна, "fit": "top straight"}, "frost", [False, True]), (вільна, "cool", [True, False])):
            with self.subTest(кофта=кофта, смуга=смуга):
                речі = [пальто, верх, *([_річ("к", "outer layer", **кофта)] if кофта else [])]
                вдягнено = {"п": {"unbuttoned": "no"}}
                вимір = шар.виміряти(речі, _погода(смуга), вдягнено=вдягнено)
                self.assertIn("outer_will_not_fit_over_bulky", {з[0] for з in шар.причини(речі, None, вимір=вимір)[0]})
                self.assertEqual([шар.можна_ремонтувати(вимір, ід) for ід in ("п", "в")], очікуємо)
