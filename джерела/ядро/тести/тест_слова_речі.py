"""Назва й факти картки зі слів нового запису речі (`ядро/назва_речі.py`, `ядро/факти_речі.py`)."""
import json
import re
import unittest
from pathlib import Path
from types import SimpleNamespace

from читання_запису import прочитати
from ядро import (запит, картка, назва_речі, питання_речі, примірка, річ_гардероба, ситуація, слова_запису,
                  факти_речі)
from ядро.поняття import НЕВІДОМО, Річ, Ситуація, Факт
from ядро.річ_таблиці import Волокно, КОДИ_КРАМНИЦІ, Крамниця
from ядро.тести.записи_проб import РЕДАКЦІЇ, річ_запису

_ПРОБА = Path(__file__).parent / "фікстури"


def _річ(рядки, **крамниця):
    return прочитати(рядки, питання_речі.РЕДАКЦІЯ, Крамниця(**крамниця))


def _погода(рядки, **крамниця):
    return факти_речі.для_погоди(річ_запису(рядки, дані_крамниці=Крамниця(**крамниця)))


def _назва(рядки):
    return назва_речі.назва(_річ(рядки))


class Назва(unittest.TestCase):
    def test_кожен_вид_і_кожне_місце_мають_шість_форм(self):
        види = {в for перелік in питання_речі.ВИДИ.values() for в in перелік}
        self.assertEqual(set(назва_речі.ВИДИ), види)
        self.assertEqual(set(назва_речі.МІСЦЯ), set(питання_речі.ВИДИ))
        for слово, (рід, *форми) in {**назва_речі.ВИДИ, **назва_речі.МІСЦЯ}.items():
            self.assertIn(рід, ("ч", "ж", "с", "мн"), слово)
            self.assertEqual((len(форми), all(форми)), (6, True), слово)

    def test_колір_узгоджено_з_видом(self):
        н = _назва("c base, main, blue, blue, medium, clear, cool: deep blue\nplace top | kind shirt")
        self.assertEqual((н["н"], н["р"], н["з"], н["о"]),
                         ("синя сорочка", "синьої сорочки", "синю сорочку", "синьою сорочкою"))
        self.assertEqual(_назва("c base, main, black, black: black\nplace bottom | kind trousers")["р"], "чорних штанів")

    def test_колір_не_прикметник_стоїть_після_речі(self):
        н = _назва("c base, main, khaki, olive: khaki\nplace outer layer | kind coat")
        self.assertEqual((н["н"], н["м"]), ("пальто кольору хакі", "пальті кольору хакі"))

    def test_слово_крамниці_впізнає_колір_запису(self):
        """Її «темно-синій» і код `navy` — той самий колір (`річ_гардероба._колір_не_той`)."""
        річ = _річ("c base, main, navy, blue, dark, clear, cool: navy\nplace top | kind sweater")
        self.assertEqual(назва_речі.колір(річ), "темно-синій")
        self.assertFalse(річ_гардероба._колір_не_той(річ, "темно-синій"))
        self.assertTrue(річ_гардероба._колір_не_той(річ, "червоний"))

    def test_колір_поза_переліком_зветься_родиною(self):
        річ = _річ("c base, main, other: oxblood, red, dark: oxblood\nplace top | kind shirt")
        self.assertEqual((назва_речі.назва(річ)["н"], факти_речі.кольори(річ)), ("темно-червона сорочка", "темно-червоний"))

    def test_світлоту_каже_назва_коли_слово_кольору_її_не_каже(self):
        """Перша сцена за новим записом (#5652): графітове пальто картка звала «сірим»."""
        for барва, назва in (("grey, grey, very dark", "темно-сіре"), ("blue, blue, dark", "темно-синє"),
                             ("grey, grey, light", "світло-сіре"), ("blue, blue, light", "блакитне"),
                             ("grey, grey, medium / dark", "сіре"), ("beige, beige, light", "бежеве"),
                             ("navy, blue, very dark", "темно-синє"), ("chocolate, brown, dark", "шоколадне"),
                             ("black, black, very dark", "чорне")):
            річ = _річ(f"c base, main, {барва}, ?, neutral: проба\nplace outer layer | kind coat")
            self.assertEqual(назва_речі.назва(річ)["н"], f"{назва} пальто", барва)
            self.assertEqual(факти_речі.кольори(річ), назва_речі.колір(річ), барва)
        графіт = _річ("c base, main, grey, grey, very dark, ?, neutral: graphite\nplace outer layer | kind coat")
        self.assertFalse(річ_гардероба._колір_не_той(графіт, "сірий"))

    def test_колір_речі_каже_основа(self):
        рядки = ("c sole, main, white, white: white\nc pattern, noticeable, red, red: red letters\n"
                 "c base, main, beige, beige: sand\nplace shoes | kind plimsolls")
        self.assertEqual(_назва(рядки)["н"], "бежеві кеди")

    def test_рисунок_усієї_речі_йде_за_кольором(self):
        основа = "c base, main, blue, blue: blue\nplace dress | kind dress | pattern "
        self.assertEqual(_назва(основа + "dots; where all over")["н"], "синя сукня в горох")
        for інший in ("melange; where all over", "lettering; where one spot; spot bust"):
            self.assertEqual(_назва(основа + інший)["н"], "синя сукня")
        self.assertEqual(_назва("c base, main, blue, blue: blue\nplace outer layer | kind blazer | "
                                "pattern stripe; where all over")["н"], "синій жакет у смужку")

    def test_виду_нема_в_переліку_річ_зветься_місцем(self):
        self.assertEqual(_назва("c base, main, black, black: black\nplace shoes | kind other: leg warmers")["н"],
                         "чорне взуття")
        self.assertIsNone(_назва("c base, main, black, black: black"))

    def test_прикраса_без_кольору(self):
        self.assertEqual(_назва("c base, main, gold, yellow: gold\nplace earrings | kind hoops")["н"],
                         "сережки-кільця")

    def test_комплект_називає_речі_а_колір_лише_спільний(self):
        def комплект(другий):
            return _назва("place set | kind matching set\n+\nc base, main, grey, grey: grey\nplace top | "
                          f"kind sweater\n+\nc base, main, {другий}, {другий}: it\nplace bottom | kind leggings")["н"]
        self.assertEqual(комплект("grey"), "сірий комплект зі светра й легінсів")
        self.assertEqual(комплект("black"), "комплект зі светра й легінсів")

    def test_назви_340_записів_проб(self):
        """`назви_340.json` — назви, які код дає речам проб: нове правило назви видно на кожній із них."""
        for файл, назви in json.loads((_ПРОБА / "назви_340.json").read_text(encoding="utf-8")).items():
            записи = json.loads((_ПРОБА / файл).read_text(encoding="utf-8"))
            self.assertEqual({н: назва_речі.назва(прочитати(р["запис"], РЕДАКЦІЇ[файл]))["н"] for н, р in записи.items()},
                             назви)


class Словник(unittest.TestCase):
    def test_кожне_слово_питань_має_українське(self):
        for ключ, опис in питання_речі.ВІДПОВІДІ.items():
            for код in опис["слова"]:
                with self.subTest(ключ=ключ, код=код):
                    self.assertIsNone(re.search("[a-z]", слова_запису.українською(ключ, код)))

    def test_кожен_колір_відмінюється_або_стоїть_після_речі(self):
        незмінні = {слово for код in питання_речі.слова("colours.plain name")
                    if назва_речі._прикметник(слово := слова_запису.українською("colours.plain name", код), "ж") is None}
        self.assertEqual(незмінні, {"марсала", "фуксія", "хакі", "кемел"})


class Факти(unittest.TestCase):
    def test_чого_запис_не_каже_того_у_фактах_нема(self):
        річ = _річ("place shoes | kind pumps | warms ?")
        self.assertEqual((факти_речі.силует(річ), факти_речі.вигляд(річ), факти_речі.підбор(річ)), ({}, {}, None))
        self.assertNotIn("warmth", _погода("place shoes | kind pumps | warms ?"))

    def test_силует_і_край_словами_таблиці(self):
        річ = _річ("place dress | kind dress | hem knee / below knee | fit top fitted; hips loose | toward hem flares | "
                   "waistline none")
        self.assertEqual(факти_речі.силует(річ), {"cut": "верх облягає, стегна просторо; донизу розширюється",
                                                  "length": "коліно / під коліном"})

    def test_деталі_лише_ті_що_видно_одразу(self):
        річ = _річ("d bow at collar, main: big bow under the neck\nd topstitching at bottom edge, up close: double seam\n"
                   "place top | kind blouse")
        self.assertEqual(факти_речі.вигляд(річ)["details"], "big bow under the neck")

    def test_точне_від_крамниці_а_висоту_сходинкою_картка_не_каже(self):
        рядки = "place shoes | kind pumps | shoe heel block; heel height 5–8"
        self.assertEqual(факти_речі.підбор(_річ(рядки)), "стійкий")
        self.assertEqual(факти_речі.підбор(_річ(рядки, підбор_см=6.5)), "стійкий, 6.5 см")
        self.assertEqual(факти_речі.підбор(_річ(рядки, підбор_до_см=4)), "стійкий, до 4 см")
        self.assertEqual(факти_речі.підбор(_річ("place shoes | kind pumps", підбор_см=0)), "без підбора")

    def test_кожен_код_крамниці_має_слово(self):
        for поле in ("волокно", "наповнювач", "підошва"):
            self.assertEqual(set(факти_речі._КРАМНИЦЯ[поле]), set(КОДИ_КРАМНИЦІ[поле]) - {"none"})
        self.assertEqual(факти_речі.підбор(_річ("place shoes | kind plimsolls | shoe heel none")), "без підбора")

    def test_матеріал_волокно_й_утеплення(self):
        рядки = ("place outer layer | kind coat | material wool coating; where outside | material padding; where inside | "
                 "origin wool natural | warms well")
        факти = _погода(рядки, склад=(Волокно("shell", "polyamide", 20), Волокно("shell", "wool", 80),
                                      Волокно("lining", "viscose", 100)), наповнювач="down")
        self.assertEqual(факти, {
            "material": "вовна пальтова (натуральне)", "fiber": "вовна, поліамід", "insulation": "пух", "warmth": "добре"})
        self.assertEqual(_погода(рядки)["insulation"], "утеплювач")

    def test_дві_сходинки_тепла_ще_не_слово_про_річ(self):
        self.assertNotIn("warmth", _погода("place top | kind sweater | warms moderately / well"))

    def test_плащова_оболонка_лише_захищає(self):
        """Картка каже про тепло те саме, що знає стилістка (`придатність.лише_захист`); утеплений плащ гріє."""
        тренч = "place outer layer | kind trench | material raincoat fabric; where outside | warms moderately"
        self.assertEqual(_погода(тренч)["warmth"], "захисний шар без підтвердженого тепла")
        self.assertEqual(_погода(тренч.replace("moderately", "well"), наповнювач="down")["warmth"], "добре")

    def test_гладка_поверхня_сама_не_факт_а_поруч_з_іншою_факт(self):
        def поверхня(слова):
            return _погода(f"place bag | kind tote | surface {слова}").get("surface")
        self.assertEqual((поверхня("smooth"), поверхня("smooth / grained")), (None, "гладка / зерниста"))

    def test_факти_комплекту_кажуть_про_яку_річ(self):
        річ = _річ("place set | kind trouser suit\n+\nplace outer layer | kind blazer | hem waist\n+\n"
                   "place bottom | kind trousers | hem ankle")
        self.assertEqual(факти_речі.силует(річ)["length"], "жакет: талія; штани: щиколотка")

    def test_метал_прикраси_окремо_від_барви_каменя(self):
        """Золоті сережки з прозорим каменем картка звала «з білого металу»."""
        сережки = "c base, main, white, white, very light, ?, neutral: clear glass\nplace earrings | kind studs | metal gold"
        сумка = "c base, main, black, black, very dark, ?, neutral: black\nplace bag | kind bag | metal gold"
        факти = [факти_речі.для_картки(річ_запису(р), погода=False)[0] for р in (сережки, сумка)]
        self.assertEqual(факти, [{"color": "білий", "metal": "золотий"}, {"color": "чорний"}])

    def test_кольори_без_дрібного_й_споду(self):
        річ = _річ("c base, main, blue, blue: blue\nc pattern, noticeable, white, white: white\n"
                   "c trim, small, red, red: red\nc sole, noticeable, black, black: black\nplace shoes | kind plimsolls")
        self.assertEqual(факти_речі.кольори(річ), "синій, білий")
        self.assertEqual(факти_речі.кольори(_річ("place necklace | kind pendant | metal silver")), "срібний")


def _проба(номер):
    записи = json.loads((_ПРОБА / "записи_300.json").read_text(encoding="utf-8"))
    return прочитати(записи[номер]["запис"], РЕДАКЦІЇ["записи_300.json"])


class Картка(unittest.TestCase):
    """Річ із новим записом: картка й запит її тексту кажуть слова запису."""

    def _межа(self, день, профіль=None, **речі):
        склад = SimpleNamespace(
            речі=[{"н": н, "ід": р.ід, "слот": р.слот, "опора_опису": факти_речі.для_погоди(р)}
                  for н, р in речі.items()], заяви_картки=(), дія_для_вибору=None, свідомі=(), невідоме=(), рука=1)
        межа = запит.межа_картки(склад, день, записи=речі, профіль_силуету=профіль)
        return межа, {н: межа.факти[межа.адреси_речей[н]] for н in речі}

    def test_назва_й_вигляд_зі_слів_запису(self):
        сукня = Річ("с", "сукня", запис=_проба("338"))
        self.assertEqual(картка.назва_на_картці(сукня), "темно-синя сукня в горох")
        межа, факти = self._межа(ситуація.порожня("2026-12-23"), р1=сукня)
        self.assertEqual((факти["р1"]["label"], факти["р1"]["forms"]["з"], факти["р1"]["color"]),
                         ("темно-синя сукня в горох", "темно-синю сукню в горох", "темно-синій, білий"))
        self.assertNotIn("material", факти["р1"])     # погоди в її дні нема
        вигляд = {межа.факти[н]["field"]: межа.факти[н]["value"] for н in межа.вигляд}
        self.assertEqual({п: вигляд[п] for п in ("cut", "length")}, факти_речі.силует(сукня.запис))
        self.assertIsNone(re.search("[a-z]", вигляд["cut"] + вигляд["length"]))

    def test_про_погоду_картка_каже_матеріал_і_тепло(self):
        мороз = Ситуація(1, {"смуга_погоди": Факт("мороз", "її_слова", "мороз")}, {})
        рядки = ("place shoes | kind tall boots | material leather; where outside | material fur; where inside | warms strongly | "
                 "shoe sole deep tread")
        _, факти = self._межа(мороз, р1=Річ("ч", "взуття", запис=_річ(рядки)))
        self.assertEqual({п: факти["р1"].get(п) for п in ("material", "insulation", "sole", "warmth")},
                         {"material": "шкіра", "insulation": "хутро", "sole": "глибокий протектор", "warmth": "дуже"})

    def test_силует_для_її_мети_ті_самі_слова(self):
        сукня = Річ("с", "сукня", запис=_проба("338"))
        межа, _ = self._межа(ситуація.порожня("2026-12-23"), {}, р1=сукня)
        факти = [(ф["field"], ф["value"]) for ф in межа.факти.values() if ф.get("field") in ("cut", "length")]
        self.assertEqual(sorted(факти), sorted(факти_речі.силует(сукня.запис).items()), "кожен клас — один раз")

    def test_примірка_убору_що_тримає_форму(self):
        def речення(вид, форма):
            return примірка.речення(Річ("у", "головний_убір", запис=_річ(
                f"place headwear | kind {вид} | holds shape {форма}")), ())
        self.assertIsNotNone(речення("beret", "holds"))
        self.assertIsNotNone(речення("brimmed hat", "holds / between"))
        self.assertIsNone(речення("knit hat", "between"))
        self.assertIsNone(речення("brimmed hat", "drapes"))

    def test_невідоме_за_записом(self):
        вирок = SimpleNamespace(брак_полів={})
        def невідоме(рядки):
            річ = Річ("ч", "взуття", запис=_річ(рядки))
            return {з["поле"] for з in картка._невідомі_ознаки(річ, вирок, {"каблук", "підошва", "колір"}, False)}
        self.assertEqual(невідоме("place shoes | kind pumps"), {"колір", "каблук", "підошва"})
        self.assertEqual(невідоме("c base, main, black, black: black\nplace shoes | kind pumps | shoe heel stiletto; "
                                  "sole smooth"), set())
        # Запису нема, а колір відомий: сказала вона чи виміряно з фото.
        for колір, чекаємо in ((Факт("чорний", "її_слова", "чорний"), set()), (Факт({"hex": "#111111"}, "фото"), set()),
                               (Факт(НЕВІДОМО), {"колір"})):
            річ = Річ("ч", "взуття", поля={"колір": колір})
            self.assertEqual({з["поле"] for з in картка._невідомі_ознаки(річ, вирок, {"колір"}, False)}, чекаємо, колір)


if __name__ == "__main__":
    unittest.main()
