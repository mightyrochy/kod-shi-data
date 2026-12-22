"""Її відмова, про яку запис речі мовчить: така річ чекає нестачі, а картка каже, чого не знаємо."""
import unittest

from ядро import вимоги, відмови, незнане_відмови as нв, під_день, пул, ситуація
from ядро.item_record import decode, encode
from ядро.поняття import НЕВІДОМО, Ситуація
from ядро.правила_речі import основа
from ядро.річ import читати
from ядро.тести.тест_вимоги_дня import _рядок

ДАТА = "2026-12-21"


def _річ(ід, місце="верх", **код):
    return _рядок(ід, місце, **код)


def _день(межі):
    факт = відмови.факт(межі, {ід: "її слова" for ід, _, _ in відмови.умови(межі)})
    return ситуація.скласти(1, {"відмови": факт}, ДАТА)


def _умови(рядок, межі):
    return [у[1:] for у in нв.незнане(читати(рядок), межі)]


class Незнане(unittest.TestCase):
    def test_виріз(self):
        межі = {"зона": ["neckline"]}
        self.assertEqual(_умови(_річ("a", kind="t_shirt"), межі), [("зона", "neckline")])
        self.assertEqual(_умови(_річ("b", kind="t_shirt", neckline={"shape": "round", "depth": "collarbone"}), межі), [])
        self.assertEqual(_умови(_річ("c", "взуття", kind="ankle_boots"), межі), [])

    def test_закрита_спина_відома(self):
        межі = {"зона": ["back"]}
        self.assertEqual(_умови(_річ("a", kind="t_shirt"), межі), [("зона", "back")])
        self.assertEqual(_умови(_річ("b", kind="t_shirt", exposure="none"), межі), [])
        self.assertEqual(_умови(_річ("c", kind="t_shirt", exposure={"open_back": "none", "midriff_exposure": "bare"}),
                                межі), [])

    def test_вовна(self):
        межі = {"речі": [{"fiber": ["wool"]}]}
        self.assertTrue(_умови(_річ("a", kind="sweater"), межі))
        self.assertFalse(_умови(_річ("b", kind="sweater", fiber=[{"fiber": "cotton", "percent": 100}]), межі))
        self.assertFalse(_умови(_річ("c", kind="sweater", fiber=[{"fiber": "wool", "percent": 100}]), межі))
        self.assertFalse(_умови(_річ("d", "сумка", kind="bag", material="leather"), межі))

    def test_не_певний_між_переліками(self):
        """Кандидат «не певного» складеного поля — перелік складових: «або без малюнка, або квіти» — ми не знаємо."""
        квіти, смуги = [{"motif": "floral"}], [{"motif": "stripes"}]
        межі = {"речі": [{"print": ["floral"]}]}
        for ід, кандидати, мовчить in (("a", ["none", квіти], True), ("b", [смуги, квіти], True),
                                       ("c", ["none", смуги], False), ("d", [смуги + квіти, "none"], True)):
            with self.subTest(кандидати=кандидати):
                рядок = _річ(ід, kind="t_shirt", print={"uncertain": кандидати})
                self.assertEqual(bool(_умови(рядок, межі)), мовчить)
        вовна, бавовна = [{"fiber": "wool", "percent": 100}], [{"fiber": "cotton", "percent": 100}]
        for ід, кандидати, мовчить in (("e", [вовна, бавовна], True), ("f", [бавовна, [{"fiber": "linen"}]], False)):
            with self.subTest(кандидати=кандидати):
                рядок = _річ(ід, kind="sweater", fiber={"uncertain": кандидати})
                self.assertEqual(bool(_умови(рядок, {"речі": [{"fiber": ["wool"]}]})), мовчить)

    def test_підбор_що_перетинає_межу(self):
        self.assertTrue(_умови(_річ("a", "взуття", kind="ankle_boots"), {"підбор_до_см": 5}))
        self.assertFalse(_умови(_річ("b", "взуття", kind="ankle_boots", heel_shape="none"), {"без_підборів": True}))

    def test_ознака_цілком(self):
        """#6785: на відмову від будь-якого рисунка річ без запису про рисунок — «запис мовчить»: ні знята, ні чиста;
        так само «не певний», однотонна вона чи з рисунком."""
        межі = {"речі": [{"print": ["any"]}]}
        квіти = [{"motif": "floral"}]
        for ід, код, знята, мовчить in (("мовчить", {}, False, True), ("однотонна", {"print": "none"}, False, False),
                                        ("квіти", {"print": квіти}, True, False),
                                        ("не_певний", {"print": {"uncertain": ["none", квіти]}}, False, True)):
            with self.subTest(ід):
                рядок = _річ(ід, kind="t_shirt", **код)
                self.assertEqual(під_день.відмова(читати(рядок), межі) == "запис", знята)
                self.assertEqual(bool(_умови(рядок, межі)), мовчить)

    def test_інший_вид_не_мовчить(self):
        self.assertFalse(_умови(_річ("a", "низ", kind="trousers"),
                                {"речі": [{"kind": ["skirt"], "length": ["mid_thigh"]}]}))


    def test_довжина_проміжком(self):
        """«Без коротких спідниць»: 118 із 372 коротких проходили — поділ записано проміжком чи коротшим щаблем."""
        межі = {"речі": [{"kind": ["skirt"], "length": ["mid_thigh", "above_knee"]}]}
        for поділ, знята, мовчить in (("mid_thigh", True, False), ("mid_thigh–above_knee", True, False),
                                      ("hip–mid_thigh", True, False), ("hip", True, False),
                                      ("above_knee–knee", False, True), ({"uncertain": ["knee", "above_knee"]}, False, True),
                                      ("knee", False, False), ("below_knee–mid_calf", False, False)):
            with self.subTest(поділ):
                рядок = _річ("с", "низ", kind="skirt", length=поділ)
                self.assertEqual(під_день.відмова(читати(рядок), межі) == "запис", знята)
                self.assertEqual(bool(_умови(рядок, межі)), мовчить)

    def test_проміжок_це_кожен_щабель(self):
        """Названо обидва краї проміжку — певно; названо лише середину — не виключено (#6994)."""
        річ = _річ("с", "сукня", kind="dress", length="above_knee–below_knee")
        for довжини, знята, мовчить, неможливо in ((["above_knee", "below_knee"], True, False, False),
                                                   (["knee"], False, True, False),
                                                   (["above_knee", "knee"], False, True, False),
                                                   (["ankle"], False, False, True)):
            with self.subTest(довжини):
                межа = {"length": довжини}
                self.assertEqual(основа.збіг(читати(річ), межа), знята)
                self.assertEqual(bool(_умови(річ, {"речі": [межа]})), мовчить)
                self.assertEqual(вимоги._неможливий_збіг(читати(річ), межа, НЕВІДОМО, ()), неможливо)

    def test_коротше_лише_там_де_поділ(self):
        """Довга туніка їй не до вподоби — коротший верх лишається; «без міді» коротких спідниць не бере."""
        self.assertIsNone(під_день.відмова(читати(_річ("a", kind="shirt", length="hip")),
                                           {"речі": [{"length": ["mid_thigh"]}]}))
        self.assertIsNone(під_день.відмова(читати(_річ("b", "низ", kind="skirt", length="mid_thigh")),
                                           {"речі": [{"length": ["below_knee", "mid_calf"]}]}))

    def test_рожеве_вся_родина(self):
        """«Без рожевого» знімає й фуксію, і малинове (рішення менеджера 22.12); фуксію, яку вона просила, — ні."""
        def річ(відтінок):
            return читати(_річ("a", kind="t_shirt", colour=[{"shade": відтінок, "share": 1.0}]))
        межі = {"колір": ["pink"]}
        for відтінок in ("strong_pink", "vivid_purplish_red", "strong_purplish_red"):
            with self.subTest(відтінок):
                self.assertEqual(під_день.відмова(річ(відтінок), межі), "колір")
        self.assertIsNone(під_день.відмова(річ("vivid_red"), межі))
        self.assertIsNone(під_день.відмова(річ("vivid_purplish_red"), межі, бажані=("fuchsia",)))
        self.assertEqual(під_день.відмова(річ("strong_pink"), межі, бажані=("fuchsia",)), "колір")

    def test_родина_в_частині_тла(self):
        """Бордові рукави чорної сукні — червоне; бордовий рисунок і бордо, яке вона просила, — ні."""
        def річ(роль):
            запис = {"місце": "сукня", "опис": "Black dress, burgundy sleeves.", "код": {
                "kind": "dress", "colour": [{"shade": "black", "share": 0.8}, {"shade": "dark_red", "share": 0.2}],
                "colour_placements": [{"role": "ground", "shade": "black", "part": "body"},
                                      {"role": роль, "shade": "dark_red", "part": "sleeve"}]}}
            return читати({"id": "a", "слот": "сукня", "мітки_речі": decode(encode(запис))})
        межі = {"колір": ["red"]}
        self.assertEqual(під_день.відмова(річ("ground"), межі), "колір")
        self.assertIsNone(під_день.відмова(річ("motif"), межі))
        self.assertIsNone(під_день.відмова(річ("ground"), межі, бажані=("burgundy",)))

    def test_кожен_колір_уся_родина(self):
        """Відмова від кольору — вся родина; відтінок на межі двох знімають обидві; просила сама — лишається (22.12)."""
        def знято(відтінок, колір, *бажані):
            річ = читати(_річ("a", kind="t_shirt", colour=[{"shade": відтінок, "share": 1.0}]))
            return під_день.відмова(річ, {"колір": [колір]}, бажані=бажані) == "колір"
        for колір, бажані, знімає, лишає in (
                ("red", (), ("vivid_red", "deep_purplish_red", "very_dark_red"), ("strong_purplish_pink", "strong_pink")),
                ("green", (), ("vivid_green", "moderate_olive", "deep_bluish_green"), ("vivid_blue",)),
                ("blue", (), ("blackish_blue", "very_pale_blue", "deep_bluish_green"), ("vivid_green",)),
                ("burgundy", (), ("very_dark_red",), ("vivid_red",)),
                ("orange", (), ("deep_orange", "moderate_reddish_orange", "strong_reddish_orange"),
                 ("moderate_reddish_brown", "strong_reddish_brown", "light_yellowish_brown", "pale_yellowish_pink")),
                ("beige", (), ("light_yellowish_brown",), ("moderate_brown",)),
                ("pink", (), ("deep_purplish_pink",), ("deep_purplish_red",)),
                ("brown", ("camel",), ("dark_brown",), ("light_yellowish_brown",)),
                ("navy", ("blue",), ("blackish_blue",), ("vivid_blue",))):
            for відтінок in знімає + лишає:
                with self.subTest(колір=колір, відтінок=відтінок):
                    self.assertEqual(знято(відтінок, колір, *бажані), відтінок in знімає)


class ДобірІКартка(unittest.TestCase):
    МЕЖІ = {"речі": [{"fiber": ["wool"]}]}
    БАВОВНА = [{"fiber": "cotton", "percent": 100}]

    def _пул(self, чистих, мовчазних=5):
        каталог = ([_річ(f"ч{i}", kind="t_shirt", fiber=self.БАВОВНА) for i in range(чистих)]
                   + [_річ(f"м{i}", kind="t_shirt") for i in range(мовчазних)]
                   + [_річ("вовна", kind="t_shirt", fiber=[{"fiber": "wool", "percent": 100}])])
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
            _річ("сукня", "сукня", kind="dress"), _річ("пара", "взуття", kind="shoes", material="leather")])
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
        речі = покупка.оцінити(вхід, [_річ("а", kind="t_shirt"), _річ("б", kind="t_shirt", fiber=self.БАВОВНА)])
        брак = [[б for б in р["missing"] if б["input"] == нв.ПРИЧИНА] for р in речі["покупка"]["items"]]
        self.assertEqual(брак, [[{"input": нв.ПРИЧИНА, "refusal": {"kind": "item", "value": {"fiber": ["wool"]}},
                                  "her_words": "її слова"}], []])

    def test_без_відмови_мовчання_нічого_не_міняє(self):
        річ = читати(_річ("м", kind="t_shirt"))
        вирок = під_день.судити(річ, під_день.день(ситуація.скласти(1, {}, ДАТА)))
        self.assertFalse(вирок.не_знає_відмови)
