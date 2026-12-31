"""Що в образі від самої людини (#7749): збіг із її барвами й виконане сказане про себе."""
import unittest
from dataclasses import replace
from unittest.mock import patch

from колорит_коду import lab_волосся
from ядро import запит, про_неї, протокол, пул, уподобання
from ядро.вимір_кольору import lch
from ядро.річ import читати
from ядро.поняття import Факт, Ситуація
from ядро.річ_таблиці import Крамниця
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести import обвязка
from ядро.тести.записи_проб import барва, вимір, рядок_барви, рядок_запису
from ядро.тести.тест_н3 import _складач

_ДЕНЬ = Ситуація(1, {"смуга_погоди": Факт("frost", "її_слова", "мінус вісім")})
_ПРИКРАСИ = ["earrings", "necklace", "bracelet"]
_МІСЦЯ = {"верх": "top", "шарф": "scarf", "взуття": "shoes", "рукавички": "gloves", "сережки": "earrings"}


def _річ(ід, слот, колір, ще=""):
    return слот, ід, читати(рядок_запису(ід, f"place {_МІСЦЯ[слот]}{ще}\n{барва(колір)}", слот=слот, **вимір(колір)))


def _особа(очі=None, волосся=(), борода=None):
    глибина, тон = борода or (None, None)
    return {"eyes": {"family": очі, "families": [очі] if очі else []}, "hair": {"families": list(волосся)},
            **({"facial_hair": {"style": {"value": "short"}, "depth": {"value": глибина}, "tone": {"value": тон}}}
               if борода else {})}


def _портрет(глибина, тон="golden"):
    """Волосся портрета за кодом глибини й тону."""
    lab = lab_волосся({"hair_depth": глибина, "hair_tone": тон, "hair_grey": "none"})
    return {"волосся": dict(zip(("L", "C", "h"), lch(lab)), a=lab[1], b=lab[2])}


class БарваРиси(unittest.TestCase):
    def test_найпомітніша_річ_біля_обличчя(self):
        """Восьма перевірка, Северин: синій костюм і блакитні очі, а картка мовчала, бо план назвав іншу основу."""
        її = про_неї.риси(_особа("blue"))
        речі = [_річ("взуття", "взуття", "vivid_blue"), _річ("рукавички", "рукавички", "vivid_blue"),
                _річ("шарф", "шарф", "vivid_blue"), _річ("верх", "верх", "strong_blue")]
        self.assertEqual(про_неї.відлуння(речі, її), ("eyes", "верх"))
        self.assertEqual(про_неї.відлуння(речі, її, акцент={"шарф"}), ("eyes", "шарф"))
        self.assertIsNone(про_неї.відлуння(речі[:2], її))
        self.assertIsNone(про_неї.відлуння([_річ("верх", "верх", "vivid_red")], її))

    def test_бура_річ_кароокої_каже_про_волосся(self):
        """Сім запитів 24.12: «цей колір повторює колір твоїх очей» стояло в 15 із 21 картки — за кожне буре пальто
        (K-ECHO-01: очі повторює акцент, основа — волосся)."""
        особа = {**_особа("brown", ("orange", "yellow")), "eyes": {"family": "brown", "families": ["orange"]}}
        речі = [_річ("верх", "верх", "dark_yellowish_brown")]
        її = про_неї.риси(особа, _портрет("mid_deep"))
        self.assertEqual(про_неї.відлуння(речі, її), ("hair", "верх"))
        self.assertEqual(про_неї.відлуння(речі, її, акцент={"верх"}), ("eyes", "верх"))

    def test_про_волосся_лише_коли_річ_такої_самої_світлоти(self):
        """Коричневе — і світло-русяве волосся, і темний шоколад; світлоти не знаємо — теж мовчимо."""
        речі, особа = [_річ("верх", "верх", "dark_yellowish_brown")], _особа(волосся=("orange", "yellow"))
        for портрет, є in ((_портрет("deep"), ("hair", "верх")), (_портрет("light"), None), (None, None)):
            with self.subTest(портрет=портрет):
                self.assertEqual(про_неї.відлуння(речі, про_неї.риси(особа, портрет)), є)

    def test_сірі_очі_повторює_лише_сіра_їхньої_світлоти(self):
        """K-ECHO-01: риса без тону важить світлотою. Графіт поруч зі світло-сірими очима — не їхній колір."""
        for глибина, свій in (("light", "medium_gray"), ("deep", "dark_gray"), (None, None)):
            особа = {**_особа("grey"), "eyes": {"family": "grey", "families": [], "depth": {"value": глибина}}}
            for колір in ("white", "light_gray", "medium_gray", "dark_gray", "black", "pale_blue"):
                with self.subTest(глибина=глибина, колір=колір):
                    self.assertEqual(про_неї.відлуння([_річ("верх", "верх", колір)], про_неї.риси(особа)),
                                     ("eyes", "верх") if колір == свій else None)

    def test_про_чорне_волосся_каже_лише_носій_основи_від_волосся(self):
        """K-PAL-02: «hair as neutral». Чорне пальто саме по собі ні про кого не говорить; сивого й фарбованого не звемо чорним."""
        речі, чорне = [_річ("верх", "верх", "black")], _портрет("very_deep", "neutral")
        її = про_неї.риси(_особа(), чорне)
        self.assertIsNone(про_неї.відлуння(речі, її))
        self.assertIsNone(про_неї.відлуння(речі, її, основа_від_волосся={"низ"}))
        self.assertEqual(про_неї.відлуння(речі, її, основа_від_волосся={"верх"}), ("hair", "верх"))
        self.assertIsNone(про_неї.відлуння([_річ("верх", "верх", "dark_gray")], її, основа_від_волосся={"верх"}))
        for змінене in ("grey", "dyed"):
            особа = {**_особа(), "hair": {"families": [], "re_measure": змінене}}
            self.assertIsNone(про_неї.відлуння(речі, про_неї.риси(особа, чорне), основа_від_волосся={"верх"}))

    def test_основу_взято_від_волосся(self):
        def план(код, **ще):
            return {"повідомлення": {"statements": [{"code": код, "values": {}, **ще}]}}

        від = запит._основа_від_волосся
        self.assertTrue(від(план("why_her_hair", part="base")))
        for код in ("palette_base_echoes_hair", "palette_base_hair_lightness"):
            self.assertTrue(від(план(код, values={"role": "base", "feature": "hair"})))
        for чужий in ({}, план("why_her_hair", part="scheme"), план("palette_base_her_word", values={"role": "base"}),
                      план("palette_dark", values={"role": "dark", "feature": "hair"})):
            self.assertFalse(від(чужий))

    def test_борода_має_свій_колір(self):
        """Борода інша за волосся; срібної чи без названого тону не повторюємо, як і сивого волосся."""
        речі = [_річ("верх", "верх", "dark_yellowish_brown")]
        for борода, є in ((("mid_deep", "neutral"), ("beard", "верх")), (("mid_deep", "silver"), None),
                          (("mid_deep", None), None)):
            with self.subTest(борода):
                self.assertEqual(про_неї.відлуння(речі, про_неї.риси(_особа(борода=борода))), є)


class СказанеПроСебе(unittest.TestCase):
    def _сказане(self, речі, *рядки):
        профіль = {"уподобання": [{"вид": в, "слова": с, "умова": у} for в, с, у in рядки]}
        return про_неї.сказане(речі, профіль, _ДЕНЬ)

    def _річ(self, **запис):
        return {"kind": "item", "record": {{"colours_family": "colours.family"}.get(к, к): list(в) for к, в in запис.items()}}

    def test_сережки_не_золоті_бо_золотих_не_любить(self):
        не_золоті = "dislike", "золоті прикраси не люблю", self._річ(place=_ПРИКРАСИ, metal=["gold", "rose gold"])
        срібні, золоті = (_річ(м, "сережки", "white", f" | metal {м}") for м in ("silver", "gold"))
        self.assertEqual(self._сказане([срібні], не_золоті), ("золоті прикраси не люблю", "dislike", "silver"))
        self.assertIsNone(self._сказане([золоті], не_золоті))
        # про метал запис мовчить — не кажемо, що виконано; верх прикрасою не є
        self.assertIsNone(self._сказане([_річ("с", "сережки", "white"), _річ("в", "верх", "white")], не_золоті))

    def test_улюблене_і_нічого_про_решту(self):
        люблю = "like", "люблю зелений", self._річ(colours_family=["green"])
        self.assertEqual(self._сказане([_річ("б", "верх", "white"), _річ("з", "верх", "vivid_green")], люблю),
                         ("люблю зелений", "like", "з"))
        # «шарфів не ношу» виконує весь образ, а не річ; зони тіла й звички картка причиною не називає
        for рядок in (("never", "шарфів не ношу", self._річ(place=["scarf"])),
                      ("never", "не ношу чорного", self._річ(colours_family=["black"])),
                      ("never", "ховаю живіт", {"kind": "zone", "value": "waist"}), ("habit", "гублю їх", None)):
            with self.subTest(рядок[1]):
                self.assertIsNone(self._сказане([_річ("з", "верх", "vivid_green")], рядок))

    def test_люблю_нічого_не_вирішило_коли_вибору_не_було(self):
        """Лука «люблю чорний», а в пулі рукавичок інших і не було: уподобання складу не вирішувало."""
        профіль = {"уподобання": [{"вид": "like", "слова": "люблю зелений", "умова": self._річ(colours_family=["green"])}]}
        каталог = [рядок_барви("з", "верх", "vivid_green"), рядок_барви("ш", "шарф", "white")]
        речі = [_річ("з", "верх", "vivid_green")]
        for ще, є in (((), None), ((рядок_барви("б", "верх", "white"),), ("люблю зелений", "like", "з"))):
            with self.subTest(ще=len(ще)):
                справжній = пул.зібрати(_ДЕНЬ, 1, 3, [*каталог, *ще], профіль=профіль)
                self.assertEqual({р["ід"] for р in справжній.речі}, {р["id"] for р in (*каталог, *ще)})
                self.assertEqual(про_неї.сказане(речі, профіль, _ДЕНЬ, справжній), є)

    def test_штучна_шкіра_для_тієї_що_натуральної_не_носить(self):
        без_шкіри = "never", "не ношу натуральну шкіру", {"kind": "item", "record": {
            "material.what": ["leather", "patent leather", "suede"], "origin": ["natural"], "composition.where": ["any part"]}}
        # про підкладку крамниця мовчить — чи виконано сказане, не знаємо
        for пара, є in ((("upper imitation_leather", "lining textile"), ("не ношу натуральну шкіру", "never", "ч")),
                        (("upper imitation_leather",), None), (("upper leather", "lining textile"), None)):
            with self.subTest(пара):
                _, _, річ = _річ("ч", "взуття", "black", "\nmaterial leather; where outside\norigin leather imitation")
                річ = replace(річ, запис=replace(річ.запис, крамниця=Крамниця(пара=пара)))
                self.assertEqual(self._сказане([("взуття", "ч", річ)], без_шкіри), є)


_ЗЕЛЕНЕ = {"kind": "item", "record": {"colours.family": ["green"]}}
_РЕЧІ = [рядок_барви(ід, слот, колір, f"kind {вид}") for ід, слот, колір, вид in (
    ("d-1", "сукня", "vivid_green", "dress"), ("d-2", "сукня", "black", "dress"), ("s-1", "взуття", "black", "ballet flats"),
    ("b-1", "сумка", "black", "tote"))]
_МОДЕЛЬ = {"вікно": 1_000_000, "джерело_вікна": "model_docs", "вихід": 4_000, "мова_картки": "uk"}


def _стилістка(з):
    """Склад обирає заглушка, а текст картки не приходить: картка йде словами коду."""
    return _складач(з) if з["вид"] in ("складання", "ремонт", "вибір") else {
        "збій": {"вид": "обрив", "що": "", "секунди": 1}}


class ВідПрофілюДоКартки(unittest.TestCase):
    """Кожен рядок «Розкажи про себе», який може лежати в профілі, — справжнім шляхом: пул, склад, суд, картка (#7806,
    #7807). «Не ношу підборів» і «люблю зелене» обривали весь образ, хоч окремі функції тести проходили."""

    def _картка(self, стать, *рядки):
        вхід = обвязка.вхід_с5(розмова="про_неї", каталог=_РЕЧІ, факти={"подія": "everyday"}, модель=_МОДЕЛЬ, профіль={
            "sex": стать, "уподобання": [{"вид": в, "слова": с, **({"умова": у} if у else {})} for в, с, у in рядки]})
        вихід, журнал = обвязка.прогнати(протокол, вхід, _стилістка)
        self.assertEqual(вихід["відмови"], [])
        текст, *_ = (з["модель"]["messages"][0]["content"] for з in журнал["запити"] if з["рука"] == 1 and з["вид"] == "опис")
        упало = [з for в in журнал["відповіді"] for з in в.get("звіт") or () if з.get("заява") == "explanation_failed"]
        картка, = (к for к in вихід["картки"] if к["рука"] == 1)
        return картка, текст, упало

    def test_кожен_вид_рядка_доходить_до_картки(self):
        умови = ({"kind": "no_heels"}, {"kind": "heel_height", "max_cm": 5}, {"kind": "zone", "value": "waist"}, _ЗЕЛЕНЕ,
                 {"kind": "item", "record": {"place": ["dress"], "colours.family": ["red"]}},
                 {"kind": "item", "record": {"kind": ["skirt", "skort"]}}, None)
        for стать in (ЖІНКА, ЧОЛОВІК):
            for вид in уподобання.ВИДИ:
                with self.subTest(стать=стать, вид=вид):
                    рядки = [(вид, f"слова {н}", у) for н, у in enumerate(умови)
                             if not (вид == "never" and у is _ЗЕЛЕНЕ)]
                    for рядок in рядки:
                        картка, _, упало = self._картка(стать, рядок)
                        self.assertEqual((картка["збій"], упало), (None, []), рядок)
                    self.assertEqual(self._картка(стать, *рядки)[2], [])

    def test_люблю_сказано_в_тексті_а_про_підбори_ні(self):
        self.assertIn("said_about_herself", self._картка(ЖІНКА, ("like", "люблю зелене", _ЗЕЛЕНЕ))[1])
        self.assertNotIn('"quote":"не ношу підборів"',
                         self._картка(ЖІНКА, ("never", "не ношу підборів", {"kind": "no_heels"}))[1])

    def test_збій_пояснення_не_забирає_образу(self):
        for де in ("сказане", "відлуння"):
            with self.subTest(де), patch.object(про_неї, де, side_effect=KeyError("слот")):
                картка, _, упало = self._картка(ЖІНКА, ("like", "люблю зелене", _ЗЕЛЕНЕ))
                self.assertIsNone(картка["збій"])
                self.assertEqual([з["причина"].split(": ", 1)[1] for з in упало], ["KeyError: 'слот'"])


if __name__ == "__main__":
    unittest.main()
