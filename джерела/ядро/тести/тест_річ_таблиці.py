"""Нова таблиця речі: питання, читання рядків і чотири стани відповіді — зокрема на 340 записах моделі."""
import json
import unittest
from functools import lru_cache
from pathlib import Path

from ядро import питання_речі as таблиця
from ядро.поняття import Річ
from ядро.річ_таблиці import (ДВІ_ВІДПОВІДІ, ЗВИЧНЕ, НЕ_ЗНАЄМО, НЕ_ПИТАЛИ, НЕ_ПРОЧИТАНО, ПОЗА_ПЕРЕЛІКОМ, ПРОПУЩЕНО, СКАЗАНО,
                              Волокно, Крамниця)
from читання_запису import зі_збереженого, прочитати, розділити

ПРОБА = Path(__file__).parent / "фікстури"
РЕДАКЦІЇ = {"записи_300.json": 1, "записи_40.json": 2}


@lru_cache(maxsize=1)
def записи():
    return {(файл, н): прочитати(з["запис"], редакція) for файл, редакція in РЕДАКЦІЇ.items()
            for н, з in json.loads((ПРОБА / файл).read_text("utf-8")).items()}


def річ(рядки, редакція=таблиця.РЕДАКЦІЯ):
    return прочитати(рядки, редакція)


class Питання(unittest.TestCase):
    def test_кожне_питання_стоїть_у_тексті_запиту(self):
        текст = таблиця.текст()
        for питання in таблиця.ПИТАННЯ:
            self.assertIn(f"- `{питання}` [", текст)
        for види in таблиця.ВИДИ.values():
            for вид in види:
                self.assertIn(вид, текст)

    def test_звичне_стоїть_у_переліку_й_назване_моделі(self):
        """Звичне, якого модель не бачила в «Звичного не пиши», вона б не пропускала свідомо."""
        форма = "\n".join(таблиця.ТАБЛИЦЯ["форма"])
        for ключ, опис in таблиця.ВІДПОВІДІ.items():
            if "звичне" not in опис or "звичне_до_редакції" in опис or ключ == "material.where":
                continue
            with self.subTest(ключ):
                self.assertIn(опис["звичне"], опис["слова"])
                self.assertIn(опис["звичне"], форма)

    def test_умови_говорять_словами_переліків(self):
        for ключ, опис in таблиця.ВІДПОВІДІ.items():
            for умова in filter(None, (опис.get("коли"), опис.get("звичне_коли"), *опис.get("також", ()))):
                про = умова.get("відповідь") or умова.get("частина") and f"{опис['питання']}.{умова['частина']}"
                for слово in (*умова.get("слова", ()), *умова.get("крім", ())):
                    self.assertIn(слово, таблиця.слова(про), ключ)


class Стани(unittest.TestCase):
    def test_чотири_стани_різні(self):
        р = річ("place top | kind shirt | hem hip bones | back ?")
        self.assertEqual((р["hem"].стан, р["hem"].слова), (СКАЗАНО, ("hip bones",)))
        self.assertEqual((р["logo"].стан, р["logo"].слова), (ЗВИЧНЕ, ("none",)))
        self.assertEqual(р["back"].стан, НЕ_ЗНАЄМО)
        self.assertEqual(р["rise"].стан, НЕ_ПИТАЛИ)

    def test_де_звичного_нема_мовчання_не_стає_відповіддю(self):
        """Застібка верхнього шару й чи тримається одяг без бретель: нема відповіді — перепитати, а не «нема»."""
        for рядки, ключ in (("place outer layer | kind coat", "closure.front"),
                            ("place dress | kind dress | neckline shape one shoulder", "stays put")):
            давній, новий = річ(рядки, 2), річ(рядки)
            self.assertEqual((давній[ключ].стан, новий[ключ].стан), (НЕ_ПИТАЛИ, НЕ_ЗНАЄМО))
            self.assertIn(ключ, {в.ключ for в in новий.вади})
            self.assertNotIn(ключ, {в.ключ for в in давній.вади})

    def test_питання_з_умовою(self):
        закрита = річ("place top | kind sweater | sleeve wrist")
        self.assertEqual(закрита["stays put"].стан, НЕ_ПИТАЛИ)
        self.assertEqual(закрита["closure.with"].стан, НЕ_ПИТАЛИ)
        self.assertEqual(закрита["sleeve volume"].слова, ("straight",))
        без_бретель = річ("place top | kind cami or bandeau | sleeve strapless")
        self.assertEqual(річ("place shoes | kind mules")["stays put"].слова, ("securely",))
        self.assertEqual(без_бретель["sleeve volume"].слова, ("none",))

    def test_давній_запис_читається_за_своїми_питаннями(self):
        """У редакції 1 рисунок і плече були звичними, а про фото не питали; тепер мовчання — пропуск."""
        рядки = "place top | kind t-shirt | sleeve above elbow"
        давній, новий = річ(рядки, 1), річ(рядки)
        self.assertEqual((давній["shoulder"].стан, давній["shoulder"].слова), (ЗВИЧНЕ, ("natural",)))
        self.assertEqual(давній["photos show"].стан, НЕ_ПИТАЛИ)
        self.assertNotIn("pattern", {в.ключ for в in давній.вади})
        self.assertEqual((новий["shoulder"].стан, новий["photos show"].стан), (НЕ_ЗНАЄМО, НЕ_ЗНАЄМО))
        self.assertLessEqual({"shoulder", "photos show", "pattern"}, {в.ключ for в in новий.вади})

    def test_слово_й_частина_яких_ще_не_було_не_стають_ні(self):
        рядки = "place top | kind sweater | surface knit pattern | fit top straight"
        давній, новий = річ(рядки, 2), річ(рядки)
        self.assertEqual((давній["surface"].є("openwork"), новий["surface"].є("openwork")), (None, False))
        self.assertEqual((давній["fit.belly"].стан, новий["fit.belly"].стан), (НЕ_ПИТАЛИ, НЕ_ЗНАЄМО))

    def test_невідоме_питання_чи_слово_падає_одразу(self):
        р = річ("place top | kind shirt")
        with self.assertRaises(KeyError):
            р["довжина"]
        with self.assertRaises(KeyError):
            р["season"].є("осіння")


class Порівняння(unittest.TestCase):
    def test_між_двома_сходинками_ще_не_певно(self):
        р = річ("place dress | kind dress | hem knee / below knee | warms slightly")
        край = р["hem"]
        self.assertIsNone(край.є("knee"))
        self.assertTrue(край.є("knee", "below knee"))
        self.assertFalse(край.є("ankle"))
        self.assertTrue(край.від("knee"))
        self.assertIsNone(край.від("below knee"))
        self.assertTrue(край.до("below knee"))
        self.assertFalse(р["warms"].від("well"))

    def test_невідоме_не_стає_ні(self):
        р = річ("place dress | kind dress | hem ? | dressiness adapts")
        self.assertIsNone(р["hem"].є("knee"))
        self.assertIsNone(р["hem"].від("knee"))
        self.assertIsNone(р["dressiness"].від("smart"))

    def test_кілька_слів_водночас_певні_кожне(self):
        р = річ("place bag | kind bag | metal gold / dark | bag size small; carried in hand / crossbody")
        self.assertTrue(р["metal"].є("dark"))
        self.assertTrue(р["bag.carried"].є("crossbody"))
        self.assertFalse(річ("place bag | kind bag | metal none")["metal"].є("gold"))


class Читання(unittest.TestCase):
    def test_списки(self):
        р = річ("d slit at side / front, main: високий розріз\nd elastic at bottom edge, up close: гумка\n"
                "c base, main, khaki, olive / green, medium, muted, warm: теплий хакі\n"
                "c trim, small, black: чорний кант\n"
                "place bottom | kind trousers | material leather | material fur; where inside | origin leather imitation\n"
                "pattern stripe; name тонка біла смужка; size small\nstyle rock clearly / boho slightly\nmore: вільні штани")
        розріз, гумка = р.деталі
        self.assertEqual((розріз.назва, розріз["where"].слова), ("високий розріз", ("side", "front")))
        self.assertEqual((гумка.назва, гумка["seen"].слова), ("гумка", ("up close",)))
        хакі, чорний = р.кольори
        self.assertEqual((хакі["plain name"].слова, хакі["family"].слова, хакі["undertone"].слова),
                         (("khaki",), ("olive", "green"), ("warm",)))
        self.assertEqual((чорний["family"].слова, чорний["family"].стан, чорний["purity"].стан),
                         (("black",), ЗВИЧНЕ, НЕ_ПИТАЛИ))
        шкіра, хутро = р.матеріали
        self.assertEqual((шкіра["where"].слова, р.справжнє(шкіра).слова), (("outside",), ("imitation",)))
        self.assertEqual((хутро["where"].слова, р.справжнє(хутро).стан), (("inside",), НЕ_ЗНАЄМО))
        self.assertEqual((р.рисунки[0].назва, р.рисунки[0]["direction"].стан), ("тонка біла смужка", НЕ_ЗНАЄМО))
        self.assertEqual((р.стилі, р.ще), ((("rock", "clearly"), ("boho", "slightly")), "вільні штани"))

    def test_слово_поза_переліком_не_стає_відповіддю(self):
        р = річ("place shoes | kind other: чешки | shoe toe shape клиноподібний; toes closed | щось дивне")
        self.assertEqual((р["kind"].слова, р["kind"].своє), (("other",), ("чешки",)))
        self.assertEqual(р["shoe.toe shape"].стан, НЕ_ЗНАЄМО)
        вади = {(в.ключ, в.чому, в.слово) for в in р.вади}
        self.assertIn(("shoe.toe shape", ПОЗА_ПЕРЕЛІКОМ, "клиноподібний"), вади)
        self.assertIn(("", НЕ_ПРОЧИТАНО, "щось дивне"), вади)
        self.assertIn(("shoe.sole", ПРОПУЩЕНО, ""), вади)

    def test_усі_частини_питання_без_його_назви(self):
        """Рядок «top ends at …; heel …» без слова `shoe` — теж про взуття: усі ці частини має лише одне питання."""
        пара = річ("place shoes | kind loafers\ntop ends at foot; heel block; heel height up to 3 cm; toes closed; sole ?")
        self.assertTrue(пара["shoe.heel"].є("block"))
        self.assertTrue(пара["shoe.top ends at"].є("foot"))
        self.assertNotIn(НЕ_ПРОЧИТАНО, {в.чому for в in пара.вади})
        сумка = річ("place bag | kind tote\nsize large; carried on shoulder / in hand; shape tall")
        self.assertTrue(сумка["bag.size"].є("large"))
        чуже = річ("place bag | kind tote\nsize large; heel block")
        self.assertIn(НЕ_ПРОЧИТАНО, {в.чому for в in чуже.вади})

    def test_порожнє_й_частина_без_питання(self):
        р = річ("place headwear | kind beret | metal\nbrim none")
        self.assertEqual((р["metal"].стан, р["metal"].слова), (СКАЗАНО, ()))
        self.assertEqual(р["accessory.brim"].слова, ("none",))
        self.assertEqual(річ("sole thickness thick | place shoes")["shoe.sole thickness"].слова, ("thick",))
        self.assertIn(("", НЕ_ПРОЧИТАНО), {(в.ключ, в.чому) for в in річ("place bag | kind bag\nbrim none").вади})

    def test_комплект(self):
        р = річ("place set | kind trouser suit | dressiness smart\n+\nplace outer layer | kind blazer | warms slightly\n"
                "+\nplace bottom | kind trousers | dressiness neat")
        жакет, штани = р.речі
        self.assertEqual((р["warms"].стан, жакет["warms"].слова), (НЕ_ПИТАЛИ, ("slightly",)))
        self.assertEqual((жакет["dressiness"].слова, штани["dressiness"].слова), (("smart",), ("neat",)))
        self.assertIn(("hem", 2), {(в.ключ, в.річ) for в in р.вади})

    def test_стиль_цілого_і_дані_крамниці_має_кожна_річ_комплекту(self):
        рядки = "place set | kind matching set | style rock clearly\n+\nplace top | kind cami or bandeau"
        топ, = прочитати(рядки, таблиця.РЕДАКЦІЯ, Крамниця(сезон=("winter",))).речі
        self.assertEqual((топ["style"].слова, топ.стилі, топ.крамниця.сезон),
                         (("rock",), (("rock", "clearly"),), ("winter",)))

    def test_чужий_вид_даних_крамниці_видно_одразу(self):
        Крамниця(склад=(Волокно("shell", "wool", 80), Волокно("lining", "viscose")), наповнювач="down", сезон=("winter",),
                 підкладка="none", водостійкість="waterproof", підбор_см=6.5, підошва=("leather", "rubber"), ден=40,
                 мірки={"довжина": {"value": [60, 64], "unit": "cm"}})
        for поле, значення in (("наповнювач", {"filling": "down", "degree": "warm"}), ("наповнювач", "пух"),
                               ("сезон", "winter"), ("підбор_см", (4, 6)), ("підбор_см", "6"), ("підошва", "leather"),
                               ("склад", ({"fiber": "wool", "part": "shell", "share": 80},)),
                               ("склад", (Волокно("shell", "wool", "невідомо"),)), ("мірки", {"довжина": 60})):
            with self.subTest(поле, значення=значення), self.assertRaises(ValueError):
                Крамниця(**{поле: значення})

    def test_стиль_без_сили_перепитуємо(self):
        р = річ("place top | kind cami or bandeau | style rock clearly / boho")
        self.assertEqual(р.стилі, (("rock", "clearly"), ("boho", None)))
        self.assertIn(("style", ПРОПУЩЕНО, "boho"), {(в.ключ, в.чому, в.слово) for в in р.вади})

    def test_доповнення_заступає_лише_те_чого_бракувало(self):
        рядки = ("d pleats at край, at once: дрібні\nd манжетик at cuff, at once: білий\nc base, main, blue: синій\n"
                 "place top | kind cami or bandeau | colours див. вище | dressiness everyday")
        ще = "d wide cuff at cuff, at once: білий\nc base, main, blue, blue, dark, clear, cool: синій\n" \
             "dressiness evening | character restrained"
        було, стало = прочитати(рядки, 3), прочитати(рядки, 3, доповнення=ще)
        self.assertEqual([д["what"].слова for д in стало.деталі], [("pleats",), ("wide cuff",)])
        self.assertEqual([к["lightness"].слова for к in стало.кольори], [("dark",)])
        self.assertEqual((стало["dressiness"].слова, стало["character"].слова), (("everyday",), ("restrained",)))
        ключі = [{в.ключ for в in р.вади} for р in (було, стало)]
        self.assertLessEqual({"details.what", "colours.lightness", "character"}, ключі[0] - ключі[1])

    def test_доповнення_речі_комплекту(self):
        рядки = "place set | kind matching set\n+ 1\nplace top | kind cami or bandeau\n+ 2\nplace bottom | kind shorts"
        верх, низ = прочитати(рядки, 3, доповнення="+ 2\nstretch no").речі
        self.assertEqual((верх["stretch"].знаємо, низ["stretch"].слова), (False, ("no",)))

    def test_давнє_слово_читається_нинішнім(self):
        self.assertTrue(річ("place swimwear | purpose beach and water", 2)["purpose"].є("beach and water"))

    def test_не_та_річ_на_фото_решти_не_питають(self):
        self.assertEqual(річ("photos show other item").вади, ())

    def test_відповідь_ділиться_на_речі(self):
        self.assertEqual(розділити("=01\nplace top\nkind cami or bandeau\n\n= 2\nplace bottom"),
                         {"01": "place top\nkind cami or bandeau", "2": "place bottom"})


class СправжніЗаписи(unittest.TestCase):
    def test_кожен_має_місце_вид_і_деталі(self):
        for номер, р in записи().items():
            with self.subTest(номер):
                self.assertTrue(р["place"].знаємо)
                self.assertEqual("set" in р.місця, bool(р.речі))
                for р_ in р.речі or (р,):
                    # 541: перша «+» — чернетка моделі про обидві речі разом, з двома місцями й двома видами.
                    двічі = ("kind", ДВІ_ВІДПОВІДІ) in {(в.ключ, в.чому) for в in р_.вади}
                    self.assertTrue(р_["kind"].знаємо or двічі and номер[-1] == "541")

    def test_читач_розуміє_рядки(self):
        """Непрочитане й слова поза переліками — поодинокі: разом не більше двох на десять записів."""
        вади = [в for р in записи().values() for в in р.вади if в.чому != ПРОПУЩЕНО]
        self.assertLess(len(вади), 60, вади)

    def test_збережена_річ_читається_тією_самою(self):
        """Сесія й каталог зберігають слова моделі, а не прочитане: назад — та сама річ, і вона, і речі комплекту."""
        крамниця = Крамниця(склад=(Волокно("shell", "wool", 80), Волокно("lining", "viscose")), сезон=("winter",),
                             підбор_см=6.5, мірки={"довжина": {"value": [60, 64], "unit": "cm"}})
        комплектів = 0
        for номер, р in записи().items():
            комплектів += bool(р.речі)
            р = прочитати(р.рядки, р.редакція, крамниця, "dressiness everyday | style rock clearly")
            for запис in (р, *р.речі):
                збережене = json.loads(json.dumps(запис.в_json(), ensure_ascii=False))
                self.assertLessEqual(set(збережене), {"редакція", "рядки", "доповнення", "крамниця", "річ"})
                self.assertEqual(зі_збереженого(збережене), запис, номер)
        self.assertTrue(комплектів)

    def test_річ_ядра_зберігає_запис_за_таблицею(self):
        рядки = "place set | kind matching set\n+ 1\nplace top | kind cami or bandeau\n+ 2\nplace bottom | kind shorts"
        ціле = прочитати(рядки, таблиця.РЕДАКЦІЯ, Крамниця(ден=40), "+ 2\nstretch no")
        for запис in (ціле, ціле.речі[1], None):
            річ_ = Річ(ід="р1", слот="низ", запис=запис)
            назад = Річ.з_json(json.loads(json.dumps(річ_.в_json(), ensure_ascii=False)))
            self.assertEqual((назад.запис, назад.в_json()), (запис, річ_.в_json()))
        self.assertNotIn("запис", назад.в_json())

    def test_рядки_збережено_дослівно(self):
        сирі = {файл: json.loads((ПРОБА / файл).read_text("utf-8")) for файл in РЕДАКЦІЇ}
        for (файл, номер), р in записи().items():
            self.assertEqual(р.рядки, сирі[файл][номер]["запис"])


class ТеСамеПитанняДвічі(unittest.TestCase):
    """Модель повторила питання в одному записі: друга відповідь не затирає першої мовчки (#6704)."""

    def test_де_відповідей_кілька_вони_складаються(self):
        р = річ("place outer layer | kind puffer | style minimalism clearly | style rock slightly\n"
                "collar type hood; height to chin | collar type stand | collar type fur")
        self.assertEqual(р["collar.type"].слова, ("hood", "stand", "fur"))
        self.assertEqual(р["collar.height"].слова, ("to chin",))
        self.assertEqual(р.стилі, (("minimalism", "clearly"), ("rock", "slightly")))

    def test_де_відповідь_одна_різні_йдуть_у_вади(self):
        рядки = "place bag | kind bag\nshine amount matte; where all over | shine amount shiny; where all over"
        р = річ(рядки)
        self.assertEqual((р["shine.amount"].стан, р["shine.where"].слова), (НЕ_ЗНАЄМО, ("all over",)))
        self.assertEqual([в.слово for в in р.вади if в.чому == ДВІ_ВІДПОВІДІ], ["matte / shiny"])
        після = прочитати(рядки, таблиця.РЕДАКЦІЯ, доповнення="shine amount matte; where small areas")
        self.assertEqual((після["shine.amount"].слова, після["shine.where"].слова), (("matte",), ("all over",)))
        self.assertNotIn(ДВІ_ВІДПОВІДІ, {в.чому for в in після.вади})

    def test_знак_питання_поруч_із_відповіддю_її_не_знімає(self):
        for рядки in ("thickness ? | thickness thin", "thickness thin | thickness ?", "thickness thin | thickness thin"):
            self.assertEqual(річ(f"place top | kind cami or bandeau\n{рядки}")["thickness"].слова, ("thin",), рядки)


if __name__ == "__main__":
    unittest.main()
