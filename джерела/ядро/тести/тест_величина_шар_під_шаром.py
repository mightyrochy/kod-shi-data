"""Чи вміщає верхній шар річ під ним: припуск, товщина, об'єм (K-OUT-06/08/21/36, K-CRA-06)."""
from unittest import TestCase

from ядро.величини import шар_під_шаром as шар
from ядро.тести.величини_спільне import _одяг, _погода

_ПАЛЬТО = dict(kind="coat", fit="tight", thickness="medium", construction="woven",
               front_closure="single_breasted", surface="smooth", silhouette="fitted", extras="none", length="mid_calf")


def _заяви(речі, смуга="frost", вдягнено=None):
    """({код: (факти, іди)}, стани правил) складу."""
    вимір = шар.виміряти(речі, _погода(смуга), вдягнено=вдягнено)
    заяви, _ = шар.причини(речі, None, вимір=вимір)
    return {код: (ф, іди) for код, ф, іди, _ in заяви}, шар.стани(вимір)


class Припуск(TestCase):
    def _під(self, під=None, смуга="frost", як=None, **зміни):
        светр = _одяг("в", "верх", **{**dict(kind="pullover", fit="oversized", thickness="medium"), **(під or {})})
        заяви, стани = _заяви([_одяг("п", "верхній_шар", **{**_ПАЛЬТО, **зміни}), светр], смуга, {"п": як} if як else None)
        return "outer_will_not_fit_over_bulky" in заяви, стани["K-OUT-06"]["стан"]

    def test_вільне_під_прилеглим_застебнутим(self):
        """K-OUT-06: прилегле пальто не вміщає дуже вільного светра; шар не прилегліший за светр вміщає його, а на межі
        між ними таблиця сперечається, і правило не знає."""
        self.assertEqual(self._під(), (True, "суджено"))
        self.assertEqual(self._під({"fit": "tight"}), (False, "суджено"))
        self.assertEqual(self._під(fit="oversized"), (False, "суджено"))
        self.assertEqual(self._під({"fit": "regular"}), (False, "немає_входу"))
        self.assertEqual(self._під(fit="relaxed"), (False, "немає_входу"))

    def test_розстібнуте_не_судимо(self):
        """K-OUT-36: припуск потрібен лише зведеним полам. Однобортне поза холодом носять відкритим, двобортне — ні."""
        self.assertEqual(self._під(як={"unbuttoned": "yes"}), (False, "суджено"))
        self.assertEqual(self._під(смуга="cool"), (False, "суджено"))
        self.assertEqual(self._під(смуга="cool", front_closure="double_breasted"), (True, "суджено"))
        self.assertEqual(self._під(смуга="cool", front_closure="невідомо"), (False, "немає_входу"))

    def test_запах_стретч_і_пуховик_поза_драбиною(self):
        """K-OUT-08 і межі таблиці: пояс міняє припуск, тканина тягнеться, об'єм дає наповнювач."""
        пояс = [{"what": "belt", "detachable": "yes"}]
        for зміни in ({"front_closure": "wrap", "extras": пояс}, {"front_closure": "open", "extras": пояс},
                      {"fiber": [{"fiber": "wool", "share": 90}, {"fiber": "elastane", "share": 10}]}, {"construction": "knit"}, {"surface": "quilted"}):
            with self.subTest(зміни=зміни):
                self.assertEqual(self._під(**зміни), (False, "суджено"))

    def test_без_посадки_не_знаємо(self):
        self.assertEqual(self._під({"fit": "невідомо"}), (False, "немає_входу"))
        self.assertEqual(self._під(fit="невідомо"), (False, "немає_входу"))

    def test_жакет_між_верхом_і_пальтом(self):
        """Вільний жакет під прилеглим пальтом — тісно; під вільним — ні."""
        for посадка, тісно in (("tight", True), ("relaxed", False)):
            речі = [_одяг("п", "верхній_шар", **{**_ПАЛЬТО, "fit": посадка}),
                    _одяг("ж", "верхній_шар", kind="jacket", fit="relaxed", front_closure="single_breasted")]
            self.assertEqual("outer_will_not_fit_over_bulky" in _заяви(речі)[0], тісно)


class Товщина(TestCase):
    def test_товсте_під_тонким(self):
        """K-CRA-06: товстий светр під тонким шаром — зауваження; навпаки чи без товщини — ні."""
        for шару, верху, є, стан in (("thin", "thick", True, "суджено"), ("thick", "thin", False, "суджено"),
                                     ("medium", "thick", False, "суджено"), ("thin", "невідомо", False, "немає_входу"),
                                     ("невідомо", "thin", False, "суджено")):
            with self.subTest(шар=шару, верх=верху):
                заяви, стани = _заяви([_одяг("п", "верхній_шар", **{**_ПАЛЬТО, "fit": "relaxed", "thickness": шару}),
                                       _одяг("в", "верх", kind="pullover", fit="regular", thickness=верху)])
                self.assertEqual("thick_layer_under_thin_outer" in заяви, є)
                self.assertEqual(стани["K-CRA-06"]["стан"], стан)

    def test_плащ_сам_просить_теплого_шару(self):
        """K-OUT-20 радить теплу річ під плащову оболонку, тож за неї не дорікаємо."""
        плащ = _одяг("п", "верхній_шар", **{**_ПАЛЬТО, "fit": "relaxed", "thickness": "thin", "fabric_type": "raincoat_fabric"})
        self.assertNotIn("thick_layer_under_thin_outer",
                         _заяви([плащ, _одяг("в", "верх", kind="pullover", fit="regular", thickness="thick")])[0])


class Обсяг(TestCase):
    _ПУХОВИК = {**_ПАЛЬТО, "fit": "oversized", "silhouette": "straight", "surface": "quilted", "thickness": "thick",
                "length": "mid_thigh"}

    def _над(self, низ=None, смуга="frost", як=None, ще=(), **зміни):
        штани = _одяг("н", "низ", **{**dict(kind="trousers", fit="relaxed", silhouette="wide", length="floor"), **(низ or {})})
        речі = [_одяг("п", "верхній_шар", **{**self._ПУХОВИК, **зміни}),
                _одяг("в", "верх", kind="pullover", fit="regular", thickness="thin"), штани, *ще]
        заяви, стани = _заяви(речі, смуга, як)
        return заяви.get("volume_not_cancelled_by_volume"), стани["K-OUT-21"]["стан"]

    def test_обʼємний_шар_над_широким_низом(self):
        self.assertEqual(self._над(), (({"bulk": "cut"}, ("п", "н")), "суджено"))
        self.assertEqual(self._над(fit="relaxed"), (({"bulk": "filling"}, ("п", "н")), "суджено"))
        self.assertEqual(self._над(fit="relaxed", surface="fluffy", surface_prominence="dominant"), (({"bulk": "pile"}, ("п", "н")), "суджено"))

    def test_ворс_обʼємний_за_звичайної_посадки(self):
        """K-OUT-22: ширина — крій плюс ворс. Оздоба ворсом, приталений контур і гладке пальто об'єму не дають."""
        шуба = dict(fit="regular", surface="fluffy", surface_prominence="dominant", surface_zone="all_over")
        ворс, нема, не_знаємо = (({"bulk": "pile"}, ("п", "н")), "суджено"), (None, "суджено"), (None, "немає_входу")
        for назва, зміни, очікуємо in (
                ("шуба", {}, ворс), ("букле", {"surface": "looped", "surface_prominence": "distinct"}, ворс),
                ("хутро", {"material": "faux_fur", "surface_prominence": "distinct"}, ворс),
                ("начісана вовна", {"material": "textile", "surface_prominence": "distinct"}, не_знаємо),
                ("хутряний комір", {"surface_zone": "neckline"}, нема),
                ("комір на вільному пальті", {"surface_zone": "neckline", "fit": "relaxed", "thickness": "medium"}, нема),
                ("ворс на спині й рукавах", {"surface_zone": ["back", "sleeves"]}, не_знаємо),
                ("короткий ворс", {"surface_prominence": "subtle"}, нема), ("гладке", {"surface": "smooth"}, нема),
                ("приталена", {"silhouette": "fitted"}, нема), ("контур невідомий", {"silhouette": "невідомо"}, не_знаємо),
                ("тісна", {"fit": "tight"}, нема), ("посадки не знаємо", {"fit": "невідомо"}, ворс)):
            with self.subTest(назва):
                self.assertEqual(self._над(**{**шуба, **зміни}), очікуємо)

    def test_два_розвʼязки_й_видима_лінія(self):
        """Вужчий низ, коротший шар, відкрита нога, названа лінія — об'єм уже врівноважено."""
        for назва, дані in (("вужчий низ", dict(низ={"silhouette": "straight", "fit": "regular"})),
                            ("короткий шар", dict(length="waist")),
                            ("ногу видно", dict(низ={"kind": "skirt", "length": "above_knee"})),
                            ("низ сховано", dict(length="floor")),
                            ("лінію названо", dict(як={"п": {"visible_line": "defined_waist"}}))):
            with self.subTest(назва):
                self.assertEqual(self._над(**дані), (None, "суджено"))

    def test_оверсайз_верх_видно_лише_між_полами(self):
        """K-OUT-21: «оверсайз-светр під оверсайз-пальтом» — теж об'єм на об'ємі, поки поли розведено."""
        речі = [_одяг("п", "верхній_шар", **self._ПУХОВИК),
                _одяг("в", "верх", kind="pullover", fit="oversized", thickness="medium"),
                _одяг("н", "низ", kind="trousers", silhouette="straight", fit="regular", length="ankle")]
        for розстебнуто, очікуємо in (("yes", ({"bulk": "cut"}, ("п", "в"))), ("no", None)):
            заяви, _ = _заяви(речі, "cool", {"п": {"unbuttoned": розстебнуто}})
            self.assertEqual(заяви.get("volume_not_cancelled_by_volume"), очікуємо)

    def test_непевне_лишається_невідомим(self):
        пояс = _одяг("я", "пояс", kind="belt")
        for назва, дані in (("край на стегнах", dict(length="hip")), ("низ без крою", dict(низ={"silhouette": "невідомо"})),
                            ("пояс без слова", dict(ще=(пояс,))), ("відкрите над прилеглим верхом", dict(смуга="cool"))):
            with self.subTest(назва):
                self.assertEqual(self._над(**дані), (None, "немає_входу"))

    def test_на_холоді_міняють_низ(self):
        речі = [_одяг("п", "верхній_шар", **self._ПУХОВИК),
                _одяг("н", "низ", kind="trousers", fit="relaxed", silhouette="wide", length="floor")]
        for смуга, шар_можна in (("frost", False), ("cool", True)):
            вимір = шар.виміряти(речі, _погода(смуга))
            self.assertEqual([шар.можна_ремонтувати(вимір, ід) for ід in ("п", "н")], [шар_можна, True])


class РемонтОднієюЗаміною(TestCase):
    """Ремонт дає лише адреса, заміна якої сама прибирає причину: інакше код даремно міряє весь пул."""

    def test_дві_вільні_речі_під_пальтом(self):
        вільна = dict(kind="cardigan", fit="oversized", thickness="medium")
        пальто, верх = _одяг("п", "верхній_шар", **_ПАЛЬТО), _одяг("в", "верх", **{**вільна, "kind": "pullover"})
        for кофта, смуга, очікуємо in (
                (None, "frost", [False, True]), (вільна, "frost", [False, False]),
                ({**вільна, "fit": "невідомо"}, "frost", [False, False]), ({**вільна, "fit": "regular"}, "frost", [False, True]),
                (вільна, "cool", [True, False])):
            with self.subTest(кофта=кофта, смуга=смуга):
                речі = [пальто, верх, *([_одяг("к", "верхній_шар", **кофта)] if кофта else [])]
                вдягнено = {"п": {"unbuttoned": "no"}}
                вимір = шар.виміряти(речі, _погода(смуга), вдягнено=вдягнено)
                self.assertIn("outer_will_not_fit_over_bulky", {з[0] for з in шар.причини(речі, None, вимір=вимір)[0]})
                self.assertEqual([шар.можна_ремонтувати(вимір, ід) for ід in ("п", "в")], очікуємо)
